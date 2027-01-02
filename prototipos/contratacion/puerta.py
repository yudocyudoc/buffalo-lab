"""Quienes miran la fila y siguen de largo, cuando nadie los ha contado: ¿cambiarían la decisión, y a partir de cuántos?

Cada modelo en pie ya propone cuántos podrían ser. Aquí se reparten en tramos de esa cantidad y en cada tramo se decide otra vez
con la misma regla. Así se ve si la decisión aguanta en todo lo que los datos permiten o en qué tramo cambia. Todo es del modelo:
nada de esto se observó.
"""
import numpy as np

from . import decidir
from .modelos import cuesta

TRAMOS, MINIMO = 6, 20            # tramos con igual número de modelos, y cuántos hacen falta en cada uno
PARTE_POR_RIVAL = 0.1             # en un tramo hay pocos modelos: una explicación cuenta si tiene al menos esta parte
DIAS_EN_LA_PUERTA = 3


def _recupera(c, accion):
    """Tickets por pico que daría la acción, por origen, y los que aún cabrían después. Cada ticket se cuenta en un solo origen."""
    b, e = c.base, c.efecto(accion)
    pagan_de_los_que_entran = np.minimum(e["pagan"] / np.maximum(e["llegan"] - e["no_entran"], 1e-9), 1)
    puerta = (b["no_entran"] - e["no_entran"]) * pagan_de_los_que_entran
    libre = lambda sale, uso: sale / np.maximum(uso, 0.02) - sale
    caja, barra = libre(e["pagan"], e["uso_caja"]), libre(e["entregan"], e["uso_barra"]) / c.negocio["pedidos_grupo"]
    return {"de_los_que_miran": puerta, "de_los_que_dejan_la_fila": e["pagan"] - b["pagan"] - puerta,
            "aun_cabrian": np.maximum(np.minimum(caja, barra), 0)}


def _decide(c, J, vivos, permitidas, tolera, actual):
    W = c.pesos()
    Wm = np.where(vivos[:, None], W, 0.0) if W.ndim == 2 else np.where(vivos, W, 0.0)
    if float(Wm.sum()) <= 0:
        Wm = np.where(vivos[:, None], np.broadcast_to(c.pesos_q[None, :], W.shape), 0.0) if W.ndim == 2 else vivos.astype(float)
    eps = decidir.epsilon_cierre(c.negocio)
    return decidir.delta(J, Wm, permitidas, tolera, eps, actual=actual)[0]


def sensibilidad(c, acciones, permitidas, H, tolera, puesto, n_con, n_sin, puestas=None, estado_inicial=None):
    """Tabla por tramos, umbral si lo hay y qué lo comprobaría. `n_con`, `n_sin`: días para compararlo en las ventas."""
    n, m, entre = c.negocio, c.base["no_entran"], lambda x, k=1: [round(float(q), k) for q in np.percentile(x, [5, 95])]
    J, actual = decidir.vale(c, acciones, H, puestas, estado_inicial=estado_inicial), acciones.index(puesto)
    c_des = decidir.deshacer(puesto, n)
    J[..., [a != puesto for a in acciones]] -= c_des
    W = c.pesos()
    eps = decidir.epsilon_cierre(n)
    decidida = decidir.delta(J, W, permitidas, tolera, eps, actual=actual)[0]
    vivos = np.flatnonzero(c.vivos)
    orden = vivos[np.argsort(m[vivos])]
    partes = [q for q in np.array_split(orden, min(TRAMOS, max(len(orden) // MINIMO, 1)))]
    en = lambda q: np.isin(np.arange(len(m)), q)
    elige = [_decide(c, J, en(q), permitidas, tolera, actual) for q in partes]
    puede = [j for j, a in enumerate(acciones) if permitidas[j] and a != "nada"]
    if not puede:
        return {"insumos_que_faltan": ["una opción que respete la espera que acepta el dueño"], "tramos": []}
    examina = decidida or next((j for j in elige if j), max(puede, key=lambda j: J[partes[-1], ..., j].mean()))
    a = acciones[examina]
    r, costo = _recupera(c, a), cuesta(a, n)
    sin = J.copy()
    for j in puede:
        quita = _recupera(c, acciones[j])["de_los_que_miran"] * c.margen * H
        sin[..., j] -= quita[:, None] if sin.ndim == 3 else quita
    tramos = [{"miran_y_siguen_por_pico": [round(float(m[q].min()), 1), round(float(m[q].max()), 1)], "decision": acciones[j],
               "tickets_por_pico": {k: round(float(np.median(v[q])), 1) + 0.0 for k, v in r.items()},
               "pesos_por_dia": entre(c.valor(a)[q], 0), "pesos_en_el_plazo": round(float(J[q, ..., examina].mean()))} for q, j in zip(partes, elige)]
    cambia = [i for i in range(1, len(partes)) if elige[i] != elige[i - 1]]
    out = {"es": "cálculo del modelo; nadie contó a quienes miran y siguen", "accion_examinada": a, "decision": acciones[decidida],
           "intervalo_que_permiten_los_datos": entre(m[c.vivos]), "plazo_dias": H,
           "tickets_por_dia_para_pagarla": [round(costo / v, 1) for v in n["margen_ticket"][::-1]], "tramos": tramos,
           "si_ninguno_comprara": acciones[_decide(c, sin, c.vivos, permitidas, tolera, actual)],
           "cambia": bool(cambia), "umbrales": [{"entre": [tramos[i - 1]["miran_y_siguen_por_pico"][1], tramos[i]["miran_y_siguen_por_pico"][0]],
                                                "por_debajo": acciones[elige[i - 1]], "por_encima": acciones[elige[i]]} for i in cambia]}
    d, s = decidir.diferencia(c, a, max(n_con, 1), n_sin, None, True)["tickets_pico"]
    out["en_las_ventas"] = {"dias": n_con, "se_distinguen_desde": round(float(decidir.Z * np.median(s[c.vivos])), 1), "se_esperan_de_mas": entre(d[c.vivos])}
    if cambia:
        out["en_la_puerta"] = _contar(c, acciones, permitidas, H, n_sin, np.mean(out["umbrales"][0]["entre"]))
    return out


def _contar(c, acciones, permitidas, H, n_sin, umbral, dias=DIAS_EN_LA_PUERTA):
    """Qué conteo en la puerta pondría el caso a un lado u otro del umbral, y cuántos pesos valdría saberlo."""
    fuente = {"contar_puerta": {"da": ["contar_salidas"], "dias": dias, "observadores": 1}}
    f = decidir.valor_de_investigar(c, {**c.negocio, "fuentes": fuente, "no_mide_desistir": False}, H, acciones, permitidas, np.random.default_rng(2),
                                    dias_registro=n_sin, limites={"dias": H, "avances": 9, "fuentes": ["contar_puerta"]}) if H > dias else []
    bajo, alto = decidir.SE_VE_IRSE
    azar = lambda y: 2 * np.sqrt(max(y, 0.3) / dias)
    return {"dias": dias, "por_encima_si_se_anotan_mas_de": round(float(alto * umbral + azar(alto * umbral)), 1),
            "por_debajo_si_se_anotan_menos_de": round(float(max(bajo * umbral - azar(bajo * umbral), 0)), 1), "valdria": f[0]["vale"] if f else None}
