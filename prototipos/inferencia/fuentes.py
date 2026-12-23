"""Recomienda qué fuente de evidencia conseguir: cuánto puede cambiar la conclusión frente a su costo.

datos["fuentes"] = {"terminal": {"costo": 2, "unidad": "pagos con tarjeta", "mide": ["compras"],
                                 "periodo": "pasado", "aclara": [], "fiabilidad": 1.0}}
- mide: observables del motor a los que se parece.
- separa_pieza: piezas que la fuente confirma o niega por otra vía, p. ej. un corte de caja con sobrante.
- periodo: "pasado" si hay registro de los días analizados; "futuro" si solo se observa desde hoy.
- aclara: supuestos sobre los que puede responder; "todos" si es una entrevista.
- fiabilidad: de 0 a 1. Lo que cuenta una persona orienta, pero no descarta por sí solo.
"""

from itertools import combinations

ACCION = {"pasado": "medir el mismo periodo", "futuro": "esperar sin cambiar nada"}


def recomendar(fuentes, opciones, preguntas, en_pie, nombrar=" + ".join, medidos=None):
    """en_pie: combinaciones y alternativas que siguen siendo posibles."""
    out = []
    for nombre, f in (fuentes or {}).items():
        fiable, aclara, mide = float(f.get("fiabilidad", 1)), f.get("aclara", []), f.get("mide", [])
        dudas = [p for p in preguntas if aclara == "todos" or p["supuesto"] in aclara]
        separa = {frozenset(par) for o in opciones if o["observable"] in mide
                  and o["accion"] == ACCION[f.get("periodo", "futuro")] for par in o["separa"]}
        for a, b in combinations(en_pie, 2):
            if any((p in a) != (p in b) for p in f.get("separa_pieza", ())):
                separa.add(frozenset((nombrar(a), nombrar(b))))
        total = len(en_pie) * (len(en_pie) - 1) / 2
        pares = len(separa) / total if total else 0
        # contar la calle hoy no explica una baja pasada si nadie la contó antes
        externo = bool(f.get("sobre_la_calle")) and f.get("periodo") == "pasado" and any(p in e for e in en_pie for p in ("cambio_entorno", "comodin_visitas"))
        # una duda vale como mucho 1: varias menores no deben pesar más que separar explicaciones
        valor = fiable * (min(sum(p["cuanto_cambia"] for p in dudas), 3) / 3 + 3 * pares + 0.3 * externo)
        nuevos = [] if en_pie or medidos is None or f.get("periodo") != "pasado" else [m for m in mide if m not in medidos]
        valor += fiable * 0.5 * len(nuevos)  # nada encaja: conviene mirar donde aún no se ha mirado
        motivos = [f"responde: {p['pregunta']}" for p in dudas]
        if pares:
            ej = [" / ".join(sorted(p)) for p in sorted(separa, key=sorted)[:3]]
            motivos.append(f"separa {len(separa)} de {total:.0f} pares de explicaciones, como " + "; ".join(ej))
        if nuevos:
            motivos.append("ninguna explicación encaja; muestra algo que aún no se ha medido: " + ", ".join(nuevos))
        if externo:
            motivos.append("dice si la baja viene de menos paso por la calle o de que entra menos gente de la que pasa")
        out.append({"fuente": nombre, "costo": f.get("costo", 0), "valor": round(valor, 2), "motivos": motivos, "separa_todo": pares >= 1,
                    **({"plan": f["plan"]} if "plan" in f else {}), "orienta_pero_no_descarta": fiable < 1})
    utiles = [o for o in out if o["valor"] > 0]
    medio = sum(o["costo"] for o in out) / max(len(out), 1) or 1
    # lo gratuito primero; después, el valor por costo
    utiles.sort(key=lambda o: (o["costo"] > 0, -o["valor"] / (0.5 + o["costo"] / medio)))
    return {"orden": utiles, "sin_utilidad_aqui": [o["fuente"] for o in out if o["valor"] == 0]}
