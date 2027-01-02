"""Revisión obligatoria antes de cerrar: ¿alguna pieza de la biblioteca, o algo que Buffalo ya calculó, cambiaría la decisión?

Nace de un error. El bucle de los clientes que regresan estaba programado, calculaba que podía invertir la decisión y nadie lo
escuchaba: Buffalo decía «nada compensa» en firme. Desde entonces ninguna pieza se deja fuera en silencio. Cada una se enciende en su
rango y se vuelve a decidir. Si la decisión cambia, o no se pudo evaluar, no puede salir en firme «nada compensa» ni «conviene
mantener», y la conclusión dice de qué depende.
"""
import numpy as np

from ..inferencia import piezas as pz
from . import clientes, decidir
from .modelos import cuesta

DENTRO, SE_ENCIENDE, NO_LA_MUEVE = "dentro de la decisión", "se enciende para probar", "la opción no la mueve"
NO_CAMBIA, CAMBIA, IMPIDE_CERRAR, NO_SE_PUDO = "no cambia", "cambia", "impide cerrar", "no se pudo evaluar"
ESCALERA = (1 / 16, 1 / 8, 1 / 4, 1 / 2, 1.0)       # parte del máximo que admite la biblioteca

# Toda pieza de la biblioteca tiene que estar aquí. Una que falte sale como «no se pudo evaluar» y bloquea el cierre.
TRATO = {
    "espera_aleja": (DENTRO, "cada modelo supone cuánto aleja la espera; aquí se recorre todo el rango"),
    "recomendacion": (DENTRO, "cada modelo supone cuánto se recomiendan los clientes; aquí se recorre todo el rango"),
    "abandono_en_fila": (DENTRO, "la jornada ya calcula quién se va de la fila y quién mira y no entra"),
    "encargado_ajusta": (SE_ENCIENDE, "si baja la fila, el encargado podría recortar gente"),
    "fatiga": (SE_ENCIENDE, "si vuelven más clientes, el equipo podría cansarse"),
    "cambio_entorno": (NO_LA_MUEVE, "llega gente de más o de menos por razones ajenas al personal; sería igual con cualquier opción"),
    "precio_con_retardo": (NO_LA_MUEVE, "ninguna opción toca los precios"),
    "desgaste_equipo": (NO_LA_MUEVE, "depende del uso y del mantenimiento, no de la espera"),
    "falla_registro": (NO_LA_MUEVE, "cambia lo que se anota, no el negocio"),
}


def _parametros(c, pieza, parte, rng):
    """Los de una pieza, con su intensidad a esa parte del máximo y lo demás sorteado en su rango."""
    intensidad, *resto = next(p for p in pz.BIBLIOTECA if p.nombre == pieza).parametros
    return {intensidad.nombre: np.full(len(c), intensidad.maximo * parte),
            **{q.nombre: c.reaccion[q.nombre] if q.nombre in c.reaccion else clientes._sortea(q.nombre, len(c), rng) for q in resto}}


def _pesos(c, acciones, dias, puestas, **como):
    """Como `decidir.total`, con otros supuestos sobre los clientes o con otra pieza encendida."""
    out = []
    for a in acciones:
        ya = (puestas or {}).get(a, 0)
        x = clientes.acumulado(c, a, ya + dias, cuesta(a, c.negocio), **como)
        out.append(x[..., ya + dias] - x[..., ya])
    return np.stack(out, axis=-1)


def _prueba(c, pieza, acciones, dias, puestas, conviene):
    """Lo que convendría con la pieza apagada y [(parte del máximo, lo que convendría)]. `conviene` da la acción y lo que costaría equivocarse con cada una."""
    rng, vuelven = np.random.default_rng(3), {clientes.TASA: np.zeros(len(c))}
    if pieza == "espera_aleja":
        como = lambda parte: {"reaccion": {**vuelven, **_parametros(c, pieza, parte, rng)}}
    elif pieza == "recomendacion":
        # sola no mueve nada: amplifica a los que vuelven por la espera
        s = {clientes.SENSIBLE: clientes._sortea(clientes.SENSIBLE, len(c), rng)}
        como = lambda parte: {"reaccion": {**s, **_parametros(c, pieza, parte, rng)}}
    else:
        como = lambda parte: {"encendidas": _parametros(c, pieza, parte, rng)}
    return conviene(_pesos(c, acciones, dias, puestas, **como(0.0))), [(e, conviene(_pesos(c, acciones, dias, puestas, **como(e)))) for e in ESCALERA]


def piezas(c, acciones, dias, puestas, conviene, decidida, tolera, eps_cierre=None):
    """Una fila por pieza de la biblioteca. `conviene(J)` devuelve `(índice, D, G)` (Fase 2) o `(índice, peor)` (legado)."""
    eps = decidir.epsilon_cierre(c.negocio) if eps_cierre is None else float(eps_cierre)

    def _otra_cosa(x):
        if len(x) >= 3:
            return x[0] != decidida
        return x[0] != decidida and x[1][decidida] - x[1][x[0]] > tolera

    def _riesgo_de(x):
        if len(x) >= 3:
            # Si decidida != 0, el riesgo es D[decidida]; si decidida == 0, la máxima ganancia positiva G[k] dejada sobre la mesa
            if decidida != 0:
                return float(x[1][decidida])
            G = x[2]
            return max([0.0] + [float(G[k]) for k in range(len(G)) if k != decidida])
        return float(x[1][decidida])

    out = []
    for p in pz.BIBLIOTECA:
        trato, por_que = TRATO.get(p.nombre, (None, "nadie ha dicho cómo tratar esta pieza al contratar"))
        fila = {"pieza": p.nombre, "que_es": p.relato, "trato": trato, "por_que": por_que, "resultado": NO_CAMBIA}
        if trato is None:
            fila["resultado"] = NO_SE_PUDO
        elif trato != NO_LA_MUEVE and p.nombre != "abandono_en_fila":
            try:
                apagada, pasos = _prueba(c, p.nombre, acciones, dias, puestas, conviene)
            except (ValueError, KeyError, FloatingPointError) as e:
                fila.update(resultado=NO_SE_PUDO, por_que=f"{por_que}; falló al encenderla: {e}")
            else:
                puntos = [(0.0, apagada), *pasos]
                otra = next(((e, x[0]) for e, x in puntos if _otra_cosa(x)), None)
                intensidad = p.parametros[0]
                fila.update(apagada=acciones[apagada[0]], encendida_del_todo=acciones[pasos[-1][1][0]])
                if otra:
                    fila.update(resultado=CAMBIA, convendria=acciones[otra[1]], desde={"parametro": intensidad.nombre, "valor": round(intensidad.maximo * otra[0], 4)})
                    if p.nombre == "espera_aleja" and otra[1]:
                        a = acciones[otra[1]]
                        q = clientes.trayectoria(c, a, dias, {clientes.TASA: np.zeros(len(c)), clientes.SENSIBLE: np.full(len(c), intensidad.maximo * otra[0])})
                        fila["desde"].update(visitas_de_mas_al_final=round(float(np.median((q["clientes"][:, -1] - 1)[c.vivos])), 3),
                                             tickets_de_mas_al_final=round(float(np.median((q["tickets_dia"][:, -1] - c.base["tickets_dia"])[c.vivos])), 1))
                else:
                    revisa = pasos if trato == SE_ENCIENDE else puntos
                    umbral = (eps if decidida == 0 else tolera) if len(apagada) >= 3 else tolera
                    base_peor = _riesgo_de(apagada) if trato == SE_ENCIENDE else min(_riesgo_de(x) for _, x in puntos)
                    rompe = next(((e, x) for e, x in revisa if _riesgo_de(x) > umbral and (base_peor <= umbral or _riesgo_de(x) - base_peor > umbral)), None)
                    if rompe:
                        peor_max = max(_riesgo_de(x) for _, x in revisa)
                        fila.update(resultado=IMPIDE_CERRAR, podria_perder_hasta=round(peor_max),
                                    desde={"parametro": intensidad.nombre, "valor": round(intensidad.maximo * rompe[0], 4)})
                        alt = next((x[0] for _, x in revisa if x[0] != decidida and _riesgo_de(x) > umbral), None)
                        if alt is not None:
                            fila["convendria"] = acciones[alt]
        out.append(fila)
    return out


def que_haria_falta(c, accion, dias, puestas=None):
    """Punto de equilibrio en palabras: tickets de más por día que pagan la opción, los que trae ya y los que tendrían que venir de clientes que vuelven."""
    paga = cuesta(accion, c.negocio) / np.mean(c.negocio["margen_ticket"])
    ya = np.median((c.efecto(accion)["tickets_dia"] - c.base["tickets_dia"])[c.vivos])
    entre = lambda x: [round(float(q), 1) for q in np.percentile(x[c.vivos], [5, 95])]
    mas = clientes.de_mas(c, accion, decidir.plazo(c.negocio), cuesta(accion, c.negocio))
    final = mas[..., dias - decidir.VENTANA:dias].mean(-1) if dias >= decidir.VENTANA else mas[..., :dias].mean(-1)
    if final.ndim == 2:
        # Estratos de la cuadratura Q=9: q=0 (sin retorno), q=1..4 (espera_aleja), q=5..8 (espera_aleja + recomendacion)
        tramos_q = (slice(0, 1), slice(1, 5), slice(5, 9))
        al_final = {k: entre_o_nada(final[c.vivos, sl].reshape(-1)) for k, sl in zip(
            ("nadie cambia sus visitas", "la espera aleja", "la espera aleja y se recomiendan"), tramos_q)}
    else:
        tipo = np.where(c.reaccion[clientes.SENSIBLE] == 0, 0, np.where(c.reaccion[clientes.TASA] == 0, 1, 2))
        al_final = {k: entre_o_nada(final[c.vivos & (tipo == i)]) for i, k in enumerate(("nadie cambia sus visitas", "la espera aleja", "la espera aleja y se recomiendan"))}
    return {"accion": accion, "tickets_de_mas_por_dia_para_pagarla": round(float(paga), 1), "con_los_clientes_de_hoy": entre(c.efecto(accion)["tickets_dia"] - c.base["tickets_dia"]),
            "tendrian_que_venir_de_los_que_vuelven": round(float(max(paga - ya, 0)), 1), "en_promedio_durante_dias": dias,
            "al_final_del_plazo": al_final}


def entre_o_nada(x):
    return [round(float(q), 1) for q in np.percentile(x, [5, 50, 95])] if len(x) else None


def que_lo_distinguiria(c, accion, dias, puestas=None):
    """Con la opción puesta y mirando los tickets: ¿cuándo se separa un negocio donde la espera afecta el regreso de otro donde no?"""
    costo = cuesta(accion, c.negocio)
    H, V, vivos = decidir.plazo(c.negocio), decidir.VENTANA, c.vivos
    nadie = {clientes.SENSIBLE: np.zeros(len(c)), clientes.TASA: np.zeros(len(c))}
    q0 = clientes.trayectoria(c, accion, H, nadie)["tickets_dia"] - c.base["tickets_dia"][:, None]
    J_mq = clientes.acumulado(c, accion, H, costo)[..., H]
    W = c.pesos()
    if J_mq.ndim == 2:
        sens_q = c.cuadratura[clientes.SENSIBLE][None, :] > 0
        paga = vivos[:, None] & (J_mq > 0) & sens_q
        parte_paga = float(W[paga].sum())
    else:
        paga = vivos & (J_mq > 0) & (c.reaccion[clientes.SENSIBLE] > 0)
        parte_paga = float(paga.sum() / max(vivos.sum(), 1))
    out = {"accion": accion, "que": "los tickets de todo el día con la opción puesta, frente a los registros de antes", "modelos_en_que_paga_por_los_que_vuelven": round(parte_paga, 2)}
    if int(paga.sum()) < 10:
        return {**out, "se_distingue": None, "por_que": "en casi ningún modelo el regreso de clientes alcanza a pagarla"}
    mas = clientes.de_mas(c, accion, H, costo)
    ruido, dia = decidir.ruido_diario(c, V), None
    q0_b = q0[:, None, :] if mas.ndim == 3 else q0
    ruido_b = np.broadcast_to(ruido[:, None], paga.shape) if mas.ndim == 3 else ruido
    for R in range(V, H + 1, 6):
        separa = np.median(((mas[..., R - V:R].mean(-1) - q0_b[..., R - V:R].mean(-1)) / ruido_b)[paga])
        if separa >= decidir.Z:
            dia = R
            break
    pierde = lambda n: round(float(-np.median((np.cumsum(q0 * c.margen[:, None] - costo, 1)[:, n - 1])[vivos])))
    return {**out, "dia": dia, "se_distingue": dia is not None, "desviaciones_al_final": round(float(np.median(((mas[..., H - V:H].mean(-1) - q0_b[..., H - V:H].mean(-1)) / ruido_b)[paga])), 1),
            "costaria_si_nadie_vuelve": pierde(dia or H), "en_dias": dia or H}
