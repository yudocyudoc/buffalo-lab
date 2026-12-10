"""Publica un resumen como anotación `::notice` del trabajo (PR 6).

Las anotaciones se leen por la API REST de GitHub (check-runs/{id}/annotations) sin descargar artefactos, de
modo que el resultado de cada ejecución queda consultable aunque la descarga de artefactos no esté disponible.
Los artefactos de 90 días siguen siendo el registro completo.

Uso: python tests/ci/anotar.py <titulo> <archivo>
"""
import sys
from pathlib import Path

LIMITE = 60000  # GitHub admite mensajes de anotación de hasta 64 KB


def main(argv=None) -> int:
    titulo, archivo = (argv or sys.argv[1:])[:2]
    ruta = Path(archivo)
    texto = ruta.read_text(encoding="utf-8") if ruta.exists() else f"(sin {archivo})"
    if len(texto) > LIMITE:
        texto = texto[:LIMITE] + "\n… (recortado; el artefacto conserva el resultado completo)"
    texto = texto.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    titulo = titulo.replace("%", "%25").replace(":", "%3A").replace(",", "%2C").replace("\n", " ")
    print(f"::notice title={titulo}::{texto}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
