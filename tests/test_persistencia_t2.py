"""T2-2 · persistencia de T2/D1 en el expediente (SPEC-009 §7, T2-21 y T2-22; SPEC-001 0.3.3; esquema 0.4.0).

Las expectativas son las del componente de T2-1 (proyeccion.py, sin cambios), las de SPEC-009 para T2-21 y T2-22
y los contratos C20–C24 del delta de SPEC-001. No hay oráculo nuevo: la persistencia debe reproducir, desde el
expediente reabierto, lo que el evaluador de T2-1 calcula en memoria.
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from buffalo_lab import proyeccion as P
from buffalo_lab import registro as R
from buffalo_lab import registro_proyeccion as RP
from buffalo_lab.registro import ErrorDeIntegridad, MOTOR_PROYECCION, Registro
from buffalo_lab.validacion import validar

RAIZ = Path(__file__).resolve().parent.parent
CONTRATO = json.loads((RAIZ / "tests" / "t2" / "caso_banco_material.json").read_text(encoding="utf-8"))
LEYES = {l["id"]: l["f"] for l in CONTRATO["familia"]}
PERSONA = {"clase": "persona", "id": "el-investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "modelo-de-prueba"}
IMPORTADOR = {"clase": "importador", "id": "banco-sintetico"}
MADUREZ = {"nivel_actual": 1, "nivel_objetivo": 1, "afecta_personas": False}
CID = "contrato-d1"
CREF = f"{CID}@1"


def lectura_para(sol, ley=None, z=..., **cambios):
    """Lectura sintética de desarrollo de la solicitud: z la genera `ley`, que la política no ve."""
    if z is ...:
        z = P.cierre(LEYES[ley], sol["u"], sol["s_m"])
    base = dict(id=f"lec-{sol['accion']}-1", raiz=f"lec-{sol['accion']}-1", solicitud=sol["id"], u=sol["u"],
                s_m=sol["s_m"], z=z, operador=sol["operador"], momento=sol["momento"], unidad=sol["unidad"],
                regimen=sol["regimen"], clase="sintetica_de_desarrollo", premisas=[])
    base.update(cambios)
    return P.sellar(base)


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)

    def nuevo(self, contrato=None, actor=PERSONA):
        reg = Registro.crear(self.tmp / "exp", "t2-d1", "Persistencia T2/D1", MADUREZ)
        rec = RP.registrar_contrato(reg, actor, CID, contrato or CONTRATO)
        self.assertEqual(rec["resultado"], "registrado", rec)
        return reg

    def episodio(self, reg, ley=None, entrega=None):
        entregar = entrega or (lambda sol: lectura_para(sol, ley))
        return RP.episodio_registrado(reg, CREF, entregar, IMPORTADOR)

    def codigos(self, recibo):
        return sorted({d["codigo"] for d in recibo.get("diagnosticos", []) if d.get("nivel", "error") == "error"})

    def rechazado(self, recibo, codigo):
        self.assertEqual(recibo["resultado"], "rechazado_en_entrada", recibo)
        self.assertIn(codigo, self.codigos(recibo), recibo)


# --------------------------------------------------------------------------
# T2-22 · reabrir el expediente y reconstruir el resultado sin datos externos
# --------------------------------------------------------------------------

class Reapertura(Base):
    def test_T2_22_recorrido_coincide_con_el_evaluador_en_memoria(self):
        """Por ley generadora y presupuesto: parada, acción, costo, celda y región igual que P.episodio (T2-1)."""
        for presupuesto in (0, 1, 3):
            for ley in LEYES:
                with self.subTest(presupuesto=presupuesto, ley=ley):
                    shutil.rmtree(self.tmp / "exp", ignore_errors=True)
                    contrato = dict(copy.deepcopy(CONTRATO), presupuesto=presupuesto)
                    reg = self.nuevo(contrato)
                    ep = self.episodio(reg, ley)
                    mem = P.episodio(contrato, contrato["menu"], presupuesto, lambda s: lectura_para(s, ley))
                    self.assertEqual(ep["parada"], mem["parada"])
                    self.assertEqual(ep.get("accion"), mem["accion"])
                    self.assertEqual(ep["costo_consumido"], mem["costo_consumido"])
                    self.assertEqual(ep.get("celda_realizada"), mem.get("celda_realizada"))
                    rec = RP.reconstruir(Registro.abrir(self.tmp / "exp"))
                    self.assertEqual(rec["diagnosticos"], [])
                    for k in ("F", "E", "S", "estado"):
                        self.assertEqual(rec["calculo"][k], mem["despues"][k], k)
                    self.assertEqual(rec["presupuesto_restante"], presupuesto - mem["costo_consumido"])
                    self.assertTrue(rec["proyeccion_registrada_al_dia"])
                    self.assertTrue(all(p["coincide"] for p in rec["proyecciones"]))

    def test_T2_22_pregunta_dominio_solicitud_lectura_region_y_resultado_recuperables(self):
        reg = self.nuevo()
        self.episodio(reg, "B4")
        abierto = Registro.abrir(self.tmp / "exp")
        rec = RP.reconstruir(abierto)
        self.assertEqual(rec["version_esquema"], "0.4.0")
        self.assertEqual(rec["admision_contrato"], "admitido")
        self.assertEqual(rec["pregunta"], CONTRATO["pregunta"])
        self.assertEqual(rec["familia"], dict(ids=["A0", "A1", "B3", "B4"], huella=P.huella_familia(CONTRATO["familia"])))
        self.assertEqual(rec["contexto_fisico_huella"], P.huella_contexto_fisico(CONTRATO))
        (sol,) = rec["solicitudes"]
        self.assertEqual((sol["accion"], sol["u"], sol["s_m"], sol["costo"]), ("u1", 1, 6, 1))
        self.assertEqual(sol["region_previa"]["F"], ["A0", "A1", "B3", "B4"])
        self.assertTrue(sol["digest_coincide"])
        self.assertEqual(sorted(sol["predicciones"]), ["3", "5"])
        (lec,) = rec["lecturas"]
        self.assertEqual(lec["solicitud_ref"], sol["ref"])
        self.assertTrue(lec["sello_valido"])
        self.assertEqual({abierto.admision(r) for r in (sol["ref"], lec["ref"], rec["proyecciones"][-1]["ref"])},
                         {"solo_registro"})
        # La solicitud se registró antes de abrir la lectura (§7.4).
        self.assertLess(sol["registrada_en_revision"], lec["registrada_en_revision"])
        self.assertEqual(rec["calculo"]["F"], ["B3", "B4"])
        self.assertEqual(rec["calculo"]["S"], [-1])
        self.assertEqual(rec["calculo"]["estado"], P.SIGNO_IDENTIFICADO)
        self.assertEqual(sorted(rec["calculo"]["exclusiones"]), ["A0", "A1"])
        # Linaje: la proyección final deriva del contrato, la solicitud y la lectura.
        final = abierto.elemento(rec["proyecciones"][-1]["ref"])
        self.assertEqual(set(final["atributos"]["procedencia"]["derivado_de"]), {CREF, sol["ref"], lec["ref"]})
        # No se sobrescribe la proyección previa ni el contrato.
        self.assertEqual([p["ref"] for p in rec["proyecciones"]], [f"{CID}.proy-1@1", f"{CID}.proy-2@1"])
        self.assertEqual(abierto.elemento(f"{CID}.proy-1@1")["contenido"]["resultado"]["F"], ["A0", "A1", "B3", "B4"])
        self.assertEqual(abierto.historial(CID)[-1]["version"], 1)

    def test_T2_22_reconstruccion_por_cli_sin_el_archivo_del_contrato(self):
        reg = self.nuevo()
        self.episodio(reg, "A0")
        destino = self.tmp / "copia"
        shutil.copytree(self.tmp / "exp", destino)
        env = dict(os.environ, PYTHONPATH=str(RAIZ))
        res = subprocess.run([sys.executable, "-m", "buffalo_lab.registro_proyeccion", "reconstruir", str(destino)],
                             cwd=self.tmp, env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(res.returncode, 0, res.stderr)
        salida = json.loads(res.stdout)
        self.assertEqual(salida["calculo"]["F"], ["A0", "A1"])
        self.assertEqual(salida["hash_estado"], reg.hash_estado)

    def test_T2_22_alcance_separado_del_calculo_contrafactual(self):
        """Premisa física refutada: el cálculo se persiste, pero no autoriza la conclusión ni la adquisición."""
        contrato = copy.deepcopy(CONTRATO)
        contrato["premisas_fisicas"][0]["estado"] = "refutada"
        reg = self.nuevo(contrato)
        ep = self.episodio(reg, "A1")
        self.assertEqual(ep["parada"], "no_evaluable")
        self.assertIsNone(ep["solicitud"])
        rec = RP.reconstruir(Registro.abrir(self.tmp / "exp"))
        self.assertEqual(rec["calculo"]["estado"], P.SIGNO_ABIERTO)
        self.assertEqual(rec["calculo"]["S"], [-1, 1])
        self.assertFalse(rec["autorizacion"]["conclusion_autorizada"])
        self.assertEqual(rec["autorizacion"]["premisas_fisicas_bloqueantes"],
                         [dict(id="sin_entradas_ni_perdidas_intraturno", razon="refutada")])
        self.assertEqual(rec["adquisicion"]["adquisicion"], "no_evaluable")

    def test_T2_22_expedientes_anteriores_se_abren_sin_reescribir_la_cabecera(self):
        for version in ("0.2.0", "0.3.0", "0.3.1"):
            with self.subTest(version=version):
                directorio = self.tmp / f"exp-{version}"
                original = R.VERSION_ESQUEMA
                R.VERSION_ESQUEMA = version
                try:
                    reg = Registro.crear(directorio, "anterior", "Expediente anterior", MADUREZ)
                finally:
                    R.VERSION_ESQUEMA = original
                bytes_antes = (directorio / "cabecera.json").read_bytes()
                abierto = Registro.abrir(directorio)
                self.assertEqual(abierto.cabecera["version_esquema"], version)
                self.assertEqual(validar(abierto.documento()), [])
                self.assertEqual((directorio / "cabecera.json").read_bytes(), bytes_antes)
                self.assertEqual(RP.reconstruir(abierto)["contratos"], [])
                del reg

    def test_T2_22_cadena_alterada_impide_reabrir(self):
        reg = self.nuevo()
        self.episodio(reg, "A1")
        ops = self.tmp / "exp" / "operaciones.jsonl"
        lineas = ops.read_text(encoding="utf-8").splitlines()
        i = next(n for n, l in enumerate(lineas) if '"tipo": "lectura"' in l and '"lote"' in l)
        op = json.loads(lineas[i])
        op["cuerpos"][0]["contenido"]["cuerpo"]["z"] = 3
        op["cuerpos"][0]["contenido"]["cuerpo"] = P.sellar(op["cuerpos"][0]["contenido"]["cuerpo"])
        lineas[i] = json.dumps(op, ensure_ascii=False, sort_keys=True)
        ops.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        with self.assertRaises(ErrorDeIntegridad):
            Registro.abrir(self.tmp / "exp")


# --------------------------------------------------------------------------
# T2-21 · identidad repetida, sello y recibo alterados
# --------------------------------------------------------------------------

class Idempotencia(Base):
    def preparar(self, ley="A1"):
        reg = self.nuevo()
        entregadas = []

        def entregar(sol):
            entregadas.append(lectura_para(sol, ley))
            return entregadas[-1]
        ep = self.episodio(reg, entrega=entregar)
        return reg, ep, entregadas[0]

    def test_T2_21_misma_identidad_y_cuerpo_mismo_recibo_sin_evento_ni_costo(self):
        reg, ep, lec = self.preparar()
        revision, hash_estado = reg.revision, reg.hash_estado
        otra = RP.incorporar_lectura(reg, IMPORTADOR, CREF, copy.deepcopy(lec))
        self.assertFalse(otra["nuevo_evento"])
        self.assertEqual(otra["recibo"], ep["recibo_lectura"])
        self.assertEqual((reg.revision, reg.hash_estado), (revision, hash_estado))
        proy = RP.registrar_proyeccion(reg, CREF)
        self.assertFalse(proy["nuevo_evento"])
        self.assertEqual(proy["ref"], ep["despues"])
        self.assertEqual(RP.reconstruir(reg)["presupuesto_restante"], 0)

    def test_T2_21_reentrega_en_un_episodio_nuevo_no_cuenta_como_evidencia(self):
        """Primer episodio con dato ausente (no se imputa cero): la región no cambia. En el segundo, el proveedor
        reentrega la lectura anterior: recibo_no_corresponde, el recibo original y ningún evento nuevo."""
        contrato = dict(copy.deepcopy(CONTRATO), presupuesto=3)
        reg = self.nuevo(contrato)
        primeras = []
        ep1 = self.episodio(reg, entrega=lambda s: primeras.append(lectura_para(s, z=None)) or primeras[-1])
        self.assertEqual(ep1["parada"], "una_adquisicion_por_episodio")
        self.assertEqual(ep1["diagnostico_lectura"]["estado"], "ausente")
        lecturas_antes = [e["id"] for e in RP.evidencia(reg.vista(), CREF)[1]]
        ep2 = self.episodio(reg, entrega=lambda s: copy.deepcopy(primeras[0]))
        self.assertEqual(ep2["parada"], "recibo_no_corresponde")
        self.assertEqual(ep2["solicitud"], f"{CID}.sol-u1-2@1")
        self.assertEqual(ep2["recibo_lectura"], ep1["recibo_lectura"])
        self.assertEqual([e["id"] for e in RP.evidencia(reg.vista(), CREF)[1]], lecturas_antes)
        rec = RP.reconstruir(reg)
        self.assertEqual(rec["presupuesto_restante"], 1)  # dos solicitudes de costo 1; la reentrega no cuesta
        self.assertEqual(rec["calculo"]["cobertura"]["pendiente"], [f"{CID}.sol-u1-1", f"{CID}.sol-u1-2"])
        self.assertEqual(rec["calculo"]["S"], [-1, 1])
        self.assertEqual(rec["diagnosticos"], [])

    def test_T2_21_misma_identidad_con_otro_cuerpo_es_conflicto(self):
        reg, ep, lec = self.preparar("A1")
        otro = P.sellar(dict(lec, z=3))
        inc = RP.incorporar_lectura(reg, IMPORTADOR, CREF, otro)
        self.assertTrue(inc["nuevo_evento"])
        self.assertEqual(inc["ref"], "lec-u1-1@2")
        proy = RP.registrar_proyeccion(reg, CREF)
        res = reg.elemento(proy["ref"])["contenido"]["resultado"]
        self.assertEqual({d["estado"] for d in res["diagnosticos"]}, {"conflicto_de_identidad"})
        self.assertEqual(res["lecturas_usadas"], [])
        self.assertEqual(res["F"], ["A0", "A1", "B3", "B4"])
        self.assertEqual(res["cobertura"]["pendiente"], [f"{CID}.sol-u1-1"])
        rec = RP.reconstruir(reg)
        self.assertEqual(rec["presupuesto_restante"], 0)  # sin doble costo
        self.assertEqual(rec["diagnosticos"], [])
        # Las dos entregas quedan en el expediente; ninguna sobrescribe a la otra.
        self.assertEqual([e["contenido"]["cuerpo"]["z"] for e in reg.historial("lec-u1-1")], [5, 3])

    def test_T2_21_sello_alterado_se_rechaza_en_la_entrada(self):
        reg = self.nuevo()
        ep = self.episodio(reg, entrega=lambda s: dict(lectura_para(s, "A1"), z=3))
        self.rechazado(ep["recibo_lectura"], "SPEC009-SELLO")
        self.assertIsNone(ep["lectura"])
        self.assertEqual(reg.bitacora()[-1]["recibo"]["resultado"], "rechazado_en_entrada")
        rec = RP.reconstruir(reg)
        self.assertEqual(rec["lecturas"], [])
        self.assertEqual(rec["calculo"]["F"], ["A0", "A1", "B3", "B4"])
        self.assertEqual(rec["calculo"]["cobertura"]["pendiente"], [f"{CID}.sol-u1-1"])
        self.assertEqual(rec["presupuesto_restante"], 0)

    def test_T2_21_recibo_alterado(self):
        reg, ep, lec = self.preparar()
        self.assertEqual(RP.verificar_recibo(reg, ep["recibo_lectura"]), [])
        for campo, valor in (("hash_estado", "0" * 64), ("revision", 1), ("resultado", "conflicto")):
            with self.subTest(campo=campo):
                alterado = dict(copy.deepcopy(ep["recibo_lectura"]), **{campo: valor})
                self.assertIn("SPEC009-RECIBO", {d["codigo"] for d in RP.verificar_recibo(reg, alterado)})
        # Recibo alterado dentro del almacenamiento: la cadena no lo cubre, la reconstrucción sí.
        ops = self.tmp / "exp" / "operaciones.jsonl"
        lineas = ops.read_text(encoding="utf-8").splitlines()
        i = next(n for n, l in enumerate(lineas) if '"tipo": "lectura"' in l and '"lote"' in l)
        op = json.loads(lineas[i])
        op["recibo"]["hash_estado"] = "f" * 64
        lineas[i] = json.dumps(op, ensure_ascii=False, sort_keys=True)
        ops.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        rec = RP.reconstruir(Registro.abrir(self.tmp / "exp"))
        self.assertIn("SPEC009-RECIBO", {d["codigo"] for d in rec["diagnosticos"]})


# --------------------------------------------------------------------------
# Contratos de entrada C20–C24
# --------------------------------------------------------------------------

class Propuestas(Base):
    def proponer(self, reg, actor, *elementos, clave=None):
        return reg.proponer(actor, reg.cabecera["id"], reg.revision, clave or f"prueba-{reg.revision}-{len(reg.bitacora())}",
                            [copy.deepcopy(e) for e in elementos])

    def propuesta(self, reg, ref, **cambios):
        el = {k: v for k, v in reg.elemento(ref).items() if k not in R.CAMPOS_RESERVADOS}
        el.update(cambios)
        return el


class Contratos(Propuestas):
    def test_C20_contrato_invalido_y_contrato_sin_confirmacion_humana(self):
        malo = copy.deepcopy(CONTRATO)
        malo["operador"]["tolerancia"] = 1
        reg = Registro.crear(self.tmp / "exp", "t2-d1", "Persistencia T2/D1", MADUREZ)
        self.rechazado(RP.registrar_contrato(reg, PERSONA, CID, malo), "SPEC009-CONTRATO")
        malo = copy.deepcopy(CONTRATO)
        malo["menu"][0]["u"] = 7
        self.rechazado(RP.registrar_contrato(reg, PERSONA, CID, malo), "SPEC009-CONTRATO")
        rec = RP.registrar_contrato(reg, LLM, CID, CONTRATO)
        self.assertEqual(rec["elementos"][0]["admision"], "pendiente")
        p = RP.registrar_proyeccion(reg, CREF)
        self.assertIsNone(p["ref"])
        self.assertEqual({d["codigo"] for d in p["diagnosticos"]}, {"SPEC009-CONTRATO"})
        # El registro también lo impide si la proyección se propone directamente (C20 en la entrada).
        contenido = RP.calcular(reg.vista().por_clave[CREF], [], [])
        el = RP._elemento(f"{CID}.proy-1", "proyeccion", "Prueba", contenido, {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, el), "SPEC009-CONTRATO")

    def test_C20_contrato_admitido_sin_confirmacion_de_una_persona(self):
        """Control negativo: otra compuerta lo admite, pero ninguna persona lo confirmó."""
        automatica = R.Compuerta("automatica", {"contrato_proyeccion"}, "especificacion", True, True,
                                 lambda el, ctx: ("pasa", "admitido sin persona"))
        reg = Registro.crear(self.tmp / "exp", "t2-d1", "Persistencia T2/D1", MADUREZ, compuertas=[automatica])
        rec = RP.registrar_contrato(reg, LLM, CID, CONTRATO)
        self.assertEqual(rec["elementos"][0]["admision"], "admitido")
        p = RP.registrar_proyeccion(reg, CREF)
        self.assertIsNone(p["ref"])
        self.assertEqual({d["codigo"] for d in p["diagnosticos"]}, {"SPEC009-CONTRATO"})
        # El registro también lo impide si la proyección se propone directamente (C20 en la entrada).
        contenido = RP.calcular(reg.vista().por_clave[CREF], [], [])
        el = RP._elemento(f"{CID}.proy-1", "proyeccion", "Prueba", contenido, {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, el), "SPEC009-CONTRATO")

    def test_C20_contrato_superado_no_admite_proyecciones_y_no_se_sobrescribe(self):
        reg = self.nuevo()
        self.episodio(reg, "A1")
        v2 = dict(copy.deepcopy(CONTRATO), presupuesto=3)
        self.assertEqual(self.proponer(reg, PERSONA, self.propuesta(reg, CREF, contenido=v2))["resultado"], "registrado")
        sols, lecs = RP.evidencia(reg.vista(), CREF)
        contenido = RP.calcular(reg.vista().por_clave[CREF], sols, lecs)
        el = RP._elemento(f"{CID}.proy-9", "proyeccion", "Prueba", contenido, {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, el), "SPEC009-CONTRATO")
        self.assertEqual(reg.elemento(CREF)["contenido"]["presupuesto"], 1)
        self.assertEqual(RP.reconstruir(reg, CREF)["calculo"]["F"], ["A0", "A1"])

    def test_C21_canal_e_inmutabilidad(self):
        reg = self.nuevo()
        ep = self.episodio(reg, "A1")
        sols, lecs = RP.evidencia(reg.vista(), CREF)
        contenido = RP.calcular(reg.vista().por_clave[CREF], sols, lecs)
        el = RP._elemento(f"{CID}.proy-9", "proyeccion", "Prueba", contenido, {"tipo": "declarado"})
        for actor in (PERSONA, LLM, R.MOTOR_ADJUDICACION, IMPORTADOR):
            with self.subTest(actor=actor["id"]):
                self.rechazado(self.proponer(reg, actor, el), "SPEC009-CANAL")
        lec = self.propuesta(reg, ep["lectura"])
        lec["id"] = "lec-motor"
        lec["contenido"]["cuerpo"] = P.sellar(dict(lec["contenido"]["cuerpo"], id="lec-motor"))
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, lec), "SPEC009-CANAL")
        nueva = self.propuesta(reg, ep["despues"], motivo="Otra versión")
        nueva["contenido"]["presupuesto_restante"] = 5
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, nueva), "SPEC009-INMUTABLE")
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, el, self.propuesta(reg, CREF, id="otro-contrato")),
                       "SPEC009-LOTE")

    def test_C22_solicitud_desde_la_proyeccion_vigente_y_su_diseno(self):
        reg = self.nuevo()
        p0 = RP.registrar_proyeccion(reg, CREF)["ref"]
        sol = RP.registrar_solicitud(reg, p0)
        self.assertIsNotNone(sol["ref"])
        # Una adquisición por episodio: otra solicitud desde la misma proyección no es vigente.
        base = self.propuesta(reg, sol["ref"], id=f"{CID}.sol-u1-9")
        self.rechazado(self.proponer(reg, MOTOR_PROYECCION, base), "SPEC009-VIGENTE")
        shutil.rmtree(self.tmp / "exp")
        reg = self.nuevo()
        p0 = RP.registrar_proyeccion(reg, CREF)["ref"]
        diseno = reg.elemento(p0)["contenido"]["diseno"]
        contrato = reg.elemento(CREF)["contenido"]
        buena = P.solicitud_para(contrato, reg.elemento(p0)["contenido"]["resultado"], diseno, contrato["menu"])
        contenido = dict(contrato_ref=CREF, proyeccion_ref=p0, **{k: v for k, v in buena.items() if k != "id"})
        casos = {
            "predicciones": dict(contenido, predicciones={"4": diseno["acciones"]["u0"]["particion"]["4"]}),
            "accion no recomendada": dict(contenido, accion="u0", u=0, costo=0),
            "region previa": dict(contenido, region_previa=dict(contenido["region_previa"], F=["A0"])),
            "costo": dict(contenido, costo=0),
        }
        for nombre, c in casos.items():
            with self.subTest(caso=nombre):
                el = RP._elemento(f"{CID}.sol-x", "solicitud_lectura", "Prueba", c, {"tipo": "declarado"})
                self.rechazado(self.proponer(reg, MOTOR_PROYECCION, el), "SPEC009-SOLICITUD")
        el = RP._elemento(f"{CID}.sol-x", "solicitud_lectura", "Prueba", contenido, {"tipo": "declarado"})
        self.assertEqual(self.proponer(reg, MOTOR_PROYECCION, el)["resultado"], "registrado")

    def test_C22_sin_diseno_recomendado_no_hay_solicitud(self):
        contrato = dict(copy.deepcopy(CONTRATO), presupuesto=0)
        reg = self.nuevo(contrato)
        p0 = RP.registrar_proyeccion(reg, CREF)["ref"]
        self.assertEqual(reg.elemento(p0)["contenido"]["diseno"]["adquisicion"], "sin_accion_informativa")
        with self.assertRaises(StopIteration):
            RP.registrar_solicitud(reg, p0)  # solicitud_para no encuentra acción recomendada

    def test_C23_linaje_de_la_lectura(self):
        reg = self.nuevo()
        p0 = RP.registrar_proyeccion(reg, CREF)["ref"]
        sol = RP.registrar_solicitud(reg, p0)["solicitud"]
        lec = lectura_para(sol, "A1")
        sin_cita = RP._elemento(lec["id"], "lectura", "Prueba", dict(contrato_ref=CREF, cuerpo=lec), {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, IMPORTADOR, sin_cita), "SPEC009-LINAJE")
        otra = lectura_para(sol, "A1", solicitud="sol-que-no-existe")
        cita_otra = RP._elemento(otra["id"], "lectura", "Prueba",
                                 dict(contrato_ref=CREF, solicitud_ref=f"{sol['id']}@1", cuerpo=otra), {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, IMPORTADOR, cita_otra), "SPEC009-LINAJE")
        ajena = RP._elemento("lec-ajena", "lectura", "Prueba",
                             dict(contrato_ref=CREF, solicitud_ref=f"{sol['id']}@1", cuerpo=lec), {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, IMPORTADOR, ajena), "SPEC009-IDENTIDAD")
        futura = RP._elemento(lec["id"], "lectura", "Prueba",
                              dict(contrato_ref=CREF, solicitud_ref=f"{CID}.sol-u1-2@1", cuerpo=lec), {"tipo": "declarado"})
        self.rechazado(self.proponer(reg, IMPORTADOR, futura), "C3")

    def test_C23_lecturas_no_autorizadas_ausentes_o_fisicamente_invalidas_se_conservan_y_no_restringen(self):
        reg = self.nuevo()
        p0 = RP.registrar_proyeccion(reg, CREF)["ref"]
        sol = RP.registrar_solicitud(reg, p0)["solicitud"]
        casos = [(lectura_para(sol, "A1", id="lec-x", raiz="lec-x", solicitud="sin-solicitud"), "no_autorizada"),
                 (lectura_para(sol, z=None, id="lec-y", raiz="lec-y"), "ausente"),
                 (lectura_para(sol, z=7, id="lec-z", raiz="lec-z"), "fisicamente_invalida")]
        for lec, estado in casos:
            with self.subTest(estado=estado):
                inc = RP.incorporar_lectura(reg, IMPORTADOR, CREF, lec)
                self.assertTrue(inc["nuevo_evento"], inc["recibo"])
        proy = RP.registrar_proyeccion(reg, CREF)
        res = reg.elemento(proy["ref"])["contenido"]["resultado"]
        self.assertEqual({d["lectura"]: d["estado"] for d in res["diagnosticos"]},
                         {"lec-x": "no_autorizada", "lec-y": "ausente", "lec-z": "fisicamente_invalida"})
        self.assertEqual(res["F"], ["A0", "A1", "B3", "B4"])
        self.assertEqual(res["cobertura"]["recibida"], [sol["id"]])
        self.assertEqual(res["cobertura"]["usada"], [])

    def test_C24_proyeccion_falsificada_o_parcial(self):
        reg = self.nuevo()
        self.episodio(reg, "A1")
        sols, lecs = RP.evidencia(reg.vista(), CREF)
        bueno = RP.calcular(reg.vista().por_clave[CREF], sols, lecs)
        casos = {
            "F alterado": ("SPEC009-CALCULO", lambda c: c["resultado"].__setitem__("F", ["A0"])),
            "autorizacion alterada": ("SPEC009-CALCULO", lambda c: c["resultado"]["alcance"].__setitem__("conclusion_autorizada", False)),
            "diseno alterado": ("SPEC009-CALCULO", lambda c: c["diseno"].__setitem__("adquisicion", "recomendada")),
            "presupuesto": ("SPEC009-CALCULO", lambda c: c.__setitem__("presupuesto_restante", 1)),
            "lectura omitida": ("SPEC009-EVIDENCIA", lambda c: c.__setitem__("lectura_refs", [])),
            "solicitud omitida": ("SPEC009-EVIDENCIA", lambda c: c.__setitem__("solicitud_refs", [])),
        }
        for nombre, (codigo, cambiar) in casos.items():
            with self.subTest(caso=nombre):
                c = copy.deepcopy(bueno)
                cambiar(c)
                el = RP._elemento(f"{CID}.proy-9", "proyeccion", "Prueba", c, {"tipo": "declarado"})
                self.rechazado(self.proponer(reg, MOTOR_PROYECCION, el), codigo)
        el = RP._elemento(f"{CID}.proy-9", "proyeccion", "Prueba", bueno, {"tipo": "declarado"})
        self.assertEqual(self.proponer(reg, MOTOR_PROYECCION, el)["resultado"], "registrado")


if __name__ == "__main__":
    unittest.main()


# --------------------------------------------------------------------------
# Revisión diferencial de GPT-Web sobre 4585a01 (GPT-T2P-H1 a H3)
# --------------------------------------------------------------------------

class RevisionGPT_T2P(Propuestas):
    def anticipada(self, reg):
        """Lectura registrada antes de su solicitud, sin citarla, con el nombre que la solicitud tendrá después."""
        p0 = RP.registrar_proyeccion(reg, CREF)["ref"]
        c0 = reg.elemento(p0)["contenido"]
        sol = P.solicitud_para(CONTRATO, c0["resultado"], c0["diseno"], CONTRATO["menu"])
        sol["id"] = f"{CID}.sol-u1-1"
        inc = RP.incorporar_lectura(reg, IMPORTADOR, CREF, lectura_para(sol, z=3, id="lec-anticipada", raiz="raiz-anticipada"))
        self.assertTrue(inc["nuevo_evento"])
        self.assertNotIn("solicitud_ref", reg.elemento(inc["ref"])["contenido"])
        p1 = RP.registrar_proyeccion(reg, CREF)["ref"]
        s = RP.registrar_solicitud(reg, p1)
        self.assertEqual(s["ref"], f"{CID}.sol-u1-1@1")
        return s["solicitud"]

    def test_H1_solicitud_posterior_con_el_mismo_nombre_no_autoriza(self):
        reg = self.nuevo()
        self.anticipada(reg)
        p2 = RP.registrar_proyeccion(reg, CREF)
        res = reg.elemento(p2["ref"])["contenido"]["resultado"]
        self.assertEqual([(d["lectura"], d["estado"]) for d in res["diagnosticos"]], [("lec-anticipada", "no_autorizada")])
        self.assertEqual(res["diagnosticos"][0]["motivo"], RP.NO_AUTORIZADA_POR_LINAJE)
        self.assertEqual(res["F"], ["A0", "A1", "B3", "B4"])
        self.assertEqual(res["cobertura"], dict(esperada=[f"{CID}.sol-u1-1"], recibida=[], usada=[], pendiente=[f"{CID}.sol-u1-1"]))
        rec = RP.reconstruir(Registro.abrir(self.tmp / "exp"))
        self.assertEqual((rec["calculo"]["F"], rec["calculo"]["estado"]), (["A0", "A1", "B3", "B4"], P.SIGNO_ABIERTO))
        self.assertEqual(rec["diagnosticos"], [])
        self.assertTrue(all(p["coincide"] for p in rec["proyecciones"]))

    def test_H1_lectura_posterior_con_referencia_filtra_y_la_anticipada_sigue_sin_autorizar(self):
        reg = self.nuevo()
        sol = self.anticipada(reg)
        inc = RP.incorporar_lectura(reg, IMPORTADOR, CREF, lectura_para(sol, "A1"))
        self.assertEqual(reg.elemento(inc["ref"])["contenido"]["solicitud_ref"], f"{CID}.sol-u1-1@1")
        res = reg.elemento(RP.registrar_proyeccion(reg, CREF)["ref"])["contenido"]["resultado"]
        self.assertEqual([(d["lectura"], d["estado"]) for d in res["diagnosticos"]],
                         [("lec-anticipada", "no_autorizada"), ("lec-u1-1", "usada")])
        self.assertEqual(res["F"], ["A0", "A1"])
        self.assertEqual(res["cobertura"]["pendiente"], [])

    def test_H1_identidad_con_cuerpos_distintos_sigue_siendo_conflicto(self):
        reg = self.nuevo()
        sol = self.anticipada(reg)
        otra = lectura_para(sol, "A1", id="lec-anticipada", raiz="raiz-anticipada")
        self.assertTrue(RP.incorporar_lectura(reg, IMPORTADOR, CREF, otra)["nuevo_evento"])
        res = reg.elemento(RP.registrar_proyeccion(reg, CREF)["ref"])["contenido"]["resultado"]
        self.assertEqual({d["estado"] for d in res["diagnosticos"]}, {"conflicto_de_identidad"})
        self.assertEqual(res["F"], ["A0", "A1", "B3", "B4"])

    def test_H2_contrato_sin_confirmar_no_autoriza_la_conclusion_vigente(self):
        signo_cero = copy.deepcopy(CONTRATO)
        signo_cero["pregunta"].update(s_q=1, intervencion=1)
        for nombre, contrato in (("base", CONTRATO), ("signo cero", signo_cero)):
            with self.subTest(contrato=nombre):
                shutil.rmtree(self.tmp / "exp", ignore_errors=True)
                reg = self.nuevo(contrato, actor=LLM)
                rec = RP.reconstruir(reg, CREF)
                self.assertFalse(rec["estado_contrato"]["apto_para_operar"])
                self.assertFalse(rec["estado_contrato"]["confirmado_por_persona"])
                self.assertTrue(rec["autorizacion"]["autorizacion_fisica"])
                self.assertFalse(rec["autorizacion"]["contrato_vigente_y_confirmado"])
                self.assertFalse(rec["autorizacion"]["conclusion_autorizada"])
                self.assertFalse(rec["adquisicion"]["operable"])
                if nombre == "signo cero":
                    self.assertEqual(rec["calculo"]["estado"], P.EFECTO_NULO)  # el cálculo se muestra, no se acredita
        shutil.rmtree(self.tmp / "exp")
        rec = RP.reconstruir(self.nuevo(signo_cero), CREF)  # control positivo: confirmado y vigente
        self.assertTrue(rec["autorizacion"]["conclusion_autorizada"])
        self.assertTrue(rec["adquisicion"]["operable"])

    def test_H2_contrato_superado_conserva_la_historia_pero_no_opera(self):
        reg = self.nuevo()
        self.episodio(reg, "A1")
        v2 = dict(copy.deepcopy(CONTRATO), presupuesto=3)
        self.assertEqual(self.proponer(reg, PERSONA, self.propuesta(reg, CREF, contenido=v2))["resultado"], "registrado")
        cache = RP.registrar_proyeccion(reg, CREF)
        self.assertIsNone(cache["ref"])
        self.assertEqual({d["codigo"] for d in cache["diagnosticos"]}, {"SPEC009-CONTRATO"})
        self.assertEqual(self.episodio(reg, "A1")["parada"], "proyeccion_rechazada")
        rec = RP.reconstruir(reg, CREF)
        self.assertEqual(rec["calculo"]["F"], ["A0", "A1"])  # el cálculo histórico no se borra
        self.assertEqual([p["autorizacion_historica"] for p in rec["proyecciones"]], [True, True])
        self.assertFalse(rec["estado_contrato"]["vigente"])
        self.assertFalse(rec["autorizacion"]["conclusion_autorizada"])
        self.assertTrue(rec["proyeccion_registrada_al_dia"])
        self.assertFalse(rec["vigente_para_operar"])
        # Control positivo: la versión vigente sí opera, con su propia evidencia (ninguna todavía).
        p = RP.registrar_proyeccion(reg, f"{CID}@2")
        self.assertTrue(p["nuevo_evento"])
        self.assertTrue(RP.reconstruir(reg, f"{CID}@2")["vigente_para_operar"])

    def test_H3_admision_y_limitaciones_del_recibo(self):
        reg = self.nuevo()
        ep = self.episodio(reg, "A1")
        original = ep["recibo_lectura"]
        RP.registrar_contrato(reg, PERSONA, "otro-contrato", CONTRATO)  # revisiones posteriores
        self.assertEqual(RP.verificar_recibo(reg, original), [])
        for nombre, cambiar in (("admision", lambda e: e.__setitem__("admision", "admitido")),
                                ("limitaciones", lambda e: e.__setitem__("limitaciones", [{"limitacion": "supuesto", "origen": CREF}])),
                                ("condicion", lambda e: e.__setitem__("condicion", "sin_limitaciones_formales"))):
            with self.subTest(campo=nombre):
                alterado = copy.deepcopy(original)
                cambiar(alterado["elementos"][0])
                self.assertIn("SPEC009-RECIBO", {d["codigo"] for d in RP.verificar_recibo(reg, alterado)})
        ops = self.tmp / "exp" / "operaciones.jsonl"
        lineas = ops.read_text(encoding="utf-8").splitlines()
        i = next(n for n, l in enumerate(lineas) if '"tipo": "lectura"' in l and '"lote"' in l)
        op = json.loads(lineas[i])
        op["recibo"]["elementos"][0]["admision"] = "admitido"
        lineas[i] = json.dumps(op, ensure_ascii=False, sort_keys=True)
        ops.write_text("\n".join(lineas) + "\n", encoding="utf-8")
        rec = RP.reconstruir(Registro.abrir(self.tmp / "exp"), CREF)
        self.assertIn("SPEC009-RECIBO", {d["codigo"] for d in rec["diagnosticos"]})


class RemanenteH1T221(Propuestas):
    anticipada = RevisionGPT_T2P.anticipada

    """Remanente de la 2.ª revisión de GPT-Web sobre 8dae748: reentrega idéntica después de emitir la solicitud."""

    def test_H1_T2_21_reentrega_identica_conserva_recibo_y_linaje(self):
        reg = self.nuevo()
        sol = self.anticipada(reg)
        cuerpo = reg.elemento("lec-anticipada@1")["contenido"]["cuerpo"]
        original = reg.lotes[reg.revision_de["lec-anticipada@1"] - 1]["recibo"]
        for momento in ("antes de reabrir", "después de reabrir"):
            with self.subTest(momento=momento):
                if momento == "después de reabrir":
                    reg = Registro.abrir(self.tmp / "exp")
                estado = (reg.revision, reg.hash_estado)
                inc = RP.incorporar_lectura(reg, IMPORTADOR, CREF, copy.deepcopy(cuerpo))
                self.assertFalse(inc["nuevo_evento"])
                self.assertEqual(inc["ref"], "lec-anticipada@1")
                self.assertEqual(inc["recibo"], original)
                self.assertEqual((reg.revision, reg.hash_estado), estado)
                self.assertEqual([e["version"] for e in reg.historial("lec-anticipada")], [1])
                res = reg.elemento(RP.registrar_proyeccion(reg, CREF)["ref"])["contenido"]["resultado"]
                self.assertEqual([(d["lectura"], d["estado"]) for d in res["diagnosticos"]], [("lec-anticipada", "no_autorizada")])
                self.assertEqual(res["F"], ["A0", "A1", "B3", "B4"])
                self.assertEqual(res["cobertura"]["pendiente"], [sol["id"]])
        rec = RP.reconstruir(Registro.abrir(self.tmp / "exp"))
        self.assertEqual(rec["calculo"]["F"], ["A0", "A1", "B3", "B4"])
        self.assertEqual(rec["diagnosticos"], [])

    def test_H1_T2_21_entrada_directa_no_cambia_el_linaje(self):
        reg = self.nuevo()
        sol = self.anticipada(reg)
        relinkada = self.propuesta(reg, "lec-anticipada@1")
        relinkada["contenido"]["solicitud_ref"] = f"{sol['id']}@1"
        self.rechazado(self.proponer(reg, IMPORTADOR, relinkada), "SPEC009-LINAJE")
        reg = Registro.abrir(self.tmp / "exp")
        self.rechazado(self.proponer(reg, IMPORTADOR, relinkada), "SPEC009-LINAJE")
        self.assertEqual([e["version"] for e in reg.historial("lec-anticipada")], [1])

    def test_H1_T2_21_lectura_autorizada_reentregada_conserva_su_recibo(self):
        """Control: una lectura con linaje legítimo, reentregada después de otras revisiones, da su recibo original."""
        reg = self.nuevo()
        sol = self.anticipada(reg)
        nueva = lectura_para(sol, "A1")
        primera = RP.incorporar_lectura(reg, IMPORTADOR, CREF, nueva)
        self.assertTrue(primera["nuevo_evento"])
        RP.registrar_proyeccion(reg, CREF)
        reg = Registro.abrir(self.tmp / "exp")
        otra = RP.incorporar_lectura(reg, IMPORTADOR, CREF, copy.deepcopy(nueva))
        self.assertFalse(otra["nuevo_evento"])
        self.assertEqual(otra["recibo"], primera["recibo"])
        self.assertEqual(RP.reconstruir(reg)["calculo"]["F"], ["A0", "A1"])
