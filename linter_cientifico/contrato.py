"""Busca colisiones semánticas en la proyección revisada de R11a de SPEC-008."""

import argparse
from collections import defaultdict
import hashlib
import json
import operator
from pathlib import Path
import sys


REVISION = "8f6b064b4caecf3ddf06f30f03737c9571d13a7a"
BLOB_SPEC = "412dd1dbbdcb96eb4827766d3b911dd23b520b41"
# Transcripción humana de los tres campos que R11a compara para la pertinencia.
CAMPOS_R11A = ("via", "agregado_condicion", "objeto")
OPERADORES = {">": operator.gt, ">=": operator.ge, "=": operator.eq, "!=": operator.ne}


def blob_git(ruta):
    contenido = ruta.read_bytes().replace(b"\r\n", b"\n")
    cabecera = f"blob {len(contenido)}\0".encode("ascii")
    return hashlib.sha1(cabecera + contenido).hexdigest()


def colisiones_g05(campos):
    """En G05, todo predicado que habilite la ruta debe descartar el saldo cero."""
    grupos = defaultdict(list)
    for signo, evaluar in OPERADORES.items():
        for umbral in (0, 1, 2):
            predicado = dict(via="E3", agregado_condicion="pendientes_final",
                             objeto="entregados_total", brazo="referencia",
                             operador=signo, valor=umbral)
            clave = tuple(predicado[campo] for campo in campos)
            grupos[clave].append((predicado, evaluar(0, umbral)))

    # La cita es la justificación concreta de G05, cuyo predicado es Q_ref > 0.
    # El saldo cero es realizable y, por conservación y monotonía, obliga Δ = 0.
    original = dict(via="E3", agregado_condicion="pendientes_final",
                    objeto="entregados_total", brazo="referencia", operador=">", valor=0)
    misma_clave = grupos[tuple(original[c] for c in campos)]
    return [{"predicado_autorizado": original, "sustitucion": p, "saldo_testigo": 0,
             "delta_forzada": 0} for p, admite_cero in misma_clave if admite_cero]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", type=Path, required=True, help="Markdown de SPEC-008")
    args = parser.parse_args()
    try:
        huella = blob_git(args.spec)
    except OSError as error:
        parser.exit(2, f"No se pudo leer la SPEC: {error}\n")
    if huella != BLOB_SPEC:
        parser.exit(2, f"Sin proyección revisada para el blob {huella}. Revisar R11a.\n")
    hallazgos = colisiones_g05(CAMPOS_R11A)
    print(json.dumps({"regla": "JUS-01", "nivel": "contrato", "revision": REVISION,
                      "blob": huella, "campos_comparados": CAMPOS_R11A,
                      "predicados_examinados": len(OPERADORES) * 3,
                      "colisiones_con_G05": hallazgos}, ensure_ascii=False, indent=2))
    return int(bool(hallazgos))


if __name__ == "__main__":
    sys.exit(main())
