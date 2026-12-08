"""Criterios de aceptación de SPEC-005 v0.2 (B01 a B15), con entregas fabricadas con el formato del contrato.

Ningún dato del mundo: E1, E2 y E4 de prueba se generan aquí con capacidades inventadas y la semántica
pública. El compromiso E0 y el contrato son los archivos públicos del repositorio.
Uso: python -m unittest tests.test_mundo -v
"""
import copy
import hashlib
import itertools
import json
import random
import shutil
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria
from buffalo_lab.conformidad.semantica import simular_brazo
from buffalo_lab.registro import COMPUERTAS_V01, Registro

try:
    import pysd  # noqa: F401
    from buffalo_lab import analisis, mundo
    from buffalo_lab.ejecutor import Almacen, Ejecutor, contrato_spec003
    from buffalo_lab.mundo import IMPORTADOR, ErrorDeEntrega, Importador
except ImportError:  # pragma: no cover
    pysd = None

try:
    from test_analisis import BRAZOS, Expediente, el
except ImportError:  # ejecutado como tests.test_mundo
    from tests.test_analisis import BRAZOS, Expediente, el

RAIZ = Path(__file__).resolve().parent.parent
PUBLICO = RAIZ / "mundos" / "caf-411eee5c4607" / "publico"
CONTRATO = (PUBLICO / "SPEC-005-CONTRATO-PUBLICO.md").read_bytes()
COMPROMISO_BYTES = (PUBLICO / "E0_compromiso.json").read_bytes()
COMPROMISO = json.loads(COMPROMISO_BYTES)
PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}
MADUREZ = {"nivel_actual": 3, "nivel_objetivo": 4, "afecta_personas": False}
_claves = itertools.count()

_rnd = random.Random(5005)
LLEGADAS = {j: [_rnd.randint(0, 7) for _ in range(60)] for j in range(1, 6)}  # fabricadas, no del mundo
FENOMENOS = {"pedidos_aceptados": "fen-acept@1", "entregados": "fen-entregados@1", "pendientes_fin": "fen-pendientes@1"}


def e1_csv(llegadas=LLEGADAS):
    return ("jornada,minuto,pedidos_aceptados\n" + "".join(f"{j},{m},{a}\n" for j, s in sorted(llegadas.items())
                                                            for m, a in enumerate(s))).encode()


def e2_csv(capacidad=3, llegadas=LLEGADAS, cambiar=None):
    filas = []
    for j, s in sorted(llegadas.items()):
        entregados, cierre = simular_brazo(s, [capacidad] * 60)
        for m in range(60):
            fila = [j, m, int(entregados[m]), int(cierre[m])]
            if cambiar:
                fila = cambiar(fila)
            if fila is not None:
                filas.append(fila)
    return ("jornada,minuto,entregados,pendientes_fin\n" + "".join(",".join(map(str, f)) + "\n" for f in filas)).encode()


def brazo(k, retener):
    """Brazo coherente con k aceptados por minuto que deja `retener` pedidos pendientes al final."""
    aceptados, entregados, pendientes, p = [k] * 60, [], [], 0
    restantes = retener
    for t in range(60):
        w = min(k, max(0, restantes - k * (59 - t)))
        restantes -= w
        e = k - w
        p = p + k - e
        entregados.append(e)
        pendientes.append(p)
    return aceptados, entregados, pendientes


def e4(solicitud: dict, sha: str, delta: int, metrica="entregados_total", **cambios):
    """E4 fabricado: delta = intervención − referencia en entregados_total."""
    delta = int(delta)
    w_ref, w_int = (delta, 0) if delta >= 0 else (0, -delta)
    arms = {"referencia": brazo(10, w_ref), "intervencion": brazo(10, w_int)}
    filas = [f"{b},6,{m},{a[m]},{e[m]},{p[m]}\n" for b, (a, e, p) in arms.items() for m in range(60)]
    csv_txt = "brazo,jornada,minuto,pedidos_aceptados,entregados,pendientes_fin\n" + "".join(filas)
    agregados = {b: {"entregados_total": sum(e), "pendientes_final": p[59], "pendientes_maximo": max(p)}
                 for b, (a, e, p) in arms.items()}
    resultado = {"case_id": solicitud["case_id"], "experiment_id": solicitud["experiment_id"],
                 "intervencion": solicitud["intervencion"], "prediccion_sha256": sha, "jornada": 6, "metrica": metrica,
                 "referencia": agregados["referencia"], "intervencion_resultados": agregados["intervencion"],
                 "delta_observado": agregados["intervencion"][metrica] - agregados["referencia"][metrica],
                 "unidad": "pedidos", "definicion_delta": "intervencion menos referencia"}
    resultado.update(cambios)
    return json.dumps(resultado).encode(), csv_txt.encode()


def preparar(reg):
    """Lo que la persona formula desde E0: fenómenos, ficha del problema e hipótesis."""
    lote = [el(f.split("@")[0], "fenomeno", {"nombre": n, "descripcion": n}) for f, n in
            (("fen-acept@1", "pedidos aceptados"), ("fen-entregados@1", "pedidos entregados por minuto"),
             ("fen-pendientes@1", "pedidos pendientes al cierre"), ("fen-m-ent@1", "entregados_total"),
             ("fen-m-fin@1", "pendientes_final"), ("fen-m-max@1", "pendientes_maximo"))]
    lote.append(el("ficha-problema", "ficha_problema", {"fenomeno": "Servicio de pedidos", "resultado_a_modificar": "Pendientes",
                                                        "preguntas": ["¿Qué recurso restringe el servicio?"]}))
    return lote


def hipotesis():
    return [el("hip-maq", "hipotesis", {"enunciado": "La capacidad de máquina limita", "mecanismo_propuesto": "MAQ", "disposicion": "activa"}),
            el("hip-per", "hipotesis", {"enunciado": "La capacidad de personal limita", "mecanismo_propuesto": "PER", "disposicion": "activa"})]


@unittest.skipIf(pysd is None, "PySD no está instalado")
class ImportacionSPEC005(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.reg = Registro.crear(Path(self._tmp.name) / "exp", "prueba-spec005", "Prueba SPEC-005", MADUREZ,
                                  compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003, analisis.contrato_spec006])
        mundo.instalar(self.reg)
        self.imp = Importador(self.reg, COMPROMISO)
        self.imp.importar_e0(CONTRATO, COMPROMISO_BYTES)

    def proponer(self, actor, elementos):
        return self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"m{next(_claves)}", elementos)

    def listo_para_e1(self):
        self.assertEqual(self.proponer(PERSONA, preparar(self.reg) + hipotesis())["resultado"], "registrado")

    def codigo(self, funcion):
        with self.assertRaises(ErrorDeEntrega) as ctx:
            funcion()
        return {d["codigo"] for d in ctx.exception.diagnosticos}

    def evaluaciones_e1(self):
        evs = [el(f"eval-e1-{h}", "evaluacion_hipotesis",
                  {"hipotesis_ref": f"{h}@1", "dimension": "empirica", "estado": "insuficiente", "discriminante": False,
                   "base_refs": ["fuente-e1-pos@1"], "nota": "E1 solo informa entradas"}) for h in ("hip-maq", "hip-per")]
        self.assertEqual(self.proponer(PERSONA, evs)["resultado"], "registrado")
        return [f"eval-e1-{h}@1" for h in ("hip-maq", "hip-per")]

    def necesidad(self, actor, evaluaciones):
        d = el("dec-necesidad", "decision", {"clase": "avance", "enunciado": "Faltan observaciones de flujo y cola",
                                              "justificacion": "Las evaluaciones de E1 son insuficientes"},
               {"procedencia": {"tipo": "derivado", "derivado_de": evaluaciones}, "incertidumbre": {"forma": "no_aplica"},
                "soporte": {"estado": "NO_APLICA"}})
        self.assertEqual(self.proponer(actor, [d])["resultado"], "registrado")
        return "dec-necesidad@1"

    def confirmar(self, ref):
        d = el("dec-confirma", "decision", {"clase": "avance", "enunciado": "Se confirma pedir E2", "justificacion": "Necesidad revisada"},
               {"procedencia": {"tipo": "derivado", "derivado_de": [ref]}, "incertidumbre": {"forma": "no_aplica"},
                "soporte": {"estado": "NO_APLICA"}})
        self.assertEqual(self.proponer(PERSONA, [d])["resultado"], "registrado")

    # B01 [R04]
    def test_B01_e1_sin_hipotesis(self):
        self.proponer(PERSONA, preparar(self.reg))
        self.assertEqual(self.codigo(lambda: self.imp.importar_e1(e1_csv(), FENOMENOS)), {"SPEC005-ORDEN"})

    # B02 [R02]
    def test_B02_e1_mal_formado(self):
        self.listo_para_e1()
        base = e1_csv().decode()
        lineas = base.splitlines()
        casos = {
            "otra columna": base.replace("jornada,minuto,pedidos_aceptados", "jornada,minuto,pedidos_aceptados,extra")
                                .replace("\n", ",0\n").replace("extra,0\n", "extra\n", 1),
            "conteo negativo": "\n".join(lineas[:5] + [lineas[5].rsplit(",", 1)[0] + ",-1"] + lineas[6:]) + "\n",
            "minuto 60": "\n".join(lineas[:5] + ["1,60,3"] + lineas[6:]) + "\n",
            "minuto faltante": "\n".join(lineas[:5] + lineas[6:]) + "\n",
            "minuto duplicado": "\n".join(lineas + [lineas[5]]) + "\n",
        }
        for nombre, texto in casos.items():
            with self.subTest(caso=nombre):
                revision = self.reg.revision
                antes = len(self.reg.bitacora())
                self.assertEqual(self.codigo(lambda: self.imp.importar_e1(texto.encode(), FENOMENOS)), {"SPEC005-ENTREGA"})
                self.assertEqual(self.reg.revision, revision)
                self.assertEqual(len(self.reg.bitacora()), antes + 1)
                self.assertEqual(self.reg.bitacora()[-1]["recibo"]["diagnosticos"][0]["codigo"], "SPEC005-ENTREGA")

    # B03 [R01 a R03, R06]
    def test_B03_e1_valido(self):
        self.listo_para_e1()
        contenido = e1_csv()
        recibo = self.imp.importar_e1(contenido, FENOMENOS)
        fuente = self.reg.elemento("fuente-e1-pos@1")
        self.assertEqual(fuente["autor"], IMPORTADOR)
        self.assertEqual(fuente["contenido"]["artefacto"]["sha256"], hashlib.sha256(contenido).hexdigest())
        self.assertEqual([o["id"] for o in fuente["contenido"]["observables"]], ["jornada", "minuto", "pedidos_aceptados"])
        self.assertIn(mundo.COBERTURA_HASH, fuente["contenido"]["cobertura"])
        self.assertIn(mundo.COBERTURA_MUNDO, fuente["contenido"]["cobertura"])
        self.assertEqual(fuente["atributos"]["soporte"]["estado"], "EVIDENCED")
        so = self.reg.elemento("so-fuente-e1-pos-pedidos-aceptados@1")
        self.assertEqual(so["contenido"]["limitaciones"], mundo.LIMITACIONES)
        self.assertEqual(so["contenido"]["operador"]["forma"], "formal")
        self.assertEqual(len(recibo["elementos"]), 2)

    # B04 [R01]
    def test_B04_canal(self):
        self.listo_para_e1()
        falsa = el("fuente-e1-pos", "fuente", {"clase": "dataset", "titulo": "E1_pos.csv", "cobertura": mundo.COBERTURA_MUNDO})
        recibo = self.proponer(LLM, [falsa])
        self.assertIn("SPEC005-CANAL", {d["codigo"] for d in recibo["diagnosticos"]})

    # B05 [R05]
    def test_B05_e2_exige_necesidad_confirmada(self):
        self.listo_para_e1()
        self.imp.importar_e1(e1_csv(), FENOMENOS)
        evaluaciones = self.evaluaciones_e1()
        self.assertEqual(self.codigo(lambda: self.imp.importar_e2(e2_csv(), FENOMENOS)), {"SPEC005-ORDEN"})
        ref = self.necesidad(LLM, evaluaciones)
        self.assertEqual(self.codigo(lambda: self.imp.importar_e2(e2_csv(), FENOMENOS)), {"SPEC005-ORDEN"})
        self.confirmar(ref)
        self.assertEqual(self.imp.importar_e2(e2_csv(), FENOMENOS)["resultado"], "registrado")
        self.assertEqual(self.reg.elemento(ref)["autor"], LLM)

    # B05b [R15]
    def test_B05b_coherencia_de_e2(self):
        self.listo_para_e1()
        self.imp.importar_e1(e1_csv(), FENOMENOS)
        self.confirmar(self.necesidad(LLM, self.evaluaciones_e1()))
        casos = {
            "minuto sin balance": lambda f: [f[0], f[1], f[2], f[3] + 1] if (f[0], f[1]) == (2, 30) else f,
            "más entregados que disponibles": lambda f: [f[0], f[1], f[2] + 50, max(0, f[3])] if (f[0], f[1]) == (3, 10) else f,
            "jornada que no empieza vacía": lambda f: [f[0], f[1], f[2], f[3] + 2] if f[1] == 0 and f[0] == 1 else f,
        }
        for nombre, cambiar in casos.items():
            with self.subTest(caso=nombre):
                self.assertEqual(self.codigo(lambda: self.imp.importar_e2(e2_csv(cambiar=cambiar), FENOMENOS)), {"SPEC005-COHERENCIA"})
        con_j6 = e2_csv() + b"".join(f"6,{m},0,0\n".encode() for m in range(60))
        self.assertEqual(self.codigo(lambda: self.imp.importar_e2(con_j6, FENOMENOS)), {"SPEC005-COHERENCIA"})

    # B05c [R16]
    def test_B05c_admision_por_conformidad(self):
        self.listo_para_e1()
        self.imp.importar_e1(e1_csv(), FENOMENOS)
        for ref in ("fuente-e1-pos@1", "so-fuente-e1-pos-pedidos-aceptados@1"):
            self.assertEqual(self.reg.admision(ref), "admitido")
            verificadores = {v["verificador"]: v["resultado"] for v in self.reg.elemento(ref)["admision"]["verificaciones"]}
            self.assertEqual(verificadores["conformidad_entrega"], "pasa")
        derivada = el("hip-derivada", "hipotesis", {"enunciado": "Hipótesis derivada de E1", "mecanismo_propuesto": "MAQ",
                                                     "disposicion": "activa"},
                      {"procedencia": {"tipo": "derivado", "derivado_de": ["fuente-e1-pos@1"]},
                       "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}})
        self.assertEqual(self.proponer(LLM, [derivada])["elementos"][0]["admision"], "pendiente")

    # B06 [R02]
    def test_B06_respuesta_no_disponible(self):
        self.listo_para_e1()
        self.imp.importar_e1(e1_csv(), FENOMENOS)
        ref = self.necesidad(PERSONA, self.evaluaciones_e1())
        respuesta = json.dumps({"case_id": COMPROMISO["case_id"], "solicitud_ref": ref, "estado": "no_disponible",
                                "motivo": "No disponible en este mundo"}).encode()
        recibo = self.imp.importar_no_disponible(respuesta)
        fuente = self.reg.elemento(recibo["elementos"][0]["ref"])
        self.assertEqual(fuente["contenido"]["clase"], "registro")
        self.assertNotIn("observables", fuente["contenido"])


class ExpedienteConHipotesis(Expediente):
    """Expediente de SPEC-006 cuyos modelos citan su hipótesis (SPEC-005 R07)."""

    def modelo(self, eid, texto=None):
        ref = super().modelo(eid, texto) if texto else super().modelo(eid)
        if eid in self.hip:
            actual = self.reg.elemento(ref)
            nuevo = {k: actual[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
            nuevo["contenido"] = dict(nuevo["contenido"], hipotesis_refs=[self.hip[eid]])
            recibo = self.proponer(PERSONA, [nuevo])
            return recibo["elementos"][0]["ref"]
        return ref


@unittest.skipIf(pysd is None, "PySD no está instalado")
class SolicitudYContrasteSPEC005(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.certificado = bateria.ejecutar()
        cls._plantillas = tempfile.TemporaryDirectory()
        cls.plantillas = {}
        for codigo in ("MAQ", "AMB"):
            d = Path(cls._plantillas.name) / codigo
            x = ExpedienteConHipotesis(d, cls.certificado)
            mundo.instalar(x.reg)
            modelos = {"mod-maq@2": x.cfg("mod-maq@1", ("sup-m-capm@1", [2, 3]), ("sup-m-capp@1", [10])),
                       "mod-per@2": x.cfg("mod-per@1", ("sup-p-capm@1", [10]), ("sup-p-capp@1", [2, 3]))}
            datos = x.plan_datos(jornadas=(1,), intervenciones=["MAQ", "AMB"], modelos=modelos)
            datos["brazos"] = {m: BRAZOS for m in modelos}
            assert x.registrar_plan("plan", datos)["resultado"] == "registrado"
            assert not analisis.correr_plan(x.reg, x.ejecutor, "plan@1")
            assert analisis.envolventes(x.reg, "plan@1")["recibo"]["resultado"] == "registrado"
            cls.registrar_experimento(x, codigo)
            cls.plantillas[codigo] = d

    @classmethod
    def tearDownClass(cls):
        cls._plantillas.cleanup()

    @staticmethod
    def registrar_experimento(x, codigo, metricas=("entregados_total", "entregados_total"), version_hip=None):
        criterios = {k: {"nivel": "medio", "nota": f"Justificación de {k}"} for k in
                     ("capacidad_discriminante", "riesgo_personas", "reversibilidad", "tiempo", "consecuencias_error")}
        criterios["costo"] = {"nivel": "bajo", "nota": f"{mundo.MENU[codigo]} puntos según el menú del contrato"}
        exp = el("exp-01", "experimento", {"ambito": "campo", "intervencion": codigo, "hipotesis_refs": ["hip-maq@1", "hip-per@1"],
                                           "criterios": criterios,
                                           "revision_etica": {"nivel": "no_requerida", "nota": "mundo sintético, sin personas"}})
        recibo = x.proponer(PERSONA, [exp])
        exp_ref = recibo["elementos"][0]["ref"]
        preds = []
        for (hip, mod), metrica in zip((("hip-maq", "mod-maq"), ("hip-per", "mod-per")), metricas):
            hip_ref = version_hip.get(hip, f"{hip}@1") if version_hip else f"{hip}@1"
            preds.append(el(f"pred-{hip}", "prediccion", {"experimento_ref": exp_ref, "hipotesis_ref": hip_ref,
                                                          "enunciado": f"Predicción de {hip} para {codigo}",
                                                          "cifra_ref": f"env-plan-{hip}-{codigo.lower()}-{metrica}@1",
                                                          "sellada": False}))
        x.proponer(PERSONA, preds)

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def copia(self, codigo="MAQ"):
        destino = Path(self._tmp.name) / f"{codigo}-{next(_claves)}"
        shutil.copytree(self.plantillas[codigo], destino)
        x = ExpedienteConHipotesis.__new__(ExpedienteConHipotesis)
        x.reg = Registro.abrir(destino, compuertas=list(COMPUERTAS_V01),
                               contratos_extra=[contrato_spec003, analisis.contrato_spec006])
        mundo.instalar(x.reg)
        x.almacen = Almacen(x.reg.directorio)
        x.ejecutor = Ejecutor(x.reg, certificado=self.certificado)
        x.hip = {"mod-maq": "hip-maq@1", "mod-per": "hip-per@1"}
        return x

    def aprobar(self, x, fuente_ref, justificacion="Se aprueba entregar la solicitud al custodio", actor=PERSONA):
        d = el(f"dec-intervencion-{next(_claves)}", "decision", {"clase": "intervencion", "enunciado": "Entregar la solicitud",
                                                                  "justificacion": justificacion},
               {"procedencia": {"tipo": "derivado", "derivado_de": [fuente_ref]}, "incertidumbre": {"forma": "no_aplica"},
                "soporte": {"estado": "NO_APLICA"}})
        return x.reg.proponer(actor, x.reg.cabecera["id"], x.reg.revision, f"m{next(_claves)}", [d])

    def entregada(self, codigo="MAQ"):
        x = self.copia(codigo)
        sol = mundo.generar_solicitud(x.reg, COMPROMISO)
        justificacion = "Se aprueba; se reconoce la discriminación no prevista" if not sol["separados"] else "Se aprueba"
        self.assertEqual(self.aprobar(x, sol["fuente_ref"], justificacion)["resultado"], "registrado")
        return x, sol

    def codigo(self, funcion):
        with self.assertRaises(ErrorDeEntrega) as ctx:
            funcion()
        return {d["codigo"] for d in ctx.exception.diagnosticos}

    def intervalos(self, sol):
        return {p["mecanismo"]: (p["min"], p["max"]) for p in sol["solicitud"]["predicciones"]}

    # B07 [R08]
    def test_B07_solicitud_determinista(self):
        x = self.copia()
        sol = mundo.generar_solicitud(x.reg, COMPROMISO)
        datos = json.loads(sol["archivo"])
        self.assertEqual(set(datos), set(mundo.CAMPOS_SOLICITUD))
        self.assertEqual(hashlib.sha256(sol["archivo"]).hexdigest(), sol["sha256"])
        self.assertEqual(mundo.serializar_custodio(datos), sol["archivo"])
        self.assertEqual(mundo.generar_solicitud(x.reg, COMPROMISO)["sha256"], sol["sha256"])
        fuente = x.reg.elemento(sol["fuente_ref"])
        self.assertEqual(fuente["contenido"]["artefacto"]["sha256"], sol["sha256"])
        self.assertTrue(sol["separados"])

    # B08 [R07, R09]
    def test_B08_solicitudes_invalidas(self):
        base = {"case_id": COMPROMISO["case_id"], "experiment_id": "exp-01", "intervencion": "MAQ", "metrica": "entregados_total",
                "predicciones": [{"hipotesis_id": "hip-maq@1", "mecanismo": "MAQ", "min": 1, "max": 5},
                                 {"hipotesis_id": "hip-per@1", "mecanismo": "PER", "min": 0, "max": 0}]}
        variantes = {"mecanismos iguales": lambda s: s["predicciones"][1].update(mecanismo="MAQ"),
                     "min > max": lambda s: s["predicciones"][0].update(min=9),
                     "fuera de ±360": lambda s: s["predicciones"][0].update(max=361),
                     "campo de más": lambda s: s.update(extra=1)}
        for nombre, cambiar in variantes.items():
            with self.subTest(caso=nombre):
                s = copy.deepcopy(base)
                cambiar(s)
                self.assertEqual({d["codigo"] for d in mundo.validar_solicitud(s)}, {"SPEC005-SOLICITUD"})
        self.assertEqual(mundo.validar_solicitud(base), [])

        def con(preparar):
            x = self.copia()
            preparar(x)
            return self.codigo(lambda: mundo.generar_solicitud(x.reg, COMPROMISO))

        def metricas_distintas(x):
            p = x.reg.elemento("pred-hip-per@1")
            nuevo = {k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
            nuevo["contenido"] = dict(nuevo["contenido"], cifra_ref="env-plan-hip-per-maq-pendientes_final@1")
            x.proponer(PERSONA, [nuevo])

        def otra_intervencion(x):
            p = x.reg.elemento("pred-hip-per@1")
            nuevo = {k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
            nuevo["contenido"] = dict(nuevo["contenido"], cifra_ref="env-plan-hip-per-amb-entregados_total@1")
            x.proponer(PERSONA, [nuevo])

        def sin_cifra(x):
            p = x.reg.elemento("pred-hip-per@1")
            nuevo = {k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
            nuevo["contenido"] = {k: v for k, v in nuevo["contenido"].items() if k != "cifra_ref"}
            x.proponer(PERSONA, [nuevo])

        def otro_periodo(x):
            c = x.reg.elemento("env-plan-hip-per-maq-entregados_total@1")
            nueva = {k: c[k] for k in ("tipo", "motivo", "atributos", "contenido")}
            nueva["id"] = "env-otro-periodo"
            nueva["contenido"] = dict(nueva["contenido"], periodo={"inicio": 0, "fin": 30, "unidad_tiempo": "minuto"})
            self.assertEqual(x.reg.proponer(analisis.ACTOR, x.reg.cabecera["id"], x.reg.revision, f"m{next(_claves)}", [nueva])["resultado"], "registrado")
            p = x.reg.elemento("pred-hip-per@1")
            nuevo = {k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
            nuevo["contenido"] = dict(nuevo["contenido"], cifra_ref="env-otro-periodo@1")
            x.proponer(PERSONA, [nuevo])

        def otra_version_de_hipotesis(x):
            h = x.reg.elemento("hip-per@1")
            x.proponer(PERSONA, [{k: h[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")} | {"motivo": "Nueva versión", "contenido": dict(h["contenido"], enunciado=h["contenido"]["enunciado"] + " (revisada)")}])
            p = x.reg.elemento("pred-hip-per@1")
            nuevo = {k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
            nuevo["contenido"] = dict(nuevo["contenido"], hipotesis_ref="hip-per@2")
            x.proponer(PERSONA, [nuevo])

        def sin_experimento(x):
            pass

        casos = {"métricas distintas": metricas_distintas, "otra intervención": otra_intervencion, "sin cifra": sin_cifra,
                 "otro periodo": otro_periodo, "modelo de otra versión de la hipótesis": otra_version_de_hipotesis}
        for nombre, preparar in casos.items():
            with self.subTest(caso=nombre):
                self.assertEqual(con(preparar), {"SPEC005-SOLICITUD"})
        with self.subTest(caso="sin experimento"):
            x = self.copia()
            directorio = Path(self._tmp.name) / "vacio"
            vacio = Registro.crear(directorio, "vacio", "Vacío", MADUREZ)
            self.assertEqual(self.codigo(lambda: mundo.generar_solicitud(vacio, COMPROMISO)), {"SPEC005-SOLICITUD"})

    # B08b [R07]: una cifra de intervalo que no es una envolvente verificada de SPEC-006
    def test_B08b_cifra_sin_plan_no_es_envolvente(self):
        x = self.copia()
        c = x.reg.elemento("env-plan-hip-per-maq-entregados_total@1")
        corridas = [r for r in c["atributos"]["procedencia"]["derivado_de"] if r.startswith("corr-")]
        for nombre, actor in (("persona", PERSONA), ("motor de análisis", analisis.ACTOR)):
            with self.subTest(autor=nombre):
                x = self.copia()
                nueva = {k: c[k] for k in ("tipo", "motivo", "atributos", "contenido")}
                nueva = json.loads(json.dumps(nueva))
                nueva["id"] = f"cifra-seleccionada-{next(_claves)}"
                nueva["atributos"]["procedencia"]["derivado_de"] = corridas[:1]
                recibo = x.reg.proponer(actor, x.reg.cabecera["id"], x.reg.revision, f"m{next(_claves)}", [nueva])
                self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
                p = x.reg.elemento("pred-hip-per@1")
                pred = {k: p[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
                pred["contenido"] = dict(pred["contenido"], cifra_ref=recibo["elementos"][0]["ref"])
                x.proponer(PERSONA, [pred])
                self.assertEqual(self.codigo(lambda: mundo.generar_solicitud(x.reg, COMPROMISO)), {"SPEC005-SOLICITUD"})

    # B11b [R10]: versionar la aprobación no restaura el presupuesto
    def test_B11b_presupuesto_por_historial(self):
        x, sol = self.entregada()
        dec = next(vs[-1] for vs in x.reg.vista().versiones.values()
                   if vs[-1]["tipo"] == "decision" and vs[-1]["contenido"].get("clase") == "intervencion")
        nueva = {k: dec[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}
        nueva["contenido"] = dict(nueva["contenido"], clase="otra", enunciado="Decisión reclasificada")
        nueva["atributos"] = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                              "soporte": {"estado": "NO_APLICA"}}
        self.assertEqual(x.reg.proponer(PERSONA, x.reg.cabecera["id"], x.reg.revision, f"m{next(_claves)}", [nueva])["resultado"], "registrado")
        self.assertEqual(mundo.solicitud_entregada(x.reg)[0]["contenido"]["artefacto"]["sha256"], sol["sha256"])
        self.registrar_experimento(x, "AMB")
        otra = mundo.generar_solicitud(x.reg, COMPROMISO)
        recibo = self.aprobar(x, otra["fuente_ref"], "Se aprueba; se reconoce la discriminación no prevista")
        self.assertIn("SPEC005-PRESUPUESTO", {d["codigo"] for d in recibo["diagnosticos"]})

    # B09 [R09]
    def test_B09_intervalos_solapados(self):
        x = self.copia("AMB")
        sol = mundo.generar_solicitud(x.reg, COMPROMISO)
        self.assertFalse(sol["separados"])
        self.assertIn(mundo.NO_PREVISTA, x.reg.elemento(sol["fuente_ref"])["contenido"]["cobertura"])
        recibo = self.aprobar(x, sol["fuente_ref"], "Se aprueba")
        self.assertIn("SPEC005-APROBACION", {d["codigo"] for d in recibo["diagnosticos"]})
        self.assertEqual(self.aprobar(x, sol["fuente_ref"], "Se aprueba; se reconoce la discriminación no prevista")["resultado"], "registrado")

    # B10 [R10]
    def test_B10_aprobacion_solo_por_persona(self):
        x = self.copia()
        sol = mundo.generar_solicitud(x.reg, COMPROMISO)
        recibo = self.aprobar(x, sol["fuente_ref"], actor=LLM)
        self.assertIn("SPEC005-APROBACION", {d["codigo"] for d in recibo["diagnosticos"]})
        self.assertIsNone(mundo.solicitud_entregada(x.reg))

    # B11 [R10]
    def test_B11_presupuesto_unico(self):
        x, sol = self.entregada()
        self.registrar_experimento(x, "AMB")
        otra = mundo.generar_solicitud(x.reg, COMPROMISO)
        self.assertNotEqual(otra["sha256"], sol["sha256"])
        recibo = self.aprobar(x, otra["fuente_ref"], "Se aprueba; se reconoce la discriminación no prevista")
        self.assertIn("SPEC005-PRESUPUESTO", {d["codigo"] for d in recibo["diagnosticos"]})

    # B12, B13 [R12, R15]
    def test_B12_B13_e4_invalidos(self):
        x, sol = self.entregada()
        imp = Importador(x.reg, COMPROMISO)
        s, sha = sol["solicitud"], sol["sha256"]
        res, csv_ok = e4(s, sha, 50)
        casos = {
            "otro hash": (e4(s, "0" * 64, 50)[0], csv_ok, "SPEC005-ENTREGA"),
            "otra métrica": (e4(s, sha, 50, metrica="pendientes_final")[0], csv_ok, "SPEC005-ENTREGA"),
            "otra jornada": (e4(s, sha, 50, jornada=5)[0], csv_ok, "SPEC005-ENTREGA"),
            "delta que no cuadra": (e4(s, sha, 50, delta_observado=49)[0], csv_ok, "SPEC005-ENTREGA"),
            "CSV distinto de los agregados": (res, e4(s, sha, 40)[1], "SPEC005-ENTREGA"),
            "brazo sin balance": (res, csv_ok.replace(b"referencia,6,30,10,", b"referencia,6,30,11,"), None),
        }
        for nombre, (r, c, esperado) in casos.items():
            with self.subTest(caso=nombre):
                codigos = self.codigo(lambda: imp.importar_e4(r, c, FENOMENOS))
                self.assertTrue(codigos <= {"SPEC005-ENTREGA", "SPEC005-COHERENCIA"} and codigos, codigos)
                if esperado:
                    self.assertEqual(codigos, {esperado})
        # Brazos con llegadas distintas (y cada uno coherente): SPEC005-COHERENCIA.
        a, e, p = brazo(10, 0)
        a2 = list(a)
        a2[59], e2_ = 9, list(e)
        e2_[59] = e[59] - 1
        filas = [f"referencia,6,{m},{a[m]},{e[m]},{p[m]}\n" for m in range(60)]
        filas += [f"intervencion,6,{m},{a2[m]},{e2_[m]},{p[m]}\n" for m in range(60)]
        distintas = ("brazo,jornada,minuto,pedidos_aceptados,entregados,pendientes_fin\n" + "".join(filas)).encode()
        self.assertEqual(self.codigo(lambda: imp.importar_e4(res, distintas, FENOMENOS)), {"SPEC005-COHERENCIA"})

    def contraste(self, codigo, delta):
        x, sol = self.entregada(codigo)
        Importador(x.reg, COMPROMISO).importar_e4(*e4(sol["solicitud"], sol["sha256"], delta), FENOMENOS)
        recibo = mundo.contrastar_e4(x.reg)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        estados = {}
        for item in recibo["elementos"]:
            c = x.reg.elemento(item["ref"])["contenido"]
            estados[c["hipotesis_ref"]] = (c["estado"], c["discriminante"], c["nota"])
        return x, sol, estados

    # B14a, B14b, B14c [R13]
    def test_B14_contraste_con_intervalos_separados(self):
        x = self.copia()
        iv = self.intervalos(mundo.generar_solicitud(x.reg, COMPROMISO))
        (a, b), (c, d) = iv["PER"], iv["MAQ"]  # PER = [0, 0] < MAQ
        self.assertLess(b, c)
        casos = [(a, "hip-per@1"), (b, "hip-per@1"), (c, "hip-maq@1"), (d, "hip-maq@1")]
        for delta, compatible in casos:
            with self.subTest(delta=delta):
                _, _, estados = self.contraste("MAQ", delta)
                for hip, (estado, disc, _) in estados.items():
                    self.assertEqual((estado, disc), ("compatible" if hip == compatible else "contradicho", True))
        for delta in ((b + c) // 2 if c - b > 1 else None, d + 1, a - 1):
            if delta is None:
                continue
            with self.subTest(delta=delta):
                _, _, estados = self.contraste("MAQ", delta)
                self.assertEqual({e[:2] for e in estados.values()}, {("contradicho", False)})
                for _, _, nota in estados.values():
                    self.assertIn("fallaron las dos predicciones", nota)
                    self.assertIn("no demuestra por sí sola", nota)

    # B14d [R13]
    def test_B14d_intervalos_solapados(self):
        x = self.copia("AMB")
        iv = self.intervalos(mundo.generar_solicitud(x.reg, COMPROMISO))
        comun = max(iv["MAQ"][0], iv["PER"][0])
        self.assertLessEqual(comun, min(iv["MAQ"][1], iv["PER"][1]))
        _, _, estados = self.contraste("AMB", int(comun))
        self.assertEqual({e[:2] for e in estados.values()}, {("compatible", False)})
        for _, _, nota in estados.values():
            self.assertIn("indeterminado", nota)

    # B14e, B14f [R13]
    def test_B14e_B14f_versiones_y_disposicion(self):
        x, sol = self.entregada()
        h = x.reg.elemento("hip-maq@1")
        x.proponer(PERSONA, [{k: h[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")} | {"motivo": "Versión posterior", "contenido": dict(h["contenido"], enunciado=h["contenido"]["enunciado"] + " (revisada)")}])
        Importador(x.reg, COMPROMISO).importar_e4(*e4(sol["solicitud"], sol["sha256"], 0), FENOMENOS)
        recibo = mundo.contrastar_e4(x.reg)
        hips = {x.reg.elemento(i["ref"])["contenido"]["hipotesis_ref"] for i in recibo["elementos"]}
        self.assertEqual(hips, {"hip-maq@1", "hip-per@1"})
        for item in recibo["elementos"]:
            ev = x.reg.elemento(item["ref"])
            self.assertIn("cifra-e4-delta@1", ev["contenido"]["base_refs"])
            self.assertTrue(any(r.startswith("env-plan-") for r in ev["contenido"]["base_refs"]))
            self.assertTrue(any(r.startswith("pred-") for r in ev["contenido"]["base_refs"]))
        self.assertEqual(x.reg.elemento("hip-maq@2")["contenido"]["disposicion"], "activa")
        self.assertEqual(x.reg.elemento("hip-per@1")["contenido"]["disposicion"], "activa")

    # B15 [R14]
    def test_B15_sin_identificacion_discriminante(self):
        x, _, _ = self.contraste("MAQ", 0)
        texto = json.dumps(x.reg.exportar(), ensure_ascii=False).lower()
        self.assertNotIn("identificación discriminante", texto)


if __name__ == "__main__":
    unittest.main()
