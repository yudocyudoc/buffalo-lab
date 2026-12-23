"""El método de Buffalo en lo más sencillo: un negocio inventado, un experimento, una pantalla.

    python -m prototipos.metodo_minimo

Modelo mínimo, moléculas e inferencia son los de `prototipos.inferencia`; el ATMS es el de IGC (`prototipos.atms`).
Aquí solo se unen: inferir, ensayar experimentos en el simulador, recibir el resultado, volver a inferir y apoyar.
El negocio inventado usa las ecuaciones de la biblioteca: prueba que el ciclo corre, no que acierte en uno real.
"""
from concurrent.futures import ProcessPoolExecutor
from itertools import product

import numpy as np

from .atms import ATMS, Rule
from .inferencia.inferencia import Problema, inferir
from .inferencia.piezas import BIBLIOTECA, INDICE, limites, simular

ANTES, SE_VA = 84, 28                       # días de registros; día en que se fue una persona del pico
TICKET, MARGEN, TURNO = 85, 0.60, 4 * 65    # pesos, fracción y pesos por día de la persona extra: los dice el dueño
VERDAD = {"esp_sensibilidad": 1.2, "esp_retardo": 10}  # Buffalo no la lee: solo recibe `registros`

DICE = {(): "Fila sola: esperan más, pero compran igual",
        ("cambio_entorno",): "Llega menos gente por algo de afuera; la fila no tiene que ver",
        ("espera_aleja",): "La espera cansa a los clientes y dejan de volver",
        ("abandono_en_fila",): "Ven la fila larga y se van sin comprar",
        ("encargado_ajusta",): "El encargado mueve al personal según ve la fila",
        ("recomendacion",): "Los clientes traen a otros clientes",
        ("fatiga",): "El equipo se cansa y atiende más lento",
        ("desgaste_equipo",): "La máquina rinde cada vez menos"}


def nombre(h):
    """El motor prueba pares cuando ninguna molécula sola alcanza."""
    return DICE[h] if h in DICE else " + ".join(DICE[(p,)] for p in h)


EXPERIMENTOS = {"Seguir igual 6 semanas": (42, 0), "Una persona más, 2 semanas": (14, 1),
                "Una persona más, 4 semanas": (28, 1), "Una persona más, 6 semanas": (42, 1)}


def turnos(dias, mas):
    t = np.where(np.arange(dias) < SE_VA, 5.0, 4.0)
    t[ANTES:] += mas
    return t


def registros(parametros, dias=ANTES, mas=0, semilla=1, ajeno=None):
    """Lo que vería el negocio en el pico: tickets y minutos de espera por semana, con azar y error de medición.
    `ajeno` es una causa que no está en la biblioteca."""
    x = limites(dias)[2].copy()
    for k, v in {"V0": 150, "Wb": 4, "S0": 5, "compras_por_visita": 0.9, "permanencia": 60, **parametros}.items():
        if k in INDICE:
            x[INDICE[k]] = v
    turno, azar = turnos(dias, mas), np.random.default_rng(semilla)
    s, ruido = simular(x, {"personal_programado": turno}, dias, perturbar=ajeno), azar.normal(0, 1, (2, 200))[:, :dias]
    media = s["compras"][0] * (1 + 0.03 * ruido[0])
    tickets = media + np.sqrt(media) * np.random.default_rng(semilla + 1).normal(0, 1, 200)[:dias]
    semana = lambda y: y.reshape(-1, 7).mean(1).tolist()
    return {"dias": dias, "bloque": 7, "entradas": {"personal_programado": turno.tolist()}, "observables": {
        "compras": {"valores": semana(tickets), "error_relativo": 0.015, "conteo": True},
        "espera": {"valores": semana(s["espera"][0] * (1 + 0.10 * ruido[1])), "error_relativo": 0.05}}}


def que_lo_produce(datos, solo=None, **k):
    """Inferencia: la fila sola y la fila más cada molécula. Devuelve las que producen los datos con sus parámetros,
    las que caen, y las que caben sin que los datos las pidan."""
    r = inferir(datos, max_piezas=1, piezas=solo, con_preguntas=False, con_comodines=False, con_distinguir=False, **k)
    vivas = {tuple(m["piezas"]): m["parametros"] for m in r["minimas"]}
    return vivas, [tuple(d["piezas"]) for d in r["descartadas"]], [tuple(e) for e in r["compatibles"] if tuple(e) not in vivas]


def _ensayo(caso):
    (nombre, h, par), semilla, solo = caso
    dias, mas = EXPERIMENTOS[nombre]
    futuro = registros({k: v["mejor"] for k, v in par.items()}, ANTES + dias, mas, 100 + semilla)
    return list(que_lo_produce(futuro, solo, gens=30, pob=24)[0]) == [h]


def ensayar(vivas, repeticiones=8):
    """Antes de pagar un experimento, se corre en el simulador: si una hipótesis fuera la cierta, ¿caería la otra?"""
    claves = [(e, h, vivas[h]) for e in EXPERIMENTOS for h in vivas]
    casos = [(c, s, [p for h in vivas for p in h]) for c, s in product(claves, range(repeticiones))]
    with ProcessPoolExecutor() as grupo:
        sola = np.reshape(list(grupo.map(_ensayo, casos)), (len(claves), repeticiones)).mean(1)
    return {(e, h): float(v) for (e, h, _), v in zip(claves, sola)}


def costo(nombre):
    dias, mas = EXPERIMENTOS[nombre]
    return dias * mas * TURNO


def elegir(tabla, vivas):
    """El que más separa; si empatan, el más barato. Ninguno, si en el simulador ninguno separa nada."""
    if len(vivas) > 1 and not any(tabla.values()):
        return None
    return max(EXPERIMENTOS, key=lambda e: (round(np.mean([tabla[e, h] for h in vivas]), 1), -costo(e)))


# ---------- ATMS: en qué se apoya cada conclusión ----------
HECHOS = {"M1": "tickets y espera de 12 semanas", "M2": "tickets y espera durante la prueba"}
SUPUESTOS = {"S0": "las fórmulas de la biblioteca describen bien tu negocio",
             "S1": "durante la prueba no cambió nada más",
             "S2": "la causa es una sola y está entre las moléculas que probé",
             "S3": "quien contrates rendirá como la persona de la prueba",
             "D1": f"el ticket de ${TICKET}, el margen de {MARGEN:.0%} y el turno de ${TURNO} son como dices"}
BAJARON, SUBIERON = "Las ventas del pico bajaron", "Las ventas del pico subieron en la prueba"
POR_ELLA, PAGA = "Subieron por la persona extra", "Contratarla pagaría su turno"


def armar(reglas, contradicciones, hechos, hipotesis=()):
    if any(not antecedentes for antecedentes, _ in reglas):
        raise ValueError("Una conclusión sin premisas no tiene en qué apoyarse")
    return ATMS(set(SUPUESTOS) | {nombre(h) for h in [*DICE, *hipotesis]}, set(hechos),
                [Rule(f"r{i}", tuple(a), c) for i, (a, c) in enumerate(reglas)], {frozenset(n) for n in contradicciones})


def estado(a, nodo):
    """En firme: se apoya solo en lo medido. Condicionado: en lo medido y en supuestos, que se nombran."""
    contexto = frozenset(a.assumptions & set(SUPUESTOS))
    mide = lambda n: n["via"] == "fact" or any(mide(p) for p in n["premises"])
    vivos = [(frozenset(c["environment"]), mide(c)) for c in a.explain(nodo)["paths"]
             if a._consistent(contexto | set(c["environment"]))]
    for env, medido in sorted(vivos, key=lambda v: len(v[0])):
        if medido and env <= contexto:
            return ("condicionado a", sorted(env)) if env else ("en firme", [])
    return ("sin comprobar", []) if vivos else ("no se sostiene", [])


def si_se_retira(a, supuesto):
    """Qué conclusiones caen y qué hipótesis vuelven a estar en pie."""
    caen = [n for n, c in a.what_if(disable_assumptions=[supuesto])["changed_nodes"].items() if n != supuesto and not c["after"]]
    return caen, sorted(x for n in a.nogoods if supuesto in n for x in n - {supuesto})


def cambio(datos, a, b):
    """Diferencia de tickets por día entre dos pares de semanas y su error (2 errores estándar)."""
    c = np.array(datos["observables"]["compras"]["valores"])
    x, y = c[a].mean(), c[b].mean()
    return y - x, 2 * np.sqrt((x + y) / 14 + 2 * (0.03 * x) ** 2 / 14)


def la_persona_agrega(datos, despues):
    """El mismo negocio con ella y sin ella, según cada explicación en pie. Verdadero solo si todas dicen que vende más.
    Comparar antes y después no basta: las ventas pueden subir por otra razón, o sin que se haya puesto a nadie."""
    dias, con = datos["dias"], np.array(datos["entradas"]["personal_programado"])
    sin = np.where(np.arange(dias) < ANTES, con, turnos(dias, 0))
    if not despues or np.array_equal(con, sin):
        return False
    for par in despues.values():
        x = limites(dias)[2].copy()
        for k, v in par.items():
            if k in INDICE:
                x[INDICE[k]] = v["mejor"]
        a, b = (simular(x, {"personal_programado": t}, dias)["compras"][0, -14:].mean() for t in (con, sin))
        if a - b < 1:                            # menos de un ticket al día
            return False
    return True


def apoyar(antes, caen, datos=None, despues=(), caen_despues=(), caben=()):
    reglas, contra = [], [{nombre(h), "S0"} for h in caen]
    baja, error = cambio(antes, slice(2, 4), slice(-2, None))
    if baja < -error:
        reglas.append((["M1"], BAJARON))
    if datos is None:
        return armar(reglas, contra, ["M1"], caen)
    contra += [{nombre(h), "S0", "S1"} for h in caen_despues if h not in caen]
    sube, error = cambio(datos, slice(10, 12), slice(-2, None))
    if sube > error:
        reglas.append((["M1", "M2"], SUBIERON))
        if la_persona_agrega(datos, despues):
            reglas.append(([SUBIERON, "S0", "S1"], POR_ELLA))
            if (sube - error) * TICKET * MARGEN > TURNO:
                reglas.append(([POR_ELLA, "D1", "S3"], PAGA))
    if len(despues) == 1 and list(despues) != [()] and not caben:
        reglas.append((["M1", "M2", "S0", "S1", "S2"], "Causa: " + nombre(list(despues)[0])))
    return armar(reglas, contra, HECHOS, [*caen, *despues, *caen_despues])


def en_tres_meses(datos, modelo, par, semilla=0):
    """Pesos por semana que deja la persona extra a 13 semanas, ya pagado su turno, según los juegos que reproducen los datos."""
    prob, azar, dias = Problema(datos), np.random.default_rng(semilla), datos["dias"] + 91
    X = np.repeat(prob.neutro[None], 40000, 0)
    for k, v in par.items():
        if k in INDICE:
            X[:, INDICE[k]] = azar.uniform(v["min"], v["max"], len(X))
            X[0, INDICE[k]] = v["mejor"]
    S = (prob.residuos(prob.unitario(X)) ** 2).sum(1)
    X = X[S <= S[0] + 12.6][:400]
    con, sin_ella = (simular(X, {"personal_programado": np.r_[datos["entradas"]["personal_programado"], np.full(91, n)]},
                             dias)["compras"][:, -7:].mean(1) for n in (5.0, 4.0))
    return np.percentile(7 * ((con - sin_ella) * TICKET * MARGEN - TURNO), [5, 95]), len(X)


def investigar(verdad=VERDAD, semilla=1):
    antes = registros(verdad, semilla=semilla)
    vivas, caen, caben = que_lo_produce(antes)
    r = dict(antes=antes, vivas=vivas, caen=caen, caben=caben, tabla=ensayar(vivas))
    r["prueba"] = elegir(r["tabla"], vivas)
    if r["prueba"] is None:
        return {**r, "atms": apoyar(antes, caen)}
    dias, mas = EXPERIMENTOS[r["prueba"]]
    r["datos"] = registros(verdad, ANTES + dias, mas, semilla)
    r["despues"], r["caen_despues"], r["caben_despues"] = que_lo_produce(r["datos"])
    r["atms"] = apoyar(antes, caen, r["datos"], r["despues"], r["caen_despues"], r["caben_despues"])
    return r


# ---------- La pantalla para el dueño ----------
def pagina(r):
    ventas, espera = (np.array(r.get("datos", r["antes"])["observables"][k]["valores"]) for k in ("compras", "espera"))
    a, p = r["atms"], lambda x: f"${x:,.0f}"
    lista = lambda hs: "; ".join(f"«{nombre(h)}»" for h in hs) or "ninguna"
    causa = [h for h in r.get("despues", ()) if estado(a, "Causa: " + nombre(h))[0] in ("en firme", "condicionado a")]
    o = ["# «Creo que estoy perdiendo ventas en las horas pico. ¿Me conviene contratar a otra persona?»", "",
         "*Negocio inventado. En la semana 5 se fue una de las cinco personas del pico.*", "",
         "**1. Lo que se ve.** " + f"Tickets al día en el pico: {ventas[:4].mean():.0f} antes, {ventas[10:12].mean():.0f} en las semanas 11 y 12. "
         f"Espera: {espera[:4].mean():.1f} minutos antes, {espera[4]:.1f} al irse la persona, {espera[10:12].mean():.1f} al final.", "",
         "**2. Modelo mínimo: la fila sola.** Clientes → llegan → fila, según cuántos atienden → compran. "
         + ("No alcanza, pero en buena parte por cómo está escrita: ahí todo el que llega compra, así que la espera no puede "
            "quitarle ventas. Eso no se midió. Y la fila es la espera media del día, no gente que se acumula." if () in r["caen"] else "Alcanza para producir estos datos."), "",
         "**3. Hacia atrás: ¿qué puede producir estos datos?** Se probó la fila sola y la fila más cada molécula que aplica.", "",
         "- Siguen en pie: " + lista(r["vivas"]) + ".", "- Caen: " + lista(r["caen"]) + "."]
    if r["caben"]:
        o.append("- Caben, pero los datos no las piden: " + lista(r["caben"]) + ".")
    o += ["", "**4. Qué experimento las separa.** Ensayado antes en el simulador: de cada 8 veces, en cuántas quedaría sola la cierta.", "",
          "| Experimento | Cuesta | " + " | ".join(f"Si es cierta «{nombre(h)}»" for h in r["vivas"]) + " |",
          "|---|---|" + "---|" * len(r["vivas"])]
    o += [f"| {'**' + e + '**' if e == r['prueba'] else e} | {p(costo(e))} | "
          + " | ".join(f"{8 * r['tabla'][e, h]:.0f} de 8" for h in r["vivas"]) + " |" for e in EXPERIMENTOS]
    if r["prueba"] is None:
        return "\n".join(o + ["", "Ninguno las separa. Hace falta otro experimento, y todavía no hay ninguna acción con algo medido detrás."]) + "\n"
    dias, mas = EXPERIMENTOS[r["prueba"]]
    turno = turnos(ANTES + dias, mas)
    o += ["", f"Se propone: **{r['prueba'].lower()}**. Lo que proyecta cada hipótesis para la última semana, antes de probar:", ""]
    for h, par in r["vivas"].items():
        x = limites(len(turno))[2].copy()
        for k, v in par.items():
            if k in INDICE:
                x[INDICE[k]] = v["mejor"]
        o.append(f"- «{nombre(h)}»: {simular(x, {'personal_programado': turno}, len(turno))['compras'][0, -7:].mean():.0f} tickets al día.")
    for h in r["vivas"] if len(r["vivas"]) > 1 else ():
        o.append(f"- Si sale como «{nombre(h)}», " + ("cae lo demás." if r["tabla"][r["prueba"], h] > 0.5 else "no alcanza para tumbar lo demás: seguirían en pie."))
    o += ["", f"**5. Resultado.** Semana por semana: {', '.join(f'{v:.0f}' for v in ventas[12:])} tickets al día.", "",
          "- Cae: " + lista(h for h in r["vivas"] if h in r["caen_despues"]) + ".", "- Sigue en pie: " + lista(r["despues"]) + "."]
    if r["caben_despues"]:
        o.append("- Caben, pero los datos no las piden: " + lista(r["caben_despues"]) + ".")
    o += ["", "**6. El modelo crece.** " + (" ".join(f"Entra la molécula `{b.nombre}`. {b.relato} En corto, {b.realimentacion.replace('->', '→')}."
                                                   for b in BIBLIOTECA if b.nombre in causa[0]) if causa else "No entra ninguna molécula: nada quedó comprobado."), "",
          "**7. En qué se apoya cada conclusión.**", ""]
    for n in dict.fromkeys(regla.consequent for regla in a.justifications):
        que, de = estado(a, n)
        o.append(f"- {n}: **{que}**{' que ' + '; que '.join(SUPUESTOS[s] for s in de) if de else ''}.")
    retiros = {s: si_se_retira(a, s) for s in SUPUESTOS}
    if any(caen for caen, _ in retiros.values()):
        o += ["", "Si se retira un supuesto:", ""]
    for s, texto in SUPUESTOS.items():
        caen, vuelven = retiros[s]
        if caen:
            o.append(f"- «{texto}»: cae {'; '.join('«' + c + '»' for c in caen)}" + (f". Vuelve a ser posible {'; '.join('«' + v + '»' for v in vuelven if v in map(nombre, [*r['vivas'], ()]))}." if vuelven else "."))
    o += ["", "**8. Qué puedes hacer.** Tú decides.", ""]
    semana = 7 * TURNO
    if causa:
        (lo, hi), n = en_tres_meses(r["datos"], causa[0], r["despues"][causa[0]])
        o += ["| Acción | Lo que se sabe | Lo que arriesgas | Cómo lo revisas |", "|---|---|---|---|",
              f"| Contratar | A tres meses el modelo proyecta entre {p(lo)} y {p(hi)} por semana, ya pagado el turno | {p(semana)} por semana si algún supuesto falla | Si en 6 semanas el pico baja de {ventas[-2:].mean() - cambio(r['datos'], slice(10, 12), slice(-2, None))[1]:.0f} tickets al día, se vuelve a investigar |",
              f"| Seguir con la persona temporal | Lo mismo, sin compromiso fijo | {p(semana)} por semana | Cada 2 semanas, contra {ventas[-2:].mean():.0f} tickets al día |",
              f"| Dejarlo como estaba | Antes de la prueba el pico andaba en {ventas[10:12].mean():.0f} tickets al día | Dejar de ganar lo de arriba | Contando tickets del pico |"]
    else:
        o += [f"- Contratar ahora: cuesta {p(semana)} por semana y nada medido dice que se recupere.",
              "- No contratar todavía: lo que falta es un dato que separe lo que sigue en pie."]
    o += ["", "**No se sabe:** si la persona contratada rendirá igual, y si hay otra causa fuera de las moléculas probadas."]
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    print(pagina(investigar()))
