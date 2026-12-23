"""La investigación completa, contada en una página.

    python -m prototipos.nivel0                      el recipiente de agua; la fuga la provoca la intervención
    python -m prototipos.nivel0 agua ajena           la misma, pero la fuga iba a ocurrir de todos modos
    python -m prototipos.nivel0 cafeteria            el mismo problema con otros nombres (también: justicia)
"""
import sys

from .cierre import afirmaciones, cierre, recomendacion
from .mundo import Mundo
from .nucleo import Accion, Investigacion, Objetivo, Sistema
from .relato import contar as contar_historia

NOMBRES = {"agua": ("agua", "entrada", "desagüe", "litros"),
           "cafeteria": ("pedidos pendientes", "pedidos recibidos", "pedidos entregados", "pedidos"),
           "justicia": ("expedientes pendientes", "denuncias recibidas", "expedientes resueltos", "expedientes")}


def n(valor):
    return "?" if valor is None else f"{float(valor):g}"


def entre(par):
    bajo, alto = par
    return n(bajo) if bajo == alto else f"{n(bajo)} o más" if alto is None else f"entre {n(bajo)} y {n(alto)}"


def signo(par):
    return " o ".join(f"{float(x):+g}" for x in sorted(set(par), reverse=True))


def lista(cosas):
    return ", ".join(f"«{c}»" for c in cosas) or "nada"


def contar(dominio="agua", fuga="provocada"):
    que, entra, sale, unidad = NOMBRES[dominio]
    bajar, devolver = f"bajar «{sale}» en 2", f"subir «{sale}» en 2"
    acciones = {"no hacer nada": Accion(0), f"subir «{entra}» en 1": Accion(5, cambia={entra: 1}),
                f"subir «{entra}» en 2": Accion(10, cambia={entra: 2}), bajar: Accion(7, cambia={sale: -2}),
                f"cerrar «{sale}»": Accion(4, fija={sale: 0}), devolver: Accion(7, cambia={sale: 2})}
    # Lo que Buffalo no sabe: entran 3, salen 5, y al intervenir empieza a perderse 1 por otro lado.
    mundo = Mundo(que, [entra], [sale], 100, {entra: 3, sale: 5}, al_actuar=-1, provocado=fuga == "provocada")
    i = Investigacion(Sistema(que, [entra], [sale], {que: 1, entra: 3, sale: 5}, acciones),
                      [(0, mundo.nivel)] + [mundo.pasar(2) for _ in range(5)])
    costo = lambda plan: sum(i.sistema.costos[q] for q in plan)
    precio = lambda planes: "no hay medición que alcance" if planes is None else f"{lista(sorted(planes[0], key=i.sistema.costos.get))}, ${n(costo(planes[0]))}"
    objetivo, gasto = Objetivo(0, 0, 10), {}

    def medir(pregunta):
        while pedir := (i.siguiente([entra, sale]) if pregunta == "línea base" else i.siguiente(causa=True)):
            i.medir(pedir, mundo.medir(pedir))
            gasto[pregunta] = gasto.get(pregunta, 0) + i.sistema.costos[pedir]

    accion = i.decidir(objetivo).acciones[0]
    o = [f"# ¿Por qué baja «{que}» y qué se puede hacer para que no cambie?", "",
         f"Lecturas del minuto 0 al {n(i.ahora)}: " + ", ".join(n(v) for *_, v in i.lecturas) + ".", "",
         "## Antes de intervenir", "",
         f"- Se sabe: el balance es {entre(i.vale('balance'))} {unidad} por minuto. No se sabe: «{entra}» puede valer "
         f"{entre(i.vale(entra))} y «{sale}», {entre(i.vale(sale))}.",
         f"- Lo más barato que cumple el objetivo: **{accion}** (${n(acciones[accion].costo)}), valga lo que valga «{entra}».",
         "- Eso depende de supuestos que se pueden comprobar antes: "
         + "; ".join(f"{s}, midiendo «{q}» (${n(i.sistema.costos[q])})" for s, q in sorted(i.de_que_depende(accion, objetivo).items()) if q) + ".",
         f"- Medir «{entra}» ($3) no cambia la decisión. Sirve de línea base: si algo sale mal, sin ese dato no se podrá saber qué cambió."]
    medir("línea base")
    o += [f"- Se mide: «{entra}» = {entre(i.vale(entra))}, así que «{sale}» = {entre(i.vale(sale))}."]
    previsto = i.vale("lectura", t=i.ahora + 6, accion=accion)
    i.aplicar(accion)
    mundo.intervenir(acciones[accion])
    for _ in range(3):
        i.leer(*mundo.pasar(2))
    o += ["", f"## Se aplica «{accion}»", "",
          f"Se esperaba {entre(previsto)}. Lecturas: " + ", ".join(n(v) for k, _, v in i.lecturas if k == 1) + ".", "",
          "Pudo cambiar una de estas cosas:", "", f"| Qué cambió | {que} | {entra} | {sale} |", "|---|---:|---:|---:|"]
    vistos = set()
    for e in i.explicaciones():
        (q, v), = i.piezas(e).items()
        if q not in vistos:
            o.append(f"| {q} = {entre(v)} | " + " | ".join(entre(i.esperado(m)[e]) for m in (que, entra, sale)) + " |")
            vistos.add(q)
    o += ["", "Las tres últimas columnas dicen cuánto daría cada medición en cada caso: por eso sirve hacerla.", "",
          "| Para saber | Hay que medir |", "|---|---|",
          f"| qué hacer | {precio(i.decidir(objetivo).medir)} |",
          f"| cuánto hizo la intervención | {precio(i.que_medir(efecto=True, lo_que_se_pueda=True))}; si no da lo pedido, no se sabrá si falló o si otro cambio lo movió |",
          f"| qué cambió | {precio(i.que_medir(causa=True))} |", f"| si lo provocó la intervención | {precio(i.que_medir(origen=True))} |"]
    medir("qué cambió")
    responder(i, o, objetivo, unidad, gasto)
    (prueba, marca), = i.que_probar().items()
    o += ["", f"Ninguna medición separa lo que queda. Lo separa un experimento: **{prueba}** (${n(acciones[prueba].costo)}). La lectura cambiaría "
          + "; ".join(f"{entre(v)} por minuto si {'la sostiene la intervención' if any('intervención' in s for s in e) else 'ya no depende de ella'}"
                      for e, v in marca.items()) + ".", "", f"## Se aplica «{prueba}»", ""]
    i.aplicar(prueba)
    mundo.intervenir(acciones[prueba])
    for _ in range(2):
        i.leer(*mundo.pasar(2))
    total = i.efecto(total=True, tramo=2)
    historias = "Queda una explicación" if len(i.explicaciones()) == 1 else "Los mismos datos salen de cualquiera de estas historias"
    d = i.decidir(objetivo)
    o += ["Lecturas: " + ", ".join(n(v) for k, _, v in i.lecturas if k == 2) + f". {historias}:", "",
          "| Qué pudo pasar | Lo más barato si fuera cierta |", "|---|---|",
          *(f"| {contar_historia(i, e)} | {'; '.join(d.segun[e]) or 'ninguna acción de la lista'} |" for e in i.explicaciones()), "",
          f"El efecto total de «{accion}» es {signo(total[:1])} por minuto." if total[0] == total[1] else
          f"Por eso el efecto total de «{accion}» sigue entre {n(total[0])} y {n(total[1])} por minuto, y ninguna medición lo aclara.",
          "", "**Qué hacer ahora.** " + siguiente_paso(i, objetivo, accion),
          "", f"Se prefieren las explicaciones con menos fallas; eso es un supuesto. Con una falla más hay {len(i.alternativas())} que cuentan otros hechos.",
          "", f"Mediciones: ${n(sum(gasto.values()))} (" + ", ".join(f"{p}, ${n(c)}" for p, c in gasto.items()) + "). "
          "Para decidir qué hacer habría bastado $1.", "", "## Qué se sabe y por qué se para", "",
          "| Afirmación | Estado | Qué la invalida | Consecuencia |", "|---|---|---|---|",
          *map(fila, [*afirmaciones(i, objetivo), *filter(None, [recomendacion(i, objetivo)])]), "",
          "Las fallas se cuentan sobre la explicación preferida, y la consecuencia es la de esas historias, las que piden menos.",
          "", "- **Qué tan plausibles son esas fallas: desconocido.** Ningún dato dice qué tan seguido ocurren, ni si varias comparten una causa.",
          "- **Cuánto costaría equivocarse: desconocido.** El caso trae el precio de medir y de actuar, no el de fallar.", ""]
    for para, c in cierre(i, objetivo).items():
        falta = c["pendiente"]
        o.append(f"- **Para {para}:** {', '.join(c['razones']) or 'todavía no se cierra'}."
                 + (f" Queda por {'medir' if 'medir' in falta else 'probar'}: {'; '.join(falta.get('medir') or falta['probar'])} (${n(falta['costo'])})." if falta else "")
                 + (f" Podrían cumplir, sin seguridad: {'; '.join(c['podrian_cumplir'])}." if c.get("podrian_cumplir") else ""))
        if c.get("supone"):
            o += ["  - Supone que no pasó nada de esto:",
                  *(f"    - {s['que_no_paso']} ({s['fallas_mas']} fallas más" + (f"; el efecto total sería {entre(s['efecto_total'])}" if "efecto_total" in s else "") + ")"
                    for s in c["supone"])]
        if "busqueda" in c:
            b = c["busqueda"]
            o.append(f"  - Se buscó hasta con {b['hasta_fallas_mas']} falla más y se encontraron {b['encontradas']}. Con más fallas: {b['mas_alla']}.")
    return "\n".join(o) + "\n"


def fila(a):
    """Una afirmación con lo que la invalida y lo que cambiaría. De muchas historias se muestra una, o tres si es la acción:
    están todas en las respuestas de `correr.py`."""
    v, c = a["invalida"], a["consecuencia"]
    fallas = {0: "ninguna falla más: ya es falsa si", 1: "1 falla más:"}.get(v["fallas_mas"], f"{v['fallas_mas']} fallas más:")
    muestra = v["con"][:3 if "objetivo" in c else 1]
    con = "; o bien, ".join(muestra) + (f" (y {quedan} {'forma' if quedan == 1 else 'formas'} más)" if (quedan := len(v["con"]) - len(muestra)) else "")
    if (ya := v.get("fallas_mas_en_lo_ya_ocurrido")) is not None:
        con += f". Solo con lo que ya ocurrió {'haría' if ya == 1 else 'harían'} falta {ya}"
    cambia = c.get("objetivo") or {"no cambia": "cambia la explicación", "cambia": "cambian la explicación y la intervención",
                                   "podría cambiar": "cambia la explicación y podría cambiar la intervención",
                                   "sin decidir": "cambia la explicación; la intervención aún no se decide"}[c["intervencion"]]
    return f"| {a['afirmacion']} | {a['estado'].split(';')[0]} | {fallas} {con} | {cambia} |"


def siguiente_paso(i, objetivo, primera):
    d = i.decidir(objetivo)
    balance = i.vale("balance", accion=primera)
    repetir = (f"Cuánto haría repetir «{primera}» no se sabe: si el daño fue suyo, podría agrandarlo" if None in balance else
               f"Repetir «{primera}» dejaría el balance en {signo(balance)} por minuto")
    return (f"{d.acciones[0]} (${n(d.costo)}). {repetir}." if d.acciones
            else f"Ninguna acción de la lista cumple el objetivo con seguridad. {repetir}.")


def responder(i, o, objetivo, unidad, gasto):
    """Las seis preguntas, con lo que se sabe hasta aquí."""
    q, v = next(iter(i.piezas().items()))
    d = i.decidir(objetivo)
    o += ["", f"## Se mide todo (${n(gasto['qué cambió'])})", "",
          f"1. **Qué ocurrió.** El balance cambió {signo(i.cambio_fisico())} {unidad} por minuto.",
          f"2. **Por qué pudo ocurrir.** Además de la intervención apareció «{q}», {entre(v)} por minuto. Se llegó a ella por descarte.",
          f"3. **Qué hizo directamente la intervención.** {signo(i.efecto())} por minuto.",
          f"4. **Qué pudo provocar.** Si provocó «{q}», su efecto total es {signo(i.efecto(total=True)[:1])}; si no, {signo(i.efecto(total=True)[1:])}. "
          f"Sin intervenir habría hoy {' o '.join(n(x) for x in i.sin_intervenir())}, y hay {entre(i.vale(i.sistema.acumulacion))}.",
          f"5. **Si se cumplió el objetivo.** {'Sí' if i.se_cumplio(objetivo) else 'No'}. Para cumplirlo ahora: {'; '.join(d.acciones)} (${n(d.costo)}).",
          "6. **Qué falta saber.** " + ("Si la intervención lo provocó." if len(i.explicaciones()) > 1 else "Nada que cambie la explicación.")]


if __name__ == "__main__":
    print(contar(*sys.argv[1:3]))
