"""Cuestionario cerrado y adaptativo. Lo elige el motor, sin modelo de lenguaje.

Las preguntas salen de los tramos que recorre una compra en el modelo mínimo, no de la lista de piezas: así
Buffalo pregunta también por lo que ninguna pieza representa. Solo se muestran los tramos que los datos no
han descartado y que nadie ha contestado. La respuesta marcada se detalla con campos fijos y se convierte en
una hipótesis con fecha, que se contrasta con otra fuente: lo que alguien recuerda nunca basta por sí solo.
"""
from datetime import date

TRAMOS = {
    "llegar": {"pregunta": "la cantidad de gente que pasa o llega hasta el negocio", "piezas": ("cambio_entorno", "recomendacion"),
               "afecta": {"gente que pasa": "gente_que_llega"}},
    "entrar": {"pregunta": "lo que hace que la gente entre o no (fachada, oferta, precios, horario)",
               "piezas": ("cambio_entorno", "precio_con_retardo", "espera_aleja"), "afecta": {"gente que entra": "gente_que_entra"}},
    "esperar": {"pregunta": "la espera o cuánta gente atiende", "piezas": ("espera_aleja", "encargado_ajusta", "abandono_en_fila", "fatiga",
                "desgaste_equipo"), "afecta": {"la fila": "espera"}},
    "pedir": {"pregunta": "lo que se ofrece o si hay de todo", "piezas": (), "afecta": {"lo que se compra": "ventas"}},
    "pagar": {"pregunta": "la forma de cobrar", "piezas": (),
              "afecta": {"tarjetas": "pago_con_tarjeta", "efectivo": "pago_en_efectivo", "todos los pagos": "ventas"}},
    "preparar": {"pregunta": "el equipo o la forma de preparar", "piezas": ("desgaste_equipo", "fatiga"),
                 "afecta": {"lo que se prepara": "ventas", "cuánto se tarda": "espera"}},
    "registrar": {"pregunta": "la forma de registrar las ventas", "piezas": ("falla_registro",),
                  "afecta": {"ventas que no quedan anotadas": "registro_en_caja"}},
}
# Tramo que cada serie permite revisar día por día
VISTO_POR = {"entradas": ("llegar", "entrar"), "comandas": ("pedir", "preparar", "registrar"), "cobros_tarjeta": ("pagar",)}
SIN_CAMBIO = "no"
SIN_INFORMACION = ("no lo sé", "no lo recuerdo")
OTRAS = ("no aplica", "la pregunta parte de un supuesto incorrecto", "otro")
OPCIONES = ("sí", SIN_CAMBIO) + SIN_INFORMACION + OTRAS
DETALLE = (("afecta", None), ("efecto", ("baja", "sube", "no lo sé")), ("inicio", "fecha"),
           ("dias", "número, o «sigue» si no ha terminado"), ("seguridad", ("seguro", "aproximado", "muy dudoso")),
           ("hay_registro", ("sí", "no", "no lo sé")))
MARGEN = {"seguro": 1, "aproximado": 2, "muy dudoso": 7}


def tramos_abiertos(en_pie, hay_senal, series, contestados, incidentes=()):
    """Tramos por los que aún tiene sentido preguntar.

    en_pie: combinaciones que siguen siendo posibles. Un tramo sin pieza queda abierto mientras ninguna
    serie permita revisarlo. Si ya hay una explicación con datos, los tramos anteriores a ella se cierran.
    """
    piezas = {p for e in en_pie for p in e}
    vistos = {t for s, ts in VISTO_POR.items() if s in series for t in ts}
    out = []
    for t, d in TRAMOS.items():
        if t in contestados:
            continue
        por_pieza = any(p in piezas for p in d["piezas"]) or (t in ("llegar", "entrar") and "comodin_visitas" in piezas)
        if por_pieza or (t not in vistos and (not hay_senal or not d["piezas"])):
            out.append(t)
    return out


def pregunta_de_tramos(tramos, desde, hasta, motivo):
    return {"id": "tramos:" + ",".join(tramos), "tipo": "tramos", "motivo": motivo,
            "pregunta": f"Entre el {desde} y el {hasta}, ¿recuerda algún cambio o problema en alguno de estos puntos?",
            "puntos": {t: TRAMOS[t]["pregunta"] for t in tramos}, "opciones": list(OPCIONES),
            "si_responde_si": [{"campo": c, "opciones": o or "según el punto"} for c, o in DETALLE],
            "afecta": {t: list(TRAMOS[t]["afecta"]) for t in tramos}}


def procesar(respuestas, inicio, n=0):
    """De respuestas cerradas a hipótesis con fecha. Lo que no se entiende se anota, no se interpreta.

    respuestas = {"pagar": {"respuesta": "sí", "afecta": "tarjetas", "efecto": "baja", "inicio": "2027-03-23",
                            "dias": 3, "seguridad": "aproximado", "hay_registro": "no lo sé"},
                  "llegar": {"respuesta": "no lo sé"}}
    """
    hip, notas, premisas = [], [], []
    for t, r in respuestas.items():
        if t not in TRAMOS:
            raise ValueError(f"Punto desconocido: {t}")
        q = r["respuesta"]
        if q not in OPCIONES:
            raise ValueError(f"{t}: respuesta fuera de las opciones: {q}")
        if q == "otro":
            notas.append({"tramo": t, "texto": r.get("texto", "")})
        elif q == OTRAS[1]:
            premisas.append({"tramo": t, "texto": r.get("texto", "")})
        elif q == "sí":
            sobre = TRAMOS[t]["afecta"].get(r.get("afecta"))
            if sobre is None or r.get("inicio") in (None, "no lo sé") or r.get("efecto") not in ("baja", "sube"):
                notas.append({"tramo": t, "texto": "respondió que sí, sin fecha o sin decir qué cambió: no se puede contrastar"})
                continue
            d = r.get("dias")
            hip.append({"id": f"h{n + len(hip) + 1}", "origen": "entrevista", "tramo": t, "sobre": sobre, "efecto": r["efecto"],
                        "inicio": (date.fromisoformat(r["inicio"]) - date.fromisoformat(inicio)).days,
                        "dias": None if d in (None, "sigue", "no lo sé") else int(d),
                        "margen": MARGEN.get(r.get("seguridad"), 7), "hay_registro": r.get("hay_registro", "no lo sé")})
    return hip, notas, premisas
