"""Lector y validador P0 para la interfaz OpenModelica -> contrato matemático (Buffalo_03 v0.3 §3 y §6).

Valida en streaming (sin cargar trayectorias completas en RAM):
  - Esquema, claves únicas y tripletas completas (A0, A1, A1+pan) en `escenarios.csv`.
  - Unidades consistentes, valores finitos, separación de variables `no_disponible`,
    no negatividad de stocks físicos y balance físico por insumo en `trayectorias.csv`.
  - Identidad exacta del control nulo (`diseno == "control_nulo"`): A1 == A0 y A1+pan == A0.
  - Esquema de `economia.json` sin imputación implícita de ceros ni uso de `costo_turno`.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path

INSUMOS = ("pan", "cafe", "leche", "avena")
ACCIONES_TRIPLETA = ("A0", "A1", "A1+pan")

COLUMNAS_ESCENARIOS = (
    "realization_id",
    "action_id",
    "model_id",
    "model_version",
    "state0_id",
    "external_profile_id",
    "horizonte_dias",
    "calendario",
    "zona_horaria",
    "parametros",
    "procedencia",
    "admisibilidad",
    "diseno",
)

COLUMNAS_TRAYECTORIAS = (
    "realization_id",
    "action_id",
    "t",
    "unidad_t",
    "zona_horaria",
    "fecha_hora_fin",
    "franja",
    "duracion_intervalo_h",
    "variable_id",
    "value",
    "unit",
    "tipo",
    "disponibilidad",
    "restriccion",
)

CLAVES_ECONOMIA_REQUERIDAS = (
    "moneda",
    "convencion_devengo",
    "precios",
    "costo_unitario",
    "B",
    "costos_variables_otros",
    "costo_implementacion",
    "costo_reversion",
    "L_max",
    "epsilon",
)


class ErrorValidacionP0(ValueError):
    """Error estructural, de unidades, de balance físico o de control nulo en los insumos P0."""


def cargar_escenarios(ruta: Path) -> dict:
    """Carga y valida `escenarios.csv`, exigiendo tripletas completas y consistentes."""
    ruta = Path(ruta)
    with ruta.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        faltantes = [c for c in COLUMNAS_ESCENARIOS if c not in (reader.fieldnames or ())]
        if faltantes:
            raise ErrorValidacionP0(f"Columnas faltantes en escenarios.csv: {faltantes}")
        filas = list(reader)

    if not filas:
        raise ErrorValidacionP0("escenarios.csv está vacío.")

    por_clave: dict[tuple[str, str], dict] = {}
    por_realizacion: dict[str, dict[str, dict]] = {}
    huellas_no_base: dict[tuple[str, str, str, str, str], str] = {}

    for row in filas:
        rid = row["realization_id"].strip()
        act = row["action_id"].strip()
        if not rid or not act:
            raise ErrorValidacionP0(f"Clave vacía en escenarios.csv: {(rid, act)}")
        if (rid, act) in por_clave:
            raise ErrorValidacionP0(f"Clave duplicada (realization_id, action_id): {(rid, act)}")
        try:
            horizonte = float(row["horizonte_dias"])
        except ValueError as exc:
            raise ErrorValidacionP0(f"horizonte_dias inválido en {(rid, act)}: {row['horizonte_dias']}") from exc
        if not math.isfinite(horizonte) or horizonte <= 0:
            raise ErrorValidacionP0(f"horizonte_dias debe ser positivo y finito en {(rid, act)}: {horizonte}")
        try:
            params = json.loads(row["parametros"])
        except json.JSONDecodeError as exc:
            raise ErrorValidacionP0(f"parametros JSON inválido en {(rid, act)}") from exc

        registro = {
            **row,
            "realization_id": rid,
            "action_id": act,
            "horizonte_dias": horizonte,
            "parametros_dict": params,
            "parametros_canon": json.dumps(params, sort_keys=True),
        }
        por_clave[(rid, act)] = registro
        por_realizacion.setdefault(rid, {})[act] = registro

        # Rechazar parametrizaciones duplicadas entre realizaciones activas (A0 repetidos son comparadores)
        if act != "A0" and row["diseno"].strip() != "control_nulo":
            huella = (
                act,
                row["model_version"].strip(),
                row["state0_id"].strip(),
                row["external_profile_id"].strip(),
                registro["parametros_canon"],
            )
            if huella in huellas_no_base:
                raise ErrorValidacionP0(
                    f"Parametrización duplicada para {act}: {rid} repite exactamente a {huellas_no_base[huella]}"
                )
            huellas_no_base[huella] = rid

    # Validar tripletas completas y consistencia de estado/exógenas/horizonte dentro de cada realización
    campos_fijos = (
        "model_id",
        "model_version",
        "state0_id",
        "external_profile_id",
        "horizonte_dias",
        "calendario",
        "zona_horaria",
    )
    for rid, acciones_map in por_realizacion.items():
        faltan_act = [a for a in ACCIONES_TRIPLETA if a not in acciones_map]
        if faltan_act:
            raise ErrorValidacionP0(f"Tripleta incompleta en realización '{rid}': faltan {faltan_act}")
        ref = acciones_map["A0"]
        for act in ACCIONES_TRIPLETA[1:]:
            cur = acciones_map[act]
            for campo in campos_fijos:
                if cur[campo] != ref[campo]:
                    raise ErrorValidacionP0(
                        f"Inconsistencia de '{campo}' en realización '{rid}' entre A0 ({ref[campo]}) y {act} ({cur[campo]})"
                    )

    return {
        "filas": list(por_clave.values()),
        "por_clave": por_clave,
        "por_realizacion": por_realizacion,
        "realizaciones": list(por_realizacion.keys()),
    }


def cargar_economia(ruta: Path) -> dict:
    """Carga y valida el esquema base de `economia.json` (sin aceptar `costo_turno`)."""
    ruta = Path(ruta)
    data = json.loads(ruta.read_text(encoding="utf-8"))
    if "costo_turno" in data:
        raise ErrorValidacionP0("economia.json no debe usar `costo_turno` (específico de contratación).")
    faltantes = [k for k in CLAVES_ECONOMIA_REQUERIDAS if k not in data]
    if faltantes:
        raise ErrorValidacionP0(f"Claves faltantes en economia.json: {faltantes}")
    if data["convencion_devengo"] not in ("recepcion", "pedido"):
        raise ErrorValidacionP0(
            f"convencion_devengo inválida: {data['convencion_devengo']!r} (esperado 'recepcion' o 'pedido')."
        )
    return data


def _t_clave(t_val: float) -> int:
    """Discretiza `t` en pasos de 1/48 de día (o milésimas si no es múltiplo) para comparaciones exactas."""
    return int(round(t_val * 48.0 * 1000.0))


def validar_y_resumir_trayectorias(
    ruta_csv: Path,
    escenarios: dict,
    *,
    tol_stock: float = 1e-6,
    tol_balance: float = 1e-5,
    tol_nulo: float = 1e-6,
    exigir_serie_completa: bool = False,
) -> dict:
    """Valida `trayectorias.csv` en streaming y devuelve los resúmenes exactos en `t=0` y `t=H`.

    Comprueba:
      1. Esquema, claves sin duplicados y correspondencia con `escenarios.csv`.
      2. Consistencia de unidades por `variable_id`.
      3. Separación explícita de `disponibilidad == "no_disponible"` (sin imputar cero).
      4. Valores finitos en variables simuladas; stocks físicos `>= -tol_stock` en todos los pasos.
      5. `abs(errorBalance_*) <= tol_balance` en todos los pasos y reconciliación independiente
         `stock_0 + compras_T - consumo_T - merma_T == stock_T` por insumo.
      6. Identidad de paquetes y cotas físicas (`paquetes <= min(ventaCafe, ventaPan)`).
      7. Identidad exacta del control nulo (`A1 == A0` y `A1+pan == A0` en todas las variables).
    """
    ruta_csv = Path(ruta_csv)
    por_clave = escenarios["por_clave"]
    por_realizacion = escenarios["por_realizacion"]

    unidades_var: dict[str, str] = {}
    no_disponibles: set[str] = set()
    pasos_vistos: dict[tuple[str, str], set[int]] = {k: set() for k in por_clave}
    estado_t0: dict[tuple[str, str], dict[str, float]] = {k: {} for k in por_clave}
    estado_tT: dict[tuple[str, str], dict[str, float]] = {k: {} for k in por_clave}

    # Control de duplicados por bloque (clave, t) en streaming sin almacenar 1.4M claves en RAM
    bloque_actual: tuple[str, str, int] | None = None
    vars_en_bloque: set[str] = set()
    bloques_cerrados: set[tuple[str, str, int]] = set()

    # Para el control nulo, verificamos TODOS los pasos (si la serie es completa) o los presentes
    nulos_rids = {
        rid for rid, m in por_realizacion.items() if m["A0"]["diseno"].strip() == "control_nulo"
    }
    nulo_trazas: dict[tuple[str, str, int], dict[str, float]] = {}

    total_filas = 0
    min_stock_global = float("inf")
    max_error_balance_reportado = 0.0

    with ruta_csv.open(encoding="utf-8", newline="") as fh:
        reader = csv.DictReader(fh)
        faltantes = [c for c in COLUMNAS_TRAYECTORIAS if c not in (reader.fieldnames or ())]
        if faltantes:
            raise ErrorValidacionP0(f"Columnas faltantes en trayectorias.csv: {faltantes}")

        for row in reader:
            total_filas += 1
            rid = row["realization_id"].strip()
            act = row["action_id"].strip()
            clave = (rid, act)
            if clave not in por_clave:
                raise ErrorValidacionP0(f"Trayectoria para clave no declarada en escenarios.csv: {clave}")

            try:
                t_val = float(row["t"])
            except ValueError as exc:
                raise ErrorValidacionP0(f"Valor t inválido en {clave}: {row['t']!r}") from exc
            if not math.isfinite(t_val) or t_val < -1e-9:
                raise ErrorValidacionP0(f"Valor t fuera de rango en {clave}: {t_val}")

            tk = _t_clave(t_val)
            var_id = row["variable_id"].strip()
            unit = row["unit"].strip()
            disp = row["disponibilidad"].strip()
            raw_val = row["value"].strip()

            # Detección de duplicados por (realization_id, action_id, t, variable_id)
            bloque = (rid, act, tk)
            if bloque != bloque_actual:
                if bloque in bloques_cerrados:
                    raise ErrorValidacionP0(f"Bloque temporal fuera de orden o duplicado: {bloque}")
                if bloque_actual is not None:
                    bloques_cerrados.add(bloque_actual)
                bloque_actual = bloque
                vars_en_bloque = set()
            if var_id in vars_en_bloque:
                raise ErrorValidacionP0(f"Clave duplicada (realization_id, action_id, t, variable_id): {(rid, act, t_val, var_id)}")
            vars_en_bloque.add(var_id)
            pasos_vistos[clave].add(tk)

            # Consistencia de unidades
            if var_id in unidades_var:
                if unidades_var[var_id] != unit:
                    raise ErrorValidacionP0(
                        f"Unidad incompatible para '{var_id}': {unidades_var[var_id]!r} vs {unit!r} en {clave} t={t_val}"
                    )
            else:
                unidades_var[var_id] = unit

            # Manejo explícito de variables no disponibles (sin imputar cero)
            if disp == "no_disponible":
                if raw_val != "":
                    raise ErrorValidacionP0(
                        f"Variable marcada no_disponible '{var_id}' no debe traer valor numérico ({raw_val!r})"
                    )
                no_disponibles.add(var_id)
                continue

            if raw_val == "":
                raise ErrorValidacionP0(f"Valor vacío en variable simulada '{var_id}' en {clave} t={t_val}")
            try:
                val = float(raw_val)
            except ValueError as exc:
                raise ErrorValidacionP0(f"Valor no numérico para '{var_id}' en {clave} t={t_val}: {raw_val!r}") from exc
            if not math.isfinite(val):
                raise ErrorValidacionP0(f"Valor no finito para '{var_id}' en {clave} t={t_val}: {val}")

            # Invariantes físicos en cada paso
            if var_id.startswith("stock_"):
                min_stock_global = min(min_stock_global, val)
                if val < -tol_stock:
                    raise ErrorValidacionP0(f"Stock físico negativo en {clave} t={t_val}: {var_id}={val}")
            elif var_id.startswith("errorBalance_"):
                max_error_balance_reportado = max(max_error_balance_reportado, abs(val))
                if abs(val) > tol_balance:
                    raise ErrorValidacionP0(f"Error de balance reportado excede tolerancia en {clave} t={t_val}: {var_id}={val}")

            horizonte = por_clave[clave]["horizonte_dias"]
            if tk == 0:
                estado_t0[clave][var_id] = val
            elif tk == _t_clave(horizonte):
                estado_tT[clave][var_id] = val

            if rid in nulos_rids:
                nulo_trazas.setdefault((rid, act, tk), {})[var_id] = val

    # Validaciones de fronteras, serie completa, balance independiente y control nulo
    max_error_balance_recalculado = 0.0
    for clave, meta in por_clave.items():
        h_dias = meta["horizonte_dias"]
        if not estado_t0[clave]:
            raise ErrorValidacionP0(f"Falta frontera t=0 para {clave}")
        if not estado_tT[clave]:
            raise ErrorValidacionP0(f"Falta frontera t={h_dias} para {clave}")
        if exigir_serie_completa:
            esperados = int(round(h_dias * 48)) + 1
            if len(pasos_vistos[clave]) != esperados:
                raise ErrorValidacionP0(
                    f"Serie temporal incompleta en {clave}: {len(pasos_vistos[clave])} pasos vs {esperados} esperados"
                )

        s0 = estado_t0[clave]
        sT = estado_tT[clave]
        # Reconciliación independiente del balance físico por insumo: I_0 + compras - consumo - merma == I_T
        for ins in INSUMOS:
            req = (f"stock_{ins}", f"compras_{ins}", f"consumo_{ins}", f"merma_{ins}")
            if all(k in sT for k in req) and f"stock_{ins}" in s0:
                bal = (s0[f"stock_{ins}"] + sT[f"compras_{ins}"] - sT[f"consumo_{ins}"] - sT[f"merma_{ins}"]) - sT[f"stock_{ins}"]
                max_error_balance_recalculado = max(max_error_balance_recalculado, abs(bal))
                if abs(bal) > tol_balance:
                    raise ErrorValidacionP0(
                        f"Balance físico inconsistente para '{ins}' en {clave}: residual={bal}"
                    )

        # Invariante de paquetes si están exportados
        if all(k in sT for k in ("paquetes", "paquetesMigrados", "paquetesAgregados", "paquetesNuevos")):
            suma_p = sT["paquetesMigrados"] + sT["paquetesAgregados"] + sT["paquetesNuevos"]
            if abs(sT["paquetes"] - suma_p) > tol_balance:
                raise ErrorValidacionP0(
                    f"Descomposición de paquetes inconsistente en {clave}: {sT['paquetes']} vs {suma_p}"
                )
        if all(k in sT for k in ("paquetes", "ventaCafe", "ventaPan")):
            if sT["paquetes"] > min(sT["ventaCafe"], sT["ventaPan"]) + tol_balance:
                raise ErrorValidacionP0(
                    f"Paquetes exceden ventas físicas de café o pan en {clave}: {sT['paquetes']}"
                )

    # Identidad exacta del control nulo en todos los pasos observados
    max_diff_nulo = 0.0
    n_pasos_nulo_verificados = 0
    for rid in nulos_rids:
        pasos_ref = sorted(pasos_vistos[(rid, "A0")])
        for act in ("A1", "A1+pan"):
            if sorted(pasos_vistos[(rid, act)]) != pasos_ref:
                raise ErrorValidacionP0(f"Control nulo '{rid}' tiene distintos pasos temporales en {act} vs A0")
            for tk in pasos_ref:
                n_pasos_nulo_verificados += 1
                v_ref = nulo_trazas[(rid, "A0", tk)]
                v_act = nulo_trazas[(rid, act, tk)]
                if set(v_ref.keys()) != set(v_act.keys()):
                    raise ErrorValidacionP0(f"Control nulo '{rid}' difiere en variables entre A0 y {act} en tk={tk}")
                for var_id, val_ref in v_ref.items():
                    diff = abs(v_act[var_id] - val_ref)
                    max_diff_nulo = max(max_diff_nulo, diff)
                    if diff > tol_nulo:
                        raise ErrorValidacionP0(
                            f"Control nulo falló en '{rid}' ({act} vs A0) variable '{var_id}' tk={tk}: diff={diff}"
                        )

    return {
        "total_filas_leidas": total_filas,
        "unidades": unidades_var,
        "variables_no_disponibles": sorted(no_disponibles),
        "pasos_por_corrida": {f"{rid}:{act}": len(ps) for (rid, act), ps in pasos_vistos.items()},
        "min_stock_global": float(min_stock_global),
        "max_error_balance_reportado": float(max_error_balance_reportado),
        "max_error_balance_recalculado": float(max_error_balance_recalculado),
        "controles_nulos_verificados": sorted(nulos_rids),
        "max_diff_control_nulo": float(max_diff_nulo),
        "pasos_control_nulo_verificados": n_pasos_nulo_verificados,
        "estado_t0": estado_t0,
        "estado_tT": estado_tT,
    }
