"""Prueba integral del corte A (pasos 1 a 6) con fixtures de desarrollo.

Todo lo que viene "del mundo" se fabrica aquí: un mundo de prueba con capacidades inventadas, generado
con la semántica pública del contrato. No es el mundo reservado caf-411eee5c4607 ni lo aproxima; solo
ejercita el recorrido completo con los contratos instalados. El paso 7 queda pendiente de SPEC-007.
Uso: python -m unittest tests.test_corte_a -v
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
    from buffalo_lab import analisis, compuerta_modelos, mundo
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
_claves = itertools.count()

# Mundo de prueba fabricado (no es el reservado): capacidad de máquina 3 y de personal 10.
_rnd = random.Random(7007)
LLEGADAS = {j: [_rnd.randint(1, 7) for _ in range(60)] for j in range(1, 7)}
VERDAD = {"maquina": 3, "personal": 10}
MENU_CAMBIOS = {"REF": (0, 0), "MAQ": (2, 0), "PER": (0, 2), "AMB": (2, 2)}


def capacidad(intervencion="REF"):
    dm, dp = MENU_CAMBIOS[intervencion]
    return min(VERDAD["maquina"] + dm, VERDAD["personal"] + dp)


def e1_csv():
    return ("jornada,minuto,pedidos_aceptados\n" + "".join(f"{j},{m},{a}\n" for j in range(1, 6)
                                                            for m, a in enumerate(LLEGADAS[j]))).encode()


def e2_csv():
    filas = []
    for j in range(1, 6):
        e, p = simular_brazo(LLEGADAS[j], [capacidad()] * 60)
        filas += [f"{j},{m},{int(e[m])},{int(p[m])}\n" for m in range(60)]
    return ("jornada,minuto,entregados,pendientes_fin\n" + "".join(filas)).encode()


def e4(solicitud, sha):
    """El custodio de prueba ejecuta la solicitud en la jornada 6 del mundo fabricado."""
    brazos = {"referencia": simular_brazo(LLEGADAS[6], [capacidad()] * 60),
              "intervencion": simular_brazo(LLEGADAS[6], [capacidad(solicitud["intervencion"])] * 60)}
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


@unittest.skipIf(pysd is None, "PySD no está instalado")
class CorteA(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.certificado = bateria.ejecutar()
        self.dir = Path(self._tmp.name) / "expediente"
        self.reg = self.abrir(crear=True)

    def abrir(self, crear=False):
        kw = dict(compuertas=list(COMPUERTAS_V01), contratos_extra=[contrato_spec003, analisis.contrato_spec006])
        reg = (Registro.crear(self.dir, "corte-a-prueba", "Corte A con fixtures", MADUREZ, **kw) if crear
               else Registro.abrir(self.dir, **kw))
        compuerta_modelos.instalar(reg, self.certificado)
        mundo.instalar(reg)
        return reg

    def proponer(self, actor, elementos):
        recibo = self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"a{next(_claves)}", elementos)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return [e["ref"] for e in recibo["elementos"]]

    def confirmar(self, *refs):
        """El investigador confirma lo que formuló la función LLM."""
        nuevas = []
        for ref in refs:
            recibo = self.reg.reevaluar(PERSONA, self.reg.cabecera["id"], self.reg.revision, f"a{next(_claves)}", ref)
            self.assertEqual(recibo["elementos"][0]["admision"], "admitido", (ref, recibo))
            nuevas.append(recibo["elementos"][0]["ref"])
        return nuevas

    def test_recorrido_completo(self):
        reg, compromiso = self.reg, json.loads((PUBLICO / "E0_compromiso.json").read_bytes())
        imp = mundo.Importador(reg, compromiso)

        # Paso 1: E0, sistema, pregunta e hipótesis (la función LLM formula, el investigador confirma).
        imp.importar_e0((PUBLICO / "SPEC-005-CONTRATO-PUBLICO.md").read_bytes(), (PUBLICO / "E0_compromiso.json").read_bytes())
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
        self.assertTrue(all(reg.admision(r) == "pendiente" for r in refs))
        V = {r.split("@")[0]: r for r in self.confirmar(*refs)}  # versión confirmada de cada elemento

        # Paso 2: supuestos y modelos ejecutables, admitidos por la compuerta de SPEC-002.
        sup = [supuesto("sup-m-capm", "fen-cap-m@1", intervalo=(2, 4)), supuesto("sup-m-capp", "fen-cap-p@1", valor=10),
               supuesto("sup-p-capm", "fen-cap-m@1", valor=10), supuesto("sup-p-capp", "fen-cap-p@1", intervalo=(2, 4)),
               supuesto("sup-inc-m", "fen-inc-m@1", intervalo=(0, 2)), supuesto("sup-inc-p", "fen-inc-p@1", intervalo=(0, 2))]
        V.update({r.split("@")[0]: r for r in self.confirmar(*self.proponer(LLM, sup))})
        sha = Almacen(reg.directorio).guardar(MDL.encode())
        modelos = []
        for eid, hip, sups in (("mod-maq", V["hip-maq"], [V["sup-m-capm"], V["sup-m-capp"]]),
                               ("mod-per", V["hip-per"], [V["sup-p-capm"], V["sup-p-capp"]])):
            modelos.append(el(eid, "modelo", {"rama": "prototipo", "via_origen": "edicion", "hipotesis_refs": [hip],
                                              "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "vensim"},
                                              "supuesto_refs": sups + [V["sup-inc-m"], V["sup-inc-p"]], "variables": VARIABLES,
                                              "mecanismos_declarados": COLAS}))
        refs = self.confirmar(*self.proponer(LLM, modelos))
        V.update({r.split("@")[0]: r for r in refs})
        for r in refs:
            verifs = {x["verificador"]: x["resultado"] for x in reg.elemento(r)["admision"]["verificaciones"] if "verificador" in x}
            self.assertEqual((verifs["modelo_integridad"], verifs["modelo_conformidad"]), ("pasa", "pasa"))

        # Paso 3: E1 por el canal importador.
        imp.importar_e1(e1_csv(), FENOMENOS_OBS)
        self.assertEqual(reg.admision("fuente-e1-pos@1"), "admitido")

        # Plan de exploración (formulado por la función LLM).
        cfg = {}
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
        self.assertEqual(datos["conteo"], {"reproduccion": 30, "prediccion": 120})
        sha_plan = Almacen(reg.directorio).guardar(json.dumps(datos, sort_keys=True).encode())
        usados = sorted(set(cfg) | {"fuente-e1-pos@1"} | {V[s["id"]] for s in sup})
        (plan_ref,) = self.proponer(LLM, [el("plan", "decision", {
            "clase": "avance", "enunciado": f"Plan de exploración: {datos['conteo']}",
            "justificacion": "Extremos y punto medio de cada supuesto acotado; las cinco jornadas observadas; todo el menú",
            "artefacto": {"localizador": f"artefactos/{sha_plan}", "sha256": sha_plan, "formato": "json"}}, derivado(*usados))])
        ejecutor = Ejecutor(reg, certificado=self.certificado)
        self.assertEqual(analisis.correr_plan(reg, ejecutor, plan_ref), {})

        # Paso 4: qué distingue E1; necesidad de información; E2; contraste de reproducción.
        aporte = analisis.aporte(reg, plan_ref, "fuente-e1-pos@1")
        self.assertEqual(aporte["distinguen"], [])
        evals_e1 = [e["ref"] for e in aporte["recibo"]["elementos"]]
        self.assertEqual({reg.elemento(r)["contenido"]["estado"] for r in evals_e1}, {"insuficiente"})
        (necesidad,) = self.proponer(LLM, [el("dec-necesidad", "decision", {
            "clase": "avance", "enunciado": "Faltan observaciones de flujo y de cola",
            "justificacion": "E1 solo informa entradas: ninguna hipótesis se distingue"}, derivado(*evals_e1))])
        self.proponer(PERSONA, [el("dec-confirma-e2", "decision", {"clase": "avance", "enunciado": "Pedir E2",
                                                                    "justificacion": "Necesidad revisada"}, derivado(necesidad))])
        imp.importar_e2(e2_csv(), FENOMENOS_OBS)
        recibo = analisis.contrastar(reg, plan_ref, "fuente-e2-flujo@1")
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        evals_e2 = {reg.elemento(e["ref"])["contenido"]["hipotesis_ref"]: reg.elemento(e["ref"])["contenido"] for e in recibo["elementos"]}
        for c in evals_e2.values():
            self.assertIn("no identifica el mecanismo", c["nota"])
        if all(c["estado"] == "compatible" for c in evals_e2.values()):
            self.assertTrue(all(c["discriminante"] is False for c in evals_e2.values()))

        # Paso 5: envolventes, tabla, experimento, predicciones y solicitud aprobada.
        env = analisis.envolventes(reg, plan_ref)
        self.assertEqual(env["omitidas"], [])
        filas = analisis.tabla(reg, plan_ref)
        candidatas = [f for f in filas if f["separadas"]]
        self.assertTrue(candidatas, "la tabla debe ofrecer al menos una intervención con envolventes separadas")
        elegida = min(candidatas, key=lambda f: (f["costo"], f["intervencion"], f["metrica"]))
        codigo, metrica = elegida["intervencion"], elegida["metrica"]
        criterios = {k: {"nivel": "medio", "nota": f"Ver la tabla de discriminabilidad: {k}"} for k in
                     ("capacidad_discriminante", "riesgo_personas", "reversibilidad", "tiempo", "consecuencias_error")}
        criterios["capacidad_discriminante"] = {"nivel": "alto", "nota": f"Envolventes separadas en {metrica}"}
        criterios["costo"] = {"nivel": "bajo", "nota": f"{mundo.MENU[codigo]} puntos según el menú del contrato"}
        (exp_ref,) = self.proponer(LLM, [el("exp-01", "experimento", {
            "ambito": "campo", "intervencion": codigo, "hipotesis_refs": [V["hip-maq"], V["hip-per"]], "criterios": criterios,
            "revision_etica": {"nivel": "no_requerida", "nota": "mundo sintético, sin personas"}})])
        (exp_ref,) = self.confirmar(exp_ref)
        preds = [el(f"pred-{h}", "prediccion", {"experimento_ref": exp_ref, "hipotesis_ref": V[h],
                                                "enunciado": f"Intervalo de {metrica} para {codigo} según {h}",
                                                "cifra_ref": elegida["envolventes"][V[h]]["cifra_ref"], "sellada": False})
                 for h in ("hip-maq", "hip-per")]
        self.proponer(LLM, preds)
        sol = mundo.generar_solicitud(reg, compromiso)
        self.assertTrue(sol["separados"])
        self.assertEqual(hashlib.sha256(sol["archivo"]).hexdigest(), sol["sha256"])
        self.proponer(PERSONA, [el("dec-intervencion", "decision", {"clase": "intervencion", "enunciado": "Entregar solicitud.json",
                                                                     "justificacion": "Intervalos separados al menor costo"},
                                   derivado(sol["fuente_ref"]))])
        revision_solicitud = reg.revision

        # Paso 6: E4 del custodio de prueba y contraste automático.
        imp.importar_e4(*e4(sol["solicitud"], sol["sha256"]), FENOMENOS_OBS)
        recibo = mundo.contrastar_e4(reg)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        contraste = {reg.elemento(e["ref"])["contenido"]["hipotesis_ref"]: reg.elemento(e["ref"])["contenido"] for e in recibo["elementos"]}
        delta = reg.elemento("cifra-e4-delta@1")["contenido"]["valor"]
        for p in sol["solicitud"]["predicciones"]:
            dentro = p["min"] <= delta <= p["max"]
            self.assertEqual(contraste[p["hipotesis_id"]]["estado"], "compatible" if dentro else "contradicho")
        self.assertEqual(sum(c["estado"] == "compatible" for c in contraste.values()) == 1,
                         all(c["discriminante"] for c in contraste.values()))

        # Garantías transversales.
        reabierto = self.abrir()  # la cadena de hashes se verifica al abrir
        self.assertEqual(reabierto.revision, reg.revision)
        pred_rev = max(reg.vista().revision_de[f"pred-{h}@1"] for h in ("hip-maq", "hip-per"))
        self.assertLess(pred_rev, reg.vista().revision_de[sol["fuente_ref"]])
        self.assertLess(reg.vista().revision_de[sol["fuente_ref"]], revision_solicitud + 1)
        e4_sha = reg.elemento("fuente-e4-resultado@1")["contenido"]["artefacto"]["sha256"]
        self.assertEqual(json.loads(Almacen(reg.directorio).leer(e4_sha))["prediccion_sha256"], sol["sha256"])
        for corrida in reg.vigentes("corrida"):
            self.assertIn(plan_ref, corrida["atributos"]["procedencia"]["derivado_de"])
        self.assertNotIn("identificación discriminante", json.dumps(reg.exportar(), ensure_ascii=False).lower())
        self.reporte = {"intervencion": codigo, "metrica": metrica, "delta": delta,
                        "estados": {h: c["estado"] for h, c in contraste.items()},
                        "e2": {h: c["estado"] for h, c in evals_e2.items()}}
        print("\nCorte A con fixtures:", json.dumps(self.reporte, ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
