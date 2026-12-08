"""Sesión 2b · Paso 2: supuestos y modelos propuestos por la función LLM (sin confirmación del investigador).

Uso: python expedientes/caf-411eee5c4607/sesiones/sesion_02b_paso2.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, LLM, abrir  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402
from buffalo_lab.ejecutor import Almacen  # noqa: E402


def informar(reg, recibo, etiqueta):
    print(f"{etiqueta}: {recibo['resultado']}")
    for d in recibo["diagnosticos"]:
        print("  diagnóstico:", d)
    for e in recibo["elementos"]:
        print(f"  {e['ref']}: {e['admision']}", [l["limitacion"] + " " + str(l["origen"]) for l in e.get("limitaciones", [])])
        for ver in reg.elemento(e["ref"])["admision"].get("verificaciones", []):
            print(f"     · {ver['verificador']}: {ver['resultado']} — {ver.get('detalle', '')}")


def main():
    certificado = bateria.ejecutar()
    print("Batería:", certificado["resultado"])
    reg = abrir(certificado)
    propuesta = json.loads((CASO / "propuestas" / "paso2.json").read_text(encoding="utf-8"))
    if not reg.historial("sup-maq-capacidad-maquina"):
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-02b-supuestos", propuesta["elementos"]),
                 "Fenómeno y supuestos")
    almacen = Almacen(reg.directorio)
    for m in propuesta["modelos"]:
        if reg.historial(m["id"]):
            continue
        sha = almacen.guardar((CASO / m["archivo"]).read_bytes())
        el = {k: v for k, v in m.items() if k != "archivo"}
        el["contenido"] = dict(el["contenido"], artefacto={"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "vensim"})
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, f"sesion-02b-{m['id']}", [el]), f"Modelo {m['id']}")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
