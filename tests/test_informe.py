"""Criterios de aceptación de SPEC-007 v0.1 (G01 a G08) y precisiones de su aprobación.

Usa un expediente completo del corte A construido con el mundo de prueba de tests/test_corte_a.py
(fabricado, no es el mundo reservado). Uso: python -m unittest tests.test_informe -v
"""
import itertools
import shutil
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria

try:
    import pysd  # noqa: F401
    from buffalo_lab import informe, mundo
    from buffalo_lab.ejecutor import Almacen
except ImportError:  # pragma: no cover
    pysd = None

try:
    from test_corte_a import LLM, MUNDOS, PERSONA, Recorrido, abrir, el, derivado
except ImportError:
    from tests.test_corte_a import LLM, MUNDOS, PERSONA, Recorrido, abrir, el, derivado

_claves = itertools.count()


@unittest.skipIf(pysd is None, "PySD no está instalado")
class CriteriosSPEC007(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.certificado = bateria.ejecutar()
        cls._plantilla = tempfile.TemporaryDirectory()
        r = Recorrido(Path(cls._plantilla.name) / "expediente", cls.certificado, MUNDOS["MAQ"], unittest.TestCase())
        for paso in (r.paso1, r.paso2, r.paso3, r.paso4, r.paso5, r.paso6, r.paso7):
            paso()
        cls.origen, cls.V, cls.r = r.dir, dict(r.V), r.r

    @classmethod
    def tearDownClass(cls):
        cls._plantilla.cleanup()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        destino = Path(self._tmp.name) / "exp"
        shutil.copytree(self.origen, destino)
        self.reg = abrir(destino, self.certificado)

    def proponer(self, actor, elementos):
        return self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"i{next(_claves)}", elementos)

    def codigos(self, funcion):
        with self.assertRaises(informe.ErrorDeInforme) as ctx:
            funcion()
        return {d["codigo"] for d in ctx.exception.diagnosticos}

    def comentario(self, texto, actor=LLM, eid="comentario-1"):
        refs = sorted(set(informe.REF.findall(texto)))
        atributos = derivado(*refs) if refs else None
        recibo = self.proponer(actor, [el(eid, "afirmacion", {"texto": texto, "respaldo": {"estado": "no_revisado"}}, atributos)])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return recibo["elementos"][0]["ref"]

    # G01 [R01, R02]
    def test_G01_determinista_y_siete_secciones(self):
        a, _ = informe.generar(self.reg)
        b, _ = informe.generar(self.reg)
        self.assertEqual(a, b)
        self.assertEqual([l[3:] for l in a.splitlines() if l.startswith("## ")], list(informe.SECCIONES))
        n = self.reg.revision
        primero = informe.registrar(self.reg, revision=n)
        segundo = informe.registrar(self.reg, revision=n)
        self.assertEqual((segundo["fuente_ref"], segundo["sha256"]), (primero["fuente_ref"], primero["sha256"]))
        self.assertTrue(all(l.rstrip().endswith("]") for l in a.splitlines() if l.startswith("- ")))

    # G02 [R01, R03]
    def test_G02_revision_anterior_al_contraste(self):
        vista = self.reg.vista()
        n = vista.revision_de["cifra-e4-delta@1"] - 1  # antes de E4 y de su contraste
        texto, citas = informe.generar(self.reg, n)
        s6, s7 = texto.split("## 6.")[1].split("## 7.")
        self.assertIn(informe.SIN_ELEMENTOS, s6)
        self.assertIn(informe.SIN_ELEMENTOS, s7)
        self.assertTrue(all(vista.revision_de[c] <= n for c in citas))

    # G03 [R03]
    def test_G03_citas_alteradas(self):
        texto, _ = informe.generar(self.reg)
        lineas = texto.splitlines()
        i = next(k for k, l in enumerate(lineas) if l.startswith("- "))
        sin_cita = "\n".join(lineas[:i] + [lineas[i].rsplit(" [", 1)[0]] + lineas[i + 1:])
        inexistente = texto + "- Afirmación inventada. [no-existe@1]\n"
        for nombre, alterado in (("sin cita", sin_cita), ("cita inexistente", inexistente)):
            with self.subTest(caso=nombre):
                self.assertEqual({d["codigo"] for d in informe.verificar(alterado, self.reg.vista(), self.reg.revision)},
                                 {"SPEC007-CITA"})
                sha = Almacen(self.reg.directorio).guardar(alterado.encode())
                fuente = el(f"fuente-informe-alterado-{next(_claves)}", "fuente", {
                    "clase": "documento", "titulo": "informe.md", "cobertura": informe.COBERTURA,
                    "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "markdown"}})
                recibo = self.proponer(informe.ACTOR, [fuente])
                self.assertIn("SPEC007-CITA", {d["codigo"] for d in recibo["diagnosticos"]})

    def test_G03b_cita_posterior_a_la_revision(self):
        vista = self.reg.vista()
        n = vista.revision_de["cifra-e4-delta@1"] - 1
        texto, _ = informe.generar(self.reg, n)
        posterior = texto + "- Afirmación con una cita posterior. [cifra-e4-delta@1]\n"
        self.assertEqual({d["codigo"] for d in informe.verificar(posterior, vista, n)}, {"SPEC007-CITA"})
        self.assertEqual(informe.verificar(texto, vista, n), [])

    def test_G09_notas_limitaciones_y_justificacion(self):
        """Precisión del cierre: el informe conserva notas metodológicas, limitaciones de las envolventes y
        la justificación del contraste experimental, cada una con su cita."""
        texto, _ = informe.generar(self.reg)
        s4 = texto.split("## 4.")[1].split("## 5.")[0]
        s5 = texto.split("## 5.")[1].split("## 6.")[0]
        s6 = texto.split("## 6.")[1].split("## 7.")[0]
        self.assertIn("Nota metodológica de", s4)
        self.assertIn("no identifica el mecanismo", s4)
        self.assertIn("solo corresponden a entradas", s4)
        self.assertIn("Limitaciones de la envolvente", s5)
        self.assertIn("no un intervalo de confianza", s5)
        self.assertIn("si la jornada 6 presenta un perfil fuera de los explorados", s5)
        self.assertIn("Criterio capacidad_discriminante de exp-01@", s5)
        self.assertIn("Aprobación de la solicitud", s5)
        self.assertIn("Justificación del contraste", s6)
        self.assertIn("no demuestra por sí sola que el mecanismo sea falso", s6)
        self.assertEqual(informe.verificar(texto, self.reg.vista(), self.reg.revision), [])

    # G04 [R05]
    def test_G04_limitacion_ficticio_visible(self):
        sup = el("sup-ficticio", "supuesto", {"enunciado": "Valor puesto para correr", "unidad": "pedidos/minuto", "valor": 1},
                 {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "ficticio"}, "soporte": {"estado": "ASSUMED"}})
        hip = el("hip-extra", "hipotesis", {"enunciado": "Hipótesis auxiliar de prueba", "disposicion": "activa"},
                 derivado("sup-ficticio@1"))
        self.assertEqual(self.proponer(PERSONA, [sup, hip])["resultado"], "registrado")
        texto, _ = informe.generar(self.reg)
        linea = next(l for l in texto.splitlines() if "hip-extra@1" in l)
        self.assertIn("ficticio", linea.split("limitaciones:")[1])

    # G05 [R04] y precisión 2: comentario registrado, versionado y confirmado
    def test_G05_comentario_propuesto(self):
        e4 = sorted(r for r in self.reg.vista().por_clave if r.startswith("eval-e4-"))
        ref = self.comentario(f"El contraste favorece una hipótesis dentro del mundo de prueba ({e4[0]}).\n\n"
                              f"La otra queda suspendida, no descartada ({e4[1]}).")
        r1 = informe.registrar(self.reg, comentario_ref=ref)
        self.assertIn(informe.TITULO_COMENTARIO, r1["texto"])
        self.assertIn("no equivale a una validación computacional", r1["texto"])
        self.assertEqual(self.reg.admision(r1["fuente_ref"]), "pendiente")
        actual = self.reg.elemento(ref)
        confirmado = {k: actual[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
        confirmado["contenido"] = dict(actual["contenido"], respaldo={"estado": "respalda", "revisor": "investigador"})
        recibo = self.proponer(PERSONA, [confirmado])
        ref2 = recibo["elementos"][0]["ref"]
        r2 = informe.registrar(self.reg, comentario_ref=ref2)
        self.assertEqual(self.reg.admision(r2["fuente_ref"]), "admitido")
        self.assertIn(f"Comentario {ref2}, propuesto por funcion_llm/proponente en {ref}", r2["texto"])
        self.assertIn("sí, respalda por investigador", r2["texto"])
        self.assertEqual(self.reg.elemento(ref)["autor"], LLM)  # la versión propuesta conserva su autoría
        with self.subTest(caso="comentario no registrado"):
            self.assertEqual(self.codigos(lambda: informe.generar(self.reg, comentario_ref="no-existe@1")), {"SPEC007-CITA"})
        with self.subTest(caso="comentario posterior a la revisión"):
            self.assertEqual(self.codigos(lambda: informe.generar(self.reg, revision=self.reg.revision - 3, comentario_ref=ref2)),
                             {"SPEC007-CITA"})
        with self.subTest(caso="párrafo sin cita"):
            sin = self.comentario("Un párrafo sin ninguna cita.", eid="comentario-sin-cita")
            self.assertEqual(self.codigos(lambda: informe.generar(self.reg, comentario_ref=sin)), {"SPEC007-CITA"})

    # G06 [R06] y precisión 1: protección complementaria
    def test_G06_expresiones_prohibidas(self):
        e4 = sorted(r for r in self.reg.vista().por_clave if r.startswith("eval-e4-"))
        for i, frase in enumerate(("Hay identificación discriminante del mecanismo", "El resultado es válido para cafeterías reales")):
            with self.subTest(frase=frase):
                ref = self.comentario(f"{frase} ({e4[0]}).", eid=f"comentario-frase-{i}")
                self.assertEqual(self.codigos(lambda: informe.generar(self.reg, comentario_ref=ref)), {"SPEC007-FRASE"})

    # G07 [R07]
    def test_G07_cambios_con_autores(self):
        texto, _ = informe.generar(self.reg)
        s7 = texto.split("## 7.")[1]
        suspendida = self.r["suspendida"]
        anterior = f"{suspendida.split('@')[0]}@{int(suspendida.split('@')[1]) - 1}"
        linea = next(l for l in s7.splitlines() if f"pasa a {suspendida}" in l)
        self.assertIn(f"{anterior} (de persona/investigador)", linea)
        self.assertIn("disposición suspendida", linea)
        self.assertIn(anterior, linea.rsplit("[", 1)[1])  # la versión anterior sigue citable

    # G08 [R01]
    def test_G08_canal(self):
        texto, _ = informe.generar(self.reg)
        sha = Almacen(self.reg.directorio).guardar(texto.encode())
        fuente = el("fuente-informe-llm", "fuente", {"clase": "documento", "titulo": "informe.md", "cobertura": informe.COBERTURA,
                                                    "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "markdown"}})
        self.assertIn("SPEC007-CANAL", {d["codigo"] for d in self.proponer(LLM, [fuente])["diagnosticos"]})

    # Precisión 3: el informe no es una entrega del custodio
    def test_informe_distinto_de_las_entregas(self):
        r = informe.registrar(self.reg)
        el_inf = self.reg.elemento(r["fuente_ref"])
        self.assertFalse(mundo._dice_ser_entrega(el_inf))
        con_caso = dict(el_inf, contenido=dict(el_inf["contenido"], cobertura=f"informe del caso {mundo.CASE_ID}"))
        self.assertFalse(mundo._dice_ser_entrega(con_caso))
        self.assertEqual(el_inf["atributos"]["procedencia"]["tipo"], "derivado")
        self.assertEqual(el_inf["atributos"]["soporte"]["estado"], "NO_APLICA")
        impostora = el("fuente-copia-e2", "fuente", {"clase": "dataset", "titulo": "E2_flujo.csv"})
        self.assertIn("SPEC005-CANAL", {d["codigo"] for d in self.proponer(LLM, [impostora])["diagnosticos"]})


if __name__ == "__main__":
    unittest.main()
