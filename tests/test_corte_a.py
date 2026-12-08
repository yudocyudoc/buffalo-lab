"""Prueba integral del corte A (pasos 1 a 7) con fixtures de desarrollo.

Todo lo que viene "del mundo" se fabrica aquí: un mundo de prueba con capacidades inventadas, generado con
la semántica pública del contrato. No es el mundo reservado caf-411eee5c4607 ni lo aproxima. El recorrido se
repite con el mecanismo verdadero intercambiado (máquina o personal), y los resultados esperados se
comprueban de forma explícita: resultan de las reglas aplicadas a ese mundo de prueba, no de la
implementación. Uso: python -m unittest tests.test_corte_a -v
"""
import hashlib
import itertools
import json
import random
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria
from buffalo_lab.conformidad.semantica import simular_brazo
from buffalo_lab.registro import COMPUERTAS_V01, Registro

try:
    import pysd  # noqa: F401
    from buffalo_lab import analisis, compuerta_modelos, informe, mundo
    from buffalo_lab.ejecutor import Almacen, Ejecutor, contrato_spec003
except ImportError:  # pragma: no cover
    pysd = None

RAIZ = Path(__file__).resolve().parent.parent
PUBLICO = RAIZ / "mundos" / "caf-411eee5c4607" / "publico"
PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}
MADUREZ = {"nivel_actual": 2, "nivel_objetivo": 4, "afecta_personas": False}
NA = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}
MDL = bateria.MODELO.read_text(encoding="utf-8")
MENU_CAMBIOS = {"REF": (0, 0), "MAQ": (2, 0), "PER": (0, 2), "AMB": (2, 2)}
_claves = itertools.count()

_rnd = random.Random(7007)
LLEGADAS = {j: [_rnd.randint(1, 7) for _ in range(60)] for j in range(1, 7)}  # fabricadas, no del mundo
MUNDOS = {"MAQ": {"maquina": 3, "personal": 10}, "PER": {"maquina": 10, "personal": 3}}  # mundos de prueba inventados


class MundoDePrueba:
    """Custodio de prueba: genera E1, E2 y E4 con capacidades inventadas y la semántica pública."""

    def __init__(self, verdad):
        self.verdad = verdad

    def capacidad(self, intervencion="REF"):
        dm, dp = MENU_CAMBIOS[intervencion]
        return min(self.verdad["maquina"] + dm, self.verdad["personal"] + dp)

    def e1(self):
        return ("jornada,minuto,pedidos_aceptados\n" + "".join(f"{j},{m},{a}\n" for j in range(1, 6)
                                                                for m, a in enumerate(LLEGADAS[j]))).encode()

    def e2(self):
        filas = []
        for j in range(1, 6):
            e, p = simular_brazo(LLEGADAS[j], [self.capacidad()] * 60)
            filas += [f"{j},{m},{int(e[m])},{int(p[m])}\n" for m in range(60)]
        return ("jornada,minuto,entregados,pendientes_fin\n" + "".join(filas)).encode()

    def brazos_e4(self, intervencion):
        return {"referencia": simular_brazo(LLEGADAS[6], [self.capacidad()] * 60),
                "intervencion": simular_brazo(LLEGADAS[6], [self.capacidad(intervencion)] * 60)}

    def e4(self, solicitud, sha):
        brazos = self.brazos_e4(solicitud["intervencion"])
        filas = [f"{b},6,{m},{LLEGADAS[6][m]},{int(e[m])},{int(p[m])}\n" for b, (e, p) in brazos.items() for m in range(60)]
        ag = {b: {"entregados_total": int(sum(e)), "pendientes_final": int(p[59]), "pendientes_maximo": int(max(p))}
              for b, (e, p) in brazos.items()}
        m = solicitud["metrica"]
        resultado = {"case_id": solicitud["case_id"], "experiment_id": solicitud["experiment_id"],
                     "intervencion": solicitud["intervencion"], "prediccion_sha256": sha, "jornada": 6, "metrica": m,
                     "referencia": ag["referencia"], "intervencion_resultados": ag["intervencion"],
                     "delta_observado": ag["intervencion"][m] - ag["referencia"][m], "unidad": "pedidos",
                     "definicion_delta": "intervencion menos referencia"}
        return json.dumps(resultado).encode(), ("brazo,jornada,minuto,pedidos_aceptados,entregados,pendientes_fin\n"
                                                + "".join(filas)).encode()


def el(eid, tipo, contenido, atributos=None, motivo="Formulado en la investigación de prueba"):
    return {"id": eid, "tipo": tipo, "motivo": motivo, "atributos": atributos or NA, "contenido": contenido}


def derivado(*refs):
    return {"procedencia": {"tipo": "derivado", "derivado_de": list(refs)}, "incertidumbre": {"forma": "no_aplica"},
            "soporte": {"estado": "NO_APLICA"}}


def supuesto(eid, fen, valor=None, intervalo=None):
    inc = {"forma": "intervalo", "minimo": intervalo[0], "maximo": intervalo[1]} if intervalo else {"forma": "puntual"}
    c = {"enunciado": f"Supuesto {eid}", "fenomeno_ref": fen, "unidad": "pedidos/minuto"}
    if valor is not None:
        c["valor"] = valor
    return el(eid, "supuesto", c, {"procedencia": {"tipo": "declarado"}, "incertidumbre": inc,
                                   "soporte": {"estado": "BOUNDED" if intervalo else "ASSUMED"}})


def v(vid, nombre, tipo, fen=None, unidad="pedidos"):
    x = {"id": vid, "nombre": nombre, "tipo": tipo, "unidad": unidad}
    if fen:
        x["correspondencias"] = [{"fenomeno_ref": fen, "relacion": "representa"}]
    return x


VARIABLES = [
    v("v_acept", "Aceptados", "constante", "fen-acept@1", "pedidos/minuto"),
    v("v_capm", "Capacidad maquina", "constante", "fen-cap-m@1", "pedidos/minuto"),
    v("v_capp", "Capacidad personal", "constante", "fen-cap-p@1", "pedidos/minuto"),
    v("v_incm", "Incremento maquina", "constante", "fen-inc-m@1", "pedidos/minuto"),
    v("v_incp", "Incremento personal", "constante", "fen-inc-p@1", "pedidos/minuto"),
    v("v_pend_ref", "Pendientes ref", "stock", "fen-pendientes@1"), v("v_pend_int", "Pendientes int", "stock", "fen-pendientes@1"),
    v("v_ent_ref", "Entregados ref", "flujo", "fen-entregados@1", "pedidos/minuto"),
    v("v_ent_int", "Entregados int", "flujo", "fen-entregados@1", "pedidos/minuto"),
    v("v_acum_ref", "Entregados acumulados ref", "stock"), v("v_acum_int", "Entregados acumulados int", "stock"),
    v("v_max_ref", "Maximo pendientes ref", "stock"), v("v_max_int", "Maximo pendientes int", "stock"),
    v("v_d_ent", "Delta entregados total", "auxiliar", "fen-m-ent@1"),
    v("v_d_fin", "Delta pendientes final", "auxiliar", "fen-m-fin@1"),
    v("v_d_max", "Delta pendientes maximo", "auxiliar", "fen-m-max@1"),
]
COLAS = [{"mecanismo": "cola_de_servicio", "roles": {"pendientes": "v_pend_ref", "aceptados": "v_acept", "entregados": "v_ent_ref"}},
         {"mecanismo": "cola_de_servicio", "roles": {"pendientes": "v_pend_int", "aceptados": "v_acept", "entregados": "v_ent_int"}}]
BRAZOS = {"referencia": {"pendientes": "v_pend_ref", "entregados": "v_ent_ref"},
          "intervencion": {"pendientes": "v_pend_int", "entregados": "v_ent_int"}}
FENOMENOS_OBS = {"pedidos_aceptados": "fen-acept@1", "entregados": "fen-entregados@1", "pendientes_fin": "fen-pendientes@1"}


def abrir(directorio, certificado, crear=False):
    kw = dict(compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003, analisis.contrato_spec006])
    reg = (Registro.crear(directorio, "corte-a-prueba", "Corte A con fixtures", MADUREZ, **kw) if crear
           else Registro.abrir(directorio, **kw))
    compuerta_modelos.instalar(reg, certificado)
    mundo.instalar(reg)
    informe.instalar(reg)
    return reg


class Recorrido:
    """Los siete pasos del corte A. Claude formula como función LLM; el investigador confirma y decide."""

    def __init__(self, directorio, certificado, verdad, test):
        self.t, self.certificado, self.mundo = test, certificado, MundoDePrueba(verdad)
        self.dir = Path(directorio)
        self.reg = abrir(self.dir, certificado, crear=True)
        self.compromiso = json.loads((PUBLICO / "E0_compromiso.json").read_bytes())
        self.imp = mundo.Importador(self.reg, self.compromiso)
        self.V, self.r = {}, {}

    def proponer(self, actor, elementos):
        recibo = self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"a{next(_claves)}", elementos)
        self.t.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return [e["ref"] for e in recibo["elementos"]]

    def confirmar(self, *refs):
        nuevas = []
        for ref in refs:
            recibo = self.reg.reevaluar(PERSONA, self.reg.cabecera["id"], self.reg.revision, f"a{next(_claves)}", ref)
            self.t.assertEqual(recibo["elementos"][0]["admision"], "admitido", (ref, recibo))
            nuevas.append(recibo["elementos"][0]["ref"])
        self.V.update({x.split("@")[0]: x for x in nuevas})
        return nuevas

    def paso1(self):
        self.imp.importar_e0((PUBLICO / "SPEC-005-CONTRATO-PUBLICO.md").read_bytes(), (PUBLICO / "E0_compromiso.json").read_bytes())
        fen = [el(f, "fenomeno", {"nombre": n, "descripcion": n}) for f, n in
               (("fen-acept", "pedidos aceptados"), ("fen-entregados", "pedidos entregados por minuto"),
                ("fen-pendientes", "pedidos pendientes al cierre"), ("fen-cap-m", "capacidad de máquina"),
                ("fen-cap-p", "capacidad de personal"), ("fen-inc-m", "incremento de máquina"),
                ("fen-inc-p", "incremento de personal"), ("fen-m-ent", "entregados_total"),
                ("fen-m-fin", "pendientes_final"), ("fen-m-max", "pendientes_maximo"))]
        ficha = el("ficha-problema", "ficha_problema", {"fenomeno": "Servicio de pedidos", "resultado_a_modificar": "Pendientes",
                                                         "preguntas": ["¿Qué recurso restringe el servicio?"]})
        hips = [el("hip-maq", "hipotesis", {"enunciado": "La capacidad de máquina limita el servicio", "mecanismo_propuesto": "MAQ",
                                            "disposicion": "activa"}),
                el("hip-per", "hipotesis", {"enunciado": "La capacidad de personal limita el servicio", "mecanismo_propuesto": "PER",
                                            "disposicion": "activa"})]
        refs = self.proponer(LLM, fen + [ficha] + hips)
        self.t.assertTrue(all(self.reg.admision(x) == "pendiente" for x in refs))
        self.confirmar(*refs)

    def paso2(self):
        V = self.V
        self.sup = [supuesto("sup-m-capm", "fen-cap-m@1", intervalo=(2, 4)), supuesto("sup-m-capp", "fen-cap-p@1", valor=10),
                    supuesto("sup-p-capm", "fen-cap-m@1", valor=10), supuesto("sup-p-capp", "fen-cap-p@1", intervalo=(2, 4)),
                    supuesto("sup-inc-m", "fen-inc-m@1", intervalo=(0, 2)), supuesto("sup-inc-p", "fen-inc-p@1", intervalo=(0, 2))]
        self.confirmar(*self.proponer(LLM, self.sup))
        self.sha_mdl = Almacen(self.reg.directorio).guardar(MDL.encode())
        modelos = [self.modelo(eid, V[hip], [V[a], V[b]]) for eid, hip, a, b in
                   (("mod-maq", "hip-maq", "sup-m-capm", "sup-m-capp"), ("mod-per", "hip-per", "sup-p-capm", "sup-p-capp"))]
        for x in self.confirmar(*self.proponer(LLM, modelos)):
            verifs = {y["verificador"]: y["resultado"] for y in self.reg.elemento(x)["admision"]["verificaciones"]}
            self.t.assertEqual((verifs["modelo_integridad"], verifs["modelo_conformidad"]), ("pasa", "pasa"))

    def modelo(self, eid, hip, sups, rama="prototipo"):
        return el(eid, "modelo", {"rama": rama, "via_origen": "edicion", "hipotesis_refs": [hip],
                                  "artefacto": {"localizador": f"artefactos/{self.sha_mdl}", "sha256": self.sha_mdl, "formato": "vensim"},
                                  "supuesto_refs": sups + [self.V["sup-inc-m"], self.V["sup-inc-p"]], "variables": VARIABLES,
                                  "mecanismos_declarados": COLAS})

    def paso3(self):
        self.imp.importar_e1(self.mundo.e1(), FENOMENOS_OBS)
        self.t.assertEqual(self.reg.admision("fuente-e1-pos@1"), "admitido")
        V, cfg = self.V, {}
        for mod, hip, capm, capp in ((V["mod-maq"], V["hip-maq"], (V["sup-m-capm"], [2, 3, 4]), (V["sup-m-capp"], [10])),
                                     (V["mod-per"], V["hip-per"], (V["sup-p-capm"], [10]), (V["sup-p-capp"], [2, 3, 4]))):
            cfg[mod] = {"hipotesis_ref": hip, "entrada": "Aceptados",
                        "parametros": {"Capacidad maquina": {"origen": capm[0], "valores": capm[1]},
                                       "Capacidad personal": {"origen": capp[0], "valores": capp[1]}},
                        "intervencion": {"origenes": {"Incremento maquina": V["sup-inc-m"], "Incremento personal": V["sup-inc-p"]},
                                         "valores": {c: {"Incremento maquina": dm, "Incremento personal": dp}
                                                     for c, (dm, dp) in MENU_CAMBIOS.items()}}}
        perfiles = [{"fuente_ref": "fuente-e1-pos@1", "observable_id": "pedidos_aceptados", "jornada": j} for j in range(1, 6)]
        datos = analisis.construir_plan(cfg, perfiles, ["REF", "MAQ", "PER", "AMB"], {m: BRAZOS for m in cfg})
        self.t.assertEqual(datos["conteo"], {"reproduccion": 30, "prediccion": 120})
        sha_plan = Almacen(self.reg.directorio).guardar(json.dumps(datos, sort_keys=True).encode())
        usados = sorted(set(cfg) | {"fuente-e1-pos@1"} | {V[s["id"]] for s in self.sup})
        (self.plan,) = self.proponer(LLM, [el("plan", "decision", {
            "clase": "avance", "enunciado": f"Plan de exploración: {datos['conteo']}",
            "justificacion": "Extremos y punto medio de cada supuesto acotado; las cinco jornadas observadas; todo el menú",
            "artefacto": {"localizador": f"artefactos/{sha_plan}", "sha256": sha_plan, "formato": "json"}}, derivado(*usados))])
        self.t.assertEqual(analisis.correr_plan(self.reg, Ejecutor(self.reg, certificado=self.certificado), self.plan), {})

    def estados(self, recibo):
        return {self.reg.elemento(e["ref"])["contenido"]["hipotesis_ref"]: self.reg.elemento(e["ref"])["contenido"]
                for e in recibo["elementos"]}

    def paso4(self):
        aporte = analisis.aporte(self.reg, self.plan, "fuente-e1-pos@1")
        self.t.assertEqual(aporte["distinguen"], [])
        self.r["e1"] = self.estados(aporte["recibo"])
        (necesidad,) = self.proponer(LLM, [el("dec-necesidad", "decision", {
            "clase": "avance", "enunciado": "Faltan observaciones de flujo y de cola",
            "justificacion": "E1 solo informa entradas: ninguna hipótesis se distingue"},
            derivado(*[e["ref"] for e in aporte["recibo"]["elementos"]]))])
        self.proponer(PERSONA, [el("dec-confirma-e2", "decision", {"clase": "avance", "enunciado": "Pedir E2",
                                                                    "justificacion": "Necesidad revisada"}, derivado(necesidad))])
        self.imp.importar_e2(self.mundo.e2(), FENOMENOS_OBS)
        recibo = analisis.contrastar(self.reg, self.plan, "fuente-e2-flujo@1")
        self.t.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        self.r["e2"] = self.estados(recibo)

    def paso5(self):
        env = analisis.envolventes(self.reg, self.plan)
        self.t.assertEqual(env["omitidas"], [])
        self.r["tabla"] = filas = analisis.tabla(self.reg, self.plan)
        elegida = min((f for f in filas if f["separadas"]), key=lambda f: (f["costo"], f["intervencion"], f["metrica"]))
        codigo, metrica = elegida["intervencion"], elegida["metrica"]
        criterios = {k: {"nivel": "medio", "nota": f"Ver la tabla de discriminabilidad: {k}"} for k in
                     ("capacidad_discriminante", "riesgo_personas", "reversibilidad", "tiempo", "consecuencias_error")}
        criterios["capacidad_discriminante"] = {"nivel": "alto", "nota": f"Envolventes separadas en {metrica}"}
        criterios["costo"] = {"nivel": "bajo", "nota": f"{mundo.MENU[codigo]} puntos según el menú del contrato"}
        V = self.V
        (exp_ref,) = self.confirmar(*self.proponer(LLM, [el("exp-01", "experimento", {
            "ambito": "campo", "intervencion": codigo, "hipotesis_refs": [V["hip-maq"], V["hip-per"]], "criterios": criterios,
            "revision_etica": {"nivel": "no_requerida", "nota": "mundo sintético, sin personas"}})]))
        self.proponer(LLM, [el(f"pred-{h}", "prediccion", {"experimento_ref": exp_ref, "hipotesis_ref": V[h],
                                                           "enunciado": f"Intervalo de {metrica} para {codigo} según {h}",
                                                           "cifra_ref": elegida["envolventes"][V[h]]["cifra_ref"], "sellada": False})
                            for h in ("hip-maq", "hip-per")])
        self.sol = mundo.generar_solicitud(self.reg, self.compromiso)
        self.t.assertEqual(hashlib.sha256(self.sol["archivo"]).hexdigest(), self.sol["sha256"])
        self.proponer(PERSONA, [el("dec-intervencion", "decision", {"clase": "intervencion", "enunciado": "Entregar solicitud.json",
                                                                     "justificacion": "Intervalos separados al menor costo"},
                                   derivado(self.sol["fuente_ref"]))])
        self.r["elegida"] = (codigo, metrica)
        self.r["intervalos"] = {p["mecanismo"]: (p["min"], p["max"]) for p in self.sol["solicitud"]["predicciones"]}

    def paso6(self):
        self.imp.importar_e4(*self.mundo.e4(self.sol["solicitud"], self.sol["sha256"]), FENOMENOS_OBS)
        recibo = mundo.contrastar_e4(self.reg)
        self.t.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        self.r["e4"] = self.estados(recibo)
        self.r["delta"] = self.reg.elemento("cifra-e4-delta@1")["contenido"]["valor"]

    def paso7(self):
        """El investigador suspende la hipótesis contradicha, registra una versión nueva del modelo de la
        compatible y se informa. La versión nueva solo cambia un campo declarativo (`rama`) y conserva
        ecuaciones, supuestos y parámetros: demuestra versionado y readmisión por la compuerta de SPEC-002,
        no una revisión matemática sustantiva del modelo."""
        V, contradicha, compatible = self.V, None, None
        for hip_ref, c in self.r["e4"].items():
            if c["estado"] == "contradicho":
                contradicha = hip_ref
            else:
                compatible = hip_ref
        h = self.reg.elemento(contradicha)
        self.r["suspendida"] = self.proponer(PERSONA, [el(h["id"], "hipotesis", dict(h["contenido"], disposicion="suspendida"),
                                                          motivo="Contradicha por el contraste de E4; se conserva suspendida")])[0]
        mod_id = {V["hip-maq"]: "mod-maq", V["hip-per"]: "mod-per"}[compatible]
        anterior = self.reg.elemento(V[mod_id])
        nuevo = self.modelo(mod_id, compatible, anterior["contenido"]["supuesto_refs"][:2], rama="poc")
        self.r["modelo_versionado"] = self.proponer(PERSONA, [nuevo])[0]
        self.r["informe"] = informe.registrar(self.reg)


@unittest.skipIf(pysd is None, "PySD no está instalado")
class CorteA(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.certificado = bateria.ejecutar()

    def recorrer(self, mecanismo):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        r = Recorrido(Path(tmp.name) / "expediente", self.certificado, MUNDOS[mecanismo], self)
        for paso in (r.paso1, r.paso2, r.paso3, r.paso4, r.paso5, r.paso6, r.paso7):
            paso()
        return r

    def comprobar(self, r, verdadera):
        V, reg = r.V, r.reg
        rival = {"MAQ": "PER", "PER": "MAQ"}[verdadera]
        hip = {"MAQ": V["hip-maq"], "PER": V["hip-per"]}
        # Paso 4: E1 no distingue; E2 se reproduce con ambas hipótesis (equivalencia observacional).
        self.assertEqual({(c["estado"], c["discriminante"]) for c in r.r["e1"].values()}, {("insuficiente", False)})
        self.assertEqual({(c["estado"], c["discriminante"]) for c in r.r["e2"].values()}, {("compatible", False)})
        # Paso 5: la intervención más barata con envolventes separadas es PER sobre entregados_total.
        self.assertEqual(r.r["elegida"], ("PER", "entregados_total"))
        self.assertEqual(r.r["intervalos"]["MAQ"], (0.0, 0.0))  # +2 de personal no cambia nada si limita la máquina
        self.assertGreater(r.r["intervalos"]["PER"][0], 0)
        # Paso 6: delta observado igual al que da la semántica pública en el mundo de prueba.
        brazos = r.mundo.brazos_e4("PER")
        esperado = sum(brazos["intervencion"][0]) - sum(brazos["referencia"][0])
        self.assertEqual(r.r["delta"], esperado)
        self.assertEqual(r.r["e4"][hip[verdadera]]["estado"], "compatible")
        self.assertEqual(r.r["e4"][hip[rival]]["estado"], "contradicho")
        self.assertTrue(all(c["discriminante"] for c in r.r["e4"].values()))
        # Paso 7: versiones anteriores disponibles, versionado y readmisión del modelo (no una revisión
        # matemática) e informe con cada afirmación citada.
        self.assertEqual(reg.elemento(r.r["suspendida"])["contenido"]["disposicion"], "suspendida")
        self.assertEqual(reg.elemento(hip[rival])["contenido"]["disposicion"], "activa")  # la versión anterior sigue ahí
        self.assertEqual(reg.admision(r.r["modelo_versionado"]), "admitido")
        nuevo, viejo = reg.elemento(r.r["modelo_versionado"]), reg.historial(r.r["modelo_versionado"].split("@")[0])[0]
        self.assertEqual({k for k in nuevo["contenido"] if nuevo["contenido"][k] != viejo["contenido"].get(k)}, {"rama"})
        texto = r.r["informe"]["texto"]
        self.assertEqual(reg.admision(r.r["informe"]["fuente_ref"]), "admitido")
        self.assertEqual([l[3:] for l in texto.splitlines() if l.startswith("## ")], list(informe.SECCIONES))
        self.assertEqual(informe.verificar(texto, reg.vista(), reg.revision), [])
        seccion7 = texto.split("## 7.")[1]
        self.assertIn(f"pasa a {r.r['suspendida']}", seccion7)
        self.assertIn(f"pasa a {r.r['modelo_versionado']}", seccion7)
        # Garantías transversales.
        self.assertEqual(abrir(r.dir, self.certificado).revision, reg.revision)  # la cadena se verifica al abrir
        vista = reg.vista()
        self.assertLess(max(vista.revision_de[f"pred-{h}@1"] for h in ("hip-maq", "hip-per")), vista.revision_de[r.sol["fuente_ref"]])
        e4_sha = reg.elemento("fuente-e4-resultado@1")["contenido"]["artefacto"]["sha256"]
        self.assertEqual(json.loads(Almacen(reg.directorio).leer(e4_sha))["prediccion_sha256"], r.sol["sha256"])
        for corrida in reg.vigentes("corrida"):
            self.assertIn(r.plan, corrida["atributos"]["procedencia"]["derivado_de"])
        self.assertNotIn("identificación discriminante", json.dumps(reg.exportar(), ensure_ascii=False).lower())

    def test_mecanismo_verdadero_maquina(self):
        self.comprobar(self.recorrer("MAQ"), "MAQ")

    def test_mecanismo_verdadero_personal(self):
        self.comprobar(self.recorrer("PER"), "PER")


if __name__ == "__main__":
    unittest.main()
