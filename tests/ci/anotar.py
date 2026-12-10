"""Publica resúmenes y fallos como anotaciones `::notice` del trabajo (PR 6).

Las anotaciones se leen por la API REST de GitHub (check-runs/{id}/annotations) sin descargar artefactos, de
modo que el resultado de cada ejecución queda consultable aunque la descarga de artefactos no esté disponible.
Los artefactos de 90 días siguen siendo el registro completo. GitHub recorta cada mensaje a 4096 caracteres
y admite pocas anotaciones por paso: el texto se compacta y se reparte en un máximo de 9 anotaciones.

Uso: python tests/ci/anotar.py <titulo> <archivo>            (texto o Markdown)
     python tests/ci/anotar.py --junit <titulo> <junit.xml>   (un aviso por prueba fallida o con error)
"""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

TROZO, MAXIMO = 3900, 9


def _compactar(texto: str) -> str:
    lineas = []
    for linea in texto.splitlines():
        linea = linea.rstrip()
        if not linea or re.fullmatch(r"[=_\-.\s]{8,}", linea) or "DeprecationWarning" in linea or "chardet" in linea:
            continue
        lineas.append(re.sub(r"\s{3,}", "  ", linea))
    return "\n".join(lineas)


def _emitir(titulo: str, texto: str) -> None:
    trozos = [texto[i:i + TROZO] for i in range(0, max(len(texto), 1), TROZO)][:MAXIMO]
    for n, t in enumerate(trozos, 1):
        t = t.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        tt = f"{titulo} ({n}/{len(trozos)})" if len(trozos) > 1 else titulo
        tt = tt.replace("%", "%25").replace(":", "%3A").replace(",", "%2C").replace("\n", " ")
        print(f"::notice title={tt}::{t}")


def _junit(ruta: Path) -> str:
    partes = []
    for caso in ET.parse(ruta).iter("testcase"):
        for tipo in ("failure", "error"):
            for f in caso.findall(tipo):
                cuerpo = _compactar((f.get("message") or "") + "\n" + (f.text or ""))
                partes.append(f"[{tipo}] {caso.get('classname')}::{caso.get('name')}\n{cuerpo[-1800:]}")
    return "\n\n".join(partes) or "(sin fallos en el JUnit)"


def main(argv=None) -> int:
    args = list(argv or sys.argv[1:])
    junit = args and args[0] == "--junit"
    if junit:
        args = args[1:]
    titulo, archivo = args[:2]
    ruta = Path(archivo)
    if not ruta.exists():
        texto = f"(sin {archivo})"
    else:
        texto = _junit(ruta) if junit else _compactar(ruta.read_text(encoding="utf-8"))
    _emitir(titulo, texto)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
