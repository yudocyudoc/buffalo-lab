"""Corre el ciclo en casos sintéticos y lo compara con la verdad y con reglas sencillas.

    python -m prototipos.contratacion.medir 500 548 salida.jsonl

Mide por separado cinco cosas: describir, no ver cambios donde no los hay, nombrar lo que frena, elegir evidencia y decidir.
"""
import json
import sys
from multiprocessing import Pool

import numpy as np

from . import casos, decidir, investigar, modelos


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


def uno(semilla):
    caso = casos.NegocioSintetico(semilla)
    n, opciones = caso.negocio, modelos.acciones(caso.negocio)
    v = casos.valores_verdaderos(caso, opciones)
    margen = np.mean(n["margen_ticket"])
    pesos = {a: (x["tickets_dia"] - v["nada"]["tickets_dia"]) * margen - modelos.cuesta(a, n) for a, x in v.items()}
    sirve = {a: p for a, p in pesos.items() if v[a]["espera"] - v["nada"]["espera"] <= n["espera_extra_aceptable"]}
    mejor = max(sirve.values())
    frena = que_frena({"perdida": v["nada"]["perdida"], "mundo": caso._verdad}, n)
    x = investigar.hasta_proyectar(caso, semilla)
    antes = x.decision
    rivales = x.estado() if x.c.vivos.any() else {}
    pasos = [d for d in x.diario if d["paso"] == "dato_recibido"]
    tras = None
    if antes["accion"] != "nada":
        x.probar_y_revisar(caso.probar(x.personal_de_prueba()))
        r2 = x.estado() if x.c.vivos.any() else {}
        comp = next(d for d in x.diario if d["paso"] == "comparacion")
        tras = {"accion": x.decision["accion"], "rivales": list(r2), "firme": x.decision["alcanza_para_decidir"],
                "verdadero_dentro_de_lo_proyectado": None if frena not in comp["por_rival"] else frena not in comp["no_sostienen_la_proyeccion"],
                "falsas_que_caen": [len([k for k in comp["no_sostienen_la_proyeccion"] if k != frena]), len([k for k in comp["por_rival"] if k != frena])],
                "tickets_dentro": None if frena not in comp["por_rival"] else "tickets_pico" not in comp["por_rival"][frena]["fuera_de_lo_proyectado"],
                "supuesto_retirado": any(d["paso"] == "supuesto_retirado" for d in x.diario)}
    q = x.cuenta
    visible = q["entran_y_no_compran_de_mas"]["grupos_por_dia"]
    otra = {"siempre_nada": "nada", "lo_que_pide_el_dueno": "contratar_caja", "regla_sencilla": regla_sencilla(casos.NegocioSintetico(semilla), opciones),
            "entradas_contra_tickets": "contratar_caja" if visible >= q["ventas_por_recuperar"][1] else "nada"}
    perdidos = v["nada"]["perdida"] * q["tickets_en_pico"] / max(1 - v["nada"]["perdida"], 0.01)
    return investigar._limpio({
        "semilla": semilla, "situacion": caso._verdad["situacion"], "frena": frena, "costo_turno": n["costo_turno"],
        "se_pierden_por_dia": perdidos, "faltan_segun_entradas": visible, "ve_un_cambio_que_no_hay": q["pico_segunda_mitad_contra_primera"]["fuera_de_lo_habitual"],
        "pesos": pesos, "aceptables": sorted(sirve), "mejor": max(sirve, key=sirve.get),
        "accion": antes["accion"], "firme": antes["alcanza_para_decidir"], "rivales": list(rivales),
        "fuentes": [d["fuente"] for d in pasos], "gasto_observar": sum(1 if d["fuente"] == "cronometrar" else 3 for d in pasos) * n["costo_observar_dia"],
        "deja_de_ganar": mejor - pesos[antes["accion"]], "tras_prueba": tras,
        "deja_de_ganar_tras_prueba": mejor - pesos[(tras or antes)["accion"]],
        "otras": {k: {"accion": a, "deja_de_ganar": mejor - pesos[a]} for k, a in otra.items()},
        "testimonio_falso": caso._cabe != "no sé" and (caso._cabe == "sí") != (caso._verdad["puestos_barra"] > max(n["personal"]["barra"])),
    })


def resumen(R):
    bien = lambda d, r: d <= decidir.ALCANZA * r["costo_turno"]
    n = len(R)
    out = {"casos": n,
           "1_describir": {"entradas_contra_tickets_se_equivoca_en_mas_de_5_grupos": sum(abs(r["faltan_segun_entradas"] - r["se_pierden_por_dia"]) > 5 for r in R)},
           "2_cambio": {"ve_un_cambio_que_no_hay": sum(r["ve_un_cambio_que_no_hay"] for r in R)},
           "3_que_frena": {"solo_el_verdadero": sum(r["rivales"] == [r["frena"]] for r in R),
                           "el_verdadero_entre_varios": sum(r["frena"] in r["rivales"] and len(r["rivales"]) > 1 for r in R),
                           "descarta_el_verdadero": sum(r["frena"] not in r["rivales"] for r in R)},
           "4_evidencia": {"fuentes_por_caso": round(np.mean([len(r["fuentes"]) for r in R]), 2), "gasto_medio": round(np.mean([r["gasto_observar"] for r in R]))},
           "5_decidir": {}}
    metodos = {"buffalo_antes_de_probar": [r["deja_de_ganar"] for r in R], "buffalo_tras_la_prueba": [r["deja_de_ganar_tras_prueba"] for r in R],
               **{k: [r["otras"][k]["deja_de_ganar"] for r in R] for k in R[0]["otras"]}}
    for k, d in metodos.items():
        out["5_decidir"][k] = {"buena_decision": sum(bien(q, r) for q, r in zip(d, R)), "deja_de_ganar_medio": round(float(np.mean(d))), "peor": round(float(np.max(d)))}
    out["5_decidir"]["firmes_y_malas"] = [r["semilla"] for r in R if r["firme"] and not bien(r["deja_de_ganar"], r)]
    p = [r["tras_prueba"] for r in R if r["tras_prueba"]]
    out["proyeccion"] = {"pruebas": len(p), "tickets_dentro_de_lo_proyectado": sum(bool(q["tickets_dentro"]) for q in p),
                         "la_explicacion_verdadera_se_sostiene": sum(bool(q["verdadero_dentro_de_lo_proyectado"]) for q in p),
                         "explicaciones_falsas_que_caen": [sum(q["falsas_que_caen"][i] for q in p) for i in (0, 1)]}
    return out


if __name__ == "__main__":
    a, b = int(sys.argv[1]), int(sys.argv[2])
    with Pool(4) as pool:
        R = pool.map(uno, range(a, b), chunksize=1)
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r, ensure_ascii=False) + "\n" for r in R)
    print(json.dumps(resumen(R), ensure_ascii=False, indent=1))
