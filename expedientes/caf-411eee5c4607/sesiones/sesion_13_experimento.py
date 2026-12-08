"""Sesión 13 · Experimento exp-01 y predicciones, formulados por la función LLM.

Autorización explícita del investigador (7 de diciembre de 2026, 23:37): «Aceptada la recomendación de intervención
PER con la métrica entregados_total. Autorizado formular y registrar como función LLM el experimento exp-01 y sus
predicciones correspondientes, utilizando exclusivamente las envolventes registradas de plan-e2@1.» No se confirma
nada, no se genera solicitud.json y no se solicita E4.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import LLM, abrir  # noqa: E402
from sesion_02b_paso2 import informar  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

ENV = {"hip-maq@2": ("env-plan-e2-hip-maq-per-entregados_total@1", 0, 0),
       "hip-per@2": ("env-plan-e2-hip-per-per-entregados_total@1", 50, 89)}
COMUN = ("Condiciones que se conservan: (1) la capacidad limitante 3 es una calibración dentro de la muestra con E2, condicionada "
         "al modelo y a las capacidades enteras; (2) las envolventes dependen de los perfiles de llegadas de E1 y una jornada 6 con "
         "otro perfil puede quedar fuera aun con el mecanismo correcto; (3) limitación L3: la envolvente PER [50, 89] es la unión "
         "de los subintervalos [50, 51] (holgura 1) y [76, 89] (holgura 2), y el hueco 52–75 no lo produce ninguna combinación "
         "explorada; (4) Δentregados_total = −Δpendientes_final en todas las corridas, así que pendientes_final no aporta "
         "información adicional; (5) limitación L4: una jornada sin demanda suficiente para formar cola daría Δ = 0 incluso "
         "bajo PER.")
INTERPRETACION = (
    "Criterios de interpretación definidos antes de observar E4 (el contraste automático de SPEC-005 R13 se aplica igual; estos "
    "criterios guían la decisión del investigador): (a) si el brazo de referencia de E4 no forma cola (pendientes_fin = 0 en los "
    "60 minutos), un Δ = 0 no discrimina y se registra como indeterminado (L4), aunque el contraste automático declare "
    "discriminación; (b) Δ = 0 con cola en el brazo de referencia: compatible con MAQ y contradice la predicción PER, "
    "condicionado a los supuestos; (c) Δ en [50, 51] o en [76, 89]: compatible con PER y contradice la predicción MAQ; el "
    "subintervalo sugiere la clase de holgura, sin estimarla; (d) Δ en 52–75: el contraste automático dirá PER compatible, pero "
    "ninguna combinación explorada lo produce (L3); se registra como compatible con reserva y obliga a revisar holgura o perfiles; "
    "(e) Δ negativo, entre 1 y 49 o mayor que 89: ambas predicciones fallan; se revisan supuestos y modelos, no se elige la "
    "hipótesis menos mala. Comprobación complementaria fuera de la muestra: si el brazo de referencia de E4 no se reproduce con "
    "capacidad 3, la calibración queda en duda, sea cual sea el resultado del contraste.")


def main():
    reg = abrir(bateria.ejecutar())
    for hip, (cifra, lo, hi) in ENV.items():
        c = reg.elemento(cifra)
        inc = c["atributos"]["incertidumbre"]
        assert c["autor"] == {"clase": "motor", "id": "analisis"} and (inc["minimo"], inc["maximo"]) == (lo, hi), (cifra, inc)
        assert c["contenido"]["escenario"] == "PER-menos-REF" and c["contenido"]["variable"]["variable_id"] == "v_delta_entregados_total"
        print(f"Envolvente verificada: {cifra} = [{inc['minimo']:g}, {inc['maximo']:g}] ({c['contenido']['variable']['modelo_ref']})")
    if not reg.historial("exp-01"):
        criterios = {
            "capacidad_discriminante": {"nivel": "alto", "nota": (
                "En la tabla de plan-e2@1, PER separa las hipótesis en entregados_total: MAQ [0, 0] y PER [50, 89], brecha de 50 "
                "pedidos; MAQ separa igual por simetría y AMB y REF no separan. " + COMUN)},
            "costo": {"nivel": "bajo", "nota": "1 punto según el menú del contrato; es la intervención discriminante más barata (MAQ cuesta 3; AMB, 4, y no discrimina)."},
            "riesgo_personas": {"nivel": "bajo", "nota": "Mundo sintético, sin personas: no hay riesgo para personas."},
            "reversibilidad": {"nivel": "bajo", "nota": ("El presupuesto admite una sola solicitud válida; aprobarla consume el experimento y no "
                                                        "se puede deshacer (SPEC-005 R10).")},
            "tiempo": {"nivel": "bajo", "nota": "Una jornada de 60 minutos (jornada 6), entregada por el custodio."},
            "consecuencias_error": {"nivel": "medio", "nota": (
                "Una interpretación incorrecta llevaría a suspender una hipótesis que podría ser la verdadera dentro del mundo "
                "sintético, sin presupuesto para repetir el experimento. Los riesgos principales son L4 (demanda insuficiente "
                "que produzca Δ = 0 bajo PER), L3 (un Δ en el hueco 52–75) y un perfil de la jornada 6 distinto de los de E1. "
                + INTERPRETACION)},
        }
        exp = {"id": "exp-01", "tipo": "experimento", "motivo": "Experimento recomendado y aceptado por el investigador: PER con entregados_total",
               "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": sorted(["plan-e2@1"] + [v[0] for v in ENV.values()])},
                             "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
               "contenido": {"ambito": "campo", "intervencion": "PER", "hipotesis_refs": ["hip-maq@2", "hip-per@2"], "criterios": criterios,
                             "revision_etica": {"nivel": "no_requerida", "estado": "no_aplica", "nota": "mundo sintético, sin personas"}}}
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-13-experimento", [exp]), "Experimento")
    exp_ref = f"exp-01@{reg.historial('exp-01')[-1]['version']}"
    if not reg.historial("pred-hip-maq"):
        preds = []
        for hip, (cifra, lo, hi) in ENV.items():
            pid = "pred-" + hip.split("@")[0]
            detalle = (" Subintervalos por holgura: [50, 51] (holgura 1) y [76, 89] (holgura 2); el hueco 52–75 no lo produce ninguna "
                       "combinación explorada (L3)." if hip == "hip-per@2" else
                       " Bajo esta hipótesis, aumentar la capacidad de personal no cambia el servicio, sea cual sea la holgura o el perfil.")
            preds.append({"id": pid, "tipo": "prediccion", "motivo": "Predicción de intervalo para exp-01 desde la envolvente de plan-e2@1",
                          "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [cifra, exp_ref]},
                                        "incertidumbre": {"forma": "intervalo", "minimo": lo, "maximo": hi,
                                                          "descripcion": "Envolvente condicionada a los escenarios de plan-e2@1; no es un intervalo de confianza."},
                                        "soporte": {"estado": "SIMULATED"}},
                          "contenido": {"experimento_ref": exp_ref, "hipotesis_ref": hip, "cifra_ref": cifra, "sellada": False,
                                        "enunciado": (f"Bajo {hip}, con la intervención PER durante la jornada 6, Δentregados_total "
                                                      f"(intervención menos referencia) estará en [{lo}, {hi}] pedidos." + detalle + " " + COMUN)}})
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-13-predicciones", preds), "Predicciones")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
