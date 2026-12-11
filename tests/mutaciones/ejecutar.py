"""PR 5.1 de T0/T1 · ejecutor común de mutaciones (P1–P4).

Uso (desde la raíz del repositorio, con el Python que tiene PySD 3.15.0):

    python tests/mutaciones/ejecutar.py tests/mutaciones/pr5.json --modo frio --salida /tmp/frio.json
    python tests/mutaciones/ejecutar.py tests/mutaciones/pr5.json --modo reutilizacion --salida /tmp/reut.json
    python tests/mutaciones/comparar.py /tmp/frio.json /tmp/reut.json

No modifica el repositorio: cada mutación trabaja sobre una copia completa (con `.git`, porque las
regresiones HX necesitan `0ae4aa6`) en `--trabajo`. Reglas:

- Línea base obligatoria, sin mutación, en la misma modalidad: si falla, no se ejecuta ninguna mutación.
  En la modalidad con reutilización es también la preparación del almacén (`escritura`); las mutaciones
  solo lo leen (`lectura`) y, si su clave no está, construyen en local sin publicar. El almacén empieza
  vacío en cada ejecución, de modo que el tiempo total incluye la preparación de las instantáneas.
- Clasificación (P1): `detectada` (pytest termina con pruebas fallidas, o el script de validación rechaza
  sin traza), `sobrevive`, `equivalente` (con motivo, no se ejecuta), `no_aplicable` (el texto original no
  aparece como exige el manifiesto) o `error_infraestructura` (colección, errores sin fallos, histórico no
  disponible, tiempo agotado). Ni `no_aplicable` ni `error_infraestructura` cuentan como detectadas.
- Sin `-x`: se ejecuta la selección completa y se registran todas las pruebas que fallan con su motivo
  normalizado, para comparar modalidades mutante a mutante.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
RESUMEN = re.compile(r"(\d+) (failed|passed|errors?|skipped|deselected|xfailed|xpassed)")
LINEA_FALLO = re.compile(r"^(FAILED|ERROR|SUBFAILED\S*) (\S+)(?: - (.*))?$")


def normalizar(motivo: str | None) -> str:
    m = motivo or ""
    m = re.sub(r"/tmp/[^\s'\",)\]]*", "<tmp>", m)
    m = re.sub(r"0x[0-9a-fA-F]+", "0x?", m)
    m = re.sub(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?(Z|[+-]\d{2}:?\d{2})?", "<fecha>", m)
    return m.strip()


def _instantaneas():
    spec = importlib.util.spec_from_file_location("instantaneas_pr51", RAIZ / "tests" / "instantaneas.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def copiar_repo(origen: Path, destino: Path) -> float:
    t = time.perf_counter()
    if destino.exists():
        shutil.rmtree(destino)
    shutil.copytree(origen, destino, symlinks=True, ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"))
    return time.perf_counter() - t


def aplicar(manifiesto: dict, mut: dict, raiz: Path) -> tuple[str | None, str | None]:
    """Devuelve (texto mutado, None) o (None, motivo de no aplicable)."""
    p = raiz / mut["archivo"]
    texto = p.read_text(encoding="utf-8")
    for s in mut["sustituciones"]:
        if s["original"] is None:
            texto += s["sustitucion"]
            continue
        n = texto.count(s["original"])
        if n == 0 or (manifiesto["ocurrencias"] == "unica" and n != 1):
            return None, f"el texto original aparece {n} veces (política {manifiesto['ocurrencias']})"
        texto = texto.replace(s["original"], s["sustitucion"], 1)
    return texto, None


def comando(python: str, prueba: dict, completa: bool) -> list:
    if prueba["tipo"] == "script":
        return [python, *prueba["argv"]]
    cmd = [python, "-m", "pytest", "-q", "-rfE", "-p", "no:cacheprovider", prueba["archivo"]]
    if prueba.get("k") and not completa:
        cmd += ["-k", prueba["k"]]
    return cmd


def ejecutar(cmd: list, cwd: Path, entorno: dict, tiempo_max: int) -> tuple[int | None, str, float]:
    t = time.perf_counter()
    proc = subprocess.Popen(cmd, cwd=cwd, env=entorno, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            start_new_session=True)
    try:
        salida, _ = proc.communicate(timeout=tiempo_max)
        return proc.returncode, salida, time.perf_counter() - t
    except subprocess.TimeoutExpired:
        os.killpg(proc.pid, signal.SIGKILL)
        salida, _ = proc.communicate()
        return None, salida, time.perf_counter() - t


def clasificar(prueba: dict, rc: int | None, salida: str) -> tuple[str, str, list]:
    if rc is None:
        return "error_infraestructura", "tiempo agotado", []
    if prueba["tipo"] == "script":
        if rc == 0:
            return "sobrevive", "el script termina sin errores", []
        if "Traceback" in salida:
            return "error_infraestructura", "el script termina con una traza", []
        return "detectada", "el script rechaza", [{"prueba": "script", "motivo": normalizar(salida.strip()[-300:])}]
    ultima = salida.strip().splitlines()[-1] if salida.strip() else ""
    cuentas = {k.rstrip("s"): int(n) for n, k in RESUMEN.findall(ultima)}
    fallos = []
    for linea in salida.splitlines():
        m = LINEA_FALLO.match(linea)
        if m:
            fallos.append({"prueba": f"{m.group(1)} {m.group(2)}", "motivo": normalizar(m.group(3))})
    fallos.sort(key=lambda f: (f["prueba"], f["motivo"]))
    if "HistoricoNoDisponible" in salida:
        return "error_infraestructura", "histórico no disponible", fallos
    if rc == 1 and cuentas.get("failed", 0) > 0:
        return "detectada", ultima, fallos
    if rc == 0:
        return "sobrevive", ultima, fallos
    return "error_infraestructura", f"pytest rc={rc}: {ultima}", fallos


def entorno_base(args, trabajo: Path, modo_almacen: str | None) -> dict:
    e = dict(os.environ)
    for k in list(e):
        if k.startswith("BUFFALO_"):
            del e[k]
    e.update({"COLUMNS": "2000", "PYTHONDONTWRITEBYTECODE": "1",
              "BUFFALO_MEDICION": str(trabajo / "medicion.json"),
              "BUFFALO_INSTANTANEAS_EVENTOS": str(trabajo / "eventos.jsonl")})
    if args.modo == "reutilizacion":
        e["BUFFALO_INSTANTANEAS"] = str(args.almacen)
        e["BUFFALO_INSTANTANEAS_MODO"] = modo_almacen
    return e


def leer_extras(trabajo: Path) -> dict:
    extras = {"eventos_almacen": {}, "medicion": None}
    ev = trabajo / "eventos.jsonl"
    if ev.exists():
        for linea in ev.read_text(encoding="utf-8").splitlines():
            r = json.loads(linea)["resultado"]
            extras["eventos_almacen"][r] = extras["eventos_almacen"].get(r, 0) + 1
    med = trabajo / "medicion.json"
    if med.exists():
        m = json.loads(med.read_text(encoding="utf-8"))
        extras["medicion"] = {"pared_s": m["total_pared_s"], "categorias_s": m["total_categorias_s"]}
    return extras


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("manifiestos", nargs="+", type=Path)
    ap.add_argument("--modo", choices=("frio", "reutilizacion"), required=True)
    ap.add_argument("--trabajadores", type=int, default=3)
    ap.add_argument("--solo", nargs="*", default=[], help="subcadenas de nombres de mutación")
    ap.add_argument("--completa", action="store_true", help="ejecuta todas las pruebas del archivo, no la selección")
    ap.add_argument("--python", default=sys.executable)
    ap.add_argument("--tiempo-max", type=int, default=1800)
    ap.add_argument("--repo", type=Path, default=RAIZ)
    ap.add_argument("--trabajo", type=Path, default=None)
    ap.add_argument("--salida", type=Path, required=True)
    ap.add_argument("--fragmento", default="1/1", help="i/N: solo las mutaciones de índice ≡ i−1 (mód N)")
    ap.add_argument("--almacen", type=Path, default=None, help="almacén de instantáneas (por defecto, en --trabajo)")
    ap.add_argument("--solo-linea-base", action="store_true", help="solo la línea base (prepara el almacén)")
    ap.add_argument("--sin-linea-base", action="store_true",
                    help="omite la línea base: la ejecutó un trabajo de preparación sobre el mismo SHA y almacén")
    args = ap.parse_args(argv)
    args.trabajo = args.trabajo or Path("/tmp/buffalo-mutaciones") / args.modo
    args.almacen = args.almacen or args.trabajo / "almacen"
    if args.sin_linea_base and (args.modo != "reutilizacion" or not args.almacen.exists()):
        ap.error("--sin-linea-base exige --modo reutilizacion y un --almacen ya preparado")
    if args.almacen.resolve().is_relative_to(args.trabajo.resolve()) and args.sin_linea_base:
        ap.error("con --sin-linea-base el almacén no puede estar dentro de --trabajo (se borraría)")
    frag_i, frag_n = (int(x) for x in args.fragmento.split("/"))
    if args.trabajo.exists():
        shutil.rmtree(args.trabajo)
    args.trabajo.mkdir(parents=True)
    inst = _instantaneas()

    manifiestos = []
    for ruta in args.manifiestos:
        man = json.loads(ruta.read_text(encoding="utf-8"))
        manifiestos.append((ruta.name, man))
    t_total = time.perf_counter()

    # ------------------------------------------------ línea base (y preparación del almacén)
    base = args.trabajo / "base"
    seg_copia_base = copiar_repo(args.repo, base)
    huella_base = inst.huella_codigo(base)
    grupos = {}
    for nombre_man, man in manifiestos:
        for mut in man["mutaciones"]:
            if "equivalente" in mut or (args.solo and not any(s in mut["nombre"] for s in args.solo)):
                continue
            p = mut["prueba"]
            clave = (p["tipo"], p.get("archivo") or " ".join(p.get("argv", [])))
            grupos.setdefault(clave, {"prueba": p, "ks": set()})
            grupos[clave]["ks"].add(p.get("k"))
    lineas_base = []

    def correr_base(i_item):
        i, ((tipo, objetivo), g) = i_item
        prueba = dict(g["prueba"])
        if tipo == "pytest":
            ks = sorted(k for k in g["ks"] if k)
            prueba["k"] = None if (None in g["ks"] or args.completa) else " or ".join(f"({k})" for k in ks)
        dir_ev = args.trabajo / f"base-{i}"
        dir_ev.mkdir()
        rc, salida, seg = ejecutar(comando(args.python, prueba, False), base,
                                   entorno_base(args, dir_ev, "escritura"), args.tiempo_max)
        ok = rc == 0
        return {"objetivo": objetivo, "k": prueba.get("k"), "ok": ok, "segundos": round(seg, 1),
                "resumen": (salida.strip().splitlines() or [""])[-1], **leer_extras(dir_ev),
                **({} if ok else {"salida": salida[-4000:]})}

    t_base = time.perf_counter()
    if not args.sin_linea_base:
        with ThreadPoolExecutor(args.trabajadores) as ex:
            lineas_base = list(ex.map(correr_base, enumerate(sorted(grupos.items(), key=lambda x: x[0]))))
    seg_base = time.perf_counter() - t_base
    for lb in lineas_base:
        print(f"línea base {lb['objetivo']}: {lb['resumen']} [{lb['segundos']} s]", flush=True)
    if not all(lb["ok"] for lb in lineas_base):
        for lb in lineas_base:
            if not lb["ok"]:
                print(lb["salida"])
        return 99
    if args.solo_linea_base:
        args.salida.write_text(json.dumps({"formato": "buffalo-lab/linea-base 1", "modo": args.modo,
                                           "pared_linea_base_s": round(seg_base, 1), "lineas_base": lineas_base},
                                          ensure_ascii=False, indent=1), encoding="utf-8")
        return 0

    # ------------------------------------------------ mutaciones
    tareas = []
    for nombre_man, man in manifiestos:
        for mut in man["mutaciones"]:
            if args.solo and not any(s in mut["nombre"] for s in args.solo):
                continue
            tareas.append((nombre_man, man, mut))
    tareas = [t for k, t in enumerate(tareas) if k % frag_n == frag_i - 1]

    def correr_mut(i_tarea):
        i, (nombre_man, man, mut) = i_tarea
        r = {"manifiesto": nombre_man, "nombre": mut["nombre"], "archivo": mut["archivo"], "prueba": mut["prueba"]}
        actual = (args.repo / mut["archivo"]).read_bytes()
        r["archivo_cambiado_desde_referencia"] = hashlib.sha256(actual).hexdigest() != mut["sha256_original"]
        if "equivalente" in mut:
            return {**r, "clasificacion": "equivalente", "motivo": mut["equivalente"], "fallos": [], "segundos": 0.0}
        w = args.trabajo / f"w{i}"
        t = time.perf_counter()
        seg_copia = copiar_repo(args.repo, w)
        texto, motivo = aplicar(man, mut, w)
        if texto is None:
            shutil.rmtree(w)
            return {**r, "clasificacion": "no_aplicable", "motivo": motivo, "fallos": [], "segundos": 0.0}
        (w / mut["archivo"]).write_text(texto, encoding="utf-8")
        r["huella_productora_igual_a_base"] = inst.huella_codigo(w) == huella_base
        rc, salida, seg = ejecutar(comando(args.python, mut["prueba"], args.completa), w,
                                   entorno_base(args, w, "lectura"), args.tiempo_max)
        clase, motivo, fallos = clasificar(mut["prueba"], rc, salida)
        extras = leer_extras(w)
        shutil.rmtree(w)
        return {**r, "clasificacion": clase, "motivo": motivo, "fallos": fallos, **extras,
                "segundos": round(time.perf_counter() - t, 1), "segundos_copia": round(seg_copia, 1),
                "segundos_pruebas": round(seg, 1), "cola_salida": salida[-1500:]}

    t_mut = time.perf_counter()
    resultados = []
    with ThreadPoolExecutor(args.trabajadores) as ex:
        for r in ex.map(correr_mut, enumerate(tareas)):
            resultados.append(r)
            print(f"{r['clasificacion'].upper():22} [{r['segundos']:>6} s] {r['manifiesto']} · {r['nombre']}"
                  + ("" if r["clasificacion"] in ("detectada", "equivalente") else f"\n    {r['motivo']}"), flush=True)
    seg_mut = time.perf_counter() - t_mut
    total = time.perf_counter() - t_total
    cuenta = {}
    for r in resultados:
        cuenta[r["clasificacion"]] = cuenta.get(r["clasificacion"], 0) + 1
    salida = {"formato": "buffalo-lab/resultado-mutaciones 1", "modo": args.modo, "trabajadores": args.trabajadores,
              "python": args.python, "repo_head": subprocess.run(["git", "rev-parse", "HEAD"], cwd=args.repo,
                                                                 capture_output=True, text=True).stdout.strip(),
              "manifiestos": [n for n, _ in manifiestos], "completa": args.completa, "fragmento": args.fragmento,
              "linea_base_omitida": args.sin_linea_base,
              "pared_total_s": round(total, 1), "pared_copia_base_s": round(seg_copia_base, 1),
              "pared_linea_base_s": round(seg_base, 1), "pared_mutaciones_s": round(seg_mut, 1),
              "suma_mutaciones_s": round(sum(r["segundos"] for r in resultados), 1),
              "clasificaciones": cuenta, "lineas_base": lineas_base, "mutaciones": resultados}
    args.salida.write_text(json.dumps(salida, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{args.modo}: {cuenta}; pared total {total:.0f} s (línea base {seg_base:.0f} s, mutaciones {seg_mut:.0f} s) "
          f"con {args.trabajadores} trabajadores")
    return 0 if aceptable(resultados, manifiestos) else 1


def aceptable(resultados: list, manifiestos: list) -> bool:
    """Todas detectadas o equivalentes, salvo las limitaciones documentadas en el manifiesto con su clase."""
    limites = {(n, m["nombre"]): m["limitacion"]["clasificacion"] for n, man in manifiestos
               for m in man["mutaciones"] if "limitacion" in m}
    return all(r["clasificacion"] in ("detectada", "equivalente")
               or limites.get((r["manifiesto"], r["nombre"])) == r["clasificacion"] for r in resultados)


if __name__ == "__main__":
    sys.exit(main())
