"""PR 6 de T0/T1 · atribución con E6 y E7, E5 registrado y fila Δ en E4 (SPEC-008 0.2.3).

Como en el PR 5, las pruebas trabajan sobre copias del expediente cerrado (`0ae4aa6`) con la copia base de
`tests/test_diagnostico.py` (testigos EMPATE y supuestos de diagnóstico de prueba). Cada familia (fuente,
compromiso con afirmaciones de atribución, sus planes de diagnóstico y las corridas PySD) se registra una vez
en una instantánea inmutable y cada prueba trabaja sobre su copia.

Los valores esperados se transcriben del oráculo r3 (`salidas.json`); el producto no lo importa. Adaptaciones
respecto de las entradas del oráculo, indicadas en cada prueba:

- las envolventes históricas de `0ae4aa6` no registran valores alcanzados (son anteriores a R14), así que en
  G02, K05, K06 y K11 `en_valores_alcanzados` se omite donde el oráculo da `true`;
- K05 (simetría R16) se prueba invirtiendo el orden de rivales, predicciones y vectores, no renombrando los
  mecanismos del fixture;
- K21c (0.2.3): la afirmación incorpora la métrica `entregados_total` y el testigo declara solo la Δ directa
  (`delta_entregados_total`), la representación de T1 del testigo `solo_delta` de r3; se conserva la propiedad
  examinada (testigo no excluido: E5 parcial y E6 preferencia condicionada);
- A20 (0.2.3): la configuración original (una sola predicción) se rechaza en T0 por R11b y se añade el control
  admitido con las predicciones completas;
- las justificaciones son decisiones de clase `justificacion_matematica` con alcance estructurado (S5) y las
  premisas llevan declaración y ámbito (S4); la premisa de entradas idénticas es la comprobación del vocabulario
  `contexto_comun.entradas_identicas_entre_brazos`, declarada `a_verificar`.

Las regresiones K22–K33 y las variantes del oráculo r4 están en `tests/test_regresiones_023.py`.

Uso: python -m unittest tests.test_atribucion -v
"""
import copy
import unittest

from buffalo_lab import adjudicacion
from tests.test_adjudicacion import (CSV_HIST, EQ, HUELLA_CSV, INI_IGUAL, PERSONA, PRED, Base, alcance_justificacion, csv_de,
                                     filas_csv, filas_sinteticas, perfiles_de, premisa, sha)
from tests.test_diagnostico import (EMP, MAQ, PER, SHA_C1, SHA_K06, SHA_K12, BaseDiag, afirmacion, decl_testigo,
                                    maq, por_modelo, per)

HIP_MAQ, HIP_PER = "hip-maq@2", "hip-per@2"
P1 = EQ  # [S4] premisa del vocabulario contrastable: se contrasta siempre con la evidencia autorizada
# [0.2.4 D2] P1 del anexo (§4) es «mismas llegadas y mismo estado inicial»: se traduce en dos premisas contrastables,
# igualdad de entradas (P1) e igualdad del estado inicial entre brazos (P1_INICIAL), con la misma declaración.
P1_INICIAL = INI_IGUAL
P2, P3, P4 = ("Servicio codicioso", "Capacidad constante en cada brazo durante la jornada",
              "La intervención no reduce la capacidad efectiva")
P5 = "Aumento efectivo de capacidad bajo la intervención (holgura positiva)"
ENUNCIADOS = {
    "dec-just-l4": ("Bajo P1–P4, Δentregados_total = pendientes_final_ref − pendientes_final_int; con saldo final de "
                    "referencia nulo el total no puede separar rivales (anexo de trazabilidad §4, L4, AST-H01)."),
    "dec-just-o2": ("Bajo P1–P5, si algún cierre de la referencia deja cola, las trayectorias de los brazos difieren "
                    "(anexo de trazabilidad §4, O2, AST-H06)."),
}


def premisas_lema(via, p1="a_verificar"):
    """[S4; 0.2.4 D2] Premisas de los lemas L4 (vía E3) y O2 (vía E4): P1 (mismas llegadas y mismo estado inicial) son
    dos comprobaciones del vocabulario, igualdad de entradas e igualdad del estado inicial entre brazos, declaradas
    `a_verificar`; P2–P4 son supuestos de modelo asumidos; P5 (aumento efectivo de capacidad) es premisa de PER (K26f)."""
    comunes = [premisa(P1, p1), premisa(P1_INICIAL, p1), premisa(P2), premisa(P3)]
    return comunes + ([premisa(P4)] if via == "E3" else [premisa(P5, ambito={"hipotesis": [HIP_PER]})])


ALCANCES = {
    "dec-just-l4": alcance_justificacion("E3", "pendientes_final", premisas=premisas_lema("E3")),
    "dec-just-o2": alcance_justificacion("E4", "pendientes_maximo", premisas=premisas_lema("E4")),
}


def condicion(via, ref, brazo="referencia", jornada=6, agregado=None, operador=">", valor=0, premisas=None):
    agregado = agregado or ("pendientes_final" if via == "E3" else "pendientes_maximo")
    premisas = premisas if premisas is not None else premisas_lema(via)
    return {"via": via, "predicado": {"brazo": brazo, "jornada": jornada, "agregado": agregado, "operador": operador,
                                      "valor": valor, "unidad": "pedidos"},
            "justificacion": {"ref": ref, "premisas": [dict(p) for p in premisas]}}


def atribucion(aid, fref, vectores, condiciones, preds=None, metrica=None, experimento="exp-01@3", **kw):
    a = afirmacion(aid, fref, vectores, experimento=experimento, **kw)
    a["tipo"] = "atribucion"
    a["condiciones_informativas"] = condiciones
    if preds:
        a["prediccion_refs"] = list(preds)
    if metrica:
        a["metrica"] = metrica
    return a


class Apoyo:
    """Justificaciones y predicciones fabricadas comunes a las clases con y sin PySD."""

    def justificaciones(self, reg):
        """[S5] Dos decisiones vigentes de clase justificacion_matematica con el enunciado de cada lema y su alcance
        estructurado (predicado autorizado, premisas requeridas con ámbito, carácter y conclusión)."""
        refs = {}
        for eid, enunciado in ENUNCIADOS.items():
            if reg.vista().por_clave.get(f"{eid}@1") is None:
                self.registrar_justificacion(reg, eid, ALCANCES[eid], enunciado)
            refs[eid] = f"{eid}@1"
        return refs

    def predicciones(self, reg, sufijo, envolventes, experimento=None):
        """Experimento y predicciones fabricadas para un fixture: envolventes {"maq"|"per": (min, max, valores)}."""
        exp_id = experimento or f"exp-{sufijo}"
        if reg.vista().por_clave.get(f"{exp_id}@1") is None:
            self.proponer(reg, PERSONA, [{
                "id": exp_id, "tipo": "experimento", "motivo": "Experimento de prueba (fixture)",
                "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                              "soporte": {"estado": "NO_APLICA"}},
                "contenido": {"ambito": "virtual", "intervencion": "PER", "hipotesis_refs": [HIP_MAQ, HIP_PER],
                              "criterios": {k: {"nivel": "medio"} for k in ("capacidad_discriminante", "costo", "riesgo_personas",
                                                                              "reversibilidad", "tiempo", "consecuencias_error")}}}])
        elementos, refs = [], []
        for nombre, (lo, hi, vals) in envolventes.items():
            mod, hip = (MAQ, HIP_MAQ) if nombre == "maq" else (PER, HIP_PER)
            inc = {"forma": "intervalo", "minimo": lo, "maximo": hi, "valores_alcanzados": list(vals),
                   "descripcion": "Envolvente fabricada para un fixture; no es un resultado del plan histórico."}
            elementos.append({"id": f"env-{sufijo}-{nombre}", "tipo": "cifra", "motivo": "Envolvente fabricada (fixture)",
                              "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": inc,
                                            "soporte": {"estado": "ASSUMED"}},
                              "contenido": {"unidad": "pedidos", "escenario": "intervencion-menos-referencia",
                                            "periodo": {"inicio": 0, "fin": 59, "unidad_tiempo": "minuto"},
                                            "variable": {"modelo_ref": mod, "variable_id": "v_delta_entregados_total"}}})
            elementos.append({"id": f"pred-{sufijo}-{nombre}", "tipo": "prediccion", "motivo": "Predicción fabricada (fixture)",
                              "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [f"env-{sufijo}-{nombre}@1"]},
                                            "incertidumbre": dict(inc), "soporte": {"estado": "ASSUMED"}},
                              "contenido": {"experimento_ref": f"{exp_id}@1", "hipotesis_ref": hip, "sellada": False,
                                            "cifra_ref": f"env-{sufijo}-{nombre}@1", "enunciado": f"Predicción del fixture {sufijo}"}})
            refs.append(f"pred-{sufijo}-{nombre}@1")
        self.proponer(reg, PERSONA, elementos)
        return refs, f"{exp_id}@1"


def bytes_c4():
    """Fixture C4: entradas 4 por minuto en ambos brazos; referencia con capacidad 3 e intervención con 4 (Δ = +60)."""
    perfil = [4] * 60
    return csv_de(filas_sinteticas({("intervencion", 6): perfil, ("referencia", 6): perfil},
                                   {("intervencion", 6): 4, ("referencia", 6): 3}))


# --------------------------------------------------------------------------
# Vía E3 sola (sin PySD): G05, G10b, A20, premisa verificada refutada, K14 en E3 y validación
# --------------------------------------------------------------------------

class ViaE3(Apoyo, Base):

    def caso(self, contenido, envolventes, sufijo, condiciones=None, identicas=True, aplicabilidad=None, perfiles=None,
             parametros="compartidos", preparar=None):
        reg = self.copia()
        just = self.justificaciones(reg)
        if preparar:
            preparar(reg)
        fref = self.fuente_fixture(reg, f"fuente-{sufijo}", contenido)
        preds, exp = self.predicciones(reg, sufijo, envolventes)
        conds = condiciones(just) if condiciones else [condicion("E3", just["dec-just-l4"])]
        a = atribucion("at", fref, [], conds, preds=preds, metrica="entregados_total", experimento=exp, parametros=parametros)
        datos = self.compromiso(fref, contenido, afirmaciones=[a], identicas=identicas, perfiles=perfiles)
        if aplicabilidad is not None:
            datos["aplicabilidad"] = aplicabilidad
        cref = self.registrar_compromiso(reg, datos, eid="dec-compromiso-pr6", derivado=[HIP_MAQ, HIP_PER, fref])
        c, d, _ = self.adjudicar(reg, cref, "at")
        return c, d

    def test_G05_condicion_no_cumplida(self):
        """G05: con pendientes_final de referencia = 0 el Δ total no informa; E6 abstención (R11.3)."""
        contenido = BaseDiag.bytes_c1()
        self.assertEqual(sha(contenido), SHA_C1)
        c, d = self.caso(contenido, {"maq": (0, 0, [0]), "per": (1, 2, [1, 2])}, "g05")
        ev = c["evaluaciones"]
        self.assertEqual((ev["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 3))
        self.assertEqual(d["E6"]["condiciones"][0]["valor_observado"], 0)
        self.assertEqual(d["E6"]["condiciones"][0]["comprobacion"], "no_se_cumple")
        self.assertNotIn("favorece", ev["E6"])
        self.assertEqual((ev["E3"]["estado"], ev["E4"]["estado"], ev["E5"]["estado"]), ("cumple", "fuera_de_alcance", "fuera_de_alcance"))
        self.assertEqual({x["uso_autorizado"] for x in ev.values()}, {"diagnostico_matematico"})

    def test_G10b_coincidencia_sin_valor_alcanzado_y_perfil_fuera_del_plan(self):
        """G10b: E6 cumple a favor de PER solo por E3, con en_valores_alcanzados false en condicionada_a; E7
        señala que el perfil observado no está entre los del plan que produjo las predicciones (C4)."""
        aplicabilidad = [{"predicado": P1, "forma": "comprobacion_sobre_datos",
                          "comprobacion": "contexto_comun.entradas_identicas_entre_brazos"},
                         {"predicado": "Perfiles de entradas dentro de los del plan de predicción",
                          "forma": "comprobacion_sobre_datos", "comprobacion": "perfiles_del_plan:plan-e2@1"}]
        c, d = self.caso(bytes_c4(), {"maq": (0, 0, [0]), "per": (50, 89, [50, 51, 76, 77, 84, 89])}, "g10b",
                         aplicabilidad=aplicabilidad)
        ev = c["evaluaciones"]
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                         ("cumple", HIP_PER, "preferencia_condicionada"))
        ca = ev["E6"]["condicionada_a"]
        self.assertEqual((ca["naturaleza"], ca["en_valores_alcanzados"], ca["vias"]), ("solo_predictiva", False, ["E3"]))
        self.assertEqual(ca["premisas_verificadas"], [{"premisa": p, "declaracion": "a_verificar", "resultado": "verificada"}
                                                       for p in (P1, P1_INICIAL)])
        self.assertEqual([x["premisa"] for x in ca["premisas_asumidas"]], sorted([P2, P3, P4]))
        self.assertEqual({(x["justificacion"]["comprobacion_matematica"], x["justificacion"]["caracter"])
                          for x in ca["condiciones"]}, {("no_realizada", "necesaria")})
        self.assertEqual(ev["E7"]["estado"], "no_cumple")
        perfiles = d["E7"]["predicados"][1]
        self.assertEqual((perfiles["resultado"], perfiles["perfil_fuera_del_plan"]), ("no_cumple", True))
        self.assertEqual(ev["E6"]["momentos"]["diagnostico"], False)
        self.assertEqual(d["momentos"]["atribucion"], "retrospectivo")  # compromiso posterior a la fuente (K11)

    def test_A20_prediccion_unica(self):
        """Frontera A20 (0.2.3): la configuración original de r3 (una sola predicción, de PER) se rechaza en T0 por
        R11b, porque MAQ queda sin predicción; el control con las predicciones completas se admite y separa."""
        reg = self.copia()
        just = self.justificaciones(reg)
        contenido = bytes_c4()
        fref = self.fuente_fixture(reg, "fuente-a20", contenido)
        preds, exp = self.predicciones(reg, "a20", {"per": (50, 89, [50, 89])})
        a = atribucion("at", fref, [], [condicion("E3", just["dec-just-l4"])], preds=preds, metrica="entregados_total",
                       experimento=exp)
        r = self.registrar_compromiso(reg, self.compromiso(fref, contenido, afirmaciones=[a]), eid="dec-compromiso-a20", ok=False)
        self.assertTrue(any(x["codigo"] == "SPEC008-COMPROMISO" and "R11b" in x["mensaje"] and HIP_MAQ in x["mensaje"]
                            for x in r["diagnosticos"]), r["diagnosticos"])
        # La propiedad de r3 (una sola predicción no separa) se conserva con una familia de una sola rival, que
        # cumple R11b: E6 abstención.
        solo_per = self.compromiso(fref, contenido, afirmaciones=[a], rivales=[{"hipotesis_ref": HIP_PER, "modelo_refs": [PER]}])
        cref = self.registrar_compromiso(reg, solo_per, eid="dec-compromiso-a20-una", derivado=[HIP_PER, fref])
        c, d, _ = self.adjudicar(reg, cref, "at")
        self.assertEqual(c["evaluaciones"]["E6"]["estado"], "abstencion")
        self.assertIn("una sola predicción", c["evaluaciones"]["E6"]["nota"])
        c, d = self.caso(contenido, {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "a20c")
        ev = c["evaluaciones"]
        self.assertEqual((ev["E3"]["estado"], ev["E6"]["estado"], ev["E6"]["favorece"]), ("cumple", "cumple", HIP_PER))

    def test_sin_separacion_predictiva(self):
        c, d = self.caso(bytes_c4(), {"maq": (0, 100, [0, 100]), "per": (50, 89, [50, 89])}, "a05")
        self.assertEqual(c["evaluaciones"]["E6"]["estado"], "abstencion")
        self.assertIn("sin separación predictiva", c["evaluaciones"]["E6"]["nota"])

    def test_premisa_verificada_refutada_por_E7(self):
        """R11.4: entradas distintas entre brazos (sin declararlas idénticas, E2 no lo exige) refutan la premisa
        verificada P1 de la condición; E6 abstención con la premisa en la nota."""
        filas = filas_sinteticas({("intervencion", 6): [5] * 60, ("referencia", 6): [4] * 60},
                                 {("intervencion", 6): 4, ("referencia", 6): 3})
        contenido = csv_de(filas)
        c, d = self.caso(contenido, {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "ref", identicas=False)
        ev = c["evaluaciones"]
        self.assertEqual(ev["E2"]["estado"], "cumple")
        self.assertEqual(ev["E7"]["estado"], "no_cumple")
        self.assertEqual((ev["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 4))
        self.assertIn(P1, ev["E6"]["nota"])

    def test_premisa_asumida_tambien_se_refuta(self):
        """[S4, K26d/e] Asumir no inmuniza: la misma premisa del vocabulario declarada asumida, sin predicado de
        aplicabilidad que la compruebe, se contrasta igualmente y queda refutada; E6 abstención."""
        filas = filas_sinteticas({("intervencion", 6): [5] * 60, ("referencia", 6): [4] * 60},
                                 {("intervencion", 6): 4, ("referencia", 6): 3})
        c, d = self.caso(csv_de(filas), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "asu", identicas=False,
                         aplicabilidad=[], condiciones=lambda j: [condicion("E3", j["dec-just-l4"],
                                                                            premisas=premisas_lema("E3", "asumida"))])
        self.assertEqual(c["evaluaciones"]["E7"]["estado"], "fuera_de_alcance")
        self.assertEqual((c["evaluaciones"]["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 4))
        p1 = next(x for x in d["E6"]["condiciones"][0]["premisas"] if x["premisa"] == P1)
        self.assertEqual((p1["declaracion"], p1["resultado"]), ("asumida", "refutada"))

    def test_K14_justificacion_invalida_en_E3(self):
        c, d = self.caso(bytes_c4(), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "k14",
                         condiciones=lambda j: [condicion("E3", "fuente-e0-contrato@1")])
        self.assertEqual((c["evaluaciones"]["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 2))

    def test_E2_no_cumple_prevalece(self):
        """R04a (3): una incoherencia física en la fuente deja E6 en abstención aunque E3 separe."""
        filas = filas_csv(bytes_c4())
        for f in filas:
            if f["brazo"] == "intervencion" and f["minuto"] == "10":
                f["pendientes_fin"] = str(int(f["pendientes_fin"]) + 5)  # rompe la conservación
        c, d = self.caso(csv_de(filas), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "e2")
        ev = c["evaluaciones"]
        self.assertEqual(ev["E2"]["estado"], "no_cumple")
        self.assertEqual(ev["E6"]["estado"], "abstencion")
        self.assertIn("E2 no_cumple", ev["E6"]["nota"])

    def test_justificacion_no_vigente(self):
        """R11.2: la justificación citada en una versión que ya no es la vigente no es válida."""
        def nueva_version(reg):
            el = copy.deepcopy(reg.elemento("dec-just-l4@1"))
            for k in ("autor", "version", "revision", "lote", "sello"):
                el.pop(k, None)
            el["contenido"]["enunciado"] += " (revisada)"
            self.proponer(reg, PERSONA, [{k: el[k] for k in ("id", "tipo", "motivo", "atributos", "contenido")}])
        c, d = self.caso(bytes_c4(), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "nv", preparar=nueva_version)
        self.assertEqual((c["evaluaciones"]["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 2))

    def test_parametros_libres_por_jornada(self):
        """[S2, K30a] Solo vía E3 con parámetros libres por jornada: E6 cumple solo_predictiva, sin afirmar constancia
        paramétrica (antes de 0.2.3, abstención)."""
        c, d = self.caso(bytes_c4(), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "lib", parametros="libres_por_jornada")
        ev = c["evaluaciones"]["E6"]
        self.assertEqual((ev["estado"], ev["favorece"], ev["alcance"], ev["condicionada_a"]["naturaleza"]),
                         ("cumple", HIP_PER, "preferencia_condicionada", "solo_predictiva"))
        self.assertIn("constancia", ev["nota"])

    def test_E3_sin_agregado_no_evaluado(self):
        """Sin agregado del brazo intervenido (jornada incompleta) y con la condición de referencia cumplida, la
        vía E3 no compara ninguna predicción: E6 no_evaluado, nunca cumple (R04a, dependencias)."""
        filas = [f for f in filas_csv(bytes_c4()) if f["brazo"] != "intervencion" or int(f["minuto"]) < 50]
        # P1 asumida: sin contraejemplo y con entradas incompletas queda desconocida, que no bloquea a una asumida.
        c, d = self.caso(csv_de(filas), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "sin-ag",
                         perfiles=perfiles_de(bytes_c4()),
                         condiciones=lambda j: [condicion("E3", j["dec-just-l4"], premisas=premisas_lema("E3", "asumida"))])
        ev = c["evaluaciones"]
        self.assertEqual((ev["E2"]["estado"], ev["E3"]["estado"], ev["E6"]["estado"]), ("parcial", "no_evaluado", "no_evaluado"))
        # [S4] Con P1 a_verificar, la premisa sin resultado precede a la dependencia de E3 (orden de r4): abstención.
        c, d = self.caso(csv_de(filas), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "sin-ag-v",
                         perfiles=perfiles_de(bytes_c4()))
        self.assertEqual(c["evaluaciones"]["E6"]["estado"], "abstencion")
        self.assertIn("a verificar", c["evaluaciones"]["E6"]["nota"])

    def test_agregado_simulado_y_fila_delta(self):
        """Unitaria (sin registro): agregados simulados de un brazo con la correspondencia de tiempos de las filas
        (flujos en t, existencias al cierre de t) y fila Δ con tolerancia y sin observación."""
        from buffalo_lab import diagnostico
        man = {"ve_r": {"nombre": "ER", "tipo": "flujo"}, "vp_r": {"nombre": "PR", "tipo": "stock"},
               "ve_i": {"nombre": "EI", "tipo": "flujo"}, "vp_i": {"nombre": "PI", "tipo": "stock"}}
        brazos = {"referencia": {"entregados": "ve_r", "pendientes": "vp_r"},
                  "intervencion": {"entregados": "ve_i", "pendientes": "vp_i"}}
        salidas = {"ER": [3, 3, 2, 9], "PR": [0, 2, 5, 1, 7], "EI": [4, 4, 3, 9], "PI": [0, 0, 1, 0, 7]}
        f = diagnostico.agregado_simulado
        self.assertEqual([f(salidas, man, brazos, "referencia", m, 3) for m in ("entregados_total", "pendientes_final", "pendientes_maximo")],
                         [8, 1, 5])
        base = {"metrica": "entregados_total", "horizonte": 3, "tolerancia": 0}
        fila, cert = diagnostico.fila_delta(salidas, man, brazos, dict(base, observado={6: 3}), 6)
        self.assertEqual((fila["simulado"], fila["evaluada"], cert), (3, True, None))
        fila, cert = diagnostico.fila_delta(salidas, man, brazos, dict(base, observado={6: 5}), 6)
        self.assertEqual(cert, {"fila": ["delta", "entregados_total", 6], "observado": 5, "simulado": 3, "residuo": -2})
        _, cert = diagnostico.fila_delta(salidas, man, brazos, dict(base, observado={6: 5}, tolerancia=2), 6)
        self.assertIsNone(cert)
        fila, cert = diagnostico.fila_delta(salidas, man, brazos, dict(base, observado={6: None}), 6)
        self.assertEqual((fila["evaluada"], cert), (False, None))

    def test_E7_desconocido_da_parcial(self):
        aplicabilidad = [{"predicado": "Sin abandono de pedidos", "forma": "desconocido"},
                         {"predicado": "Otra comprobación", "forma": "comprobacion_sobre_datos", "comprobacion": "fuera.del.vocabulario"}]
        c, d = self.caso(bytes_c4(), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "e7", aplicabilidad=aplicabilidad)
        self.assertEqual(c["evaluaciones"]["E7"]["estado"], "parcial")
        self.assertEqual([x["resultado"] for x in d["E7"]["predicados"]], ["desconocido", "desconocido"])
        self.assertEqual(c["evaluaciones"]["E6"]["estado"], "cumple")  # E7 parcial no bloquea E6 sin premisa refutada
        c, d = self.caso(bytes_c4(), {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])}, "e7b", aplicabilidad=[])
        self.assertEqual(c["evaluaciones"]["E7"]["estado"], "fuera_de_alcance")

    def test_validacion_de_la_atribucion(self):
        """SPEC008-COMPROMISO: sin vía, condición de una vía no usada, vía E3 sin métrica, testigos sin vía E4 y
        predicado de un grupo sin perfil."""
        reg = self.copia()
        contenido = bytes_c4()
        fref = self.fuente_fixture(reg, "fuente-val", contenido)
        just = self.justificaciones(reg)
        preds, exp = self.predicciones(reg, "val", {"maq": (0, 0, [0]), "per": (50, 89, [50, 89])})
        e3 = condicion("E3", just["dec-just-l4"])

        def base(**cambios):
            a = atribucion("at", fref, [], [copy.deepcopy(e3)], preds=preds, metrica="entregados_total", experimento=exp)
            a.update(cambios)
            return self.compromiso(fref, contenido, afirmaciones=[a])
        sin_via = base()
        del sin_via["afirmaciones"][0]["prediccion_refs"]
        sin_metrica = base()
        del sin_metrica["afirmaciones"][0]["metrica"]
        con_testigo = base()
        con_testigo["familia"]["testigos"] = [decl_testigo("at", fref)]
        casos = [("sin vía", sin_via, "al menos una vía"),
                 ("condición de una vía no usada", base(condiciones_informativas=[condicion("E4", just["dec-just-o2"])]),
                  "que la afirmación no usa"),
                 ("vía E3 sin métrica", sin_metrica, "exige metrica"),
                 ("testigos sin vía E4", con_testigo, "sin vía E4"),
                 ("grupo sin perfil", base(condiciones_informativas=[condicion("E3", just["dec-just-l4"], jornada=9)]),
                  "sin perfil de entradas")]
        for nombre, datos, texto in casos:
            with self.subTest(caso=nombre):
                r = self.registrar_compromiso(reg, datos, eid="dec-compromiso-val", ok=False)
                self.assertTrue(any(x["codigo"] == "SPEC008-COMPROMISO" and texto in x["mensaje"] for x in r["diagnosticos"]),
                                r["diagnosticos"])
        self.registrar_compromiso(reg, base(), eid="dec-compromiso-val")  # control positivo


# --------------------------------------------------------------------------
# Datos históricos de E4 (empíricos, huella del custodio): G02, G11, K05, K11, K14, K16
# --------------------------------------------------------------------------

class AtribucionE4(Apoyo, BaseDiag):

    def construir(self, reg):
        just = self.justificaciones(reg)
        contenido = self.bytes_e4(reg)
        fref = self.fuente_importada(reg, "fuente-pr6-e4", contenido)
        rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
        dos = [condicion("E3", just["dec-just-l4"]), condicion("E4", just["dec-just-o2"])]
        k14 = [condicion("E3", just["dec-just-l4"]), condicion("E4", CSV_HIST)]  # una fuente no justifica
        afs = [atribucion("at-g02", fref, rival, dos, preds=PRED, metrica="entregados_total"),
               atribucion("at-g11", fref, rival, dos, preds=PRED, metrica="entregados_total"),
               atribucion("at-k05", fref, list(reversed(rival)), dos, preds=list(reversed(PRED)), metrica="entregados_total"),
               atribucion("at-k14", fref, rival, k14, preds=PRED, metrica="entregados_total"),
               atribucion("at-k16", fref, [maq(2, 1), per(4, 1)], [condicion("E4", just["dec-just-o2"])]),
               atribucion("at-r111", fref, rival, dos[:1], preds=PRED, metrica="entregados_total")]
        testigos = [decl_testigo(a, fref) for a in ("at-g02", "at-k05", "at-k14", "at-k16")]
        return self.familia_e4(reg, fref, contenido, afs, testigos, huella=HUELLA_CSV, eid="dec-compromiso-pr6")

    def familia(self):
        return self.instantanea("at-e4", self.construir)

    def test_G02_K11_dos_vias(self):
        reg, fam = self.familia()
        el, d, r = self.adj(reg, fam, "at-g02")
        c = el["contenido"]
        ev = c["evaluaciones"]
        # E4 con fila Δ: las realizaciones compatibles reproducen también Δentregados_total.
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[MAQ]["vectores_compatibles"]), ("cumple", [0, 1]))
        self.assertEqual((m[PER]["estado"], m[PER]["exclusion_exhaustiva"]), ("no_cumple", True))
        self.assertTrue(all(fd["evaluada"] and fd["simulado"] == fd["observado"] for v in m[MAQ]["vectores"] for fd in v["delta"]))
        self.assertEqual(d["E4"]["delta"]["metrica"], "entregados_total")
        # E5 no_cumple con EMPATE indistinguible (G11 con testigo).
        self.assertEqual((ev["E5"]["estado"], ev["E5"]["testigos_indistinguibles"]), ("no_cumple", [EMP]))
        # E6: cumple a favor de MAQ, preferencia condicionada (E5 no_cumple), estructural condicionada.
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                         ("cumple", HIP_MAQ, "preferencia_condicionada"))
        ca = ev["E6"]["condicionada_a"]
        self.assertEqual((ca["vias"], ca["naturaleza"]), (["E3", "E4"], "estructural_condicionada"))
        self.assertEqual([x["valor_observado"] for x in ca["condiciones"]], [83, 84])  # oráculo: 83 (E3), 84 (E4)
        self.assertNotIn("en_valores_alcanzados", ca)  # adaptación: envolventes históricas sin valores alcanzados
        self.assertEqual({x["uso_autorizado"] for x in ev.values()}, {"empirico_autenticado"})
        # K11: predicción anterior a la fuente (E3 prospectivo), compromiso posterior: atribución retrospectiva.
        self.assertEqual(ev["E3"]["momentos"]["momento_prediccion"], "prospectivo")
        self.assertEqual((ev["E6"]["momentos"]["momento_compromiso"], ev["E6"]["momentos"]["diagnostico"]),
                         ("retrospectivo", True))
        self.assertEqual(d["momentos"]["atribucion"], "retrospectivo")
        self.assertIn("Atribución retrospectivo", ev["E6"]["nota"])
        self.assertTrue(c["rival_compatible"])
        self.assertEqual(r["operaciones"], [])

    def test_G11_sin_testigo(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-g11")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual(ev["E5"]["estado"], "fuera_de_capacidad")
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["alcance"]), ("cumple", "preferencia_condicionada"))

    def test_K05_R16_orden_de_la_familia(self):
        """R16: invertir el orden de rivales, predicciones y vectores no cambia E5 ni E6."""
        reg, fam = self.familia()
        a, _, _ = self.adj(reg, fam, "at-g02")
        b, _, _ = self.adj(reg, fam, "at-k05")
        for e in ("E5", "E6"):
            ea, eb = a["contenido"]["evaluaciones"][e], b["contenido"]["evaluaciones"][e]
            self.assertEqual({k: ea.get(k) for k in ("estado", "favorece", "alcance", "testigos_indistinguibles")},
                             {k: eb.get(k) for k in ("estado", "favorece", "alcance", "testigos_indistinguibles")})

    def test_K14_condicion_sin_justificacion(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-k14")
        self.assertEqual((el["contenido"]["evaluaciones"]["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 2))

    def test_R11_1_falta_la_condicion_de_una_via(self):
        """Dos vías comprometidas y solo la condición de E3: abstención por R11.1."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-r111")
        self.assertEqual((el["contenido"]["evaluaciones"]["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 1))
        self.assertIn("vía E4", el["contenido"]["evaluaciones"]["E6"]["nota"])

    def test_K16_testigo_compatible_sin_rival(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-k16")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual(ev["E5"]["estado"], "no_evaluado")
        self.assertEqual(ev["E6"]["estado"], "no_cumple")
        self.assertIn("ninguna rival compatible", ev["E6"]["nota"])
        self.assertFalse(el["contenido"]["dominio_compatible_vacio"])

    def test_invariantes_E5_E6(self):
        """Propuestas directas: el contrato rechaza una E6 o una E5 que no sostiene el detalle o la precedencia."""
        reg, fam = self.familia()
        contenido, detalle = adjudicacion.calcular(reg, fam["cref"], "at-g02")
        from buffalo_lab.ejecutor import Almacen
        from buffalo_lab.registro import MOTOR_ADJUDICACION
        import json

        def proponer(c, ok):
            texto = json.dumps(detalle, sort_keys=True, ensure_ascii=False, indent=1).encode("utf-8")
            s = Almacen(reg.directorio).guardar(texto)
            c = copy.deepcopy(c)
            c["artefacto"] = {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}
            el = {"id": f"adj-directa-{sha(json.dumps(c, sort_keys=True).encode())[:12]}", "tipo": "adjudicacion",
                  "motivo": "Propuesta directa (PR 6)",
                  "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [fam["cref"], fam["fuente"]]},
                                "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                  "contenido": c}
            return self.proponer(reg, dict(MOTOR_ADJUDICACION), [el], ok=ok)

        def con(f):
            c = copy.deepcopy(contenido)
            f(c["evaluaciones"])
            return c
        casos = {
            "favorece_ajena": (lambda e: e["E6"].update(favorece="hip-maq@1"), "no es una rival de la familia"),
            "identificada_con_E5_no_cumple": (lambda e: e["E6"].update(alcance="identificada_frente_a_testigos"),
                                              "identificada_frente_a_testigos exige"),
            "favorece_la_excluida": (lambda e: e["E6"].update(favorece=HIP_PER), "una sola rival compatible"),
            "condiciones_alteradas": (lambda e: e["E6"]["condicionada_a"]["condiciones"].pop(), "condicionada_a no cita"),
            "abstencion_con_favorecida": (lambda e: e["E6"].update(estado="abstencion"), "no favorece a ninguna rival"),
            "E5_cumple": (lambda e: e["E5"].update(estado="cumple"), "no es el que deriva el detalle"),
            "E6_fuera_de_alcance": (lambda e: e.update(E6={"estado": "fuera_de_alcance", "uso_autorizado": "empirico_autenticado"}),
                                    "no puede quedar fuera de alcance"),
            "E7_fuera_con_aplicabilidad": (lambda e: e.update(E7={"estado": "fuera_de_alcance", "uso_autorizado": "empirico_autenticado"}),
                                           "E7 fuera de alcance"),
            "momentos_sin_diagnostico": (lambda e: e["E6"]["momentos"].update(diagnostico=False), "momentos de E6"),
            # [S5] T1 nunca realiza la comprobación matemática; [S4] no favorece con una premisa refutada.
            "comprobacion_matematica_realizada": (
                lambda e: e["E6"]["condicionada_a"]["condiciones"][0]["justificacion"].update(comprobacion_matematica="realizada"),
                "no realiza la comprobación matemática"),
            "premisa_refutada_con_favorecida": (
                lambda e: e["E6"]["condicionada_a"]["premisas_verificadas"][0].update(resultado="refutada"),
                "premisa refutada o a verificar"),
        }
        for nombre, (f, texto) in casos.items():
            with self.subTest(invariante=nombre):
                r = proponer(con(f), ok=False)
                self.assertTrue(any(x["codigo"] == "SPEC008-ALCANCE" and texto in x["mensaje"] for x in r["diagnosticos"]),
                                r["diagnosticos"])
        proponer(contenido, ok=True)


# --------------------------------------------------------------------------
# E4 alterado: G04, G04b (dominio vacío); K06, K12 (R16 y R04a)
# --------------------------------------------------------------------------

class AtribucionAlterada(Apoyo, BaseDiag):

    def familia_desde(self, nombre, contenido_de, huella=None, importada=False):
        def construir(reg):
            just = self.justificaciones(reg)
            contenido = contenido_de(reg)
            fref = (self.fuente_importada(reg, f"fuente-{nombre}", contenido) if importada
                    else self.fuente_fixture(reg, f"fuente-{nombre}", contenido))
            rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
            a = atribucion("at", fref, rival, [condicion("E3", just["dec-just-l4"]), condicion("E4", just["dec-just-o2"])],
                           preds=PRED, metrica="entregados_total")
            return self.familia_e4(reg, fref, contenido, [a], [decl_testigo("at", fref)], huella=huella,
                                   eid="dec-compromiso-pr6")
        return self.instantanea(nombre, construir)

    def test_G04_dominio_vacio(self):
        reg, fam = self.familia_desde("g04", self.bytes_alterado)
        el, d, _ = self.adj(reg, fam, "at")
        c = el["contenido"]
        self.assertTrue(c["dominio_compatible_vacio"])
        self.assertEqual(c["evaluaciones"]["E6"]["estado"], "no_cumple")
        self.assertIn("familia declarada sin realización compatible", c["evaluaciones"]["E6"]["nota"])

    def test_G04b_huella_prevalece(self):
        reg, fam = self.familia_desde("g04b", self.bytes_alterado, huella=HUELLA_CSV)
        el, d, _ = self.adj(reg, fam, "at")
        c = el["contenido"]
        self.assertTrue(c["dominio_compatible_vacio"])
        self.assertEqual(c["evaluaciones"]["E6"]["estado"], "abstencion")
        self.assertIn("dato no autenticado", c["evaluaciones"]["E6"]["nota"])

    def test_K06_brazos_en_orden_inverso(self):
        def k06(reg):
            contenido = csv_de(list(reversed(filas_csv(self.bytes_e4(reg)))))
            self.assertEqual(sha(contenido), SHA_K06)
            return contenido
        reg, fam = self.familia_desde("k06", k06)
        el, d, _ = self.adj(reg, fam, "at")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["uso_autorizado"]),
                         ("cumple", HIP_MAQ, "diagnostico_matematico"))

    def test_K12_crlf_empirico(self):
        def k12(reg):
            contenido = self.bytes_e4(reg).replace(b"\n", b"\r\n")
            self.assertEqual(sha(contenido), SHA_K12)
            return contenido
        reg, fam = self.familia_desde("k12", k12, huella=HUELLA_CSV, importada=True)
        el, d, _ = self.adj(reg, fam, "at")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual(ev["E1"]["estado"], "no_cumple")
        self.assertEqual(ev["E6"]["estado"], "abstencion")
        self.assertIn("dato no autenticado", ev["E6"]["nota"])
        self.assertEqual(por_modelo(d)[MAQ]["vectores_compatibles"], [0, 1])  # E4 se conserva como diagnóstico


# --------------------------------------------------------------------------
# C1 (sintético): G06, G06b, K21a/b/c
# --------------------------------------------------------------------------

class AtribucionC1(Apoyo, BaseDiag):

    def construir(self, reg):
        just = self.justificaciones(reg)
        contenido = self.bytes_c1()
        fref = self.fuente_fixture(reg, "fuente-pr6-c1", contenido)
        rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
        cond = [condicion("E4", just["dec-just-o2"])]
        # [K21c, 0.2.3] La afirmación incorpora la métrica y el testigo declara solo la Δ directa (solo_delta de r3).
        k21c = atribucion("at-k21c", fref, rival, cond, metrica="entregados_total")
        afs = [atribucion("at-g06", fref, rival, cond), atribucion("at-g06b", fref, rival, cond),
               atribucion("at-k21a", fref, rival, cond), atribucion("at-k21b", fref, rival, cond), k21c,
               atribucion("at-k17", fref, rival, cond, por_modelo={MAQ: "muestra"})]
        testigos = [decl_testigo("at-g06b", fref), decl_testigo("at-k21a", fref),
                    decl_testigo("at-k21b", fref, alcance="muestra"), decl_testigo("at-k21c", fref, observables=("delta_entregados_total",))]
        fam = self.familia_e4(reg, fref, contenido, afs, testigos, correr=False, eid="dec-compromiso-pr6")
        for aid, (pref, plan) in fam["planes"].items():
            self.correr(reg, pref, plan, omitir={self.escenario(plan, EMP, 0)} if aid == "at-k21a" else ())
        return fam

    def familia(self):
        return self.instantanea("at-c1", self.construir)

    def test_G06_sin_testigos(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-g06")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual(ev["E5"]["estado"], "fuera_de_capacidad")
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                         ("cumple", HIP_PER, "preferencia_condicionada"))
        self.assertEqual(ev["E6"]["condicionada_a"]["condiciones"][0]["valor_observado"], 3)  # pendientes_maximo ref
        self.assertEqual(ev["E3"]["estado"], "fuera_de_alcance")

    def test_G06b_identificada_frente_a_testigos(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-g06b")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E5"]["estado"], ev["E5"]["alcance"]), ("cumple", "identificada_frente_a_testigos"))
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                         ("cumple", HIP_PER, "identificada_frente_a_testigos"))
        self.assertEqual(ev["E6"]["uso_autorizado"], "diagnostico_matematico")
        self.assertIn("nunca identificación general", ev["E6"]["nota"])

    def test_K17_exclusion_solo_en_puntos_explorados(self):
        """R11.5: la otra rival solo está excluida en los puntos explorados de una muestra; E6 parcial con alcance
        relativa_a_puntos_explorados, favorece limitado y lista de rivales no excluidas."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-k17")
        ev = el["contenido"]["evaluaciones"]["E6"]
        self.assertEqual((ev["estado"], ev["alcance"], ev["favorece"]), ("parcial", "relativa_a_puntos_explorados", HIP_PER))
        self.assertEqual(ev["condicionada_a"]["rivales_no_excluidas"], [HIP_MAQ])

    def test_K21_testigo_no_excluido(self):
        reg, fam = self.familia()
        for aid in ("at-k21a", "at-k21b", "at-k21c"):
            with self.subTest(afirmacion=aid):
                el, d, _ = self.adj(reg, fam, aid)
                ev = el["contenido"]["evaluaciones"]
                self.assertEqual((ev["E5"]["estado"], ev["E5"]["testigos_no_excluidos"]), ("parcial", [EMP]))
                self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                                 ("cumple", HIP_PER, "preferencia_condicionada"))
                if aid == "at-k21c":
                    # Δ directa sin filas primitivas: la fila Δ se evalúa (EMPATE simula Δ = 0 = observado) y el
                    # vector queda indeterminado por proyección estricta, nunca compatible ni excluido (S6).
                    t = por_modelo(d)[EMP]
                    self.assertEqual(t["modo_delta"], {"6": "directa"})
                    self.assertEqual([v["estado"] for v in t["vectores"]], ["indeterminado"])
                    self.assertTrue(all(fd["evaluada"] for fd in t["vectores"][0]["delta"]))


# --------------------------------------------------------------------------
# Fila Δ en E4 (Q2): sin Δ, MAQ y PER compatibles por tolerancia; con Δ, MAQ queda certificada
# --------------------------------------------------------------------------

class FilaDelta(Apoyo, BaseDiag):

    def construir(self, reg):
        just = self.justificaciones(reg)
        contenido = bytes_c4()
        fref = self.fuente_fixture(reg, "fuente-pr6-c4", contenido)
        rival = [maq(3, 1), per(3, 1)]
        cond = [condicion("E4", just["dec-just-o2"])]
        # A18 (adaptación): predicciones fabricadas en conflicto con la vía E4 (MAQ contiene +60, PER no).
        preds, exp = self.predicciones(reg, "a18", {"maq": (60, 60, [60]), "per": (1, 2, [1, 2])})
        afs = [atribucion("at-delta", fref, rival, cond, metrica="entregados_total"),
               atribucion("at-sin-delta", fref, rival, cond),
               atribucion("at-a18", fref, rival, [condicion("E3", just["dec-just-l4"])] + cond, preds=preds,
                          metrica="entregados_total", experimento=exp)]
        # Tolerancias amplias en las filas: MAQ (3 por minuto) queda a 1 de las entregas observadas (4) y su cola
        # dentro de la tolerancia de pendientes; Δentregados_total (0 frente a +60) solo lo separa la fila Δ.
        return self.familia_e4(reg, fref, contenido, afs, tolerancias=[("entregados", 1), ("pendientes_fin", 100),
                                                                          ("delta_entregados_total", 0)],
                               eid="dec-compromiso-pr6")

    def familia(self):
        return self.instantanea("delta", self.construir)

    def test_Q2_fila_delta_separa(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-delta")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[MAQ]["exclusion_exhaustiva"]), ("no_cumple", True))
        cert = m[MAQ]["vectores"][0]["certificados"]
        self.assertEqual([x for x in cert if x["fila"][0] == "delta"],
                         [{"fila": ["delta", "entregados_total", 6], "observado": 60, "simulado": 0, "residuo": -60}])
        self.assertEqual(m[PER]["estado"], "cumple")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"]), ("cumple", HIP_PER))
        self.assertIn("Fila Δentregados_total", ev["E4"]["nota"])

    def test_Q2_fila_delta_sin_observacion(self):
        """Una fila Δ sin Δ observado queda sin evaluar e impide la compatibilidad del vector (indeterminado)."""
        from buffalo_lab import diagnostico
        from buffalo_lab.ejecutor import Almacen
        reg, fam = self.familia()
        pref, plan = fam["planes"]["at-delta"]
        a = next(x for x in fam["datos"]["afirmaciones"] if x["id"] == "at-delta")
        filas, mal = adjudicacion.leer_filas(Almacen(reg.directorio).leer(reg.elemento(fam["fuente"])["contenido"]["artefacto"]["sha256"]),
                                             fam["datos"]["contexto_comun"])
        self.assertEqual(mal, [])
        delta = {"metrica": "entregados_total", "jornadas": [6], "observado": {6: None}, "tolerancia": 0, "horizonte": 60}
        e4 = diagnostico.evaluar_e4(reg, reg.vista(), pref, plan, fam["datos"], a, filas, None, delta)
        m = {x["modelo_ref"]: x for x in e4["modelos"]}
        self.assertEqual((m[PER]["estado"], m[PER]["vectores"][0]["estado"]), ("parcial", "indeterminado"))
        self.assertEqual(m[PER]["vectores"][0]["delta"][0]["evaluada"], False)
        # Con parámetros libres por jornada el estado por jornada tampoco puede ser compatible.
        libres = dict(copy.deepcopy(a), parametros="libres_por_jornada")
        e4 = diagnostico.evaluar_e4(reg, reg.vista(), pref, plan, fam["datos"], libres, filas, None, delta)
        m = {x["modelo_ref"]: x for x in e4["modelos"]}
        self.assertEqual(m[PER]["vectores"][0]["por_jornada"]["6"]["estado"], "indeterminado")
        self.assertNotEqual(m[PER]["estado"], "cumple")

    def test_A18_vias_en_conflicto(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-a18")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E3"]["estado"], ev["E6"]["estado"]), ("cumple", "abstencion"))
        self.assertIn("vías en conflicto", ev["E6"]["nota"])

    def test_Q2_sin_fila_delta_no_separa(self):
        """Control: la misma familia sin métrica (sin fila Δ) deja compatibles las dos rivales; E6 abstención."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-sin-delta")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[PER]["estado"]), ("cumple", "cumple"))
        self.assertNotIn("delta", m[MAQ]["vectores"][0])
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual(ev["E6"]["estado"], "abstencion")
        self.assertIn("rivales compatibles múltiples", ev["E6"]["nota"])


if __name__ == "__main__":
    unittest.main()
