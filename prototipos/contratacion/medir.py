"""Corre el ciclo en casos sintéticos y lo compara con la verdad y con reglas sencillas, todo en pesos del mismo plazo.

    python -m prototipos.contratacion.medir 700 748 salida.jsonl [días en juego] [turnos que cuesta deshacer una contratación]

Cada estrategia paga lo que observa, lo que prueba, los días que tarda y las semanas de aprendizaje de alguien nuevo. Quedarse sin
modelo, o sin evidencia para decidir, no cuenta como acierto ni como recomendación de no hacer nada: va aparte.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from . import casos, decidir, investigar, modelos

PLAZOS = (26, 78, 156)      # un mes, tres meses y medio año de trabajo
DECIDE = ("cambiar", "conviene_mantener", "nada_compensa")


def que_frena(v, negocio):
    """Etiqueta verdadera, con la misma definición que usan los rivales."""
    pico = np.array(negocio["pico"])
    if v["perdida"] < modelos.PERDIDA_MINIMA:
        return "sin_perdida"
    m = v["mundo"]
    alto, media = max(m["llegan"]), float(np.dot(m["pedidos"], [1, 2, 3]))
    manos = min(np.array(negocio["personal"]["barra"])[pico].min(), m["puestos_barra"])
    if m["cobro"] * alto >= m["preparacion"] * alto * media / manos:
        return "caja"
    return "barra" if m["puestos_barra"] > max(negocio["personal"]["barra"]) else "equipo"


def regla_sencilla(caso, opciones):
    """Sin simular: contar la fila tres picos y preguntar si cabe otra persona. Umbrales puestos por juicio antes de medir."""
    x = caso.observar("contar_fila")
    formados, pendientes = (np.mean([d[k] for d in x]) for k in ("formados", "pendientes"))
    if max(formados, pendientes / 2) < 2:
        return "nada"
    puesto = "caja" if formados >= pendientes / 2 else "barra"
    if puesto == "barra" and caso.preguntar("cabe_otra_en_barra") == "no":
        return "nada"
    return next(a for a in ("horario_" + puesto, "contratar_" + puesto) if a in opciones)


def neto(pesos, agenda, final, gasto, H):
    """Pesos en H días: lo operado mientras se investigaba, en su orden, y la decisión final el resto. Quien es contratado aprende una vez."""
    total, aprendidos, queda = -gasto, 0, H
    for a, dias in [*agenda, (final, H)]:
        dias = min(dias, queda)
        queda -= dias
        novato = min(dias, max(decidir.APRENDIZAJE - aprendidos, 0)) if a.startswith("contratar") else 0
        aprendidos += novato
        total += novato * pesos.get(a + "/novato", 0) + (dias - novato) * pesos[a]
    return total


def verdad(caso):
    """Pesos por día de cada acción en el negocio, y cuáles respetan la espera que el dueño acepta."""
    n = caso.negocio
    v = casos.valores_verdaderos(caso, modelos.acciones(n))
    margen = np.mean(n["margen_ticket"])
    pesos = {a: (x["tickets_dia"] - v["nada"]["tickets_dia"]) * margen - modelos.cuesta(a.split("/")[0], n) for a, x in v.items()}
    sirve = [a for a, x in v.items() if "/" not in a and x["espera"] - v["nada"]["espera"] <= n["espera_extra_aceptable"]]
    return v, pesos, sirve


def uno(semilla, plazo=decidir.DIAS_EN_JUEGO, turnos_deshacer=0):
    caso = casos.NegocioSintetico(semilla)
    n = caso.negocio
    n["dias_en_juego"], n["costo_deshacer"] = plazo, turnos_deshacer * n["costo_turno"]
    v, pesos, sirve = verdad(caso)
    frena = que_frena({"perdida": v["nada"]["perdida"], "mundo": caso._verdad}, n)
    x, recorrido = investigar.hasta_proyectar(caso, semilla), []
    primera = next(d["decision"] for d in x.diario if d["paso"] == "modelos_en_pie")
    while x.plan:
        prueba = bool(x.prueba)
        propone, agenda, gasto, hechas = dict(x.decision), list(x.agenda), sum(g["pesos"] for g in x.gastos), len(x.diario)
        x.avanzar()
        c, luego = (next(d for d in x.diario[hechas:] if d["paso"] == p) for p in ("comparacion", "revision"))
        dejo = None
        if prueba:
            # frente a haber actuado sin ella, con lo que se sabía justo antes
            con = neto(pesos, [*agenda, ("nada", decidir.DIAS_PRUEBA), (c["accion"], decidir.DIAS_PRUEBA)], luego["decision"]["accion"] or "nada",
                       gasto + 2 * decidir.DIAS_PRUEBA * n["costo_observar_dia"], plazo)
            dejo = con - neto(pesos, agenda, propone["accion"] or "nada", gasto, plazo)
        recorrido.append({"dejo_la_prueba": dejo, "despues": [luego["decision"]["conclusion"], luego["decision"]["accion"]],
                          "accion": c["accion"], "prueba": prueba, "antes": [propone["conclusion"], propone["accion"]], "por_rival": c["por_rival"],
                          "observado": c["observado"], "supuesto_retirado": any(d["paso"] == "supuesto_retirado" for d in x.diario)})
    final = x.decision
    antes_de_aplicar = next((q["antes"] for q in recorrido if not q["prueba"]), [final["conclusion"], final["accion"]])
    sigue = final["accion"] or final.get("dejar_puesto") or "nada"
    puestos = [q["accion"] for q in recorrido if not q["prueba"]]
    gasto = sum(g["pesos"] for g in x.gastos) + sum(decidir.deshacer(a, n) for a, b in zip(puestos, [*puestos[1:], sigue]) if a != b)
    otra = {"no_hacer_nada": "nada", "lo_que_pide_el_dueno": "contratar_caja", "regla_sencilla": regla_sencilla(casos.NegocioSintetico(semilla), modelos.acciones(n)),
            "buffalo_sin_investigar": primera["accion"] or "nada"}
    paga = {"regla_sencilla": (3 * n["costo_observar_dia"], [("nada", 3)])}
    q, valor = x.cuenta, [d for d in x.diario if d["paso"] == "seguir_o_parar"]
    return investigar._limpio({
        "semilla": semilla, "plazo": plazo, "situacion": caso._verdad["situacion"], "frena": frena, "costo_turno": n["costo_turno"], "pesos": pesos, "aceptables": sorted(sirve),
        "se_pierden_por_dia": v["nada"]["perdida"] * q["tickets_en_pico"] / max(1 - v["nada"]["perdida"], 0.01),
        "faltan_segun_entradas": q["entran_y_no_compran_de_mas"]["grupos_por_dia"],
        "ve_un_cambio_que_no_hay": q["pico_segunda_mitad_contra_primera"]["fuera_de_lo_habitual"],
        "primera": [primera["conclusion"], primera["accion"]], "propone": antes_de_aplicar, "final": [final["conclusion"], final["accion"]], "sigue": sigue,
        "alcanza": final["alcanza_para_decidir"], "rivales": x.en_pie(), "no_cuadra": final.get("no_cuadra"), "recorrido": recorrido,
        "gastos": x.gastos, "agenda": x.agenda, "esperaba_ganar": [d["opciones"][0]["vale"] if not d["sigue"] else next(o["vale"] for o in d["opciones"] if o["fuente"] == d["sigue"]) for d in valor if d["opciones"]],
        "regreso_cambiaria": x.regreso and x.regreso["cambiaria_la_decision"],
        "neto": {str(H): {"lo_mejor": max(neto(pesos, [], a, 0, H) for a in sirve), "buffalo": neto(pesos, x.agenda, sigue, gasto, H),
                          **{k: neto(pesos, paga.get(k, (0, []))[1], a, paga.get(k, (0, []))[0], H) for k, a in otra.items()}} for H in sorted({*PLAZOS, plazo})},
        "otras": otra, "testimonio_falso": caso._cabe != "no sé" and (caso._cabe == "sí") != (caso._verdad["puestos_barra"] > max(n["personal"]["barra"])),
    })


def nota(r, conclusion, accion):
    """exacta, tolerada, mala o sin decidir. Sin contar aquí lo gastado en investigar, que va en los pesos netos."""
    H = r["plazo"]
    if conclusion not in DECIDE:
        return conclusion
    if accion not in r["aceptables"]:
        return "mala"
    falta = r["neto"][str(H)]["lo_mejor"] - neto(r["pesos"], [], accion, 0, H)
    return "exacta" if falta < 1 else "tolerada" if falta <= decidir.ALCANZA * r["costo_turno"] * H else "mala"


def resumen(R):
    cuenta = lambda x: {k: sum(q == k for q in x) for k in sorted(set(x))}
    media = lambda x: round(float(np.mean(x)))
    notas = {"buffalo_sin_investigar": [nota(r, *r["primera"]) for r in R], "buffalo_antes_de_aplicar": [nota(r, *r["propone"]) for r in R],
             "buffalo_al_final": [nota(r, *r["final"]) for r in R],
             **{k: [nota(r, "cambiar", r["otras"][k]) for r in R] for k in ("regla_sencilla", "no_hacer_nada", "lo_que_pide_el_dueno")}}
    pruebas = [q for r in R for q in r["recorrido"] if q["prueba"]]
    cambian = [q for q in pruebas if q["antes"][1] != q["despues"][1]]
    sigue = [(r["frena"], k, q["queda"] != "cae") for r in R for p in r["recorrido"] for k, q in p["por_rival"].items()]
    H = R[0]["plazo"]
    desde_el_primer_dia = lambda r, d: neto(r["pesos"], [], d or "nada", 0, H)
    # todo lo que costó llegar a la decisión final: observar, probar, demorarse y corregir
    cuesta = np.mean([desde_el_primer_dia(r, r["sigue"]) - r["neto"][str(H)]["buffalo"] for r in R])
    gana = np.mean([desde_el_primer_dia(r, r["sigue"]) - desde_el_primer_dia(r, r["primera"][1]) for r in R]) / H
    def frente_a(k):
        d = np.array([r["neto"][str(H)]["buffalo"] - r["neto"][str(H)][k] for r in R])
        e = 1.96 * d.std(ddof=1) / np.sqrt(len(d))
        return {"pesos": media(d), "intervalo_95": [media(d - e), media(d + e)], "mejor_en": int((d > 1).sum()), "peor_en": int((d < -1).sum())}
    return {
        "casos": len(R),
        "decidir": {k: cuenta(x) for k, x in notas.items()},
        "pesos_netos_por_caso": {H: {k: media([r["neto"][H][k] for r in R]) for k in R[0]["neto"][H]} for H in R[0]["neto"]},
        "investigar": {
            "observaciones": sum(not g["fuente"].startswith("probar") for r in R for g in r["gastos"]), "pago_por_observar_y_probar": media([sum(g["pesos"] for g in r["gastos"]) for r in R]),
            "dias_antes_de_aplicar": round(float(np.mean([sum(g["dias"] for g in r["gastos"]) for r in R])), 1),
            "cuesta_con_demora_y_correcciones": round(float(cuesta)), "gana_por_dia_frente_a_decidir_sin_medir": round(float(gana)),
            "se_recupera_en_dias": round(float(cuesta / gana), 1) if gana > 0 else None,
            "cambia_la_primera_decision": sum(r["final"][1] != r["primera"][1] for r in R)},
        "buffalo_frente_a": {k: frente_a(k) for k in ("regla_sencilla", "buffalo_sin_investigar", "no_hacer_nada")},
        "pruebas": {"hechas": len(pruebas), "cambiaron_la_decision": len(cambian), "dejaron_en_promedio": media([q["dejo_la_prueba"] for q in pruebas]) if pruebas else None,
                    "pagaron_su_costo": sum(q["dejo_la_prueba"] > 0 for q in pruebas)},
        "cambios_aplicados_y_seguidos": sum(not q["prueba"] for r in R for q in r["recorrido"]),
        "explicaciones": {"solo_la_verdadera": sum(r["rivales"] == [r["frena"]] for r in R), "la_verdadera_entre_varias": sum(r["frena"] in r["rivales"] and len(r["rivales"]) > 1 for r in R),
                          "descarta_la_verdadera": sum(bool(r["rivales"]) and r["frena"] not in r["rivales"] for r in R), "sin_modelo": sum(not r["rivales"] for r in R),
                          "caen_y_siguen_en_pie": sum(q["queda"] == "cae" and k in r["rivales"] for r in R for p in r["recorrido"] for k, q in p["por_rival"].items()),
                          "al_comparar_la_verdadera_se_sostiene": [sum(s for f, k, s in sigue if k == f), sum(k == f for f, k, s in sigue)],
                          "al_comparar_las_falsas_caen": [sum(not s for f, k, s in sigue if k != f), sum(k != f for f, k, s in sigue)]},
        "describir": {"entradas_contra_tickets_se_equivoca_en_mas_de_5_grupos": sum(abs(r["faltan_segun_entradas"] - r["se_pierden_por_dia"]) > 5 for r in R),
                      "ve_un_cambio_que_no_hay": sum(r["ve_un_cambio_que_no_hay"] for r in R)},
        "clientes_que_regresan_cambiarian_la_decision": sum(bool(r["regreso_cambiaria"]) for r in R),
        "firmes_y_malas": [r["semilla"] for r in R if r["alcanza"] and nota(r, *r["final"]) == "mala"],
    }


if __name__ == "__main__":
    a, b, extra = int(sys.argv[1]), int(sys.argv[2]), [int(v) for v in sys.argv[4:6]]
    with Pool(4) as pool:
        R = pool.starmap(uno, [(s, *extra) for s in range(a, b)], chunksize=1)
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in R)
    print(json.dumps(resumen(R), ensure_ascii=False, indent=1))
