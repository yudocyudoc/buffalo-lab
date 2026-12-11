"""Contrasta cobertura y aplicación de lemas en el SHA histórico del segundo incremento."""

import argparse
import contextlib
import csv
import hashlib
import io
import json
from pathlib import Path
import sys

from experimental import git
from identidad_registro import artefacto, cargar_producto
import soporte as s


SHA = "a9b71bdbdd2ac48749dd1d3b0b79ddf8837a2f31"


def resumen(r):
    return {k: r[k] for k in ("estado", "esperadas", "comprobadas")} | {
        "primer_faltante": next(iter(r["faltantes"]), None), "primer_contraejemplo": next(iter(r["refutaciones"]), None)}


def caso(apoyo, nombre, jornadas=(6, 11), retiro=None, asumida=False, desigual=False, qint=0):
    from tests.test_adjudicacion import csv_de, premisa
    from tests.test_atribucion import condicion, premisas_lema

    filas, datos, perfiles, inicios = [], {}, [], {}
    for j in jornadas:
        for b in s.BRAZOS:
            tratado = b == "intervencion"
            q = qint if tratado else 0
            inicios[b, j] = q
            cap = 3 if tratado and qint == 0 else 2
            entradas = [0] * 57 + [9, 0, int(desigual and tratado and j == 11)]
            perfiles.append({"brazo": b, "jornada": j, "valores": entradas})
            for t, a in enumerate(entradas):
                d = min(q + a, cap)
                q += a - d
                if tratado and j == 11 and retiro == "brazo":
                    continue
                lectura = None if tratado and j == 11 and t == 17 and retiro == "celda" else a
                datos.update({(b, j, t, "a"): lectura, (b, j, t, "d"): d, (b, j, t, "q"): q})
                filas.append({"brazo": b, "jornada": j, "minuto": t, "pedidos_aceptados": "" if lectura is None else a,
                              "entregados": d, "pendientes_fin": q})
    modo = "asumida" if asumida else "a_verificar"
    eq, ini = s.igualdad(jornadas, 60, datos), s.inicio(inicios, datos)
    # La premisa adicional de balance inicial se observa en E7. G05 exige además igualdad entre los inicios.
    def ajustar(comp):
        if qint:
            comp["contexto_comun"]["estado_inicial"]["por_grupo"] = [
                {"brazo": "intervencion", "jornada": j, "pendientes": qint} for j in jornadas]
    def condiciones(just, _):
        return [condicion("E3", just["dec-just-l4"], premisas=premisas_lema("E3", modo))]
    aplic = [{"predicado": k, "forma": "comprobacion_sobre_datos", "comprobacion": k} for k in (s.EQ, s.INI)]
    c, detalle = apoyo.caso(nombre, filas=filas, preds={"maq": (0, 0, [0]), "per": (3, 3, [3])},
                            perfiles=perfiles, identicas=not desigual, condiciones=condiciones, ajustar=ajustar,
                            aplicabilidad=aplic)
    ev = c["evaluaciones"]
    prem = next(p for p in detalle["E6"]["condiciones"][0]["premisas"] if p["premisa"] == s.EQ)
    valores = {b: sum(datos[b, 6, t, "d"] for t in range(60)) for b in s.BRAZOS}
    delta = valores["intervencion"] - valores["referencia"]
    habilitada = s.permite(eq["estado"], modo) and qint == 0
    e7 = {p["comprobacion"]: p["resultado"] for p in detalle["E7"]["predicados"]}
    mapa = {"verificada": "cumple", "refutada": "no_cumple", "desconocida": "no_evaluable"}
    esperado = {"E3": "cumple", "delta": delta, "E7_igualdad": mapa[eq["estado"]], "E7_inicio": mapa[ini["estado"]],
                "premisa": [modo, eq["estado"]], "E6": "cumple" if habilitada else "abstencion",
                "favorece": "hip-per@2" if habilitada else None}
    real = {"E3": ev["E3"]["estado"], "delta": detalle["E3"]["valor"], "E7_igualdad": e7[s.EQ],
            "E7_inicio": e7[s.INI], "premisa": [prem["declaracion"], prem["resultado"]],
            "E6": ev["E6"]["estado"], "favorece": ev["E6"].get("favorece")}
    return {"caso": nombre, "fuente_sha256": hashlib.sha256(csv_de(filas)).hexdigest(), "jornadas": jornadas,
            "retiro": retiro, "inicial_intervenido": qint, "totales": valores, "E2": ev["E2"]["estado"],
            "igualdad": resumen(eq), "balance_inicial": resumen(ini), "esperado": esperado, "efectivo": real,
            "difieren": [k for k in esperado if esperado[k] != real[k]]}


def contraste_plan(reg):
    from buffalo_lab import adjudicacion
    from buffalo_lab.ejecutor import Almacen

    ref = "plan-e2@1"
    contenido, sha = artefacto(reg, ref)
    permitidos, fuentes = set(), {}
    for perfil in json.loads(contenido)["perfiles"]:
        contenido, fuentes[perfil["fuente_ref"]] = artefacto(reg, perfil["fuente_ref"])
        filas = csv.DictReader(io.StringIO(contenido.decode("utf-8-sig")))
        valores = sorted((int(r["minuto"]), int(r[perfil["observable_id"]])) for r in filas
                         if str(perfil["jornada"]) == r["jornada"] and r.get("brazo") == perfil.get("brazo"))
        if [t for t, _ in valores] != list(range(60)):
            raise ValueError(f"Perfil sin las sesenta lecturas esperadas: {perfil}")
        permitidos.add(tuple(v for _, v in valores))
    serie = min(permitidos)
    fuera = max(max(v) for v in permitidos) + 1
    grupos = [(b, j) for j in (6, 11) for b in s.BRAZOS]
    resultados = []
    for nombre in ("completo", "falta_grupo", "declaracion_discordante", "contraejemplo"):
        datos, filas, perfiles = {}, {}, []
        for b, j in grupos:
            ausente = nombre != "completo" and (b, j) == ("intervencion", 11)
            observada = (fuera,) + serie[1:] if nombre == "contraejemplo" and (b, j) == ("referencia", 6) else serie
            declarada = (fuera,) + serie[1:] if ausente and nombre == "declaracion_discordante" else observada
            perfiles.append({"brazo": b, "jornada": j, "valores": list(declarada)})
            if not ausente:
                for t, a in enumerate(observada):
                    datos[b, j, t, "a"] = a
                    filas[b, j, t] = {"entradas": a}
        ctx = {"reloj": {"horizonte": 60}, "entradas": {"perfiles": perfiles}}
        aplic = [{"predicado": "serie admitida", "forma": "comprobacion_sobre_datos", "comprobacion": s.PLAN}]
        e7 = adjudicacion.evaluar_e7(reg.vista(), Almacen(reg.directorio), {"contexto_comun": ctx, "aplicabilidad": aplic},
                                     filas)["predicados"][0]["resultado"]
        r = s.perfiles(grupos, 60, datos, permitidos)
        esperado = {"verificada": "cumple", "desconocida": "no_evaluable", "refutada": "no_cumple"}[r["estado"]]
        resultados.append({"caso": nombre, "soporte": resumen(r), "esperado": esperado, "efectivo": e7,
                           "difiere": esperado != e7})
    return {"plan": ref, "sha256": sha, "fuentes": fuentes, "casos": resultados}


def ejecutar(raiz):
    if git(raiz, "rev-parse", "HEAD") != SHA:
        raise ValueError("El adaptador histórico está vinculado a a9b71bd")
    if git(raiz, "status", "--porcelain"):
        raise ValueError("El control histórico requiere el árbol congelado del producto")
    cargar_producto(raiz)
    from tests.test_regresiones_023 import ViaE3_023
    apoyo = ViaE3_023()
    apoyo.setUpClass()
    try:
        reg = apoyo.copia()
        refs = apoyo.justificaciones(reg)
        lemas = {}
        for lema, ref in (("G05", refs["dec-just-l4"]), ("G06", refs["dec-just-o2"])):
            alcance = reg.elemento(ref)["contenido"]["alcance"]
            lemas[lema] = {"ref": ref, "alcance": alcance, "contraste": s.aplicacion_formal(lema, alcance)}
        plan = contraste_plan(reg)
        variantes = [("local", {"jornadas": (6,)}), ("completo", {}), ("hueco", {"retiro": "celda"}),
                     ("brazo", {"retiro": "brazo"}), ("asumida", {"retiro": "brazo", "asumida": True}),
                     ("refutada", {"retiro": "celda", "desigual": True, "asumida": True}),
                     ("inicios-distintos", {"jornadas": (6,), "qint": 3})]
        casos = []
        for nombre, opciones in variantes:
            print(f"REF/JUS {nombre}", file=sys.stderr, flush=True)
            casos.append(caso(apoyo, nombre, **opciones))
        apoyo.tearDown()
        return {"producto": SHA, "adjudicaciones": casos, "componente_E7_plan": plan, "fichas_registradas": lemas}
    finally:
        apoyo.tearDownClass()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producto", required=True, type=Path)
    args = parser.parse_args()
    try:
        with contextlib.redirect_stdout(sys.stderr):
            informe = ejecutar(args.producto.resolve())
    except Exception as error:
        parser.exit(2, f"Contraste sin completar ({type(error).__name__}): {error}\n")
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    fichas = [f["contraste"] for f in informe["fichas_registradas"].values()]
    return int(any(c["difieren"] for c in informe["adjudicaciones"]) or
               any(c["difiere"] for c in informe["componente_E7_plan"]["casos"]) or
               any(f["sin_vinculo_en_diccionario"] or not all(f[k] for k in
                   ("predicado_concuerda", "direccion_concuerda", "conclusion_concuerda")) for f in fichas))


if __name__ == "__main__":
    sys.exit(main())
