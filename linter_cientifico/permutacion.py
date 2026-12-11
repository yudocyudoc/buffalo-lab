"""Reexamina una pareja de adjudicaciones archivadas sin ejecutar el producto."""

import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys


ARCHIVOS = {
    "registro-identidad.json": "6c1c332c83861b404a56bc2bc3264a410996f5a94ed2dbb27aea7c9aa11b939a",
    "contrastar.py": "53d4437d68886d123b6d6cc6091589270b2cbf12b47d9777930ebe2c232f3aa5",
}


def comparar_orden(comp_a, e6_a, comp_b, e6_b):
    """Entradas ya vinculadas a las mismas observaciones, versiones y realizaciones."""
    canonicos, ordenes = [], []
    for compromiso in (comp_a, comp_b):
        copia = copy.deepcopy(compromiso)
        rivales = copia["familia"]["rivales"]
        orden = [r["hipotesis_ref"] for r in rivales]
        if len(orden) != len(set(orden)):
            raise ValueError("Identidad de rival repetida en la entrada")
        ordenes.append(orden)
        rivales.sort(key=lambda r: r["hipotesis_ref"])
        canonicos.append(copia)
    if ordenes[0] == ordenes[1] or canonicos[0] != canonicos[1]:
        raise ValueError("La pareja debe diferir únicamente por una permutación no trivial")
    claves = ("estado", "favorece", "naturaleza", "alcance")
    decisiones = []
    for e6 in (e6_a, e6_b):
        if not e6.get("estado") or (e6["estado"] == "cumple" and not e6.get("favorece")):
            raise ValueError("Falta la decisión de E6 o su rival favorecida")
        decisiones.append({clave: e6.get(clave) for clave in claves})
    return {"regla": "ID-01", "nivel": "registro_archivado", "ordenes": ordenes,
            "decisiones": decisiones, "coincide": decisiones[0] == decisiones[1]}


def pareja_historica(directorio):
    # El productor conservado generó exactamente puerto(5) para los dos ensayos.
    # Los nombres de las dos copias de la fuente por sí solos no prueban equivalencia.
    for nombre, esperado in ARCHIVOS.items():
        if hashlib.sha256((directorio / nombre).read_bytes()).hexdigest() != esperado:
            raise ValueError(f"No se ha verificado la procedencia de {nombre}")
    registros = json.loads((directorio / "registro-identidad.json").read_bytes())
    pareja = []
    for nombre in ("modelo-comun-ab", "modelo-comun-ba"):
        registro = registros[nombre]
        comp = copy.deepcopy(registro["compromiso"])
        afirmacion, = comp["afirmaciones"]
        afirmacion["id"] = "afirmacion-comun"
        for elemento in [*afirmacion["observables"], *comp["roles_datos"], *comp["fuentes"]]:
            if elemento["fuente_ref"] != f"fuente-{nombre}@1":
                raise ValueError("Fuente fuera de la equivalencia documentada")
            elemento["fuente_ref"] = "puerto-5"
        pareja.extend((comp, registro["E6"]))
    return comparar_orden(*pareja)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--auditoria", required=True, type=Path,
                        help="Directorio descomprimido del dictamen de cd3041a")
    args = parser.parse_args()
    try:
        resultado = pareja_historica(args.auditoria)
    except (OSError, ValueError, KeyError) as error:
        parser.exit(2, f"Pareja sin contrastar: {error}\n")
    print(json.dumps(resultado, ensure_ascii=False, indent=2))
    return int(not resultado["coincide"])


if __name__ == "__main__":
    sys.exit(main())
