"""La investigación completa, contada en una página.

    python -m prototipos.nivel0              el recipiente de agua
    python -m prototipos.nivel0 cafeteria    el mismo problema con otros nombres (también: justicia)
"""
import sys

from .mundo import Mundo
from .nucleo import Accion, Investigacion, Objetivo, Sistema

NOMBRES = {"agua": ("agua", "entrada", "desagüe", "litros"),
           "cafeteria": ("pedidos pendientes", "pedidos recibidos", "pedidos entregados", "pedidos"),
           "justicia": ("expedientes pendientes", "denuncias recibidas", "expedientes resueltos", "expedientes")}


def n(valor):
    return "?" if valor is None else f"{float(valor):g}"


def entre(par):
    bajo, alto = par
    return n(bajo) if bajo == alto else f"{n(bajo)} o más" if alto is None else f"entre {n(bajo)} y {n(alto)}"


def contar(dominio="agua"):
    que, entra, sale, unidad = NOMBRES[dominio]
    acciones = {"no hacer nada": Accion(0), f"subir «{entra}» en 1": Accion(5, cambia={entra: 1}),
                f"subir «{entra}» en 2": Accion(10, cambia={entra: 2}), f"bajar «{sale}» en 2": Accion(7, cambia={sale: -2}),
                f"cerrar «{sale}»": Accion(4, fija={sale: 0})}
    # Lo que Buffalo no sabe: entran 3, salen 5, y al intervenir empieza a perderse 1 por otro lado.
    mundo = Mundo(que, [entra], [sale], 100, {entra: 3, sale: 5}, al_actuar=-1)
    i = Investigacion(Sistema(que, [entra], [sale], {que: 1, entra: 3, sale: 5}, acciones),
                      [(0, mundo.nivel)] + [mundo.pasar(2) for _ in range(5)])
    constante, no_baje, gasto = Objetivo(0, 0, 10), Objetivo(0, None, 10), 0
    nombrar = lambda d: "; ".join(d.acciones) + f" (${n(d.costo)})" if d.acciones else "ninguna que sirva con seguridad"
    o = [f"# ¿Por qué baja «{que}» y qué se puede hacer?", "",
         "Lecturas: " + ", ".join(f"{n(v)} en el minuto {n(t)}" for _, t, v in i.lecturas) + ".", "",
         "**1. Lo que se sabe y lo que no.** " + f"El balance es {entre(i.vale('balance'))} {unidad} por minuto. «{entra}» puede valer "
         f"{entre(i.vale(entra))}; «{sale}», {entre(i.vale(sale))}.", "",
         "**2. Qué medir.** "]
    d1, d2 = i.decidir(constante), i.decidir(no_baje)
    pedir = i.siguiente([entra, sale])
    o[-1] += (f"Para saber cuánto entra y cuánto sale basta medir «{pedir}» (${n(i.sistema.costos[pedir])}). Para elegir qué hacer "
              + ("no hace falta medir nada." if not d1.medir and not d2.medir else "también conviene medir."))
    i.medir(pedir, mundo.medir(pedir))
    gasto += i.sistema.costos[pedir]
    i.concluir("balance", "balance", i.vale("balance")[0])
    i.concluir(f"«{sale}» antes de actuar", sale, i.vale(sale)[0])
    o += ["", f"**3. Resultado.** «{pedir}» vale {entre(i.vale(pedir))}, así que «{sale}» vale {entre(i.vale(sale))}. Se apoya en que:", ""]
    o += [f"- {s}" for s in sorted(min(i.apoyos(f'«{sale}» antes de actuar'), key=len))]
    o += ["", "**4. Qué hacer.**", "", "| Si lo que se busca es | Lo más barato que cumple |", "|---|---|",
          f"| que «{que}» no cambie | {nombrar(i.decidir(constante))} |", f"| que «{que}» no baje | {nombrar(i.decidir(no_baje))} |"]
    accion = i.decidir(constante).acciones[0]
    previsto = i.vale("lectura", t=i.ahora + 6, accion=accion)
    i.aplicar(accion)
    mundo.intervenir(acciones[accion])
    i.concluir(f"el medidor marcará {entre(previsto)}", "lectura", previsto[0], t=i.ahora + 6)
    i.concluir(f"habrá {entre(previsto)}", que, previsto[0], t=i.ahora + 6)
    for _ in range(3):
        i.leer(*mundo.pasar(2))
    o += ["", f"**5. Se aplica «{accion}».** Se esperaban {entre(previsto)}; las lecturas fueron "
          + ", ".join(n(v) for k, _, v in i.lecturas if k) + ". No se cumplió. Pudo fallar uno de estos supuestos:", ""]
    for e in i.explicaciones():
        o.append(f"- {'; '.join(sorted(e))}. En ese caso: {'; '.join(f'{q} = {entre(v)}' for q, v in i.piezas(e).items())}.")
    o += ["", "Qué pasa con lo que se había concluido:", ""]
    for c in i.conclusiones:
        estado, donde = i.estado(c)
        o.append(f"- {c}: **{estado}**" + (f", solo se sostiene si falla: {'; '.join(sorted(donde[0]))}" if len(donde) == 1 else "") + ".")
    d = i.decidir(constante)
    o += ["", "**6. Qué medir ahora.** Para saber la causa: " + ", ".join(f"«{q}»" for q in sorted(i.que_medir(causa=True)[0], key=i.sistema.costos.get))
          + f" (${n(sum(i.sistema.costos[q] for q in i.que_medir(causa=True)[0]))}). Para decidir qué hacer basta "
          + ", ".join(f"«{q}»" for q in d.medir[0]) + f" (${n(sum(i.sistema.costos[q] for q in d.medir[0]))}).", ""]
    while pedir := i.siguiente(causa=True):
        i.medir(pedir, mundo.medir(pedir))
        gasto += i.sistema.costos[pedir]
        d = i.decidir(constante)
        o.append(f"- «{pedir}» = {n(mundo.medir(pedir))}. {'Queda una explicación' if len(i.explicaciones()) == 1 else f'Quedan {len(i.explicaciones())} explicaciones'}. Para que no cambie: {nombrar(d)}.")
    o += ["", "**7. El modelo crece.** Entra " + ", ".join(f"«{q}», {entre(v)} por minuto" for q, v in i.piezas().items())
          + f". Con eso cuadran todas las lecturas. Se gastaron ${n(gasto)} en medir."]
    accion = i.decidir(constante).acciones[0]
    previsto = i.vale("lectura", t=i.ahora + 4, accion=accion)
    i.aplicar(accion)
    mundo.intervenir(acciones[accion])
    lecturas = [mundo.pasar(2) for _ in range(2)]
    for t, v in lecturas:
        i.leer(t, v)
    o += ["", f"**8. Se aplica «{accion}».** Se esperaban {entre(previsto)}; las lecturas fueron {', '.join(n(v) for _, v in lecturas)}. "
          + ("Se cumplió." if lecturas[-1][1] == previsto[0] else "No se cumplió."), "",
          "«Otra salida» es lo único que cuadra si falló una sola cosa. Por dónde se va no se midió: se llegó a ella por descarte."]
    return "\n".join(o) + "\n"


if __name__ == "__main__":
    print(contar(*sys.argv[1:2]))
