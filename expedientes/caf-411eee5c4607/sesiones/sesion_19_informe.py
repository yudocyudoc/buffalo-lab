"""Sesión 19 · Confirmación de P2, afirmación final y informe SPEC-007.

Autorización explícita del investigador (8 de diciembre de 2026, 00:53): «Confirmado P2. Autorizado admitir
sup-capacidad-efectiva-referencia@1, conservando su soporte EVIDENCED, alcance y condicionamientos.» «Autorizado registrar la
afirmación corregida como función LLM y confirmarla como investigador con respaldo respalda. Generar y registrar el informe
final mediante SPEC-007, sin editar manualmente su salida.»
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, LLM, abrir  # noqa: E402
from sesion_03_confirmacion_paso2 import CAMPOS, confirmar, vigente  # noqa: E402
from buffalo_lab import informe  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

PERSONA = {"clase": "persona", "id": "investigador"}
AID = "afirmacion-final-caf-411eee5c4607"


def main():
    reg = abrir(bateria.ejecutar())
    print("Revisión al abrir:", reg.revision)

    # 1. Confirmación de P2 conservando soporte, alcance y condicionamientos.
    antes, _ = vigente(reg, "sup-capacidad-efectiva-referencia")
    sup = confirmar(reg, "sup-capacidad-efectiva-referencia")
    s = reg.elemento(sup)
    for campo in ("soporte", "incertidumbre", "procedencia"):
        assert s["atributos"][campo] == antes["atributos"][campo], campo
    assert s["contenido"] == antes["contenido"]
    print(f"{sup}: {reg.admision(sup)}; soporte {s['atributos']['soporte']['estado']}; alcance {s['contenido']['alcance']}")

    # 2. Afirmación final: función LLM (pendiente) y confirmación del investigador.
    texto = (CASO / "propuestas" / "afirmacion_final_borrador.md").read_text("utf-8").strip()
    refs = sorted(set(informe.REF.findall(texto)))
    faltan = [r for r in refs if reg.elemento(r) is None]
    assert not faltan, faltan
    assert not [f for f in informe.PROHIBIDAS if f in texto.lower()]
    if not reg.historial(AID):
        el = {"id": AID, "tipo": "afirmacion", "motivo": "Afirmación final de la investigación caf-411eee5c4607 (comentario SPEC-007 R04)",
              "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": refs},
                            "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
              "contenido": {"texto": texto, "respaldo": {"estado": "no_revisado"}}}
        r = reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-19-afirmacion", [el])
        print("Afirmación propuesta:", r["resultado"], r["diagnosticos"], [(e["ref"], e["admision"]) for e in r["elementos"]])
    a, aref = vigente(reg, AID)
    if a["contenido"]["respaldo"]["estado"] == "no_revisado":
        c = {k: a[k] for k in CAMPOS}
        c["motivo"] = "Confirmación del investigador: respalda"
        c["contenido"] = dict(a["contenido"], respaldo={"estado": "respalda", "revisor": "investigador",
                                                         "nota": "Aprobada con las precisiones del 8 de diciembre de 2026 (00:53)."})
        r = reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "sesion-19-confirma-afirmacion", [c])
        print("Afirmación confirmada:", r["resultado"], r["diagnosticos"], [(e["ref"], e["admision"]) for e in r["elementos"]])
        a, aref = vigente(reg, AID)
    print(f"{aref}: {reg.admision(aref)}; respaldo {a['contenido']['respaldo']}")

    # 3. Informe: dos generaciones en la misma revisión antes de registrar, registro y comparación con el artefacto.
    n = reg.revision
    t1, _ = informe.generar(reg, n, aref)
    t2, _ = informe.generar(reg, n, aref)
    h1, h2 = (hashlib.sha256(t.encode("utf-8")).hexdigest() for t in (t1, t2))
    print("Generación 1 y 2 en la revisión", n, "idénticas:", t1 == t2, h1)
    pre = [vs for vs in reg.vista().versiones if vs.startswith(informe.PREFIJO)]
    if not pre:
        recibo = informe.registrar(reg, n, aref)
        print("Informe:", {k: v for k, v in recibo.items() if k != "texto"})
    fuente = next(vs[-1] for k, vs in reg.vista().versiones.items() if k.startswith(informe.PREFIJO))
    fref = f"{fuente['id']}@{fuente['version']}"
    art = fuente["contenido"]["artefacto"]
    guardado = (reg.directorio / art["localizador"]).read_bytes()
    print(f"{fref}: {reg.admision(fref)}; artefacto {art['sha256']}")
    print("Artefacto = generación previa:", guardado == t1.encode("utf-8"), "| sha del archivo:", hashlib.sha256(guardado).hexdigest())
    t3, _ = informe.generar(reg, n, aref)
    print("Regeneración posterior en la revisión", n, "idéntica:", t3.encode("utf-8") == guardado)
    print("Verificación SPEC-007:", informe.verificar(guardado.decode("utf-8"), reg.vista(), n))
    (CASO / "informe_final.md").write_bytes(guardado)
    print("Revisión final:", reg.revision)


if __name__ == "__main__":
    main()
