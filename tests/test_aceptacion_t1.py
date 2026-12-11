"""Aceptación dirigida de las correcciones finales de T1 (SPEC-008 0.2.4, D1–D5; dictamen científico de Astra).

Convierte en pruebas del producto los 19 escenarios del experimento de jornadas omitidas sobre a9b71bd
(`t0-t1/jornadas-omitidas-a9b71bd/`, mismos identificadores) y los controles de estados iniciales
(`inicios_distintos.py`), con las expectativas ratificadas por el investigador, más los controles nuevos que pide
D5. Cada escenario es una adjudicación completa por la vía E3 (sin PySD): fuente registrada, compromiso admitido
y adjudicación registrada. El producto no importa nada de aquí ni de los oráculos.

Universo (D1): grupos declarados en `contexto_comun.entradas.perfiles`; la máscara de la afirmación es la
jornada 6 y la jornada 7 solo está en el contexto.

Uso: python -m unittest tests.test_aceptacion_t1 -v
"""
import copy

from buffalo_lab import adjudicacion
from buffalo_lab.adjudicacion import Almacen
from buffalo_lab.analisis import datos_de_plan, serie_de_fuente
from tests.test_adjudicacion import EQ, INI_IGUAL, INIT, csv_de, filas_sinteticas, perfiles_de, premisa, trayectoria
from tests.test_atribucion import HIP_MAQ, HIP_PER, condicion, premisas_lema
import tests.test_regresiones_023 as R  # sin importar la clase: pytest la recolectaría dos veces

PLAN_P = "perfiles_del_plan:plan-e2@1"
R6, I6, R7, I7, R8, I8 = (("referencia", 6), ("intervencion", 6), ("referencia", 7), ("intervencion", 7),
                          ("referencia", 8), ("intervencion", 8))
CAPS = {R6: 2, I6: 3, R7: 2, I7: 3, R8: 2, I8: 3}
J6 = [0] * 58 + [7, 0]
J7 = [(t * 7) % 4 for t in range(60)]
FUERA = [1] * 60
APLIC = {
    EQ: {"predicado": "Entradas idénticas en ambos brazos", "forma": "comprobacion_sobre_datos", "comprobacion": EQ},
    INIT: {"predicado": "Estado inicial declarado", "forma": "comprobacion_sobre_datos", "comprobacion": INIT},
    PLAN_P: {"predicado": "Perfiles de entradas dentro de los del plan", "forma": "comprobacion_sobre_datos",
             "comprobacion": PLAN_P},
}


def construir(perfiles, extra=None, borrar=()):
    perf = {g: list(v) for g, v in perfiles.items()}
    for g, (t, d) in (extra or {}).items():
        if g in perf:
            perf[g][t] += d
    filas = filas_sinteticas(perf, CAPS)
    for rol, j, t, col in borrar:
        for f in filas:
            if (f["brazo"], f["jornada"], f["minuto"]) == (rol, j, t):
                f[col] = ""
    return filas, perf


def todo(j6=J6, j7=J7):
    return {R6: j6, I6: j6, R7: j7, I7: j7}


def sin(d, *grupos):
    return {g: v for g, v in d.items() if g not in grupos}


class AceptacionT1(R.Apoyo, R.Base):
    """Hereda los ayudantes de ViaE3_023 (caso) sin heredar sus pruebas."""
    caso = R.ViaE3_023.caso
    assertE6 = R.ViaE3_023.assertE6
    _series = None

    def series_plan(self):
        if AceptacionT1._series is None:
            reg = self.copia()
            v, al = reg.vista(), Almacen(reg.directorio)
            plan = datos_de_plan(v, al, v.por_clave.get("plan-e2@1"))
            AceptacionT1._series = [[int(x) for x in serie_de_fuente(al, v.por_clave.get(p["fuente_ref"]), p["observable_id"],
                                                                      p["jornada"], p.get("brazo"))]
                                    for p in plan["perfiles"][:2]]
        return AceptacionT1._series

    def escenario(self, sufijo, presentes, declarados, premisa_ref, declaracion, extra=None, borrar=(), identicas=True):
        """Adjudicación completa de un escenario de premisas; devuelve (contenido, detalle, premisa registrada)."""
        filas, _ = construir(presentes, extra, borrar)
        _, decl = construir(declarados, extra)
        perfiles = [{"brazo": b, "jornada": j, "valores": v} for (b, j), v in sorted(decl.items())]
        fl, _ = adjudicacion.leer_filas(csv_de(filas), {"columnas": {"brazo": "brazo", "jornada": "jornada", "minuto": "minuto",
                                                                     "entradas": "pedidos_aceptados", "entregados": "entregados",
                                                                     "pendientes": "pendientes_fin"},
                                                        "brazos": {"referencia": "referencia", "intervencion": "intervencion"},
                                                        "reloj": {"horizonte": 60}})
        ags = adjudicacion.agregados(fl, 60)
        delta = ags[I6]["entregados_total"] - ags[R6]["entregados_total"]
        premisas = premisas_lema("E3", declaracion) if premisa_ref == EQ else \
            [premisa(premisa_ref, declaracion)] + premisas_lema("E3", "asumida")
        aplic = [APLIC[EQ]] + ([APLIC[premisa_ref]] if premisa_ref != EQ else [])
        c, d = self.caso(sufijo, filas=filas, preds={"maq": (0, 0, [0]), "per": (delta, delta, [delta])}, identicas=identicas,
                         perfiles=perfiles, aplicabilidad=aplic,
                         condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas)])
        p = next(x for x in d["E6"]["condiciones"][0]["premisas"] if x["premisa"] == premisa_ref)
        return c, d, p

    def comprobar(self, c, d, p, premisa_res, e6, paso=None, favorece=HIP_PER):
        ev = c["evaluaciones"]
        self.assertEqual(ev["E3"]["estado"], "cumple", "E3 se conserva")
        self.assertEqual(p["resultado"], premisa_res, p["motivo"])
        self.assertEqual(ev["E6"]["estado"], e6, ev["E6"]["nota"])
        if e6 == "cumple":
            self.assertEqual(ev["E6"]["favorece"], favorece)
        if paso:
            self.assertEqual(d["E6"]["paso_r11"], paso)
        # [D4] soporte reconstruible y separado de la declaración
        s = p["soporte"]
        self.assertEqual(set(s) >= {"universo", "operandos", "recibidas", "comprobadas", "pendientes", "contraejemplos",
                                    "resultado", "fuente_ref"}, True, s)
        self.assertIn(p["premisa"], {x["premisa"] for x in d["lecturas_premisas"]})
        self.assertNotIn("soporte", str(ev["E6"].get("condicionada_a", {})))
        return s

    # ---------------- entradas idénticas (EQ) ----------------

    def test_EQ01_completas(self):
        c, d, p = self.escenario("eq01", todo(), todo(), EQ, "a_verificar")
        s = self.comprobar(c, d, p, "verificada", "cumple")
        self.assertEqual((s["universo"]["jornadas"], s["recibidas"], s["pendientes"]["total"]), ([6, 7], 120, 0))

    def test_EQ02_EQ03_brazo_entero_ausente(self):
        for nombre, falta in (("eq02", I7), ("eq03", R7)):
            with self.subTest(caso=nombre):
                c, d, p = self.escenario(nombre, sin(todo(), falta), todo(), EQ, "a_verificar")
                s = self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)
                self.assertEqual(c["evaluaciones"]["E2"]["estado"], "parcial")
                self.assertEqual((s["pendientes"]["total"], s["pendientes"]["detalle"]), (60, [{"jornada": 7, "minutos": [[0, 59]]}]))

    def test_EQ04_jornada_declarada_sin_datos(self):
        c, d, p = self.escenario("eq04", sin(todo(), R7, I7), todo(), EQ, "a_verificar")
        s = self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)
        self.assertEqual((s["recibidas"], s["pendientes"]["total"]), (60, 60))

    def test_EQ05_universo_parcial_declarado(self):
        solo6 = {R6: J6, I6: J6}
        c, d, p = self.escenario("eq05", solo6, solo6, EQ, "a_verificar")
        s = self.comprobar(c, d, p, "verificada", "cumple")
        self.assertEqual(s["universo"]["jornadas"], [6])

    def test_EQ06_EQ08_contraejemplo_con_grupos_ausentes(self):
        for nombre, faltan in (("eq06", (I7,)), ("eq08", (R7, I7))):
            with self.subTest(caso=nombre):
                c, d, p = self.escenario(nombre, sin(todo(), *faltan), todo(), EQ, "a_verificar", extra={I6: (59, 1)},
                                         identicas=False)
                s = self.comprobar(c, d, p, "refutada", "abstencion", paso=4)
                self.assertEqual(s["contraejemplos"]["primeros"][0], {"jornada": 6, "minuto": 59, "referencia": 0, "intervencion": 1})

    def test_EQ07_contraejemplo_en_otra_jornada_declarada(self):
        c, d, p = self.escenario("eq07", todo(), todo(), EQ, "a_verificar", extra={I7: (30, 1)}, identicas=False)
        self.comprobar(c, d, p, "refutada", "abstencion", paso=4)

    def test_EQ09_una_celda_ausente(self):
        c, d, p = self.escenario("eq09", todo(), todo(), EQ, "a_verificar", borrar=[("intervencion", 7, 10, "pedidos_aceptados")])
        s = self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)
        self.assertEqual(s["pendientes"]["detalle"], [{"jornada": 7, "minutos": [[10, 10]]}])

    def test_EQ10_asumida_sin_registrarse_verificada(self):
        c, d, p = self.escenario("eq10", sin(todo(), I7), todo(), EQ, "asumida")
        self.comprobar(c, d, p, "desconocida", "cumple")
        ca = c["evaluaciones"]["E6"]["condicionada_a"]
        self.assertNotIn(EQ, {x["premisa"] for x in ca["premisas_verificadas"]})
        self.assertIn({"premisa": EQ, "declaracion": "asumida", "resultado": "desconocida"}, ca["premisas_asumidas"])

    def test_EQ11_observaciones_fuera_del_universo_no_cuentan(self):
        """Nuevo (D1): una jornada 8 recibida pero no declarada, con entradas distintas, no altera la premisa."""
        presentes = todo() | {R8: J7, I8: [x + 1 for x in J7]}
        c, d, p = self.escenario("eq11", presentes, todo(), EQ, "a_verificar", identicas=False)
        s = self.comprobar(c, d, p, "verificada", "cumple")
        self.assertEqual(s["universo"]["jornadas"], [6, 7])

    def test_sin_instancias_no_es_evidencia_positiva(self):
        """D1: universo vacío → sin_instancias; como premisa, desconocida (nunca verificada por verdad vacua)."""
        ctx = {"columnas": {"entradas": "a", "entregados": "d", "pendientes": "z"}, "reloj": {"horizonte": 60},
               "entradas": {"perfiles": []}, "estado_inicial": {"pendientes": 0}}
        for comp in (EQ, INIT, INI_IGUAL):
            with self.subTest(comprobacion=comp):
                r = adjudicacion._comprobar(None, None, ctx, {("referencia", 6, 0): {"entradas": 1}}, comp)
                self.assertEqual(r["resultado"], "sin_instancias")
                self.assertEqual(adjudicacion.RESULTADO_PREMISA.get(r["resultado"], "desconocida"), "desconocida")

    # ---------------- estado inicial declarado (INI) ----------------

    def test_INI01_completas(self):
        c, d, p = self.escenario("ini01", todo(), todo(), INIT, "a_verificar")
        self.comprobar(c, d, p, "verificada", "cumple")

    def test_INI02_INI03_grupos_ausentes(self):
        for nombre, faltan in (("ini02", (I7,)), ("ini03", (R7, I7))):
            with self.subTest(caso=nombre):
                c, d, p = self.escenario(nombre, sin(todo(), *faltan), todo(), INIT, "a_verificar")
                s = self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)
                self.assertEqual(s["pendientes"]["total"], len(faltan))

    def test_INI04_minuto0_incompleto(self):
        c, d, p = self.escenario("ini04", todo(), todo(), INIT, "a_verificar", borrar=[("intervencion", 7, 0, "pendientes_fin")])
        self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)

    # ---------------- perfiles del plan (PLA) ----------------

    def test_PLA01_completas(self):
        s1, s2 = self.series_plan()
        c, d, p = self.escenario("pla01", todo(s1, s2), todo(s1, s2), PLAN_P, "a_verificar")
        self.comprobar(c, d, p, "verificada", "cumple")

    def test_PLA02_grupo_ausente(self):
        s1, s2 = self.series_plan()
        c, d, p = self.escenario("pla02", sin(todo(s1, s2), I7), todo(s1, s2), PLAN_P, "a_verificar")
        s = self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)
        self.assertEqual(s["discordancias_declarativas"], [])

    def test_PLA03_discordancia_declarativa_y_ausencia(self):
        s1, s2 = self.series_plan()
        c, d, p = self.escenario("pla03", sin(todo(s1, s2), I7), todo(s1, s2) | {I7: FUERA}, PLAN_P, "a_verificar",
                                 identicas=False)
        s = self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)
        self.assertEqual((s["discordancias_declarativas"], s["contraejemplos"]["total"]), (["intervencion:7"], 0))
        self.assertIn("discordancia declarativa", p["motivo"])

    def test_PLA04_perfil_observado_fuera(self):
        s1, s2 = self.series_plan()
        c, d, p = self.escenario("pla04", todo(s1, s2) | {I7: FUERA}, todo(s1, s2) | {I7: FUERA}, PLAN_P, "a_verificar",
                                 identicas=False)
        self.comprobar(c, d, p, "refutada", "abstencion", paso=4)

    def test_PLA05_una_celda_ausente(self):
        s1, s2 = self.series_plan()
        c, d, p = self.escenario("pla05", todo(s1, s2), todo(s1, s2), PLAN_P, "a_verificar",
                                 borrar=[("intervencion", 7, 10, "pedidos_aceptados")])
        self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)

    # ---------------- estados iniciales (P1 de G05/G06; D2) ----------------

    def inicio(self, sufijo, q0, caps, declarado=None, borrar=(), con_init=False, sin_inicial=False):
        """Pulso de la Base Δ2 en la jornada 6 con estados iniciales `q0` y capacidades `caps`; `declarado` es el
        estado inicial declarado en el contexto (por defecto, q0)."""
        declarado = declarado or q0
        filas = []
        for rol in ("intervencion", "referencia"):
            for t, (d, q) in enumerate(trayectoria(J6, caps[rol], q0[rol])):
                filas.append({"brazo": rol, "jornada": 6, "minuto": t, "pedidos_aceptados": J6[t], "entregados": d,
                              "pendientes_fin": q})
        for rol, t, col in borrar:
            next(f for f in filas if (f["brazo"], f["minuto"]) == (rol, t))[col] = ""
        tot = {r: sum(f["entregados"] for f in filas if f["brazo"] == r) for r in q0}

        def ajustar(datos):
            ei = {"pendientes": 0, "por_grupo": [{"brazo": r, "jornada": 6, "pendientes": declarado[r]}
                                                 for r in sorted(declarado) if declarado[r]]}
            if not ei["por_grupo"]:
                del ei["por_grupo"]
            datos["contexto_comun"]["estado_inicial"] = ei
        prem = ([premisa(INIT, "a_verificar")] if con_init else []) + premisas_lema("E3")
        if sin_inicial:
            prem = [x for x in prem if x["premisa"] != INI_IGUAL]
        full = [dict(f, pedidos_aceptados=J6[f["minuto"]]) for f in filas]
        c, d = self.caso(sufijo, filas=filas, perfiles=perfiles_de(csv_de(full)), ajustar=ajustar,
                         condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=prem)])
        p = next((x for x in d["E6"]["condiciones"][0]["premisas"] if x["premisa"] == INI_IGUAL), None)
        return c, d, p, tot

    def test_IN01_IN02_inicios_distintos(self):
        """Contraejemplo A2 de Astra: Q0 = (0, 2), c = c′ = 2: la igualdad inicial queda refutada por la declaración
        (aunque el estado inicial declarado de cada brazo sea coherente) y E6 se abstiene; E3 se conserva."""
        for nombre, con_init in (("in01", False), ("in02", True)):
            with self.subTest(caso=nombre):
                c, d, p, tot = self.inicio(nombre, {"referencia": 0, "intervencion": 2}, {"referencia": 2, "intervencion": 2},
                                           con_init=con_init)
                self.assertEqual(tot, {"referencia": 4, "intervencion": 6})
                s = self.comprobar(c, d, p, "refutada", "abstencion", paso=4)
                self.assertEqual(s["contraejemplos"]["primeros"][0],
                                 {"jornada": 6, "procedencia": "declaracion", "referencia": 0, "intervencion": 2})
                self.assertEqual(c["evaluaciones"]["E2"]["estado"], "cumple")
                if con_init:
                    ini = next(x for x in d["E6"]["condiciones"][0]["premisas"] if x["premisa"] == INIT)
                    self.assertEqual(ini["resultado"], "verificada")

    def test_IN03_iguales_no_nulos_misma_capacidad(self):
        c, d, p, _ = self.inicio("in03", {"referencia": 2, "intervencion": 2}, {"referencia": 2, "intervencion": 2})
        self.comprobar(c, d, p, "verificada", "cumple", favorece=HIP_MAQ)

    def test_IN04_iguales_nulos(self):
        c, d, p, _ = self.inicio("in04", {"referencia": 0, "intervencion": 0}, {"referencia": 2, "intervencion": 3})
        self.comprobar(c, d, p, "verificada", "cumple")

    def test_IN05_iguales_no_nulos_capacidades_distintas(self):
        """Nuevo control positivo (D5): Q0 = (2, 2), capacidades (2, 3), condición informativa satisfecha."""
        c, d, p, tot = self.inicio("in05", {"referencia": 2, "intervencion": 2}, {"referencia": 2, "intervencion": 3})
        self.assertEqual(tot, {"referencia": 6, "intervencion": 8})
        self.assertEqual(d["E6"]["condiciones"][0]["comprobacion"], "se_cumple")
        s = self.comprobar(c, d, p, "verificada", "cumple")
        self.assertEqual(s["por_jornada"],
                         [{"jornada": 6, "declarado": {"referencia": 2, "intervencion": 2},
                           "implicado": {"referencia": 2, "intervencion": 2}}])

    def test_IN06_igualdad_declarada_sin_evidencia_completa(self):
        """D5: igualdad declarada y minuto 0 incompleto en un brazo: no se acredita verificación observacional."""
        c, d, p, _ = self.inicio("in06", {"referencia": 0, "intervencion": 0}, {"referencia": 2, "intervencion": 3},
                                 borrar=[("intervencion", 0, "pendientes_fin")])
        self.comprobar(c, d, p, "desconocida", "abstencion", paso=4)

    def test_IN07_contraejemplo_observacional_y_precedencia_R04a(self):
        """Declarado (0, 0) pero el minuto 0 de la intervención implica 2: contraejemplo observacional; E2 no_cumple
        (estado inicial) precede y E6 se abstiene por R04a."""
        c, d, p, _ = self.inicio("in07", {"referencia": 0, "intervencion": 2}, {"referencia": 2, "intervencion": 2},
                                 declarado={"referencia": 0, "intervencion": 0})
        ev = c["evaluaciones"]
        self.assertEqual((ev["E2"]["estado"], ev["E6"]["estado"]), ("no_cumple", "abstencion"))
        self.assertIn("E2 no_cumple", d["E6"]["motivo"])
        self.assertEqual(p["resultado"], "refutada")
        self.assertEqual(p["soporte"]["contraejemplos"]["primeros"][0]["procedencia"], "observacion")

    def test_IN08_omitir_la_igualdad_inicial_no_elude_el_lema(self):
        """D5: el compromiso cita L4 sin declarar la igualdad inicial: pertinencia incoherente, E6 abstención (paso 2)."""
        c, d, p, _ = self.inicio("in08", {"referencia": 0, "intervencion": 2}, {"referencia": 2, "intervencion": 2},
                                 sin_inicial=True)
        self.assertIsNone(p)
        self.assertEqual(d["E6"]["condiciones"][0]["justificacion"]["pertinencia"], "incoherente")
        self.assertIn("faltan premisas requeridas", c["evaluaciones"]["E6"]["nota"])
        self.assertEqual((c["evaluaciones"]["E3"]["estado"], c["evaluaciones"]["E6"]["estado"], d["E6"]["paso_r11"]),
                         ("cumple", "abstencion", 2))

    # ---------------- brazo no declarado presente en el CSV (F1–F8; precisión del 11-XII-2026) ----------------

    def brazo_no_declarado(self, sufijo, grupos, declarados, premisas, aplic):
        """grupos {(rol, j): (entradas, capacidad, q0)} en el CSV; declarados {(rol, j): perfil} en el contexto."""
        filas = []
        for (rol, j), (ent, cap, q0) in sorted(grupos.items()):
            for t, (d, q) in enumerate(trayectoria(ent, cap, q0)):
                filas.append({"brazo": rol, "jornada": j, "minuto": t, "pedidos_aceptados": ent[t], "entregados": d,
                              "pendientes_fin": q})
        perfiles = [{"brazo": b, "jornada": j, "valores": list(v)} for (b, j), v in sorted(declarados.items())]
        tot = {r: sum(f["entregados"] for f in filas if (f["brazo"], f["jornada"]) == (r, 6)) for r in ("referencia", "intervencion")}
        delta = tot["intervencion"] - tot["referencia"]
        c, d = self.caso(sufijo, filas=filas, preds={"maq": (0, 0, [0]), "per": (delta, delta, [delta])}, identicas=False,
                         perfiles=perfiles, aplicabilidad=aplic,
                         condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas)])
        return c, d, {p["premisa"]: p for p in d["E6"]["condiciones"][0]["premisas"]}

    @staticmethod
    def p1(eq="a_verificar", ini="a_verificar", extra=()):
        from tests.test_atribucion import P2, P3, P4
        return [premisa(EQ, eq), premisa(INI_IGUAL, ini), premisa(P2), premisa(P3), premisa(P4)] + list(extra)

    def no_leido(self, p, jornada=7):
        """La premisa queda pendiente por el brazo no declarado, sin contraejemplos ni lecturas de ese brazo."""
        s = p["soporte"]
        self.assertEqual(p["resultado"], "desconocida", p["motivo"])
        self.assertEqual(s["contraejemplos"]["total"], 0)
        self.assertNotIn("intervencion:7", s["observaciones_autorizadas"]["grupos"])
        return s

    def test_F1_a_F5_brazo_no_declarado_no_verifica_ni_refuta(self):
        """Jornada 7 con solo la referencia declarada y la intervención presente en el CSV: entradas idénticas e
        igualdad inicial quedan pendientes con ese motivo; sus filas no verifican (F1, F2) ni refutan (F3, F5)."""
        base = {R6: (J6, 2, 0), I6: (J6, 3, 0)}
        decl = {R6: J6, I6: J6, R7: J7}
        distinta = [x + (1 if t == 30 else 0) for t, x in enumerate(J7)]
        ap = [APLIC[EQ]]
        casos = (("f1", base | {R7: (J7, 2, 0), I7: (J7, 3, 0)}, self.p1(ini="asumida"), EQ),
                 ("f2", base | {R7: (J7, 2, 0), I7: (J7, 3, 0)}, self.p1(), EQ),
                 ("f3", base | {R7: (J7, 2, 0), I7: (distinta, 3, 0)}, self.p1(ini="asumida"), EQ),
                 ("f4", base | {R7: (J7, 2, 0)}, self.p1(ini="asumida"), EQ),
                 ("f5", base | {R7: (J7, 2, 0), I7: (J7, 3, 2)}, self.p1(eq="asumida"), INI_IGUAL))
        for nombre, grupos, prem, bajo_prueba in casos:
            with self.subTest(caso=nombre):
                c, d, ps = self.brazo_no_declarado(nombre, grupos, decl, prem, ap)
                ev = c["evaluaciones"]
                self.assertEqual((ev["E3"]["estado"], ev["E6"]["estado"], d["E6"]["paso_r11"]), ("cumple", "abstencion", 4))
                self.assertIn("premisa a verificar sin resultado", d["E6"]["motivo"])
                self.assertNotIn("refutada", d["E6"]["motivo"])
                s = self.no_leido(ps[bajo_prueba])
                if bajo_prueba == EQ:
                    self.assertIn("brazo no declarado", ps[EQ]["motivo"])
                    self.assertEqual(s["brazos_no_declarados"], [{"jornada": 7, "brazos": ["intervencion"]}])
                    self.assertEqual((s["recibidas"], s["pendientes"]["total"]), (60, 60))
                else:
                    self.assertIn("no declarado", ps[INI_IGUAL]["motivo"])
                    self.assertEqual(s["por_jornada"][1]["implicado"], {"referencia": 0, "intervencion": None})
                if nombre != "f4":
                    self.assertEqual(d["E2"]["grupos_sin_contexto"], [["intervencion", 7]])

    def test_F6_F7_estado_inicial_y_plan_no_leen_el_brazo(self):
        """F6/F7: con las dos mitades de P1 asumidas, el estado inicial declarado y los perfiles del plan se verifican
        sobre los grupos declarados; el brazo no declarado no refuta ninguna premisa y E6 conserva la preferencia
        condicionada a las asunciones (ninguna premisa de P1 queda como verificada)."""
        s1, s2 = self.series_plan()
        for nombre, grupos, decl, extra, ap in (
                ("f6", {R6: (J6, 2, 0), I6: (J6, 3, 0), R7: (J7, 2, 0), I7: (FUERA, 3, 2)}, {R6: J6, I6: J6, R7: J7},
                 [premisa(INIT, "a_verificar")], [APLIC[EQ], APLIC[INIT]]),
                ("f7", {R6: (s1, 2, 0), I6: (s1, 3, 0), R7: (s2, 2, 0), I7: (FUERA, 3, 0)}, {R6: s1, I6: s1, R7: s2},
                 [premisa(PLAN_P, "a_verificar")], [APLIC[EQ], APLIC[PLAN_P]])):
            with self.subTest(caso=nombre):
                c, d, ps = self.brazo_no_declarado(nombre, grupos, decl, self.p1("asumida", "asumida", extra), ap)
                bajo_prueba = extra[0]["premisa"]
                self.assertEqual(ps[bajo_prueba]["resultado"], "verificada", ps[bajo_prueba]["motivo"])
                for x in (EQ, INI_IGUAL):
                    self.no_leido(ps[x])
                ev = c["evaluaciones"]
                if nombre == "f6":
                    self.assertEqual(ev["E6"]["estado"], "cumple", ev["E6"]["nota"])
                    ca = ev["E6"]["condicionada_a"]
                    self.assertEqual({x["premisa"] for x in ca["premisas_verificadas"]}, {INIT})
                    self.assertTrue({EQ, INI_IGUAL} <= {x["premisa"] for x in ca["premisas_asumidas"]})
                else:
                    self.assertEqual(ev["E3"]["estado"], "cumple")
                    self.assertNotIn("refutada", d["E6"]["motivo"])

    def test_F8_jornada_no_declarada_no_se_lee(self):
        """F8: la jornada 7 entera sin declarar, con entradas distintas, no altera las premisas (como EQ-11)."""
        distinta = [x + (1 if t == 30 else 0) for t, x in enumerate(J7)]
        c, d, ps = self.brazo_no_declarado("f8", {R6: (J6, 2, 0), I6: (J6, 3, 0), R7: (J7, 2, 0), I7: (distinta, 3, 0)},
                                           {R6: J6, I6: J6}, self.p1(ini="asumida"), [APLIC[EQ]])
        self.assertEqual((ps[EQ]["resultado"], ps[INI_IGUAL]["resultado"]), ("verificada", "verificada"))
        self.assertEqual((c["evaluaciones"]["E6"]["estado"], c["evaluaciones"]["E6"]["favorece"]), ("cumple", HIP_PER))

    # ---------------- [0.2.4] pertinencia entre instancias: G05 (dictamen diferencial de Astra sobre c27e8c2) ----------------

    @staticmethod
    def filas_g05(tarde6):
        """Datos del paquete de reproducción de Astra (`dias.py`, congelado en t0-t1/astra-diferencial-c27e8c2/):
        jornadas 6 y 11 declaradas en ambos brazos, 9 pedidos en un solo minuto (0 o 59), capacidades 2 y 3.
        Directo (tarde6=False): pulso al minuto 0 en la jornada 6 y al 59 en la 11; inverso, al revés."""
        filas, perfiles = [], []
        for dia, tarde in ((6, tarde6), (11, not tarde6)):
            arr = [0] * 60
            arr[59 if tarde else 0] = 9
            for rol, cap in (("referencia", 2), ("intervencion", 3)):
                perfiles.append({"brazo": rol, "jornada": dia, "valores": arr})
                q = 0
                for t, a in enumerate(arr):
                    d = min(q + a, cap)
                    q += a - d
                    filas.append({"brazo": rol, "jornada": dia, "minuto": t, "pedidos_aceptados": a, "entregados": d,
                                  "pendientes_fin": q})
        return filas, perfiles

    def g05(self, tarde6, dia):
        filas, perfiles = self.filas_g05(tarde6)
        return self.caso(f"g05-{int(tarde6)}-j{dia}", filas=filas, perfiles=perfiles,
                         preds={"maq": (0, 0, [0]), "per": (1, 1, [1])},
                         condiciones=lambda refs, _, j=dia: [condicion("E3", refs["dec-just-l4"], jornada=j)])

    def test_G05_cuatro_variantes_de_Astra(self):
        """Las cuatro variantes del contraejemplo: la condición solo es pertinente sobre la jornada del Δ que mide
        E3 (la 6, la de la máscara). E2 y E3 conservan su resultado en todas (Δ = 0 directo, 1 inverso)."""
        import hashlib
        esperado = {  # (tarde6, jornada): (paso R11, pertinencia, valor observado, estado E6, favorece)
            (False, 6): (3, "coherente", 0, "abstencion", None),
            (False, 11): (2, "incoherente", 7, "abstencion", None),
            (True, 6): (None, "coherente", 7, "cumple", HIP_PER),
            (True, 11): (2, "incoherente", 0, "abstencion", None),
        }
        sha = {False: "9788b4d8", True: "07ebe04d"}
        for (tarde6, dia), (paso, pert, valor, estado, fav) in esperado.items():
            with self.subTest(variante="inverso" if tarde6 else "directo", jornada=dia):
                self.assertTrue(hashlib.sha256(csv_de(self.filas_g05(tarde6)[0])).hexdigest().startswith(sha[tarde6]))
                c, d = self.g05(tarde6, dia)
                ev = c["evaluaciones"]
                self.assertEqual(ev["E2"]["estado"], "cumple", ev["E2"].get("nota"))
                self.assertEqual((d["E3"]["jornada"], d["E3"]["valor"], ev["E3"]["estado"]), (6, int(tarde6), "cumple"))
                ce = d["E6"]["condiciones"][0]
                self.assertEqual((ce["valor_observado"], ce["justificacion"]["pertinencia"]), (valor, pert))
                self.assertEqual(ce["justificacion"]["instancia"], {"jornada_condicion": dia, "jornada_conclusion": 6})
                self.assertEqual(d["E6"].get("paso_r11"), paso)
                self.assertE6(c, estado, favorece=fav)
                if pert == "incoherente":
                    self.assertIn("instancia", ce["justificacion"]["motivo"])

    # ---------------- [0.2.4] pertinencia entre instancias: controles mínimos de G06 (componente) ----------------

    @staticmethod
    def af_e4(celdas, observable="entregados"):
        """Afirmación mínima para la pertinencia de G06: máscara [(brazo, jornada, desde, hasta)]."""
        return {"tipo": "atribucion", "observables": [{"observable_id": observable, "mascara": [
            {"brazo": b, "jornada": j, "desde": d, "hasta": h} for b, j, d, h in celdas]}]}

    def test_G06_controles_de_instancia(self):
        """Controles de la pertinencia entre instancias en la vía E4, sobre `evaluar_justificacion` con la
        justificación dec-just-o2 registrada (el lema es el mismo para cualquier jornada):
        (a) aplicación pertinente: condición sobre la jornada cuyas trayectorias compara E4;
        (b) condición verdadera sobre una jornada ajena a esas trayectorias → incoherente (R11.2: E6 se abstiene);
        (c) afirmación legítima de E4 con varias jornadas: la condición sobre cualquiera de ellas es pertinente y no
            se impone una jornada única;
        (d) lectura auxiliar fuera de la máscara (pendientes_maximo con la máscara solo sobre entregados) → pertinente;
        (e) proyección parcial o con tolerancia: pertinente, y se registra como información sin extender el lema."""
        reg = self.copia()
        just = self.justificaciones(reg)
        vista = reg.vista()
        datos = {"contexto_comun": {"reloj": {"horizonte": 60}}, "regla_aceptacion": {"tolerancias": []}}
        completa = lambda *js: [(rol, j, 0, 59) for j in js for rol in ("referencia", "intervencion")]
        cond = lambda j: condicion("E4", just["dec-just-o2"], jornada=j)
        casos = {
            "a_pertinente": (self.af_e4(completa(6)), 6, "coherente", [6]),
            "b_jornada_ajena": (self.af_e4(completa(6)), 11, "incoherente", [6]),
            "b_un_solo_brazo_en_la_mascara": (self.af_e4(completa(6) + [("referencia", 11, 0, 59)]), 11, "incoherente", [6]),
            "c_varias_jornadas_6": (self.af_e4(completa(6, 11)), 6, "coherente", [6, 11]),
            "c_varias_jornadas_11": (self.af_e4(completa(6, 11)), 11, "coherente", [6, 11]),
            "d_lectura_auxiliar": (self.af_e4(completa(6), observable="entregados"), 6, "coherente", [6]),
            "e_parcial": (self.af_e4([(rol, 6, 30, 59) for rol in ("referencia", "intervencion")]), 6, "coherente", [6]),
        }
        for nombre, (af, j, pert, js) in casos.items():
            with self.subTest(nombre):
                r = adjudicacion.evaluar_justificacion(vista, af, cond(j), datos)
                self.assertEqual((r["acreditacion_documental"], r["pertinencia"]), ("valida", pert), r.get("motivo"))
                self.assertEqual((r["instancia"]["jornada_condicion"], r["instancia"]["jornadas_conclusion"]), (j, js))
                if pert == "incoherente":
                    self.assertIn("instancia", r["motivo"])
                    self.assertNotIn("proyeccion", r["instancia"])
                else:
                    self.assertNotIn("motivo", r)
        self.assertEqual(adjudicacion.evaluar_justificacion(vista, casos["e_parcial"][0], cond(6), datos)["instancia"]["proyeccion"],
                         {"entregados": {"completa": False, "tolerancia": 0}})
        con_tol = dict(datos, regla_aceptacion={"tolerancias": [{"observable_id": "entregados", "valor": 1}]})
        self.assertEqual(adjudicacion.evaluar_justificacion(vista, casos["a_pertinente"][0], cond(6), con_tol)["instancia"]["proyeccion"],
                         {"entregados": {"completa": True, "tolerancia": 1}})
