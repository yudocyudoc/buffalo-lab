"""Sesión 14 · Corrección de L4 en exp-01, confirmación y predicciones que citan el experimento confirmado.

Autorización explícita del investigador (7 de diciembre de 2026, 23:45): corregir L4 con una versión nueva propuesta por
la función LLM; «Autorizado confirmar la versión corregida de exp-01 y registrar las versiones de las dos predicciones
que citen el experimento confirmado, conservando exactamente sus intervalos y cifras de origen.»
"""
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from sesion_01_paso1 import LLM, abrir  # noqa: E402
from sesion_02b_paso2 import informar  # noqa: E402
from sesion_03_confirmacion_paso2 import confirmar  # noqa: E402
from buffalo_lab.conformidad import bateria  # noqa: E402

COMUN = ("Condiciones que se conservan: (1) la capacidad limitante 3 es una calibración dentro de la muestra con E2, condicionada "
         "al modelo y a las capacidades enteras; (2) las envolventes dependen de los perfiles de llegadas de E1 y una jornada 6 con "
         "otro perfil puede quedar fuera aun con el mecanismo correcto; (3) limitación L3: [50, 89] es la envolvente intervalar de "
         "los subintervalos [50, 51] (holgura 1) y [76, 89] (holgura 2), no su unión; el tramo 52–75 queda dentro de la envolvente "
         "pero no lo produce ninguna combinación explorada; (4) Δentregados_total = −Δpendientes_final en todas las corridas, así "
         "que pendientes_final no aporta información adicional; (5) limitación L4: por conservación de pedidos, Δentregados_total "
         "= pendientes_final_ref − pendientes_final_int; si el brazo de referencia termina la jornada sin pendientes, ambos brazos "
         "entregan todos los pedidos aceptados y Δ = 0 incluso bajo PER, aunque la intervención haya reducido la cola durante la "
         "jornada. Formar cola durante la jornada no basta para que la métrica discrimine.")
INTERPRETACION = (
    "Criterios de interpretación definidos antes de observar E4 (el contraste automático de SPEC-005 R13 se aplica igual; estos "
    "criterios guían la decisión del investigador): (a) Δ = 0 sin pendientes al final del brazo de referencia (pendientes_fin del "
    "minuto 59 igual a 0): resultado no discriminante para entregados_total, sea cual sea el máximo de pendientes, aunque el "
    "contraste automático declare discriminación (L4); (b) Δ = 0 con pendientes finales en el brazo de referencia: evidencia "
    "favorable a MAQ, condicionada a la reproducción del brazo de referencia y a los supuestos; (c) Δ en [50, 51] o en [76, 89]: "
    "compatible con PER y contradice la predicción MAQ; el subintervalo sugiere la clase de holgura, sin estimarla; (d) Δ en 52–75: "
    "el contraste automático dirá PER compatible, pero ninguna combinación explorada lo produce (L3); se registra como compatible "
    "con reserva y obliga a revisar holgura o perfiles; (e) Δ negativo, entre 1 y 49 o mayor que 89: ambas predicciones fallan; se "
    "revisan supuestos y modelos, no se elige la hipótesis menos mala. Comprobación complementaria fuera de la muestra: si el brazo "
    "de referencia de E4 no se reproduce con capacidad 3, la calibración queda en duda, sea cual sea el resultado del contraste.")


def main():
    reg = abrir(bateria.ejecutar())
    exp = reg.historial("exp-01")[-1]
    if exp["version"] == 1:
        n = copy.deepcopy({k: exp[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")})
        n["motivo"] = "Corrige L4 (conservación de pedidos) y precisa la envolvente intervalar de L3, a pedido del investigador"
        cr = n["contenido"]["criterios"]
        cr["capacidad_discriminante"]["nota"] = (
            "En la tabla de plan-e2@1, PER separa las hipótesis en entregados_total: MAQ [0, 0] y PER [50, 89], brecha de 50 pedidos; "
            "MAQ separa igual por simetría y AMB y REF no separan. " + COMUN)
        cr["consecuencias_error"]["nota"] = (
            "Una interpretación incorrecta llevaría a suspender una hipótesis que podría ser la verdadera dentro del mundo sintético, sin "
            "presupuesto para repetir el experimento. Los riesgos principales son L4 (referencia sin pendientes al final, con Δ = 0 "
            "bajo cualquier hipótesis), L3 (un Δ en el tramo 52–75) y un perfil de la jornada 6 distinto de los de E1. " + INTERPRETACION)
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, "sesion-14-exp-v2", [n]), "Experimento corregido")
    exp_ref = confirmar(reg, "exp-01")
    for pid in ("pred-hip-maq", "pred-hip-per"):
        p = reg.historial(pid)[-1]
        if p["contenido"]["experimento_ref"] == exp_ref:
            continue
        n = copy.deepcopy({k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")})
        n["motivo"] = "Cita el experimento confirmado; intervalos y cifra de origen sin cambios"
        n["contenido"]["experimento_ref"] = exp_ref
        n["atributos"]["procedencia"]["derivado_de"] = [n["contenido"]["cifra_ref"], exp_ref]
        n["contenido"]["enunciado"] = n["contenido"]["enunciado"].split(" Condiciones que se conservan:")[0].replace(
            "Subintervalos por holgura: [50, 51] (holgura 1) y [76, 89] (holgura 2); el hueco 52–75 no lo produce ninguna combinación explorada (L3).",
            "[50, 89] es la envolvente intervalar de los subintervalos [50, 51] (holgura 1) y [76, 89] (holgura 2), no su unión; el tramo 52–75 no lo produce ninguna combinación explorada (L3).") + " " + COMUN
        informar(reg, reg.proponer(LLM, reg.cabecera["id"], reg.revision, f"sesion-14-{pid}", [n]), f"Predicción {pid}")
    print("Revisión:", reg.revision)


if __name__ == "__main__":
    main()
