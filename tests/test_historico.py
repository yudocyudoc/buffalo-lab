"""Regresiones de historia HX01–HX03 (SPEC-008 R18; matriz de regresiones, sección 2.3).

El expediente cerrado de la investigación caf-411eee5c4607 se extrae en un directorio temporal desde
el commit exacto HX_COMMIT. Nunca se escribe en la rama de la investigación ni en sus archivos.
Si el commit no está disponible, las pruebas fallan explícitamente: no se omiten ni se sustituyen
por otra revisión. En un clon superficial (CI) se intenta traer ese commit por su hash:

    git fetch --no-tags --depth=1 origin 0ae4aa6593d517dc510c41b7ba0438c7562e4238

Uso: python -m unittest tests.test_historico -v
"""
import hashlib
import io
import os
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from pathlib import Path

from buffalo_lab import informe
from buffalo_lab.registro import Registro, canonico
from buffalo_lab.validacion import clave_de, validar

RAIZ = Path(__file__).resolve().parent.parent
HX_COMMIT = "0ae4aa6593d517dc510c41b7ba0438c7562e4238"
RUTA = "expedientes/caf-411eee5c4607/expediente"
REVISION = 878
HASH_ESTADO = "bf3b5902943311c89eb2cff577bd5dcf055f8b04689fae34620bddaf2ec500ca"
INFORME_SHA = "e264ea012cd24574af9fd01db046f771029432703840e49996726080f7b8a1d4"
INFORME_REVISION = 877
INFORME_COMENTARIO = "afirmacion-final-caf-411eee5c4607@2"
VISTA_REVISION = 871

PERSONA = {"clase": "persona", "id": "investigador"}
ADJUDICADOR = {"clase": "motor", "id": "adjudicacion"}


class HistoricoNoDisponible(AssertionError):
    pass


def _git(*args, entrada=None):
    return subprocess.run(["git", "-c", "core.autocrlf=false", "-C", str(RAIZ), *args],
                          input=entrada, capture_output=True, check=False)


def _commit_presente():
    return _git("cat-file", "-e", f"{HX_COMMIT}^{{commit}}").returncode == 0


def asegurar_commit():
    """Garantiza el commit exacto. En un clon superficial lo trae por su hash; si no puede, falla."""
    if _commit_presente():
        return
    traido = _git("fetch", "--no-tags", "--depth=1", "origin", HX_COMMIT)
    if traido.returncode != 0 or not _commit_presente():
        raise HistoricoNoDisponible(
            f"El commit {HX_COMMIT} del expediente histórico no está disponible y no se pudo traer "
            f"({traido.stderr.decode(errors='replace').strip()}). Las regresiones HX01–HX03 no se omiten "
            f"ni se sustituyen por otra revisión: traiga ese commit con "
            f"`git fetch --no-tags --depth=1 origin {HX_COMMIT}` y repita.")


def blobs_esperados():
    """{ruta relativa al expediente: id de blob} según el árbol del commit."""
    salida = _git("ls-tree", "-r", "--full-tree", HX_COMMIT, "--", RUTA)
    if salida.returncode != 0:
        raise HistoricoNoDisponible(salida.stderr.decode(errors="replace"))
    blobs = {}
    for linea in salida.stdout.decode().splitlines():
        meta, ruta = linea.split("\t", 1)
        _, tipo, blob = meta.split()
        if tipo == "blob":
            blobs[ruta[len(RUTA) + 1:]] = blob
    return blobs


def blob_de(contenido: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(contenido) + contenido).hexdigest()


def huella_arbol(directorio: Path) -> dict:
    return {p.relative_to(directorio).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directorio.rglob("*")) if p.is_file()}


def extraer(destino: Path) -> Path:
    """Extrae el expediente del commit exacto y verifica cada archivo contra su blob."""
    asegurar_commit()
    archivo = _git("archive", "--format=tar", HX_COMMIT, RUTA)
    if archivo.returncode != 0:
        raise HistoricoNoDisponible(archivo.stderr.decode(errors="replace"))
    with tarfile.open(fileobj=io.BytesIO(archivo.stdout)) as tar:
        miembros = [m for m in tar.getmembers() if m.isfile() or m.isdir()]
        tar.extractall(destino, members=miembros, filter="data")
    directorio = destino / RUTA
    esperados = blobs_esperados()
    obtenidos = {p.relative_to(directorio).as_posix(): blob_de(p.read_bytes())
                 for p in directorio.rglob("*") if p.is_file()}
    if obtenidos != esperados:
        raise AssertionError(f"La extracción no coincide con los blobs de {HX_COMMIT}")
    return directorio


def vista_canonica(reg: Registro, revision: int) -> bytes:
    vista = reg.vista(hasta=revision)
    return canonico([{"clave": clave, "revision": vista.revision_de[clave], "elemento": el,
                      "admision": vista.admision(clave), "limitaciones": vista.limitaciones(el)}
                     for clave, el in sorted(vista.por_clave.items())])


class Historico(unittest.TestCase):
    """HX01–HX03 sobre una copia temporal del expediente cerrado en r878."""

    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.mkdtemp(prefix="hx-")
        cls.original = extraer(Path(cls._tmp))
        cls.huella_original = huella_arbol(cls.original)

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def copia(self, nombre):
        destino = Path(self._tmp) / nombre
        shutil.copytree(self.original, destino)
        return destino

    def tearDown(self):
        # Ninguna prueba altera la extracción de referencia.
        self.assertEqual(huella_arbol(self.original), self.huella_original)

    def test_HX01_apertura_con_esquema_030(self):
        directorio = self.copia("hx01")
        antes = huella_arbol(directorio)
        reg = Registro.abrir(directorio)
        self.assertEqual(reg.revision, REVISION)
        self.assertEqual(reg.hash_estado, HASH_ESTADO)
        self.assertEqual(reg.cabecera["version_esquema"], "0.2.0", "abrir no es migrar")
        self.assertEqual(validar(reg.documento()), [], "cero diagnósticos nuevos")
        self.assertEqual(huella_arbol(directorio), antes, "abrir no escribe en el expediente")

    def test_HX02_informe_historico_byte_a_byte(self):
        directorio = self.copia("hx02")
        antes = huella_arbol(directorio)
        reg = Registro.abrir(directorio)
        texto, _ = informe.generar(reg, INFORME_REVISION, INFORME_COMENTARIO)
        contenido = texto.encode("utf-8")
        self.assertEqual(hashlib.sha256(contenido).hexdigest(), INFORME_SHA)
        registrado = reg.elemento("fuente-informe-r877-comentado@1")["contenido"]["artefacto"]
        self.assertEqual(registrado["sha256"], INFORME_SHA)
        self.assertEqual(huella_arbol(directorio), antes)

    def test_HX03_vista_historica_tras_una_adjudicacion(self):
        directorio = self.copia("hx03")
        reg = Registro.abrir(directorio)
        cabecera = (directorio / "cabecera.json").read_bytes()
        antes = vista_canonica(reg, VISTA_REVISION)
        previos = [dict(el) for el in reg.elementos]
        lotes_previos = [lote["hash_estado"] for lote in reg.lotes]

        compromiso = {
            "id": "dec-compromiso-hx03", "tipo": "decision", "motivo": "Compromiso de prueba sobre una copia",
            "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": ["hip-maq@2", "hip-per@3", "fuente-e4-experimento@1"]},
                          "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"clase": "compromiso", "enunciado": "Compromiso de prueba", "justificacion": "HX03",
                          "artefacto": {"localizador": "artefactos/" + "d" * 64, "sha256": "d" * 64, "formato": "json"}}}
        r = reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, "hx03-compromiso", [compromiso])
        self.assertEqual(r["resultado"], "registrado", r["diagnosticos"])
        evals = {f"E{i}": {"estado": "fuera_de_alcance", "uso_autorizado": "empirico_autenticado"} for i in range(1, 8)}
        evals["E1"] = {"estado": "cumple", "uso_autorizado": "empirico_autenticado", "base_refs": ["fuente-e4-experimento@1"]}
        adjudicacion = {
            "id": "adj-hx03", "tipo": "adjudicacion", "motivo": "Adjudicación de prueba sobre una copia",
            "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                          "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"compromiso_ref": "dec-compromiso-hx03@1", "afirmacion_id": "af-1", "evaluaciones": evals,
                          "origenes": [{"fuente_ref": "fuente-e4-experimento@1", "origen": "empirico"}]}}
        r = reg.proponer(ADJUDICADOR, reg.cabecera["id"], reg.revision, "hx03-adjudicacion", [adjudicacion])
        self.assertEqual(r["resultado"], "registrado", r["diagnosticos"])
        self.assertEqual(reg.revision, REVISION + 2)

        self.assertEqual(vista_canonica(reg, VISTA_REVISION), antes, "la vista en r871 no cambia")
        self.assertEqual(reg.elementos[:len(previos)], previos, "ningún elemento anterior cambia")
        self.assertEqual([lote["hash_estado"] for lote in reg.lotes[:REVISION]], lotes_previos)
        self.assertEqual((directorio / "cabecera.json").read_bytes(), cabecera, "la cabecera 0.2.0 no se reescribe")
        reabierto = Registro.abrir(directorio)
        self.assertEqual(vista_canonica(reabierto, VISTA_REVISION), antes)
        self.assertEqual(validar(reabierto.documento()), [])


class Disponibilidad(unittest.TestCase):
    def test_falla_explicitamente_si_el_commit_no_existe(self):
        global HX_COMMIT
        original = HX_COMMIT
        try:
            HX_COMMIT = "0" * 40
            os.environ["GIT_TERMINAL_PROMPT"] = "0"
            with self.assertRaises(HistoricoNoDisponible):
                asegurar_commit()
        finally:
            HX_COMMIT = original


if __name__ == "__main__":
    unittest.main()
