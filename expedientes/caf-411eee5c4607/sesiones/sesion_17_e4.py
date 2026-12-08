"""Sesión 17 · E4: verificación, importación y contraste automático (SPEC-005 R13).

Autorización explícita del investigador (8 de diciembre de 2026, 00:17): «Autorizada la importación de E4 y el contraste
conforme a SPEC-005 R13». SHA-256 declarados por el custodio:
  E4_resultado.json  42614c7cd1730660aeddb5a16f7a6b31862903acfcf9ec02ea68ddf9b673bc14
  E4_experimento.csv 0db418ae9ca036bd739256103c1c2846ba9974ba2cd69712d14b4f38aa8e85d4
"""
import csv
import hashlib
import io
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, PUBLICO, abrir  # noqa: E402
from buffalo_lab import mundo  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

DECLARADOS = {"E4_resultado.json": "42614c7cd1730660aeddb5a16f7a6b31862903acfcf9ec02ea68ddf9b673bc14",
              "E4_experimento.csv": "0db418ae9ca036bd739256103c1c2846ba9974ba2cd69712d14b4f38aa8e85d4"}
SOLICITUD_SHA = "555feea882e72c5710f8dec47c7591454f6b3fb46acddcd4110c8091d6d7e28b"
FENOMENOS = {"pedidos_aceptados": "fen-pedidos-aceptados@2", "entregados": "fen-pedidos-entregados@2",
             "pendientes_fin": "fen-pendientes-cierre@2"}


def verificar(bytes_res, bytes_csv):
    """Paso 1, independiente del importador: integridad, correspondencia y coherencia física."""
    v = {}
    for nombre, b in (("E4_resultado.json", bytes_res), ("E4_experimento.csv", bytes_csv)):
        v[f"sha {nombre}"] = hashlib.sha256(b).hexdigest() == DECLARADOS[nombre]
    r = json.loads(bytes_res)
    sol = json.loads((CASO / "solicitud" / "solicitud.json").read_bytes())
    v["solicitud en disco intacta"] = hashlib.sha256((CASO / "solicitud" / "solicitud.json").read_bytes()).hexdigest() == SOLICITUD_SHA
    v["prediccion_sha256 = solicitud aprobada"] = r["prediccion_sha256"] == SOLICITUD_SHA
    for c in ("case_id", "experiment_id", "intervencion", "metrica"):
        v[f"{c} coincide"] = r[c] == sol[c]
    v["jornada 6"] = r["jornada"] == 6
    filas = list(csv.DictReader(io.StringIO(bytes_csv.decode("utf-8"))))
    v["columnas"] = list(filas[0]) == ["brazo", "jornada", "minuto", "pedidos_aceptados", "entregados", "pendientes_fin"]
    brazos = {}
    for f in filas:
        brazos.setdefault(f["brazo"], []).append(f)
    v["dos brazos de 60 minutos"] = sorted(brazos) == ["intervencion", "referencia"] and all(
        [int(f["minuto"]) for f in s] == list(range(60)) and {f["jornada"] for f in s} == {"6"} for s in brazos.values())
    series = {b: {k: [int(f[k]) for f in s] for k in ("pedidos_aceptados", "entregados", "pendientes_fin")} for b, s in brazos.items()}
    for b, s in series.items():
        pend, ok = 0, True
        for a, e, p in zip(s["pedidos_aceptados"], s["entregados"], s["pendientes_fin"]):
            ok &= min(a, e, p) >= 0 and e <= pend + a and p == pend + a - e
            pend = p
        v[f"{b}: conservación minuto a minuto, no negatividad y entregas <= disponibles"] = ok
        v[f"{b}: aceptados = entregados + pendientes finales"] = sum(s["pedidos_aceptados"]) == sum(s["entregados"]) + s["pendientes_fin"][-1]
        agregado = r["referencia" if b == "referencia" else "intervencion_resultados"]
        v[f"{b}: agregados del JSON = CSV"] = agregado == {"entregados_total": sum(s["entregados"]),
                                                          "pendientes_final": s["pendientes_fin"][-1],
                                                          "pendientes_maximo": max(s["pendientes_fin"])}
    v["misma secuencia de aceptados en ambos brazos"] = series["referencia"]["pedidos_aceptados"] == series["intervencion"]["pedidos_aceptados"]
    m = r["metrica"]
    v["delta = intervención − referencia"] = r["delta_observado"] == r["intervencion_resultados"][m] - r["referencia"][m]
    return v, r, series


def main():
    bytes_res = (CASO / "entregas" / "E4_resultado.json").read_bytes()
    bytes_csv = (CASO / "entregas" / "E4_experimento.csv").read_bytes()
    v, r, series = verificar(bytes_res, bytes_csv)
    for k, ok in v.items():
        print(("OK   " if ok else "FALLA"), k)
    if not all(v.values()):
        sys.exit("Verificación fallida; no se importa")
    ref, inter = series["referencia"], series["intervencion"]
    print("Brazos idénticos minuto a minuto:", ref == inter)
    print("Aceptados en la jornada 6:", sum(ref["pedidos_aceptados"]), "| entregados por minuto distintos de 3:",
          [t for t, e in enumerate(ref["entregados"]) if e != 3], "| intervención:", [t for t, e in enumerate(inter["entregados"]) if e != 3])

    reg = abrir(bateria.ejecutar())
    print("Revisión al abrir:", reg.revision)
    if not reg.historial("fuente-e4-resultado"):
        imp = mundo.Importador(reg, json.loads((PUBLICO / "E0_compromiso.json").read_bytes()))
        try:
            recibo = imp.importar_e4(bytes_res, bytes_csv, FENOMENOS)
        except mundo.ErrorDeEntrega as exc:
            print("Entrega rechazada:", exc.diagnosticos)
            raise
        print("Importación de E4:", recibo["resultado"], recibo["diagnosticos"])
        for e in recibo["elementos"]:
            print(f"  {e['ref']}: {e['admision']}")
    if not reg.historial("eval-e4-hip-maqv2"):
        recibo = mundo.contrastar_e4(reg)
        print("Contraste R13:", recibo["resultado"], recibo["diagnosticos"])
    for x in reg.vigentes("evaluacion_hipotesis"):
        if x["id"].startswith("eval-e4-"):
            c = x["contenido"]
            print(f"  {x['id']}@{x['version']}: {c['hipotesis_ref']} {c['estado']} discriminante={c['discriminante']} "
                  f"admision={reg.admision(x['id'] + '@' + str(x['version']))}")
            print(f"    nota: {c['nota']}")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
