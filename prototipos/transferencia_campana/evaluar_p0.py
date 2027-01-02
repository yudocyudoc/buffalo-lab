"""CLI del adaptador P0 de campaña: valida insumos OpenModelica y genera reporte condicional sin inventar costos."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from prototipos.transferencia_campana.evaluador import DATOS_HITO2_DIR, evaluar_p0


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluación P0 del contrato matemático para la campaña Custodio 01.")
    parser.add_argument(
        "--dir-contrato",
        type=Path,
        default=DATOS_HITO2_DIR / "contrato_ci",
        help="Carpeta con escenarios.csv, economia.json y trayectorias(_bordes).csv",
    )
    parser.add_argument(
        "--trayectorias",
        type=Path,
        default=None,
        help="Ruta explícita a trayectorias.csv (p. ej. el archivo completo de CI de 1,412,250 filas)",
    )
    parser.add_argument(
        "--serie-completa",
        action="store_true",
        help="Exigir los horizonte_dias*48 + 1 pasos completos en cada corrida",
    )
    args = parser.parse_args()
    rep = evaluar_p0(
        args.dir_contrato,
        ruta_trayectorias=args.trayectorias,
        exigir_serie_completa=args.serie_completa,
    )
    print(json.dumps(rep, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
