"""Criterios de aceptación de SPEC-001 v0.3 (A01 a A31).

Uso: python -m unittest discover -s tests -v
"""
import copy
import itertools
import json
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.registro import (
    Compuerta, COMPUERTAS_V01, ErrorDeIntegridad, Registro, verificar_contenedor,
)
from buffalo_lab.validacion import validar

RAIZ = Path(__file__).resolve().parent.parent
EJEMPLO = json.loads((RAIZ / "examples" / "cafeteria-a-minimo.json").read_text(encoding="utf-8"))
POR_CLAVE = {f"{e['id']}@{e['version']}": e for e in EJEMPLO["elementos"]}

PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "gemma-4-26b"}
SIMLIN = {"clase": "motor", "id": "simlin"}

PLAN = [
    (PERSONA, ["fen-pedidos-pendientes@1", "fen-llegadas@1", "fen-tiempo-preparacion@1", "fs-cafeteria@1", "fp-colas@1"]),
    (PERSONA, ["fp-colas@2"]),
    (PERSONA, ["fuente-pos@1", "obs-pos-demanda@1"]),
    (PERSONA, ["sup-tprep@1", "sup-llegadas@1", "hip-maquina@1", "hip-personal@1", "mod-h1@1", "mod-h2@1"]),
    (LLM, ["mod-b1@1"]),
    (SIMLIN, ["corr-h1-base@1", "cifra-cola-h1@1"]),
    (PERSONA, ["just-cifra-h1@1", "mod-h1@2"]),
    (PERSONA, ["eval-h1-empirica@1", "exp-redistribuir@1", "pred-h1@1", "pred-h2@1", "dec-experimento@1"]),
]


def prop(clave, **cambios):
    """Elemento propuesto a partir del ejemplo, sin los campos que asigna el registro."""
    el = {k: v for k, v in copy.deepcopy(POR_CLAVE[clave]).items() if k not in ("version", "registrado_en", "autor", "admision")}
    el.update(cambios)
    return el


def reloj(inicio=0):
    contador = itertools.count(inicio)
    return lambda: f"2026-12-08T{next(contador) // 60:02d}:{next(contador) % 60:02d}:00Z"


_claves = itertools.count()


class Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)

    def nuevo(self, afecta=False, compuertas=None, inicio=0, nombre="exp"):
        madurez = dict(EJEMPLO["madurez"], afecta_personas=afecta)
        return Registro.crear(Path(self._tmp.name) / nombre, EJEMPLO["id"], EJEMPLO["titulo"], madurez,
                              compuertas=list(compuertas or COMPUERTAS_V01), reloj=reloj(inicio))

    def proponer(self, reg, actor, elementos, clave=None, base=None):
        elementos = [prop(e) if isinstance(e, str) else e for e in elementos]
        return reg.proponer(actor, reg.cabecera["id"], reg.revision if base is None else base,
                            clave or f"k{next(_claves)}", elementos)

    def reevaluar(self, reg, actor, ref, clave=None):
        return reg.reevaluar(actor, reg.cabecera["id"], reg.revision, clave or f"k{next(_claves)}", ref)

    def plan(self, reg, hasta=len(PLAN)):
        for actor, claves in PLAN[:hasta]:
            recibo = self.proponer(reg, actor, claves)
            self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])

    def codigos(self, recibo):
        return {d["codigo"] for d in recibo["diagnosticos"] if d["nivel"] == "error"}

    def rechazado_con(self, recibo, codigo):
        self.assertEqual(recibo["resultado"], "rechazado_en_entrada")
        self.assertIn(codigo, self.codigos(recibo), recibo["diagnosticos"])


def compuerta_modelos(resultado):
    return Compuerta("prueba_modelos", {"modelo"}, "integridad", True, True,
                     lambda el, ctx: (resultado, f"compuerta de prueba: {resultado}"))


def supuesto_llm(eid="sup-f"):
    return prop("sup-llegadas@1", id=eid)


def modelo_con(eid, supuestos=None, hipotesis=None, derivado=None):
    el = prop("mod-h1@1", id=eid)
    el["contenido"].pop("supuesto_refs", None)
    el["contenido"].pop("hipotesis_refs", None)
    if supuestos:
        el["contenido"]["supuesto_refs"] = supuestos
    if hipotesis:
        el["contenido"]["hipotesis_refs"] = hipotesis
    el["atributos"]["procedencia"] = {"tipo": "derivado", "derivado_de": derivado} if derivado else {"tipo": "declarado"}
    return el


def corrida_y_cifra(modelo_ref, sufijo):
    corrida = prop("corr-h1-base@1", id=f"corr-{sufijo}")
    corrida["contenido"]["modelo_ref"] = modelo_ref
    corrida["atributos"]["procedencia"]["derivado_de"] = [modelo_ref]
    cifra = prop("cifra-cola-h1@1", id=f"cifra-{sufijo}")
    cifra["atributos"]["procedencia"]["corrida_ref"] = f"corr-{sufijo}@1"
    cifra["atributos"]["incertidumbre"] = {"forma": "puntual"}
    cifra["contenido"]["variable"]["modelo_ref"] = modelo_ref
    return corrida, cifra


def evaluacion_empirica(eid, base, estado="contradicho"):
    return {"id": eid, "tipo": "evaluacion_hipotesis", "motivo": "Contraste",
            "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": base},
                          "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"hipotesis_ref": "hip-maquina@1", "dimension": "empirica", "estado": estado, "base_refs": base}}


def decision(eid, clase, derivado=None):
    procedencia = {"tipo": "derivado", "derivado_de": derivado} if derivado else {"tipo": "declarado"}
    return {"id": eid, "tipo": "decision", "motivo": "Decisión",
            "atributos": {"procedencia": procedencia, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
            "contenido": {"clase": clase, "enunciado": "Decisión de prueba", "justificacion": "Prueba"}}


def hipotesis_caja():
    return {"id": "hip-caja", "tipo": "hipotesis", "motivo": "Hipótesis propuesta",
            "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                          "soporte": {"estado": "ASSUMED"}},
            "contenido": {"enunciado": "La caja limita el servicio en hora pico", "disposicion": "activa"}}


class CriteriosDeAceptacion(Base):

    def test_A01_lote_con_referencias_mutuas(self):
        reg = self.nuevo()
        recibo = self.proponer(reg, PERSONA, PLAN[0][1][:3] + PLAN[3][1])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        self.assertEqual(reg.revision, 1)
        estados = {e["ref"]: e["admision"] for e in recibo["elementos"]}
        self.assertEqual(len(estados), 9)
        self.assertTrue(all(ref.endswith("@1") for ref in estados))
        for ref in ("fen-llegadas@1", "sup-tprep@1", "hip-maquina@1"):
            self.assertEqual(estados[ref], "admitido")
        for ref in ("mod-h1@1", "mod-h2@1"):
            self.assertEqual(estados[ref], "pendiente")

    def test_A02_campos_reservados(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        for campo, valor in (("version", 7), ("autor", PERSONA)):
            recibo = self.proponer(reg, PERSONA, [prop("fp-colas@2", **{campo: valor})])
            self.rechazado_con(recibo, "SPEC001-CAMPO-RESERVADO")
        self.assertEqual(reg.revision, 1)

    def test_A03_referencia_inexistente_rechaza_todo_el_lote(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        malo = prop("sup-tprep@1")
        malo["contenido"]["fenomeno_ref"] = "fen-inexistente@1"
        recibo = self.proponer(reg, PERSONA, ["fp-colas@2", malo])
        self.rechazado_con(recibo, "C3")
        self.assertEqual(reg.revision, 1)
        self.assertEqual(len(reg.bitacora()), 1)

    def test_A04_entradas_mal_formadas(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        sin_id = prop("fp-colas@2")
        del sin_id["id"]
        contenido_lista = prop("fp-colas@2", contenido=[])
        for elementos in ("x", [], [1], [None, "a@1"], [sin_id], [contenido_lista], [{"id": "x"}]):
            recibo = reg.proponer(PERSONA, reg.cabecera["id"], reg.revision, f"k{next(_claves)}", elementos)
            self.assertEqual(recibo["resultado"], "rechazado_en_entrada", elementos)
            self.assertTrue(recibo["diagnosticos"])
        self.assertEqual(reg.revision, 1)

    def test_A05_sin_cambio(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.rechazado_con(self.proponer(reg, PERSONA, ["hip-maquina@1"]), "SPEC001-SIN-CAMBIO")

    def test_A06_A07_A08_rechazo_por_compuerta_y_dependencias(self):
        reg = self.nuevo(compuertas=COMPUERTAS_V01 + [compuerta_modelos("falla")])
        self.plan(reg, 4)
        recibo = self.proponer(reg, LLM, ["mod-b1@1"])
        self.assertEqual(recibo["resultado"], "registrado")
        self.assertEqual(reg.admision("mod-b1@1"), "rechazado")
        self.assertIn("falla", [v["resultado"] for v in reg.elemento("mod-b1@1")["admision"]["verificaciones"]])

        derivado = prop("sup-tprep@1", id="sup-derivado")
        derivado["atributos"]["procedencia"] = {"tipo": "derivado", "derivado_de": ["mod-b1@1"]}
        recibo = self.proponer(reg, PERSONA, [derivado])
        self.assertEqual(recibo["resultado"], "registrado")
        self.assertEqual(recibo["elementos"][0]["admision"], "rechazado")

        just = prop("just-cifra-h1@1", id="just-b")
        just["atributos"]["procedencia"] = {"tipo": "declarado"}
        just["contenido"] = {"antecedentes": ["mod-b1@1"], "consecuente": "hip-maquina@1"}
        self.rechazado_con(self.proponer(reg, PERSONA, [just]), "C7")

    def test_A09_sin_compuerta_de_admision_queda_pendiente(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.assertEqual(reg.admision("mod-h1@1"), "pendiente")
        verificadores = [v["verificador"] for v in reg.elemento("mod-h1@1")["admision"]["verificaciones"]]
        self.assertEqual(verificadores, ["dependencias"])

    def test_A10_A26_dictamen_por_persona_y_reevaluacion_por_llm(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.proponer(reg, LLM, [hipotesis_caja()])
        self.assertEqual(reg.admision("hip-caja@1"), "pendiente")
        modelo = modelo_con("mod-caja", hipotesis=["hip-caja@1"])
        self.assertEqual(self.proponer(reg, PERSONA, [modelo])["resultado"], "registrado")

        recibo = self.reevaluar(reg, PERSONA, "hip-caja@1")
        self.assertEqual(recibo["resultado"], "registrado")
        self.assertEqual(recibo["elementos"][0]["ref"], "hip-caja@2")
        self.assertEqual(reg.elemento("hip-caja@2")["autor"], PERSONA)
        self.assertEqual(reg.admision("hip-caja@1"), "admitido")
        self.assertNotIn({"limitacion": "pendiente", "origen": "hip-caja@1"}, reg.limitaciones("mod-caja@1")["limitaciones"])

        cita = prop("exp-redistribuir@1", id="exp-caja")
        cita["contenido"]["hipotesis_refs"] = ["hip-caja@1"]
        recibo = self.proponer(reg, PERSONA, [cita])
        self.assertNotIn("C11", {d["codigo"] for d in recibo["diagnosticos"]})

        # A26: la función LLM no puede repetir la confirmación, pero tampoco la revoca.
        revision = reg.revision
        recibo = self.reevaluar(reg, LLM, "hip-caja@2")
        self.assertEqual(recibo["resultado"], "sin_cambio")
        self.assertEqual(reg.revision, revision)
        self.assertEqual(reg.admision("hip-caja@2"), "admitido")

    def test_A11_reevaluar_sin_cambio(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        recibo = self.reevaluar(reg, LLM, "hip-maquina@1")
        self.assertEqual(recibo["resultado"], "sin_cambio")
        self.assertEqual(reg.revision, 4)

    def test_A12_concluyente_provisional(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.proponer(reg, LLM, [supuesto_llm()])
        self.proponer(reg, PERSONA, [modelo_con("mod-x", supuestos=["sup-f@1"], derivado=["sup-f@1"])])
        self.proponer(reg, SIMLIN, list(corrida_y_cifra("mod-x@1", "x")))
        recibo = self.proponer(reg, PERSONA, [evaluacion_empirica("eval-x", ["cifra-x@1"])])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        info = recibo["elementos"][0]
        self.assertEqual(info["condicion"], "provisional")
        self.assertIn({"limitacion": "ficticio", "origen": "sup-f@1"}, info["limitaciones"])
        self.assertIn({"limitacion": "pendiente", "origen": "sup-f@1"}, info["limitaciones"])

    def test_A13_concluyente_sobre_algo_rechazado(self):
        reg = self.nuevo(compuertas=COMPUERTAS_V01 + [compuerta_modelos("falla")])
        self.plan(reg, 4)
        self.proponer(reg, LLM, ["mod-b1@1"])
        corrida, _ = corrida_y_cifra("mod-b1@1", "b")
        self.assertEqual(self.proponer(reg, SIMLIN, [corrida])["resultado"], "registrado")
        self.rechazado_con(self.proponer(reg, PERSONA, [evaluacion_empirica("eval-b", ["corr-b@1"], "compatible")]),
                           "SPEC001-USO")

    def test_A14_A15_prediccion_despues_de_resultado(self):
        reg = self.nuevo()
        self.plan(reg)
        resultado = {"id": "res-1", "tipo": "resultado", "motivo": "Resultado",
                     "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                                   "soporte": {"estado": "NO_APLICA"}},
                     "contenido": {"experimento_ref": "exp-redistribuir@1", "descripcion": "Resultado de prueba"}}
        nueva_pred = prop("pred-h1@1", id="pred-tardia")

        # A15: resultado y predicción en el mismo lote.
        self.rechazado_con(self.proponer(reg, PERSONA, [resultado, nueva_pred]), "C6")

        # A14: la predicción apunta a una versión nueva del experimento.
        self.assertEqual(self.proponer(reg, PERSONA, [resultado])["resultado"], "registrado")
        exp2 = prop("exp-redistribuir@1")
        exp2["contenido"]["intervencion"] = "Redistribuir tareas durante dos horas pico"
        self.assertEqual(self.proponer(reg, PERSONA, [exp2])["resultado"], "registrado")
        nueva_pred["contenido"]["experimento_ref"] = "exp-redistribuir@2"
        self.rechazado_con(self.proponer(reg, PERSONA, [nueva_pred]), "C6")

    def test_A16_etica_proporcional(self):
        reg = self.nuevo(afecta=True)
        self.plan(reg, 4)
        self.rechazado_con(self.proponer(reg, PERSONA, ["exp-redistribuir@1"]), "C10")

    def test_A17_respaldo_reservado_a_personas(self):
        reg = self.nuevo()
        self.plan(reg, 3)
        afirmacion = {"id": "afi-1", "tipo": "afirmacion", "motivo": "Extracción",
                      "atributos": {"procedencia": {"tipo": "extraido", "fuente_ref": "fuente-pos@1",
                                                    "ubicacion": {"campo": "tickets_por_minuto"}},
                                    "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                      "contenido": {"texto": "Hay más pagos a las 8:30", "respaldo": {"estado": "respalda", "revisor": "x"}}}
        self.rechazado_con(self.proponer(reg, LLM, [afirmacion]), "C8")

    def test_A18_retraccion(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        retractado = prop("sup-llegadas@1")
        retractado["atributos"]["soporte"] = {"estado": "ASSUMED", "retractado": True, "retractado_por": "fen-llegadas@1"}
        self.rechazado_con(self.proponer(reg, PERSONA, [retractado]), "C9")
        # Control positivo: la retracción apunta a una decisión del mismo lote.
        retractado["atributos"]["soporte"]["retractado_por"] = "dec-retracta@1"
        recibo = self.proponer(reg, PERSONA, [retractado, decision("dec-retracta", "otra")])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])

    def test_A19_A20_A21_idempotencia_y_concurrencia(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        original = self.proponer(reg, PERSONA, ["fp-colas@2"], clave="fija", base=1)
        self.proponer(reg, PERSONA, ["fuente-pos@1", "obs-pos-demanda@1"])
        revision = reg.revision
        repetido = self.proponer(reg, PERSONA, ["fp-colas@2"], clave="fija", base=1)
        self.assertEqual(repetido, original)
        self.assertEqual(reg.revision, revision)
        self.rechazado_con(self.proponer(reg, PERSONA, ["sup-tprep@1"], clave="fija", base=1), "SPEC001-IDEMPOTENCIA")
        conflicto = self.proponer(reg, PERSONA, ["sup-tprep@1"], base=revision - 1)
        self.assertEqual(conflicto["resultado"], "conflicto")
        self.assertEqual(reg.revision, revision)

    def test_A22_ejecucion_nueva(self):
        def funcional(reg):
            return [{k: v for k, v in lote["recibo"].items() if k != "hash_estado"} for lote in reg.lotes]
        a, b = self.nuevo(nombre="a"), self.nuevo(nombre="b", inicio=500)
        for reg in (a, b):
            for n, (actor, claves) in enumerate(PLAN):
                reg.proponer(actor, reg.cabecera["id"], reg.revision, f"plan-{n}", [prop(c) for c in claves])
        self.assertEqual(funcional(a), funcional(b))
        self.assertNotEqual(a.hash_estado, b.hash_estado)

    def test_A23_A24_reconstruccion_historica(self):
        reg = self.nuevo()
        self.plan(reg)
        contenedor = reg.exportar()
        self.assertEqual(validar(contenedor["expediente"]), [])
        self.assertEqual(verificar_contenedor(contenedor), [])
        alterado = copy.deepcopy(contenedor)
        alterado["expediente"]["elementos"][3]["contenido"]["actores"][0]["nombre"] = "Otros"
        errores = verificar_contenedor(alterado)
        self.assertEqual(errores[0]["lugar"], "revision 1")

        # El almacenamiento en disco se reabre igual y detecta alteraciones.
        reabierto = Registro.abrir(reg.directorio)
        self.assertEqual(reabierto.hash_estado, reg.hash_estado)
        archivo = reg.directorio / "operaciones.jsonl"
        archivo.write_text(archivo.read_text(encoding="utf-8").replace("Clientes", "Otros", 1), encoding="utf-8")
        with self.assertRaises(ErrorDeIntegridad):
            Registro.abrir(reg.directorio)

    def test_A25_no_hay_operaciones_de_modificacion(self):
        publicas = {n for n in dir(Registro) if not n.startswith("_")}
        self.assertFalse(publicas & {"modificar", "eliminar", "borrar", "actualizar", "editar", "reemplazar"})

    def test_A27_compuertas_no_reciben_propuestas_invalidas(self):
        invocaciones = []
        contadora = Compuerta("contadora", {"supuesto"}, "integridad", False, False,
                              lambda el, ctx: (invocaciones.append(el["id"]) or "pasa", ""))
        reg = self.nuevo(compuertas=COMPUERTAS_V01 + [contadora])
        self.plan(reg, 1)
        invalido = prop("sup-tprep@1", id="sup-invalido")
        del invalido["contenido"]["enunciado"]
        recibo = self.proponer(reg, PERSONA, [invalido, "sup-tprep@1"])
        self.assertEqual(recibo["resultado"], "rechazado_en_entrada")
        self.assertEqual(invocaciones, [])

    def test_A28_ciclo_en_el_lote(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        a = prop("sup-tprep@1", id="sup-a")
        b = prop("sup-tprep@1", id="sup-b")
        a["atributos"]["procedencia"] = {"tipo": "derivado", "derivado_de": ["sup-b@1"]}
        b["atributos"]["procedencia"] = {"tipo": "derivado", "derivado_de": ["sup-a@1"]}
        self.rechazado_con(self.proponer(reg, PERSONA, [a, b]), "SPEC001-CICLO")

    def test_A29_decision_sin_fundamentos(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        self.rechazado_con(self.proponer(reg, PERSONA, [decision("dec-descarte", "descarte")]), "SPEC001-FUNDAMENTO")

    def test_A30_sin_evidencia_no_es_sin_limitaciones(self):
        reg = self.nuevo(compuertas=COMPUERTAS_V01 + [compuerta_modelos("pasa")])
        self.plan(reg, 1)
        self.assertEqual(self.proponer(reg, PERSONA, [modelo_con("mod-y")])["resultado"], "registrado")
        self.assertEqual(reg.admision("mod-y@1"), "admitido")
        self.proponer(reg, SIMLIN, list(corrida_y_cifra("mod-y@1", "y")))
        evaluacion = evaluacion_empirica("eval-y", ["cifra-y@1"])
        evaluacion["contenido"]["hipotesis_ref"] = "hip-y@1"
        hip = dict(hipotesis_caja(), id="hip-y")
        recibo = self.proponer(reg, PERSONA, [hip, evaluacion])
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        info = next(e for e in recibo["elementos"] if e["ref"] == "eval-y@1")
        self.assertEqual(info["limitaciones"], [{"limitacion": "sin_evidencia", "origen": None}])
        self.assertEqual(info["condicion"], "provisional")

    def test_A31_conocimiento_en_una_revision_historica(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.proponer(reg, LLM, [supuesto_llm()])
        recibo = self.proponer(reg, PERSONA, [decision("dec-intervenir", "intervencion", ["sup-f@1"])])
        r = recibo["revision"]
        pendiente = {"limitacion": "pendiente", "origen": "sup-f@1"}
        self.assertIn(pendiente, recibo["elementos"][0]["limitaciones"])

        self.assertEqual(self.reevaluar(reg, PERSONA, "sup-f@1")["resultado"], "registrado")
        self.assertEqual(reg.admision("sup-f@1", r), "pendiente")
        self.assertEqual(reg.admision("sup-f@1"), "admitido")
        self.assertIn(pendiente, reg.limitaciones("dec-intervenir@1", r)["limitaciones"])
        self.assertNotIn(pendiente, reg.limitaciones("dec-intervenir@1")["limitaciones"])
        self.assertEqual(reg.lotes[r - 1]["recibo"], recibo)


class Regresiones(Base):
    """Hallazgos de la inspección estática del PR #3."""

    def _contenedor(self):
        reg = self.nuevo()
        self.plan(reg, 3)
        return reg, reg.exportar()

    def _error_cadena(self, contenedor, fragmento):
        errores = verificar_contenedor(contenedor)
        self.assertTrue(any(e["codigo"] == "CADENA" and fragmento in e["mensaje"] for e in errores), errores)

    def test_a_elemento_en_dos_lotes(self):
        _, c = self._contenedor()
        c["lotes"][1]["elementos"].append(c["lotes"][0]["elementos"][0])
        self._error_cadena(c, "más de un lote")

    def test_a_elemento_fuera_de_la_cadena(self):
        _, c = self._contenedor()
        c["lotes"][2]["elementos"].pop()
        self._error_cadena(c, "fuera de la cadena")

    def test_a_lote_cita_elemento_ausente(self):
        _, c = self._contenedor()
        c["lotes"][0]["elementos"].append("fen-inexistente@1")
        self._error_cadena(c, "ausentes")

    def test_a_orden_distinto(self):
        _, c = self._contenedor()
        c["lotes"][0]["elementos"].reverse()
        self._error_cadena(c, "orden")

    def test_a_revisiones_no_consecutivas(self):
        _, c = self._contenedor()
        c["lotes"][1]["revision"] = 7
        self._error_cadena(c, "consecutivas")

    def test_b_copias_independientes(self):
        reg, _ = self._contenedor()
        antes = reg.documento()
        hash_antes = reg.hash_estado
        doc = reg.documento()
        doc["elementos"][0]["contenido"]["nombre"] = "alterado"
        doc["madurez"]["nivel_actual"] = 8
        exp = reg.exportar()
        exp["expediente"]["elementos"][0]["autor"]["clase"] = "motor"
        exp["lotes"][0]["actor"]["id"] = "otro"
        self.assertEqual(reg.documento(), antes)
        self.assertEqual(reg.lotes[0]["actor"], PERSONA)
        self.assertEqual(reg.hash_estado, hash_antes)
        self.assertEqual(verificar_contenedor(reg.exportar()), [])

    def test_c_tipos_mal_formados(self):
        reg = self.nuevo()
        self.plan(reg, 1)
        base = prop("fp-colas@2")
        casos = [("tipo", ["ficha_problema"]), ("tipo", {"a": 1}), ("id", ["fp-colas"]), ("id", {"a": 1}),
                 ("contenido", {"x": [1]}), ("atributos", [1]), ("motivo", {"a": 1})]
        for campo, valor in casos:
            el = copy.deepcopy(base)
            el[campo] = valor
            recibo = self.proponer(reg, PERSONA, [el])
            self.assertEqual(recibo["resultado"], "rechazado_en_entrada", (campo, valor))
            self.assertTrue(recibo["diagnosticos"])
        no_json = dict(base, contenido={"valores": {1, 2}})
        recibo = self.proponer(reg, PERSONA, [no_json])
        self.assertEqual(recibo["resultado"], "rechazado_en_entrada")
        self.assertEqual(reg.revision, 1)
        Registro.abrir(reg.directorio)  # la bitácora quedó legible

    def _retractar(self, reg, destino, eid="sup-llegadas", extra=()):
        el = prop("sup-llegadas@1", id=eid)
        el["atributos"]["soporte"] = {"estado": "ASSUMED", "retractado": True, "retractado_por": destino}
        return self.proponer(reg, PERSONA, [el, *extra])

    def test_d_retractacion_autorreferente(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.rechazado_con(self._retractar(reg, "sup-llegadas@2"), "C9")

    def test_d_retractacion_hacia_otra_version(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        self.rechazado_con(self._retractar(reg, "sup-llegadas@1"), "C9")

    def test_d_retractacion_al_nacer_aun_dentro_del_lote(self):
        reg = self.nuevo()
        self.plan(reg, 4)
        recibo = self._retractar(reg, "dec-r@1", eid="sup-nuevo", extra=[decision("dec-r", "otra")])
        self.rechazado_con(recibo, "C9")


class Persistencia(Base):

    def test_reabrir_conserva_estado_e_idempotencia(self):
        reg = self.nuevo()
        self.plan(reg)
        reabierto = Registro.abrir(reg.directorio, reloj=reloj(900))
        self.assertEqual(reabierto.revision, reg.revision)
        self.assertEqual(reabierto.documento(), reg.documento())
        self.assertEqual(len(reabierto.idempotencia), len(reg.idempotencia))

    def test_ejemplo_completo_registrado_valida(self):
        reg = self.nuevo()
        self.plan(reg)
        self.assertEqual(validar(reg.documento()), [])
        self.assertEqual(len(reg.documento()["elementos"]), len(EJEMPLO["elementos"]))


if __name__ == "__main__":
    unittest.main()
