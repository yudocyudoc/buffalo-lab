"""Sesión 18 · Disposición de las hipótesis tras E4 (P1) y propuesta de revisión de la capacidad efectiva (P2).

Autorización explícita del investigador (8 de diciembre de 2026, 00:32): «P1. Registrar como investigador la disposición
activa de MAQ y suspendida de PER. Conservar las evaluaciones empíricas originales y todas las versiones históricas. La
preferencia por MAQ está condicionada al espacio de hipótesis declarado. P2. Proponer una revisión del conocimiento sobre
la capacidad efectiva de referencia, igual a 3 pedidos/minuto, corroborada fuera de la muestra mediante E4. Distinguir esta
capacidad efectiva de su atribución a un recurso específico.» P3 (L5) y P4 se incorporan a la justificación de la decisión.
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import LLM, abrir  # noqa: E402
from sesion_03_confirmacion_paso2 import CAMPOS, vigente  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

PERSONA = {"clase": "persona", "id": "investigador"}
EVALS = ["eval-e4-hip-maqv2@1", "eval-e4-hip-perv2@1"]


def informar(reg, recibo, titulo):
    print(f"{titulo}: {recibo['resultado']}", recibo["diagnosticos"])
    for e in recibo["elementos"]:
        print(f"  {e['ref']}: {e['admision']}", [l["limitacion"] for l in e.get("limitaciones", [])][:4])
    if recibo["resultado"] != "registrado":
        sys.exit("Rechazo; se detiene la sesión")


def main():
    reg = abrir(bateria.ejecutar())
    print("Revisión al abrir:", reg.revision)
    for eid in ("eval-e4-hip-maqv2", "eval-e4-hip-perv2"):
        assert len(reg.historial(eid)) == 1, "las evaluaciones originales deben conservarse sin versiones nuevas"

    # P1 · Disposición registrada por el investigador.
    if vigente(reg, "hip-per")[0]["contenido"]["disposicion"] != "suspendida":
        nuevos = []
        # hip-maq@2 ya es activa y la confirmó el investigador: una versión idéntica se rechaza (SPEC001-SIN-CAMBIO), así
        # que su disposición activa tras E4 queda registrada en la decisión dec-disposicion-e4, no en una versión nueva.
        for eid, disp, motivo in (
                ("hip-per", "suspendida", "Disposición del investigador tras E4: suspendida (predicción contradicha en E4)"),):
            el, _ = vigente(reg, eid)
            n = copy.deepcopy({k: el[k] for k in CAMPOS})
            n["motivo"] = motivo
            n["contenido"]["disposicion"] = disp
            nuevos.append(n)
        informar(reg, reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "sesion-18-disposicion-per", nuevos), "Hipótesis")
    hm, hm_ref = vigente(reg, "hip-maq")
    hp, hp_ref = vigente(reg, "hip-per")
    if not reg.historial("dec-disposicion-e4"):
        dec = {"id": "dec-disposicion-e4", "tipo": "decision", "motivo": "Disposición de las hipótesis tras el contraste de E4",
               "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": EVALS + ["resultado-exp-01@1", "exp-01@3"]},
                             "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
               "contenido": {
                   "clase": "otra",
                   "enunciado": (f"{hm_ref} se mantiene activa (sin versión nueva: su contenido no cambia) y {hp_ref} queda suspendida. La preferencia por MAQ está condicionada "
                                 "al espacio de hipótesis declarado {MAQ, PER} con desigualdades estrictas."),
                   "justificacion": (
                       "Instrucción explícita del investigador del 8 de diciembre de 2026 (00:32), tras revisar los resultados de "
                       "E4 y reproducir de forma independiente el análisis complementario con el balance discreto de las "
                       "observaciones liberadas. Base: Δentregados_total observado 0 con 83 pendientes al final del brazo de "
                       "referencia (criterio (b) de exp-01@3; L4 no se activa); contraste automático R13: hip-maq@2 compatible "
                       "con [0, 0] e hip-per@2 contradicha frente a [50, 89]. Se conservan sin cambios las evaluaciones empíricas "
                       "originales (eval-e4-hip-maqv2@1, eval-e4-hip-perv2@1) y todas las versiones históricas. "
                       "Limitación L5: la colimitación (capacidades de máquina y de personal iguales), excluida del espacio por "
                       "decisión del investigador, y MAQ son observacionalmente equivalentes bajo la intervención PER realizada; la "
                       "atribución positiva a la máquina depende del espacio de hipótesis declarado. E4 muestra que el aumento de "
                       "personal no cambia el servicio; no mide la capacidad de máquina. P4: la holgura y sus representantes "
                       "computacionales (1 y 2) conservan su incertidumbre; E4 no identifica su valor. Suspender no equivale a "
                       "descartar: la observación contradice la predicción condicionada al modelo, a los parámetros y a los "
                       "supuestos."),
                   "alternativas": ["Mantener ambas hipótesis activas como indeterminadas",
                                    "Archivar PER (descartado: la contradicción está condicionada a los supuestos)"],
                   "afecta_refs": [hm_ref, hp_ref]}}
        informar(reg, reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "sesion-18-dec-disposicion", [dec]), "Decisión")

    # P2 · Propuesta de la función LLM (queda pendiente de confirmación).
    if not reg.historial("sup-capacidad-efectiva-referencia"):
        sup = {"id": "sup-capacidad-efectiva-referencia", "tipo": "supuesto",
               "motivo": "Revisión del conocimiento sobre la capacidad efectiva de referencia tras E4",
               "atributos": {
                   "procedencia": {"tipo": "derivado", "derivado_de": ["fuente-e2-flujo@1", "analisis-compatibilidad-e2@2",
                                                                       "fuente-e4-experimento@1", "cifra-e4-referencia@1"]},
                   "incertidumbre": {
                       "forma": "intervalo", "minimo": 3, "maximo": 3,
                       "descripcion": (
                           "Calibrada dentro de la muestra con E2 (jornadas 1 a 5; analisis-compatibilidad-e2@2) y corroborada "
                           "fuera de la muestra con el brazo de referencia de E4 (jornada 6, perfil de llegadas distinto de los de "
                           "E1). Balance discreto sobre las observaciones liberadas: en 56 de los 60 minutos había más de 3 pedidos "
                           "disponibles (pendientes del minuto anterior más aceptados) y se entregaron exactamente 3, de modo que "
                           "la capacidad efectiva no supera 3; en ningún minuto se entregaron menos de 3, de modo que no es menor. "
                           "Condicionada a la semántica del servicio (entregados = mínimo entre capacidad y disponibles), a "
                           "capacidades enteras y a pasos de un minuto. Las simulaciones de sesion_17b se hicieron fuera del "
                           "procedimiento formal y no son la base de esta cifra.")},
                   "soporte": {"estado": "EVIDENCED"}},
               "contenido": {
                   "enunciado": (
                       "La capacidad efectiva de servicio sin intervención es 3 pedidos/minuto en las jornadas 1 a 6. Es una "
                       "propiedad del servicio observado, no la atribuye a un recurso: que sea la capacidad de máquina depende "
                       "de hip-maq y del espacio de hipótesis declarado (L5). La capacidad de personal igual a 3 "
                       "(sup-per-capacidad-personal@6) sigue siendo un supuesto condicionado a hip-per, hoy suspendida, y no es "
                       "conocimiento empírico confirmado de PER."),
                   "valor": 3, "unidad": "pedidos/minuto",
                   "alcance": "brazo de referencia (sin intervención), jornadas 1 a 6 del mundo sintético caf-411eee5c4607"}}
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-18-p2", [sup]), "Propuesta P2")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
