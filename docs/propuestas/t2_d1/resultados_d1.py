"""Resultados por caso y comparador de T2/D1 (SPEC-009 §8) desde el producto en un SHA. Uso: python resultados_d1.py RAIZ"""
import copy, json, platform, subprocess, sys, time
from pathlib import Path
raiz = Path(sys.argv[1]); sys.path.insert(0, str(raiz))
from buffalo_lab import proyeccion as P
base = json.loads((raiz / "tests/t2/caso_banco_material.json").read_text(encoding="utf-8"))
filas = []
t0 = time.perf_counter()
for presupuesto, s_m in ((0, 6), (1, 6), (3, 6), (1, 1), (3, 1)):
    c = copy.deepcopy(base); menu = [dict(m, s_m=s_m) for m in c["menu"]]
    r = P.comparar(c, menu, presupuesto)
    for pol, v in r["politicas"].items():
        filas.append(dict(presupuesto=presupuesto, s_m=s_m, politica=pol, accion=v["accion"], costo=v["costo"],
                          S_por_ley={l: x["S"] for l, x in v["ramas"].items()}, peor_numero_de_signos=v["peor_numero_de_signos"],
                          resuelve_siempre=v["resuelve_siempre"],
                          falso_descarte=any(x["falso_descarte"] for x in v["ramas"].values()),
                          certificacion_falsa=any(x["certificacion_falsa"] for x in v["ramas"].values()),
                          referencia_fuera_de_presupuesto=r["referencia_fuera_de_presupuesto"]))
dt = time.perf_counter() - t0
sha = subprocess.run(["git", "-C", str(raiz), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
print(json.dumps(dict(sha=sha, python=platform.python_version(), plataforma=platform.platform(), segundos=round(dt, 4),
                      evaluador=P.VERSION, filas=filas), ensure_ascii=False, indent=1))
