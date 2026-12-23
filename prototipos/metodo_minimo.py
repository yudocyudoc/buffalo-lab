"""El método de Buffalo en lo más sencillo: un negocio inventado, uno o dos experimentos, una pantalla.

    python -m prototipos.metodo_minimo

Modelo mínimo, moléculas e inferencia son los de `prototipos.inferencia`; el ATMS es el de IGC (`prototipos.atms`).
Aquí solo se unen: inferir, ensayar experimentos en el simulador, recibir el resultado, volver a inferir y apoyar.
El negocio inventado usa las ecuaciones de la biblioteca: prueba que el ciclo corre, no que acierte en uno real.
"""
import numpy as np

from .atms import ATMS, Rule
from .inferencia.inferencia import Problema, inferir
from .inferencia.piezas import BIBLIOTECA, INDICE, limites, simular

HABITUAL, HOY, INICIO = 5, 4, [5] * 28 + [4] * 56   # personas en el pico; en la semana 5 se fue una
TICKET, MARGEN, TURNO = 85, 0.60, 4 * 65            # pesos, fracción y pesos por día de la persona extra: los dice el dueño
VERDAD = {"esp_sensibilidad": 1.2, "esp_retardo": 10}  # Buffalo no la lee: solo recibe `registros`

DICE = {"cambio_entorno": "llega menos gente por algo de afuera",
        "espera_aleja": "la espera cansa a los clientes y dejan de volver",
        "abandono_en_fila": "ven la fila larga y se van sin comprar",
        "encargado_ajusta": "el encargado mueve al personal según ve la fila",
        "recomendacion": "los clientes traen a otros clientes",
        "fatiga": "el equipo se cansa y atiende más lento",
        "desgaste_equipo": "la máquina rinde cada vez menos"}


def nombre(h):
    return " y además ".join(DICE[p] for p in h) or "la fila sola: esperan más, pero compran igual"


def registros(verdad, turno=INICIO, semilla=1):
    """Lo que vería el negocio en el pico: tickets y minutos de espera por semana, con azar y error de medición.
    `ajeno` es una causa que no está en la biblioteca. El pasado no cambia al alargar el turno."""
    dias = len(turno)
    x = limites(dias)[2].copy()
    for k, v in {"V0": 150, "Wb": 4, "S0": 5, "compras_por_visita": 0.9, "permanencia": 60, **verdad}.items():
        if k in INDICE:
            x[INDICE[k]] = v
    s = simular(x, {"personal_programado": turno}, dias, perturbar=verdad.get("ajeno"))
    ruido = np.random.default_rng(semilla).normal(0, 1, (3, 400))[:, :dias]
    media = s["compras"][0] * (1 + 0.03 * ruido[0])
    return armar_datos(turno, _semana(media + np.sqrt(media) * ruido[1]), _semana(s["espera"][0] * (1 + 0.10 * ruido[2])))


def _semana(y):
    return np.reshape(y, (*np.shape(y)[:-1], -1, 7)).mean(-1)


def armar_datos(turno, tickets, espera):
    return {"dias": len(turno), "bloque": 7, "entradas": {"personal_programado": list(map(float, turno))}, "observables": {
        "compras": {"valores": list(map(float, tickets)), "error_relativo": 0.015, "conteo": True},
        "espera": {"valores": list(map(float, espera)), "error_relativo": 0.05}}}


# ---------- Inferencia ----------
def que_lo_produce(datos, desconocido=False):
    """La fila sola, más cada molécula y más cada par. `vivas`: las mínimas que producen los datos, con sus parámetros.
    `hacen_falta`: las que están en todo lo que sigue en pie. Con `desconocido` busca además causas ajenas a la biblioteca."""
    r = inferir(datos, max_piezas=2, piezas=tuple(DICE), con_preguntas=False, con_comodines=desconocido, con_distinguir=False)
    pistas = [r["pista"]] if r["pista"] else [a["causa_desconocida"] for a in r["alternativas_con_causa_desconocida"]]
    return {"vivas": {tuple(m["piezas"]): m["parametros"] for m in r["minimas"]},
            "caen": [tuple(d["piezas"]) for d in r["descartadas"]],
            "hacen_falta": [p for p, d in r["procedencia"].items() if d["estado"] == "inferida"],
            "no_alcanza": not r["minimas"] or bool(r["sospecha"]), "pistas": [p for p in pistas if p]}


def parecidos(datos, par, semilla=0):
    """Juegos de parámetros que también reproducen lo observado, no solo el que mejor ajusta."""
    prob, azar = Problema(datos), np.random.default_rng(semilla)
    X = np.repeat(prob.neutro[None], 20000, 0)
    for k, v in par.items():
        if k in INDICE:
            X[:, INDICE[k]] = np.exp(azar.uniform(np.log(max(v["min"], 1e-6)), np.log(max(v["max"], 1e-6)), len(X)))
            X[0, INDICE[k]] = v["mejor"]
    S = (prob.residuos(prob.unitario(X)) ** 2).sum(1)
    return X[S <= S[0] + 12.6][:300]             # 95 % con seis parámetros efectivos


def proyectar(X, turno):
    """Tickets y espera por semana de cada juego de parámetros."""
    s = simular(X, {"personal_programado": turno}, len(turno))
    return _semana(s["compras"]), _semana(s["espera"])


# ---------- Experimentos ----------
def opciones(turno):
    """Seguir como está, o cambiar en una persona, durante 2, 4 o 6 semanas."""
    hoy, otra = int(turno[-1]), HABITUAL + HOY - int(turno[-1])
    texto = "una persona más" if otra > hoy else "quitar a la persona extra"
    return {"seguir como está, 6 semanas": [hoy] * 42, **{f"{texto}, {n} semanas": [otra] * 7 * n for n in (2, 4, 6)}}


def costo(plan):
    return int(sum(np.array(plan) - HOY) * TURNO)


def ensayar(datos, vivas, veces=40, semilla=0):
    """Corre cada experimento en el simulador antes de pagarlo. Conserva lo ya observado: solo inventa el futuro, a partir
    de varios juegos de parámetros que reproducen ese pasado. Devuelve qué parte de las rivales caería si h fuera cierta
    y cuánto dejaría la prueba, en pesos."""
    turno, azar, tabla = datos["entradas"]["personal_programado"], np.random.default_rng(semilla), {}
    nubes = {h: parecidos(datos, par) for h, par in vivas.items()}
    for e, plan in opciones(turno).items():
        n = len(plan) // 7
        futuro = {h: [y[:, -n:] for y in proyectar(X, turno + plan)] for h, X in nubes.items()}
        for h, (tickets, espera) in futuro.items():
            i = azar.integers(len(tickets), size=veces)
            t, w = tickets[i], espera[i]
            t = t + azar.normal(size=t.shape) * np.sqrt((0.015 * t) ** 2 + t / 7)
            w = w * (1 + 0.05 * azar.normal(size=w.shape))
            caen = []
            for g, (t2, w2) in futuro.items():
                if g != h:                       # la rival cae si ninguno de sus juegos se acerca a lo que saldría
                    d = ((t[:, None] - t2) ** 2 / (0.025 ** 2 * t2 ** 2 + t2 / 7)).sum(2) + (((w[:, None] - w2) / (0.13 * w2)) ** 2).sum(2)
                    caen.append(d.min(1) > 2 * n + 2.33 * np.sqrt(4 * n) + 2)   # chi cuadrada al 99 %, aproximada
            sin_cambio = proyectar(nubes[h], turno + [HOY] * len(plan))[0][:, -n:]
            tabla[e, h] = (float(np.mean(caen)) if caen else 0.0,
                           float(np.median((tickets - sin_cambio).sum(1)) * 7 * TICKET * MARGEN - costo(plan)))
    return tabla


def elegir(tabla, turno, vivas):
    """El que más separa y, si empatan, el más barato. Ninguno si no tumbaría ni a la mitad de las rivales en ningún caso."""
    if len(vivas) < 2 or max(v for v, _ in tabla.values()) < 0.5:
        return None
    planes = opciones(turno)
    return max(planes, key=lambda e: (round(np.mean([tabla[e, h][0] for h in vivas]), 1), -costo(planes[e])))


# ---------- ATMS: en qué se apoya cada conclusión ----------
SUPUESTOS = {"S0": "las fórmulas de la biblioteca describen bien tu negocio",
             "S1": "durante la prueba no cambió nada que yo no sepa",
             "S2": "la causa está entre las moléculas que probé, solas o de a dos",
             "S3": "quien contrates rendirá como la persona de la prueba",
             "D1": f"el ticket de ${TICKET}, el margen de {MARGEN:.0%} y el turno de ${TURNO} son como dices"}
BAJARON, SUBIERON = "Las ventas del pico bajaron", "Las ventas del pico subieron con la persona extra puesta"
POR_ELLA, PAGA = "Subieron por la persona extra", "Contratarla pagaría su turno"


def causa(p):
    return "Hace falta que " + DICE[p]


def armar(reglas, contradicciones, hechos, hipotesis=()):
    if any(not premisas for premisas, _ in reglas):
        raise ValueError("Una conclusión sin premisas no tiene en qué apoyarse")
    return ATMS(set(SUPUESTOS) | set(hipotesis), set(hechos),
                [Rule(f"r{i}", tuple(p), c) for i, (p, c) in enumerate(reglas)], {frozenset(n) for n in contradicciones})


def estado(a, nodo):
    """En firme: se apoya solo en lo medido. Condicionado: en lo medido y en supuestos, que se nombran."""
    mide = lambda n: n["via"] == "fact" or any(mide(p) for p in n["premises"])
    caminos = [(set(c["environment"]), mide(c)) for c in a.explain(nodo)["paths"]]
    for env, medido in sorted(caminos, key=lambda c: len(c[0])):
        if medido and env <= set(SUPUESTOS):
            return ("condicionado a", sorted(env)) if env else ("en firme", [])
    return ("sin comprobar", []) if caminos else ("no se sostiene", [])


def si_se_retira(a, supuesto):
    """Qué conclusiones caen y qué hipótesis vuelven a estar en pie."""
    cambios = a.what_if(disable_assumptions=[supuesto])["changed_nodes"]
    vuelven = {x for n in a.nogoods if supuesto in n for x in n - set(SUPUESTOS)}
    return [n for n, c in cambios.items() if n != supuesto and not c["after"]], sorted(vuelven)


def cambio(datos, a, b):
    """Diferencia de tickets por día entre dos tramos de semanas y dos errores estándar, con el error declarado."""
    c = np.array(datos["observables"]["compras"]["valores"])
    var = (0.015 * c) ** 2 + c / 7
    return c[b].mean() - c[a].mean(), 2 * np.sqrt(var[a].mean() / len(c[a]) + var[b].mean() / len(c[b]))


def lo_que_agrega(datos, vivas, dias=0):
    """Tickets por día que agrega la persona extra al final, según cada hipótesis en pie: percentiles 5 y 95.
    Compara el mismo negocio con ella y sin ella. Con dias=0 mira la prueba ya hecha."""
    turno = datos["entradas"]["personal_programado"]
    con = turno + [HABITUAL] * dias
    sin = turno + [HOY] * dias if dias else [t if i < len(INICIO) else HOY for i, t in enumerate(turno)]
    fin = lambda X, t: proyectar(X, t)[0][:, -2:].mean(1)
    return {h: np.percentile(fin(X, con) - fin(X, sin), [5, 95]) for h, X in ((h, parecidos(datos, p)) for h, p in vivas.items())}


def apoyar(antes, primera, datos=None, ultima=None):
    """Deriva lo que se puede concluir. `primera` y `ultima` son lo que dijo la inferencia antes y después de probar."""
    reglas, hechos, r = [], ["M1"], ultima or primera
    contra = [{nombre(h), "S0"} for h in primera["caen"]]
    baja, error = cambio(antes, slice(0, 4), slice(-2, None))
    if baja < -error:
        reglas.append((["M1"], BAJARON))
    prueba = ["M1", "S0", "S2"]
    if datos is not None:
        hechos.append("M2")
        prueba += ["M2", "S1"]
        contra += [{nombre(h), "S0", "S1"} for h in ultima["caen"] if h not in primera["caen"]]
        turno, n = datos["entradas"]["personal_programado"], len(INICIO) // 7
        con = [i for i in range(n, len(turno) // 7) if turno[7 * i] == HABITUAL]
        if con:                                  # sin nadie extra no hay nada que atribuirle
            sube, error = cambio(datos, slice(n - 2, n), con[-2:])
            if sube > error:
                reglas.append((["M1", "M2"], SUBIERON))
                corte = {**armar_datos(turno[:7 * con[-1] + 7], *(datos["observables"][k]["valores"][:con[-1] + 1] for k in ("compras", "espera")))}
                agrega = lo_que_agrega(corte, r["vivas"])
                if agrega and min(lo for lo, _ in agrega.values()) > 0.5:   # todas las que siguen en pie lo dicen
                    reglas.append(([SUBIERON, *prueba], POR_ELLA))
                    if min(lo for lo, _ in agrega.values()) * TICKET * MARGEN > TURNO:
                        reglas.append(([POR_ELLA, "D1", "S3"], PAGA))
    reglas += [(prueba, causa(p)) for p in r["hacen_falta"]]
    if r["no_alcanza"]:                          # ninguna alcanza, o algo desconocido lo explica mejor
        contra.append({"S0", "S2"})
    return armar(reglas, contra, hechos, {nombre(h) for x in (primera, r) for h in [*x["vivas"], *x["caen"]]})


def investigar(verdad=VERDAD, semilla=1, rondas=2):
    datos = registros(verdad, INICIO, semilla)
    r = {"antes": datos, "datos": None, "rondas": [], "primera": que_lo_produce(datos, True)}
    r["ultima"] = r["primera"]
    for _ in range(rondas):
        turno, vivas = datos["entradas"]["personal_programado"], r["ultima"]["vivas"]
        if r["ultima"]["no_alcanza"]:
            break
        tabla = ensayar(datos, vivas)
        r["rondas"].append({"vivas": vivas, "tabla": tabla, "turno": turno, "prueba": elegir(tabla, turno, vivas)})
        if r["rondas"][-1]["prueba"] is None:
            break
        datos = r["datos"] = registros(verdad, turno + opciones(turno)[r["rondas"][-1]["prueba"]], semilla)
        r["ultima"] = r["rondas"][-1]["despues"] = que_lo_produce(datos, True)
    r["atms"] = apoyar(r["antes"], r["primera"], r["datos"], r["ultima"])
    return r
