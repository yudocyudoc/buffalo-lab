"""Sesión 16 · Confirmación de la solicitud y decisión irreversible de intervención.

Autorización explícita del investigador (8 de diciembre de 2026, 00:04): «Aprobada la solicitud experimental
fuente-solicitud-1@1 […] Autorizo explícitamente: 1. Confirmar como investigador fuente-solicitud-1@1, conservando el
artefacto y su hash. 2. Registrar la decisión irreversible de clase intervencion sobre la solicitud confirmada,
consumiendo el único presupuesto experimental disponible. 3. Preparar la entrega formal al custodio.»
"""
import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import CASO, abrir  # noqa: E402
from sesion_03_confirmacion_paso2 import confirmar  # noqa: E402
from buffalo_lab import mundo  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

PERSONA = {"clase": "persona", "id": "investigador"}
SHA = "555feea882e72c5710f8dec47c7591454f6b3fb46acddcd4110c8091d6d7e28b"


def main():
    reg = abrir(bateria.ejecutar())
    assert hashlib.sha256((CASO / "solicitud" / "solicitud.json").read_bytes()).hexdigest() == SHA
    print("Presupuesto antes:", "intacto" if mundo.solicitud_entregada(reg) is None else "consumido")
    sol = confirmar(reg, "fuente-solicitud-1")
    f = reg.elemento(sol)
    assert f["contenido"]["artefacto"]["sha256"] == SHA, "el artefacto cambió"
    print(f"{sol}: {reg.admision(sol)}; artefacto {f['contenido']['artefacto']['sha256']}")
    if mundo.solicitud_entregada(reg) is None:
        decision = {"id": "dec-intervencion-exp-01", "tipo": "decision", "motivo": "Aprobación irreversible de la solicitud experimental",
                    "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [sol]},
                                  "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                    "contenido": {"clase": "intervencion",
                                  "enunciado": (f"Se aprueba y entrega al custodio la solicitud {sol} (solicitud.json, SHA-256 {SHA}): "
                                                "exp-01, intervención PER, métrica entregados_total; predicciones MAQ [0, 0] y PER [50, 89]."),
                                  "justificacion": (
                                      "Instrucción explícita del investigador del 8 de diciembre de 2026 (00:04): «Aprobada la solicitud "
                                      "experimental fuente-solicitud-1@1», con verificación independiente de sus 258 bytes, su serialización "
                                      "canónica y su SHA-256. Fundamentos: tabla de discriminabilidad de plan-e2@1 (PER separa las hipótesis "
                                      "con brecha de 50 en entregados_total, al menor costo discriminante) y criterios de interpretación (a) a "
                                      "(e) de exp-01@3, definidos antes de E4. El investigador acepta las limitaciones L1 a L4, los supuestos de "
                                      "modelado y el riesgo de un resultado indeterminado. No se autoriza ninguna modificación posterior de la "
                                      "intervención, la métrica, los intervalos ni los criterios de interpretación. Los intervalos están "
                                      "separados; no hay discriminación no prevista."),
                                  "afecta_refs": ["exp-01@3", "pred-hip-maq@2", "pred-hip-per@2"]}}
        recibo = reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "sesion-16-intervencion", [decision])
        print("Decisión de intervención:", recibo["resultado"], recibo["diagnosticos"])
        for e in recibo["elementos"]:
            print(f"  {e['ref']}: {e['admision']}", e.get("condicion"), [l["limitacion"] for l in e.get("limitaciones", [])][:3], "…")
    entregada = mundo.solicitud_entregada(reg)
    print("Presupuesto después:", "consumido por " + entregada[0]["id"] + "@" + str(entregada[0]["version"]) if entregada else "intacto",
          "| sha:", entregada[0]["contenido"]["artefacto"]["sha256"] if entregada else None)
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
