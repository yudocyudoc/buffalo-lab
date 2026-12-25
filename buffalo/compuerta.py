"""Decide qué se le puede decir al dueño sobre cada acción. Es el único lugar de donde sale una recomendación.

Dos reglas, sin excepciones:
- si ninguna pieza evaluó una acción, no se recomienda ni se desaconseja;
- si falta un dato que podría invertir la decisión, no se ejecuta: se dice cuál falta y quién lo tiene.
"""
RECOMENDADA, NO_CONVIENE, FALTA, DESACUERDO, SIN_EVALUAR = "recomendada", "no_conviene", "falta_un_dato", "las_piezas_no_coinciden", "sin_evaluar"


def dictamen(accion, respuestas):
    """{"estado", "se_ejecuta", "motivo", "quien_la_evaluo", "falta"} de una acción, con las respuestas de todas las piezas."""
    evaluaron = [r for r in respuestas if r.pudo and accion in r.evaluo]
    a_favor = [r.pieza for r in evaluaron if accion in r.propone]
    en_contra = [r.pieza for r in evaluaron if accion in r.desaconseja]
    falta = [f for r in respuestas for f in r.falta if f["critico"] and (accion in f.get("acciones", []) or f.get("acciones") == "todas")]
    out = {"accion": accion, "se_ejecuta": False, "quien_la_evaluo": [r.pieza for r in evaluaron], "falta": falta}
    if not evaluaron:
        return {**out, "estado": SIN_EVALUAR, "motivo": "ninguna pieza la evaluó"}
    if a_favor and en_contra:
        return {**out, "estado": DESACUERDO, "motivo": f"a favor: {', '.join(a_favor)}; en contra: {', '.join(en_contra)}"}
    if falta:
        return {**out, "estado": FALTA, "motivo": "podría cambiar con: " + "; ".join(sorted({f["dato"] for f in falta}))}
    if a_favor:
        return {**out, "estado": RECOMENDADA, "se_ejecuta": True, "motivo": f"la propone {', '.join(a_favor)} y no falta nada que la cambie"}
    if en_contra:
        return {**out, "estado": NO_CONVIENE, "motivo": f"la evaluó {', '.join(en_contra)} y no conviene"}
    return {**out, "estado": FALTA, "motivo": "se evaluó, pero el resultado no alcanza para decidir"}


def todas(respuestas, preguntadas=()):
    vistas = list(dict.fromkeys([*preguntadas, *(a for r in respuestas for a in r.evaluo), *(a for r in respuestas for f in r.falta if isinstance(f.get("acciones"), list) for a in f["acciones"])]))
    return [dictamen(a, respuestas) for a in vistas]
