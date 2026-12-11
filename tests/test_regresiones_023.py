"""PR 6 de T0/T1 · regresiones de SPEC-008 0.2.3: K22–K33 y variantes del oráculo independiente r4.

Las entradas son las de docs/propuestas/T0_T1_REGRESIONES.md §2.7 y las variantes que añade el delta r4
(oraculo/spec008_t0_t1/r4/casos.py). Los valores esperados se transcriben de esa tabla y de
r4/resultados/salidas.json; el producto no importa ni lee el oráculo. Configuraciones:

- Base Δ2: entradas 58×0 y luego (7, 0) en ambos brazos; capacidad 2 en la referencia y 3 en la intervención;
  Δentregados_total = 2; predicciones MAQ [0, 0] y PER [2, 2].
- Puerto 5: entradas 58×0 y luego (5, 0); mismas capacidades; Δ = 1. En E4, MAQ@6 con capacidad de máquina 2
  (holgura de personal 1) entrega 2 en ambos brazos y PER@6 con capacidad de personal 2 (holgura de máquina 1)
  entrega 2 en la referencia y 3 en la intervención, como los modelos MAQ y PER del oráculo. El testigo W del
  oráculo es EMPATE con capacidad 2 (2 en ambos brazos).

Adaptaciones respecto de r4, indicadas en cada prueba: la premisa del vocabulario `perfiles_del_plan:p` usa el
plan registrado `plan-e2@1` (cuyos perfiles no contienen los observados), y S3_no_resuelta deja pendiente un
segundo vector de MAQ (capacidad 3) en lugar del vector (2, 3), que MAQ@6 no puede representar.
K28_directa_igual (testigo con capacidades (2, 3)) no se reproduce: ningún modelo testigo registrado tiene esa
ley. Los casos de E4 necesitan PySD; los de la vía E3 y los de admisión no.

Uso: python -m unittest tests.test_regresiones_023 -v
"""
import copy
import json
import unittest

from buffalo_lab import adjudicacion, diagnostico
from buffalo_lab.ejecutor import Almacen
from buffalo_lab.registro import MOTOR_ADJUDICACION
from tests.test_adjudicacion import (EQ, INI_IGUAL, INIT, PRED, Base, alcance_justificacion, csv_de, filas_sinteticas, perfiles_de,
                                     premisa, sha)
from tests.test_atribucion import (HIP_MAQ, HIP_PER, P2, P3, P4, Apoyo, atribucion, condicion, premisas_lema)
from tests.test_diagnostico import EMP, MAQ, PER, BaseDiag, decl_testigo, mascara, maq, por_modelo, per

CAPS = {("referencia", 6): 2, ("intervencion", 6): 3}
PRED_D2 = {"maq": (0, 0, [0]), "per": (2, 2, [2])}
SENSOR = "Sensor de demanda calibrado"
PLAN_P = "perfiles_del_plan:plan-e2@1"


def filas_pulso(carga=7, extra=0):
    """Pulso al final de la jornada: entradas (carga, 0) en t = 58, 59; `extra` entradas de la intervención en
    t = 59 (entradas distintas entre brazos)."""
    return filas_sinteticas({("referencia", 6): [0] * 58 + [carga, 0], ("intervencion", 6): [0] * 58 + [carga, extra]},
                            CAPS)


def borrar(filas, brazo, t, campo):
    for f in filas:
        if f["brazo"] == brazo and int(f["minuto"]) == t:
            f[campo] = ""
    return filas


def rechazo(prueba, r, texto, codigo="SPEC008-COMPROMISO"):
    prueba.assertEqual(r["resultado"], "rechazado_en_entrada")
    prueba.assertTrue(any(x["codigo"] == codigo and texto in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])


# --------------------------------------------------------------------------
# Vía E3 y admisión (sin PySD): K22–K27, K29, S4 y variantes de r4
# --------------------------------------------------------------------------

class ViaE3_023(Apoyo, Base):

    def caso(self, sufijo, filas=None, preds=PRED_D2, condiciones=None, identicas=True, aplicabilidad=None,
             parametros="compartidos", observables=("entregados", "pendientes_fin"), perfiles=None, ok=True,
             preparar=None, ajustar=None):
        reg = self.copia()
        just = self.justificaciones(reg)
        extra = preparar(reg) if preparar else None
        filas = filas if filas is not None else filas_pulso()
        contenido = csv_de(filas)
        fref = self.fuente_fixture(reg, f"fuente-{sufijo}", contenido)
        refs, exp = self.predicciones(reg, sufijo, preds) if isinstance(preds, dict) else preds(reg, sufijo)
        conds = condiciones(just, extra) if condiciones else [condicion("E3", just["dec-just-l4"])]
        a = atribucion("at", fref, [], conds, preds=refs, metrica="entregados_total", experimento=exp,
                       parametros=parametros, observables=observables)
        datos = self.compromiso(fref, contenido, afirmaciones=[a], identicas=identicas,
                                perfiles=perfiles if perfiles is not None else perfiles_de(csv_de(filas_pulso())))
        if aplicabilidad is not None:
            datos["aplicabilidad"] = aplicabilidad
        if ajustar:
            ajustar(datos)
        r = self.registrar_compromiso(reg, datos, eid=f"dec-compromiso-{sufijo}", ok=ok,
                                      derivado=[HIP_MAQ, HIP_PER, fref])
        if not ok:
            return r
        c, d, _ = self.adjudicar(reg, r, "at")
        return c, d

    def assertE6(self, c, estado, favorece=None, texto=None):
        ev = c["evaluaciones"]["E6"]
        self.assertEqual(ev["estado"], estado, ev["nota"])
        if favorece:
            self.assertEqual((ev["favorece"], ev["alcance"], ev["condicionada_a"]["naturaleza"]),
                             (favorece, "preferencia_condicionada", "solo_predictiva"))
        if texto:
            self.assertIn(texto, ev["nota"])

    # ---------------- R01b, R11b, unidad (producto) ----------------

    def test_K22_mismo_modelo_en_dos_rivales(self):
        """K22a/b: dos rivales que citan el mismo modelo en una afirmación con vía E4 se rechazan en T0, en
        cualquier orden (R01b, R16)."""
        reg = self.copia()
        just = self.justificaciones(reg)
        contenido = csv_de(filas_pulso(5))
        fref = self.fuente_fixture(reg, "fuente-k22", contenido)
        for orden in ("MAQ-PER", "PER-MAQ"):
            with self.subTest(orden=orden):
                rivales = [{"hipotesis_ref": HIP_MAQ, "modelo_refs": [MAQ]}, {"hipotesis_ref": HIP_PER, "modelo_refs": [MAQ]}]
                if orden == "PER-MAQ":
                    rivales.reverse()
                a = atribucion("at", fref, [maq(3, 1), maq(3, 2)], [condicion("E4", just["dec-just-o2"])])
                datos = self.compromiso(fref, contenido, afirmaciones=[a], rivales=rivales)
                rechazo(self, self.registrar_compromiso(reg, datos, eid="dec-compromiso-k22", ok=False),
                        "restricción de representación de T1")

    def _dos_predicciones(self, envolventes):
        def construir(reg, sufijo):
            refs, exp = [], None
            for i, (nombre, env) in enumerate(envolventes):
                r, exp = self.predicciones(reg, f"{sufijo}-{i}", {nombre: env}, experimento=f"exp-{sufijo}")
                refs += r
            return refs, exp
        return construir

    def test_K23_una_prediccion_por_rival(self):
        """K23a: PER con dos predicciones y MAQ sin ninguna; K23b: PER con dos. Ambos se rechazan (R11b)."""
        r = self.caso("k23a", preds=self._dos_predicciones([("per", (0, 0, [0])), ("per", (2, 2, [2]))]), ok=False)
        rechazo(self, r, f"R11b: la rival {HIP_MAQ} tiene 0")
        r = self.caso("k23b", preds=self._dos_predicciones([("maq", (0, 0, [0])), ("per", (2, 2, [2])),
                                                            ("per", (2, 2, [2]))]), ok=False)
        rechazo(self, r, f"R11b: la rival {HIP_PER} tiene 2")

    def test_K23c_K25b_control(self):
        """K23c y K25b_control: Base Δ2 con la justificación de G05 (L4): E3 cumple; E6 cumple a favor de PER,
        solo_predictiva, con comprobación matemática no realizada y carácter necesaria."""
        c, d = self.caso("k23c")
        ev = c["evaluaciones"]
        self.assertEqual((ev["E2"]["estado"], ev["E3"]["estado"]), ("cumple", "cumple"))
        self.assertE6(c, "cumple", HIP_PER)
        j = ev["E6"]["condicionada_a"]["condiciones"][0]["justificacion"]
        self.assertEqual((j["acreditacion_documental"], j["pertinencia"], j["comprobacion_matematica"], j["caracter"]),
                         ("valida", "coherente", "no_realizada", "necesaria"))
        self.assertEqual(d["agregados"], {"referencia:6": {"entregados_total": 4, "pendientes_final": 3, "pendientes_maximo": 5},
                                          "intervencion:6": {"entregados_total": 6, "pendientes_final": 1, "pendientes_maximo": 4}})

    def test_K24_unidad_distinta(self):
        def conds(just, _):
            c = condicion("E3", just["dec-just-l4"], valor=1)
            c["predicado"]["unidad"] = "millares de pedidos"
            return [c]
        rechazo(self, self.caso("k24", condiciones=conds, ok=False), "T1 no convierte unidades")

    # ---------------- acreditación y pertinencia (r4) ----------------

    def test_K25a_justificacion_de_otra_clase(self):
        """K25a: la justificación cita la decisión que registra otro compromiso: acreditación inválida, E6
        abstención (R11.2); E3 conserva su resultado."""
        def otro(reg):
            contenido = csv_de(filas_pulso())
            fref = self.fuente_fixture(reg, "fuente-k25a-otro", contenido)
            return self.registrar_compromiso(reg, self.compromiso(fref, contenido), eid="dec-compromiso-otro",
                                             derivado=[HIP_MAQ, HIP_PER, fref])
        c, d = self.caso("k25a", preparar=otro, condiciones=lambda j, ref: [condicion("E3", ref)])
        self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")
        self.assertE6(c, "abstencion", texto="clase compromiso")
        self.assertEqual(d["E6"]["paso_r11"], 2)
        self.assertEqual(d["E6"]["condiciones"][0]["justificacion"]["acreditacion_documental"], "invalida")

    def test_K25b_justificacion_impertinente(self):
        """K25b: la justificación de G06 (O2: pendientes_maximo > 0, conclusión E4/trayectorias) para la condición
        de la vía E3: pertinencia incoherente; E6 abstención (R11.2)."""
        c, d = self.caso("k25b", condiciones=lambda j, _: [condicion("E3", j["dec-just-o2"])])
        self.assertE6(c, "abstencion")
        j = d["E6"]["condiciones"][0]["justificacion"]
        self.assertEqual((j["acreditacion_documental"], j["pertinencia"]), ("valida", "incoherente"))
        self.assertIn("conclusión autorizada", j["motivo"])
        self.assertIn("no es el que autoriza", j["motivo"])

        # Solo la conclusión difiere (mismo predicado y premisas que L4, conclusión E4/trayectorias): incoherente.
        def conclusion(reg):
            return self.registrar_justificacion(reg, "dec-just-concl", alcance_justificacion(
                "E4", "pendientes_final", premisas=premisas_lema("E3"), caracter="necesaria"))
        c, d = self.caso("k25b-concl", preparar=conclusion, condiciones=lambda j, ref: [condicion("E3", ref)])
        self.assertE6(c, "abstencion")
        j = d["E6"]["condiciones"][0]["justificacion"]
        self.assertEqual(j["pertinencia"], "incoherente")
        self.assertNotIn("no es el que autoriza", j["motivo"])

    def test_K25c_predicado_no_autorizado(self):
        """K25c: «pendientes_final de la referencia = 0» con la justificación auténtica de G05 (> 0): el predicado
        no es el autorizado; E6 abstención y E3 conserva su resultado. Variante r4 sobre C1 (predicado
        verdadero, la única envolvente compatible es MAQ): la misma abstención."""
        c, d = self.caso("k25c", condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], operador="=")])
        self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")
        self.assertE6(c, "abstencion", texto="no es el que autoriza")
        c1 = filas_sinteticas({("referencia", 6): [6] + [0] * 59, ("intervencion", 6): [6] + [0] * 59},
                              {("referencia", 6): 3, ("intervencion", 6): 4})
        c, d = self.caso("k25c-g05", filas=c1, perfiles=perfiles_de(csv_de(c1)),
                         preds={"maq": (0, 0, [0]), "per": (1, 2, [1, 2])},
                         condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], operador="=")])
        self.assertEqual(d["E6"]["condiciones"][0]["comprobacion"], "se_cumple")
        self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")
        self.assertE6(c, "abstencion")

    def test_K25_premisa_requerida_omitida_y_ambito_ajeno(self):
        """Variantes r4: omitir la premisa requerida de entradas idénticas, o declarar con ámbito MAQ una premisa
        que la justificación requiere para PER: pertinencia incoherente; E6 abstención."""
        sin_p1 = [p for p in premisas_lema("E3") if p["premisa"] != EQ]
        c, d = self.caso("k25-omitida", condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=sin_p1)])
        self.assertE6(c, "abstencion", texto="faltan premisas requeridas")

        def ambito(reg):
            return self.registrar_justificacion(reg, "dec-just-ambito", alcance_justificacion(
                "E3", "pendientes_final", premisas=[premisa("P", ambito={"hipotesis": [HIP_PER]})]))
        c, d = self.caso("k25-ambito", preparar=ambito, condiciones=lambda j, ref: [
            condicion("E3", ref, premisas=[premisa("P", ambito={"hipotesis": [HIP_MAQ]})])])
        self.assertE6(c, "abstencion", texto="faltan premisas requeridas")
        self.assertEqual(d["E6"]["condiciones"][0]["justificacion"]["pertinencia"], "incoherente")

    # ---------------- premisas (S4) ----------------

    def k26a_filas(self):
        return borrar(filas_pulso(), "intervencion", 12, "pedidos_aceptados")

    def test_K26a_premisa_a_verificar_desconocida(self):
        """K26a: entradas idénticas a verificar, sin exigirlas en el contexto; falta la entrada de la intervención en
        t = 12 y ningún par recibido difiere: desconocida; E6 abstención («premisa a verificar sin resultado»)."""
        c, d = self.caso("k26a", filas=self.k26a_filas(), identicas=False, aplicabilidad=[])
        self.assertEqual(c["evaluaciones"]["E2"]["estado"], "parcial")
        self.assertE6(c, "abstencion", texto="premisa a verificar sin resultado")
        p1 = d["E6"]["condiciones"][0]["premisas"][0]
        self.assertEqual((p1["premisa"], p1["declaracion"], p1["resultado"]), (EQ, "a_verificar", "desconocida"))

    def test_K26a_prima_fuera_del_vocabulario(self):
        """K26a′: una premisa fuera del vocabulario contrastable declarada a_verificar se rechaza en T0."""
        conds = lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas_lema("E3") + [premisa(SENSOR, "a_verificar")])]
        rechazo(self, self.caso("k26ap", condiciones=conds, ok=False), "solo puede declararse asumida")

    def test_K26b_premisas_asumidas(self):
        """K26b: K26a con la premisa asumida y «Sensor de demanda calibrado» asumida: E6 cumple; las dos en
        premisas_asumidas, la primera con resultado desconocida."""
        conds = lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas_lema("E3", "asumida") + [premisa(SENSOR)])]
        c, d = self.caso("k26b", filas=self.k26a_filas(), identicas=False, aplicabilidad=[], condiciones=conds)
        self.assertE6(c, "cumple", HIP_PER)
        asumidas = {x["premisa"]: x for x in c["evaluaciones"]["E6"]["condicionada_a"]["premisas_asumidas"]}
        self.assertEqual(set(asumidas), {EQ, SENSOR, P2, P3, P4})
        self.assertEqual((asumidas[EQ]["resultado"], asumidas[SENSOR]["resultado"]), ("desconocida", "no_contrastable"))

    def mismatch(self):
        return filas_pulso(extra=1)

    def test_K26c_d_e_premisa_refutada(self):
        """K26c: a_verificar con E7 no_cumple; K26d: asumida con el mismo predicado de aplicabilidad; K26e: asumida
        sin predicado. En los tres la premisa queda refutada (asumir no inmuniza) y E6 abstención."""
        perfiles = perfiles_de(csv_de(self.mismatch()))
        aplic = [{"predicado": "Entradas idénticas", "forma": "comprobacion_sobre_datos", "comprobacion": EQ}]
        for nombre, decl, aplicabilidad in (("k26c", "a_verificar", aplic), ("k26d", "asumida", aplic), ("k26e", "asumida", [])):
            with self.subTest(caso=nombre):
                c, d = self.caso(nombre, filas=self.mismatch(), identicas=False, perfiles=perfiles, aplicabilidad=aplicabilidad,
                                 condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas_lema("E3", decl))])
                ev = c["evaluaciones"]
                self.assertEqual((ev["E2"]["estado"], ev["E3"]["estado"]), ("cumple", "cumple"))
                self.assertEqual(ev["E7"]["estado"], "no_cumple" if aplicabilidad else "fuera_de_alcance")
                self.assertE6(c, "abstencion", texto="premisa refutada")
                self.assertEqual(d["E6"]["paso_r11"], 4)

    def test_K27a_contraejemplo_con_un_faltante_previo(self):
        """K27a y S4_contraejemplo_tardio: falta la entrada de la intervención en t = 12 y en t = 59 difieren: la
        comprobación es exhaustiva y da no_cumple (t = 59), no no_evaluable; E6 abstención (refutada)."""
        filas = borrar(self.mismatch(), "intervencion", 12, "pedidos_aceptados")
        c, d = self.caso("k27a", filas=filas, identicas=False, perfiles=perfiles_de(csv_de(self.mismatch())), aplicabilidad=[])
        self.assertEqual(c["evaluaciones"]["E2"]["estado"], "parcial")
        self.assertE6(c, "abstencion", texto="premisa refutada")
        self.assertEqual(d["E6"]["condiciones"][0]["premisas"][0]["resultado"], "refutada")

    def test_K27b_S4_perfiles_del_plan(self):
        """K27b y S4_perfil_parcial_y_refutado: un grupo incompleto (falta la entrada de la intervención en t = 12)
        y otro completo fuera del plan: no_cumple por el completo; como premisa a_verificar queda refutada."""
        aplic = [{"predicado": "Perfiles del plan", "forma": "comprobacion_sobre_datos", "comprobacion": PLAN_P}]
        premisas = [premisa(PLAN_P, "a_verificar")] + premisas_lema("E3")
        c, d = self.caso("k27b", filas=self.k26a_filas(), aplicabilidad=aplic,
                         condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas)])
        e7 = d["E7"]["predicados"][0]
        self.assertEqual((e7["resultado"], e7["grupos_fuera_del_plan"]), ("no_cumple", ["referencia:6"]))
        self.assertIn("incompletos: intervencion:6", e7["motivo"])
        self.assertE6(c, "abstencion", texto="premisa refutada")

    def test_S4_estado_inicial_y_verificada_asumida(self):
        """Variantes r4 de S4: estado inicial declarado a verificar (verificada: cumple; sin el stock de la
        intervención en t = 0, desconocida: abstención) y entradas idénticas asumidas y verificadas (cumple)."""
        conds = lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=[premisa(INIT, "a_verificar")] + premisas_lema("E3"))]
        c, d = self.caso("s4-ini", condiciones=conds)
        self.assertE6(c, "cumple", HIP_PER)
        ini = next(p for p in d["E6"]["condiciones"][0]["premisas"] if p["premisa"] == INIT)
        self.assertEqual(ini["resultado"], "verificada")
        c, d = self.caso("s4-ini-d", filas=borrar(filas_pulso(), "intervencion", 0, "pendientes_fin"), condiciones=conds)
        self.assertEqual(c["evaluaciones"]["E2"]["estado"], "parcial")
        self.assertE6(c, "abstencion", texto="premisa a verificar sin resultado")
        c, d = self.caso("s4-asu", condiciones=lambda j, _: [condicion("E3", j["dec-just-l4"], premisas=premisas_lema("E3", "asumida"))])
        self.assertE6(c, "cumple", HIP_PER)
        ca = c["evaluaciones"]["E6"]["condicionada_a"]
        self.assertEqual(ca["premisas_verificadas"], [{"premisa": p, "declaracion": "asumida", "resultado": "verificada"}
                                                       for p in (EQ, INI_IGUAL)])

    # ---------------- prerrequisitos por agregado (S1) ----------------

    def test_K29a_stock_intermedio_ausente(self):
        """K29a: sin el stock de la intervención en t = 12: total 6, final 1, máximo sin valor; Δ = 2; E3 y E6 cumple."""
        c, d = self.caso("k29a", filas=borrar(filas_pulso(), "intervencion", 12, "pendientes_fin"))
        self.assertEqual((c["evaluaciones"]["E2"]["estado"], c["evaluaciones"]["E3"]["estado"]), ("parcial", "cumple"))
        self.assertEqual(d["agregados"]["intervencion:6"], {"entregados_total": 6, "pendientes_final": 1})
        self.assertE6(c, "cumple", HIP_PER)

    def test_K29b_lectura_auxiliar(self):
        """K29b-1: solo entregados comprometido; el cierre de la referencia es una lectura auxiliar autorizada por el
        predicado (fuera de la máscara) y E6 cumple. K29b-2: sin ese cierre, la condición es no_evaluable y E6
        abstención, con E3 conservado (Δ = 2)."""
        filas = borrar(filas_pulso(), "intervencion", 12, "pendientes_fin")
        c, d = self.caso("k29b1", filas=filas, observables=("entregados",))
        self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")
        self.assertE6(c, "cumple", HIP_PER)
        self.assertEqual(d["lecturas_auxiliares"][0], {"brazo": "referencia", "jornada": 6, "observable": "pendientes_fin",
                                                       "minutos": [59, 59], "celdas": 1, "recibidas": 1, "fuera_de_mascara": 1,
                                                       "via": "E3"})
        c, d = self.caso("k29b2", filas=borrar(filas, "referencia", 59, "pendientes_fin"), observables=("entregados",))
        self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")
        self.assertE6(c, "abstencion")
        self.assertEqual(d["E6"]["condiciones"][0]["comprobacion"], "no_evaluable")
        self.assertEqual(d["E6"]["paso_r11"], 3)

    def test_K29c_condicion_sobre_un_agregado_sin_valor(self):
        """K29c: sin el stock de la intervención en t = 59, una condición sobre su pendientes_final es no_evaluable
        (E6 abstención) y la de la referencia sigue valiendo (control)."""
        filas = borrar(filas_pulso(), "intervencion", 59, "pendientes_fin")

        def intervencion(reg):
            return self.registrar_justificacion(reg, "dec-just-int", alcance_justificacion(
                "E3", "pendientes_final", brazo="intervencion", premisas=premisas_lema("E3")))
        c, d = self.caso("k29c", filas=filas, preparar=intervencion,
                         condiciones=lambda j, ref: [condicion("E3", ref, brazo="intervencion")])
        self.assertEqual(d["agregados"]["intervencion:6"], {"entregados_total": 6})
        self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")
        self.assertE6(c, "abstencion")
        c, d = self.caso("k29c-ref", filas=filas)
        self.assertE6(c, "cumple", HIP_PER)

    # ---------------- K32: limitaciones del ejecutor (producto) ----------------

    def test_K32_entradas_iguales_sin_declararlas(self):
        """K32: sin exigir entradas idénticas, con series observadas y perfiles declarados iguales en los dos brazos,
        no hay motivo «entradas independientes»; con una entrada distinta, sí."""
        for nombre, filas, motivos in (("iguales", filas_pulso(5), 0), ("distintas", filas_pulso(5, extra=1), 1)):
            with self.subTest(caso=nombre):
                contenido = csv_de(filas)
                ctx = self.compromiso("fuente-k32@1", contenido, identicas=False)["contexto_comun"]
                leidas, mal = adjudicacion.leer_filas(contenido, ctx)
                self.assertEqual(mal, [])
                a = atribucion("at", "fuente-k32@1", [maq(2, 1), per(2, 1)], [])
                self.assertEqual(len(diagnostico.limitaciones(ctx, a, leidas)), motivos)


# --------------------------------------------------------------------------
# Vía E4 (PySD): K28, K30b, K31, S3, R04a, K28a y la frontera A22
# --------------------------------------------------------------------------

def mascaras_k28():
    """[K28b] entregados de ambos brazos y pendientes solo de la referencia (supera la admisión de la Δ)."""
    return {"entregados": mascara(), "pendientes_fin": mascara(roles=("referencia",))}


class Puerto5(Apoyo, BaseDiag):

    def construir(self, reg):
        just = self.justificaciones(reg)
        contenido = csv_de(filas_pulso(5))
        fref = self.fuente_fixture(reg, "fuente-p5", contenido)
        k31, exp = self.predicciones(reg, "k31", {"maq": (1, 1, [1]), "per": (0, 0, [0])})
        s3, _ = self.predicciones(reg, "s3", {"maq": (0, 0, [0]), "per": (1, 1, [1])}, experimento=exp[:-2])
        rival = [maq(2, 1), per(2, 1)]
        dos = [condicion("E3", just["dec-just-l4"]), condicion("E4", just["dec-just-o2"])]
        e4 = [condicion("E4", just["dec-just-o2"])]
        met = dict(metrica="entregados_total", experimento=exp)
        afs = [atribucion("at-k28b", fref, rival, e4, mascaras=mascaras_k28(), **met),
               atribucion("at-k31a", fref, rival, dos, preds=k31, por_modelo={MAQ: "muestra"}, **met),
               atribucion("at-k31b", fref, rival, dos, preds=k31, **met),
               atribucion("at-s3", fref, [maq(2, 1), maq(3, 1), per(2, 1)], dos, preds=k31, **met),
               atribucion("at-s3-acuerdo", fref, [maq(2, 1), maq(3, 1), per(2, 1)], dos, preds=s3, **met),
               # El esquema exige al menos una condición: falta la de la vía E4 (condición ausente en r4).
               atribucion("at-r04a", fref, [maq(2, 1), per(3, 1)], dos[:1], preds=s3, **met)]
        testigos = [decl_testigo("at-k28b", fref, observables=("pendientes_fin",), c=2)]
        fam = self.familia_e4(reg, fref, contenido, afs, testigos, correr=False, eid="dec-compromiso-p5")
        for aid, (pref, plan) in fam["planes"].items():
            omitir = {self.escenario(plan, MAQ, 1)} if aid.startswith("at-s3") else set()
            self.correr(reg, pref, plan, omitir=omitir)
        return fam

    def familia(self):
        return self.instantanea("p5", self.construir)

    def test_K28b_delta_fuera_del_alcance_del_testigo(self):
        """K28b: el testigo declara solo pendientes; su Δ (0 frente a 1) no se le aplica: sin certificados y con
        proyección estricta queda indeterminado. MAQ excluida, PER compatible; E5 parcial; E6 cumple PER,
        preferencia_condicionada."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-k28b")
        self.comprobar(el["contenido"], d, {MAQ: ("no_cumple", [], True), PER: ("cumple", [0], False),
                                            EMP: ("parcial", [], False)},
                       {"dominio_compatible_vacio": False, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": True, "realizacion_compatible": True}, "cumple")
        t = por_modelo(d)[EMP]
        self.assertEqual((t["modo_delta"], t["vectores"][0]["estado"], t["vectores"][0]["filas_con_residuo"]),
                         ({"6": "fuera_de_alcance"}, "indeterminado", 0))
        self.assertFalse(t["vectores"][0].get("delta"))  # la Δ fuera de alcance no se compara
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E5"]["estado"], ev["E5"]["testigos_no_excluidos"]), ("parcial", [EMP]))
        self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                         ("cumple", HIP_PER, "preferencia_condicionada"))

    def test_K31_vias_en_conflicto(self):
        """K31a (MAQ excluida solo en los puntos explorados) y K31b (exhaustiva): E3 favorece MAQ y E4 deja PER
        compatible: abstención por conflicto con los resultados de cada vía."""
        reg, fam = self.familia()
        for aid, exclusion in (("at-k31a", "puntos_explorados"), ("at-k31b", "exhaustiva")):
            with self.subTest(afirmacion=aid):
                el, d, _ = self.adj(reg, fam, aid)
                ev = el["contenido"]["evaluaciones"]
                self.assertEqual((ev["E3"]["estado"], ev["E4"]["estado"], ev["E6"]["estado"]), ("cumple", "cumple", "abstencion"))
                self.assertIn("vías en conflicto", ev["E6"]["nota"])
                rv = ev["E6"]["resultados_por_via"]
                self.assertEqual(rv["E3"]["favorece"], HIP_MAQ)
                self.assertEqual((rv["E4"]["compatible"], rv["E4"]["exclusion"]), (HIP_PER, {HIP_MAQ: exclusion}))

    def test_S3_rival_no_resuelta(self):
        """S3_no_resuelta: un vector de MAQ pendiente (MAQ parcial, exclusión no resuelta) y E3 a favor de MAQ:
        conflicto antes que parcial. S3_acuerdo_parcial: con E3 a favor de PER, E6 parcial relativa a los puntos
        explorados, favorece PER."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-s3")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((por_modelo(d)[MAQ]["estado"], ev["E6"]["estado"]), ("parcial", "abstencion"))
        self.assertEqual(ev["E6"]["resultados_por_via"]["E4"]["exclusion"], {HIP_MAQ: "no_resuelta"})
        el, d, _ = self.adj(reg, fam, "at-s3-acuerdo")
        ev = el["contenido"]["evaluaciones"]["E6"]
        self.assertEqual((ev["estado"], ev["favorece"], ev["alcance"]), ("parcial", HIP_PER, "relativa_a_puntos_explorados"))
        self.assertEqual(ev["condicionada_a"]["rivales_no_excluidas"], [HIP_MAQ])

    def test_R04a_vacio_antes_que_condicion_ausente(self):
        """R04a: dominio compatible vacío con la condición de la vía E4 ausente: E6 no_cumple (el vacío precede a
        R11.1). Adaptación: r4 retira todas las condiciones; el esquema del compromiso exige al menos una."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "at-r04a")
        c = el["contenido"]
        self.assertTrue(c["dominio_compatible_vacio"])
        self.assertEqual((c["evaluaciones"]["E3"]["estado"], c["evaluaciones"]["E4"]["estado"], c["evaluaciones"]["E6"]["estado"]),
                         ("cumple", "no_cumple", "no_cumple"))

    def test_K28a_delta_que_excede_lo_comprometido(self):
        """K28a: atribución E4 con métrica y la máscara de entregados solo en la referencia: SPEC008-COMPROMISO."""
        reg, fam = self.familia()
        a = atribucion("at-k28a", fam["fuente"], [maq(2, 1), per(2, 1)], [condicion("E4", "dec-just-o2@1")],
                       metrica="entregados_total", mascaras={"entregados": mascara(roles=("referencia",))})
        datos = copy.deepcopy(fam["datos"])
        datos["afirmaciones"] = [a]
        datos["familia"].pop("testigos", None)
        rechazo(self, self.registrar_compromiso(reg, datos, eid="dec-compromiso-k28a", ok=False), "excedería lo comprometido")


class Puerto5Tolerancia(Apoyo, BaseDiag):
    """K28c, su control con tolerancia de Δ 1, K28_directa_control y K28d (tolerancia por entrega 1)."""

    def construir_con(self, reg, nombre, tol_delta, filas, afs_de):
        just = self.justificaciones(reg)
        contenido = csv_de(filas)
        fref = self.fuente_fixture(reg, f"fuente-{nombre}", contenido)
        afs, testigos = afs_de(fref, [condicion("E4", just["dec-just-o2"])])
        return self.familia_e4(reg, fref, contenido, afs, testigos, eid=f"dec-compromiso-{nombre}",
                               tolerancias=[("entregados", 1), ("delta_entregados_total", tol_delta)],
                               perfiles=perfiles_de(csv_de(filas_pulso(5))))

    @staticmethod
    def afs(fref, cond, testigos):
        afs = [atribucion(aid, fref, [maq(2, 1), per(2, 1)], cond, metrica="entregados_total", mascaras=mascaras_k28())
               for aid, _ in testigos]
        return afs, [decl_testigo(aid, fref, observables=obs, c=2) for aid, obs in testigos]

    def familia(self, nombre):
        testigos = {"t1": [("at-k28c", ("entregados",)), ("at-directa", ("delta_entregados_total",))],
                    "t1d1": [("at-k28c-ctl", ("entregados",))], "k28d": [("at-k28d", ("delta_entregados_total",))]}[nombre]
        filas = borrar(filas_pulso(5), "intervencion", 59, "entregados") if nombre == "k28d" else filas_pulso(5)
        return self.instantanea(nombre, lambda reg: self.construir_con(reg, nombre, 1 if nombre == "t1d1" else 0, filas,
                                                                       lambda f, c: self.afs(f, c, testigos)))

    def test_K28c_delta_derivada_y_directa_excluyen(self):
        """K28c: el testigo con entregados de ambos brazos (Δ derivada) queda dentro de la tolerancia por fila y
        lo excluye el residuo de Δ (0 frente a 1). K28_directa_control: el testigo con Δ directa, igual. MAQ
        queda excluida por la Δ; E5 cumple y E6 cumple PER identificada_frente_a_testigos."""
        reg, fam = self.familia("t1")
        for aid, modo in (("at-k28c", "derivada"), ("at-directa", "directa")):
            with self.subTest(afirmacion=aid):
                el, d, _ = self.adj(reg, fam, aid)
                m = por_modelo(d)
                self.assertEqual({k: (x["estado"], x["exclusion_exhaustiva"]) for k, x in m.items()},
                                 {MAQ: ("no_cumple", True), PER: ("cumple", False), EMP: ("no_cumple", True)})
                self.assertEqual(m[EMP]["modo_delta"], {"6": modo})
                self.assertEqual([x for x in m[EMP]["vectores"][0]["certificados"] if x["fila"][0] == "delta"],
                                 [{"fila": ["delta", "entregados_total", 6], "observado": 1, "simulado": 0, "residuo": -1}])
                if modo == "derivada":
                    self.assertEqual([x for x in m[EMP]["vectores"][0]["certificados"] if x["fila"][0] != "delta"], [])
                ev = el["contenido"]["evaluaciones"]
                self.assertEqual(ev["E5"]["estado"], "cumple")
                self.assertEqual((ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                                 ("cumple", HIP_PER, "identificada_frente_a_testigos"))

    def test_K28c_control_tolerancia_de_delta(self):
        """Control r4: con tolerancia de Δ 1, MAQ y PER son compatibles y el testigo indeterminado: E5 parcial y
        E6 abstención (rivales compatibles múltiples)."""
        reg, fam = self.familia("t1d1")
        el, d, _ = self.adj(reg, fam, "at-k28c-ctl")
        m = por_modelo(d)
        self.assertEqual({k: x["estado"] for k, x in m.items()}, {MAQ: "cumple", PER: "cumple", EMP: "parcial"})
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E5"]["estado"], ev["E5"]["testigos_no_excluidos"]), ("parcial", [EMP]))
        self.assertEqual(ev["E6"]["estado"], "abstencion")
        self.assertIn("rivales compatibles múltiples", ev["E6"]["nota"])

    def test_K28d_delta_directa_sin_observacion(self):
        """K28d: falta un entregado de la intervención y no hay Δ observado. El testigo con Δ directa queda
        indeterminado con la fila Δ pendiente; ninguna rival es compatible; E5 no_evaluado (R10.2), E4 y E6 parcial.
        Discrepancia documentada (trazabilidad §11.2): el estado del modelo testigo es no_evaluado en el producto
        (ninguna fila evaluada) y parcial en r4; el vector es indeterminado en ambos y E4–E6 coinciden."""
        reg, fam = self.familia("k28d")
        el, d, _ = self.adj(reg, fam, "at-k28d")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[PER]["estado"]), ("parcial", "parcial"))
        self.assertEqual(m[EMP]["estado"], "no_evaluado")
        v = m[EMP]["vectores"][0]
        self.assertEqual((v["estado"], [fd["evaluada"] for fd in v["delta"]]), ("indeterminado", [False]))
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E2"]["estado"], ev["E4"]["estado"], ev["E5"]["estado"], ev["E6"]["estado"]),
                         ("parcial", "parcial", "no_evaluado", "parcial"))
        self.assertIn("rivales no resueltas", ev["E6"]["nota"])


class BaseDelta2E4(Apoyo, BaseDiag):
    """K30b (vías E3 y E4 con parámetros libres por jornada) y la frontera A22 (atribución con todo pendiente)."""

    def construir(self, reg):
        just = self.justificaciones(reg)
        contenido = csv_de(filas_pulso())
        fref = self.fuente_fixture(reg, "fuente-d2", contenido)
        preds, exp = self.predicciones(reg, "d2", PRED_D2)
        dos = [condicion("E3", just["dec-just-l4"]), condicion("E4", just["dec-just-o2"])]
        afs = [atribucion("at-k30b", fref, [maq(2, 1), per(2, 1)], dos, preds=preds, metrica="entregados_total",
                          experimento=exp, parametros="libres_por_jornada")]
        return self.familia_e4(reg, fref, contenido, afs, eid="dec-compromiso-d2")

    def test_K30b_libres_con_via_E4(self):
        reg, fam = self.instantanea("d2", self.construir)
        el, d, _ = self.adj(reg, fam, "at-k30b")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E3"]["estado"], ev["E4"]["estado"], ev["E6"]["estado"]), ("cumple", "cumple", "abstencion"))
        self.assertIn("la vía E4 con parámetros libres por jornada no certifica la constancia", ev["E6"]["nota"])
        self.assertNotIn("no existe realización compartida", ev["E6"]["nota"])
        rv = ev["E6"]["resultados_por_via"]
        self.assertEqual(rv["E3"]["favorece"], HIP_PER)
        self.assertIn("ajustes", rv["E4"])

    def construir_a22(self, reg):
        just = self.justificaciones(reg)
        contenido = self.bytes_e4(reg)
        fref = self.fuente_fixture(reg, "fuente-a22", contenido)
        rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
        a = atribucion("at-a22", fref, rival, [condicion("E3", just["dec-just-l4"]), condicion("E4", just["dec-just-o2"])],
                       preds=PRED, metrica="entregados_total")
        return self.familia_e4(reg, fref, contenido, [a], correr=False, eid="dec-compromiso-a22")

    def test_A22_atribucion_todo_pendiente(self):
        """Frontera A22 (0.2.3): datos completados con las dos predicciones que exige R11b; ninguna corrida
        ejecutada. E3 cumple; E4 no_evaluado con todas las realizaciones pendientes (comprobación original, que
        conserva también tests/test_diagnostico.py); E6 parcial («rivales no resueltas», como en r3)."""
        reg, fam = self.instantanea("a22", self.construir_a22)
        el, d, _ = self.adj(reg, fam, "at-a22")
        m = por_modelo(d)
        self.assertEqual({v["ejecucion"] for x in m.values() for v in x["vectores"]}, {"pendiente"})
        self.assertEqual({x["estado"] for x in m.values()}, {"no_evaluado"})
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E3"]["estado"], ev["E4"]["estado"], ev["E5"]["estado"], ev["E6"]["estado"]),
                         ("cumple", "no_evaluado", "fuera_de_capacidad", "parcial"))
        self.assertIn("rivales no resueltas", ev["E6"]["nota"])


if __name__ == "__main__":
    unittest.main()
