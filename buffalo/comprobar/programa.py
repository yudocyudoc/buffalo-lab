"""Las pruebas del programa completo, con el comando de verdad y la API de SDSC. Criterio: `buffalo/criterios/02_a_04_programa.json`.

    python -m buffalo.comprobar.programa RUTA_SDSC CARPETA_VACIA
"""
import copy
import csv
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from ..cruces import EXISTE
from ..respuesta import RAIZ

COMANDO = [sys.executable, "-m", "buffalo"]


def corre(sdsc, caso, salida, puerto, matar_en=None):
    p = subprocess.Popen([*COMANDO, "--sdsc", str(sdsc), "--caso", caso, "--salida", str(salida), "--puerto", str(puerto)], cwd=RAIZ, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if matar_en:
        m = salida / "memoria.jsonl"
        while p.poll() is None:
            if m.exists() and any(h.get("que") == "orden" and h.get("pieza") == matar_en for h in map(json.loads, m.read_text(encoding="utf-8").splitlines())):
                time.sleep(3)
                p.kill()
                subprocess.run(["pkill", "-f", f"sdsc.api {puerto}"])          # la API que quedó huérfana
                break
            time.sleep(.2)
        p.wait()
        return None
    texto = p.communicate()[0]
    if p.returncode:
        raise SystemExit(f"{caso}: el programa falló\n{texto[-3000:]}")
    return json.loads((salida / "resultado.json").read_text(encoding="utf-8"))


def sin_clima(sdsc, donde):
    shutil.copytree(sdsc, donde, ignore=shutil.ignore_patterns("experimentos", "verdad", ".git"))
    a = donde / "datos/caso-01/contexto.csv"
    a.write_text(a.read_text(encoding="utf-8").splitlines()[0] + "\n", encoding="utf-8")
    return donde


def otro_negocio(sdsc, donde):
    """Otra semilla, menos clientes, un solo barista por la mañana, precio nuevo en marzo y ninguna falla de registro."""
    shutil.copytree(sdsc, donde, ignore=shutil.ignore_patterns("experimentos", "verdad", ".git", "datos"))
    sys.path.insert(0, str(sdsc))
    from sdsc.registros import TABLAS, generar
    c = copy.deepcopy(json.loads((sdsc / "casos/caso-01.json").read_text(encoding="utf-8")))
    c.update(id="caso-nuevo", semilla=4242, personas=2600, cambios=[{"tipo": "precio", "desde": "2027-03-15", "factor": 1.1}])
    c["turnos"] = [t for t in c["turnos"] if t["persona"] != "E03"]
    (donde / "casos/caso-nuevo.json").write_text(json.dumps(c), encoding="utf-8")
    d = donde / "datos/caso-nuevo"
    d.mkdir(parents=True)
    for t, filas in generar(c)[0].items():
        with open(d / f"{t}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, TABLAS[t], lineterminator="\n")
            w.writeheader()
            w.writerows(filas)
    return donde


def fuentes_claras(r):
    """Punto 3 sobre un resultado de verdad."""
    inv = r["inventario"]
    todas = all(q["fuentes"].get(t) for q in r["respuestas"].values() for t in inv)
    pide = [f["dato"] for q in r["respuestas"].values() for f in q["falta"] if f["dato"] in inv or EXISTE.get(f["dato"], ("",))[0] in inv]
    return todas and not pide


def sin_opinar_de_mas(r):
    """Punto 2 sobre un resultado de verdad."""
    return all((not a["se_ejecuta"] or (a["quien_la_evaluo"] and not a["falta"])) and (a["estado"] not in ("recomendada", "no_conviene") or a["quien_la_evaluo"]) for a in r["acciones"])


def main():
    sdsc, base = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    if base.exists() and any(base.iterdir()):
        raise SystemExit("la carpeta tiene que estar vacía: se corre desde cero")
    base.mkdir(parents=True, exist_ok=True)
    a = corre(sdsc, "caso-01", base / "julia", 8771)
    reg, exp = a["respuestas"]["registros"]["datos"], a["respuestas"]["explicar"]["datos"]
    c, t = reg["cambio"], reg["sin_registrar"]
    contratar = [x["estado"] for x in a["acciones"] if x["accion"].startswith("contratar")]
    out = {"julia": {
        "fecha": c.get("desde") == "2027-05-10", "tamano": -.20 <= c.get("efecto", 0) <= -.12, "sin_registrar": len(t) == 1 and t[0]["desde"] == "2027-06-07" and 250 <= t[0]["sin_registrar"] <= 260,
        "falla_de_registro_segura": any(q["familia"] == "registro" and q["certeza"] == "firme" for q in exp["conclusiones"]), "no_recomienda_contratar": "recomendada" not in contratar}}
    b = corre(sdsc, "caso-01", base / "julia_otra_vez", 8772)
    out["repetible"] = {"misma_huella": a["huella"] == b["huella"]}
    corre(sdsc, "caso-01", base / "apagada", 8773, matar_en="caja_y_barra")
    antes = len((base / "apagada/memoria.jsonl").read_text(encoding="utf-8").splitlines())
    d = corre(sdsc, "caso-01", base / "apagada", 8774)
    hechos = [json.loads(x) for x in (base / "apagada/memoria.jsonl").read_text(encoding="utf-8").splitlines()]
    out["se_apaga"] = {"misma_huella": d["huella"] == a["huella"], "no_repitio_lo_hecho": not any(h["que"] == "orden" and h["pieza"] in ("registros", "explicar") for h in hechos[antes:]), "si_se_apago": antes < len(hechos)}
    e = corre(sin_clima(sdsc, base / "sdsc_sin_clima"), "caso-01", base / "sin_clima", 8775)
    q = e["respuestas"]["registros"]
    out["sin_lluvia"] = {"avisa": any("lluvia" in f["dato"] for f in q["falta"]), "no_la_descuenta": "lluvia" in q["no_descuenta"] and "lluvia" not in q["descuenta"], "no_sale_en_el_inventario": "contexto" not in e["inventario"]}
    f = corre(otro_negocio(sdsc, base / "sdsc_otro"), "caso-nuevo", base / "otro", 8776)
    out["otro_caso"] = {"termina": bool(f["huella"]), "no_inventa_fallas": not f["respuestas"]["registros"]["datos"]["sin_registrar"]}
    for n, r in (("julia", a), ("sin_lluvia", e), ("otro_caso", f)):
        out[n].update(fuentes_claras=fuentes_claras(r), sin_opinar_de_mas=sin_opinar_de_mas(r))
    pasa = all(v for q in out.values() for v in q.values())
    print(json.dumps({"pasa": pasa, "commit": a["respuestas"]["registros"]["version"]["commit"], "huella_julia": a["huella"], **out}, ensure_ascii=False, indent=1))
    sys.exit(not pasa)


if __name__ == "__main__":
    main()
