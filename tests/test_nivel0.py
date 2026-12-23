"""Las diez pruebas de aceptación del nivel 0: un recipiente, flujos constantes, mediciones exactas.

Las respuestas de la primera mitad se hicieron a mano y están escritas como números, con su cuenta al lado. Las de la
segunda mitad salen de `nivel0_referencia`, que no usa el programa examinado.
"""
import re
import unittest
from fractions import Fraction as F

from prototipos.nivel0.nucleo import Accion, Investigacion, Objetivo, Sistema

from tests import nivel0_referencia as ref

AGUA = {
    "acumulacion": "agua", "entradas": ["entrada"], "salidas": ["desagüe"],
    "costos": {"agua": 1, "entrada": 3, "desagüe": 5},
    "acciones": {"mantener": Accion(0), "entrada +1": Accion(5, cambia={"entrada": 1}),
                 "entrada +2": Accion(10, cambia={"entrada": 2}), "desagüe -2": Accion(7, cambia={"desagüe": -2}),
                 "cerrar desagüe": Accion(4, fija={"desagüe": 0})}}
LECTURAS = [(0, 100), (2, 96), (4, 92), (6, 88), (8, 84), (10, 80)]
CONSTANTE = Objetivo(0, 0, 10)
QUE_NO_BAJE = Objetivo(0, None, 10)

# Lo que se da por cierto sin haberlo medido. Los nombres los pone el núcleo; aquí se comprueba que sean estos.
OTRA_ENTRADA, OTRA_SALIDA = "no hay otra entrada (tramo 1)", "no hay otra salida (tramo 1)"
MEDIDOR = "el medidor no se desvía (tramo 1)"
CONSTANTES = "los flujos son constantes en cada tramo"
EXACTA = "la medición 1 («entrada») es exacta"
SIGUE_ENTRADA = "«entrada» sigue igual (tramo 2)"
SE_CUMPLIO = "«desagüe» quedó como se pidió (tramo 2)"
SIN_SALIDA_NUEVA = "«otra salida» sigue igual (tramo 2)"
SIN_DESVIO_NUEVO = "«desvío del medidor» sigue igual (tramo 2)"
SIN_ENTRADA_NUEVA = "«otra entrada» sigue igual (tramo 2)"
CUATRO = {frozenset({s}) for s in (SIGUE_ENTRADA, SE_CUMPLIO, SIN_SALIDA_NUEVA, SIN_DESVIO_NUEVO)}
# Lo que cambió junto con la intervención pudo cambiar solo, o porque ella lo movió.
NO_MOVIO_ENTRADA, NO_MOVIO_OTRA_ENTRADA, NO_MOVIO_OTRA_SALIDA = (
    f"la intervención no movió «{q}» (tramo 2)" for q in ("entrada", "otra entrada", "otra salida"))


def cambios(explicaciones):
    """Qué cambió en cada explicación, sin entrar en si lo provocó la intervención ni, en el flujo que ella tocó, en si falló
    o si otro cambio lo movió."""
    sin_origen = lambda s: re.sub(r"^la intervención no movió («.*»)", r"\1 sigue igual", s).replace("no cambió por su cuenta", "quedó como se pidió")
    return {frozenset(map(sin_origen, e)) for e in explicaciones}


def recipiente(lecturas=LECTURAS, **cambios):
    return Investigacion(Sistema(**{**AGUA, **cambios}), lecturas)


def despues_de_actuar(lecturas=((12, 78), (14, 76), (16, 74)), **cambios):
    """Entran 3 (medido); se pide bajar el desagüe en 2; llegan estas lecturas."""
    i = recipiente(**cambios)
    i.medir("entrada", 3)
    i.aplicar("desagüe -2")
    for t, v in lecturas:
        i.leer(t, v)
    return i


def aclarar(i, mundo):
    """Mide lo que el núcleo pida hasta que no pida más. Cada cosa se mide una vez: si la repite, algo anda mal."""
    pedidas = []
    while pedir := i.siguiente(causa=True):
        if pedir in pedidas:
            raise AssertionError(f"Vuelve a pedir «{pedir}»")
        pedidas.append(pedir)
        i.medir(pedir, mundo[pedir])
    return pedidas


class P01Conservacion(unittest.TestCase):
    def test_el_balance_es_menos_dos(self):                     # (80 - 100) / 10
        self.assertEqual(recipiente().vale("balance"), (-2, -2))

    def test_el_balance_solo_supone_que_el_medidor_no_se_desvia(self):
        i = recipiente()
        i.concluir("balance", "balance", -2)
        self.assertEqual(i.apoyos("balance"), {frozenset({MEDIDOR})})


class P02Identificabilidad(unittest.TestCase):
    def test_no_conoce_los_flujos_pero_si_sus_minimos(self):    # salida = entrada + 2, y la entrada no es negativa
        i = recipiente()
        self.assertEqual(i.vale("entrada"), (0, None))
        self.assertEqual(i.vale("desagüe"), (2, None))

    def test_admite_las_cuatro_hipotesis_y_rechaza_las_que_no_cuadran(self):
        i = recipiente()
        for entra, sale in ((0, 2), (1, 3), (3, 5), (8, 10)):
            self.assertTrue(i.cabe({"entrada": entra, "desagüe": sale}))
        for entra, sale in ((5, 3), (3, 4), (-1, 1)):
            self.assertFalse(i.cabe({"entrada": entra, "desagüe": sale}))


class P03Investigacion(unittest.TestCase):
    def test_para_conocer_los_flujos_basta_la_entrada(self):    # 3 < 5; repetir el volumen no separa entrada de salida
        self.assertEqual(recipiente().que_medir(["entrada", "desagüe"]), [frozenset({"entrada"})])

    def test_si_medir_la_salida_fuera_mas_barato_pide_la_salida(self):
        i = recipiente(costos={"agua": 1, "entrada": 5, "desagüe": 3})
        self.assertEqual(i.que_medir(["entrada", "desagüe"]), [frozenset({"desagüe"})])

    def test_para_decidir_no_hace_falta_medir(self):
        # Bajar el desagüe en 2 deja el balance en cero entre lo que entre. Medir (3) y luego cerrar (4) cuesta lo mismo.
        for objetivo in (CONSTANTE, QUE_NO_BAJE):
            self.assertEqual(recipiente().decidir(objetivo).medir, [])

    def test_pide_medir_antes_de_actuar_solo_si_puede_salir_mas_barato(self):
        # Si cerrar costara 1: medir (3) + cerrar (1) = 4, menos que 7, y cerrar serviría si no entrara nada.
        acciones = {**AGUA["acciones"], "cerrar desagüe": Accion(1, fija={"desagüe": 0})}
        d = recipiente(acciones=acciones).decidir(CONSTANTE)
        self.assertEqual((d.acciones, d.costo, d.medir), (["desagüe -2"], 7, [frozenset({"entrada"})]))


class P04Inferencia(unittest.TestCase):
    def test_salen_cinco(self):                                 # 3 - S = -2
        i = recipiente()
        i.medir("entrada", 3)
        self.assertEqual(i.vale("desagüe"), (5, 5))

    def test_que_todo_salga_por_el_desague_es_un_supuesto(self):
        i = recipiente()
        i.medir("entrada", 3)
        i.concluir("salida total", "salida total", 5)
        i.concluir("desagüe", "desagüe", 5)
        total = frozenset({MEDIDOR, OTRA_ENTRADA, CONSTANTES, EXACTA})
        self.assertEqual(i.apoyos("salida total"), {total})
        self.assertEqual(i.apoyos("desagüe"), {total | {OTRA_SALIDA}})


class P05Intervencion(unittest.TestCase):
    def test_balance_que_deja_cada_accion(self):                # con entrada 3 y salida 5
        i = recipiente()
        i.medir("entrada", 3)
        self.assertEqual({a: i.vale("balance", accion=a) for a in AGUA["acciones"]},
                         {"mantener": (-2, -2), "entrada +1": (-1, -1), "entrada +2": (0, 0),
                          "desagüe -2": (0, 0), "cerrar desagüe": (3, 3)})

    def test_la_accion_depende_del_objetivo(self):
        for medir in (False, True):                             # saber la entrada no cambia ninguna de las dos
            i = recipiente()
            if medir:
                i.medir("entrada", 3)
            constante, no_baje = i.decidir(CONSTANTE), i.decidir(QUE_NO_BAJE)
            self.assertEqual((constante.acciones, constante.costo), (["desagüe -2"], 7))
            self.assertEqual((no_baje.acciones, no_baje.costo), (["cerrar desagüe"], 4))

    def test_respeta_el_borde_del_recipiente(self):             # cerrar: 80 + 3 * 10 = 110
        i = recipiente()
        i.medir("entrada", 3)
        self.assertEqual(i.decidir(Objetivo(0, None, 10, tope=110)).acciones, ["cerrar desagüe"])
        self.assertEqual(i.decidir(Objetivo(0, None, 10, tope=109)).acciones, ["desagüe -2"])

    def test_no_recomienda_quitar_mas_de_lo_que_quizas_hay(self):
        # Sin medir solo se sabe que salen 2 o más: quitar 3 podría ser imposible. Con salida 5, ya se puede.
        i = recipiente(acciones={"desagüe -3": Accion(1, cambia={"desagüe": -3})})
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, [])
        i.medir("entrada", 3)
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, ["desagüe -3"])


class P06Prediccion(unittest.TestCase):
    def test_trayectoria_con_y_sin_intervenir(self):
        i = recipiente()
        self.assertEqual([i.proyectar(t) for t in (12, 20, 50)], [(76, 76), (60, 60), (0, 0)])
        self.assertEqual([i.proyectar(t, accion="desagüe -2") for t in (12, 14, 16)], [(80, 80)] * 3)

    def test_no_predice_agua_negativa(self):                    # 80 / 2 = 40 minutos después del 10 se vacía
        i = recipiente()
        self.assertIsNone(i.proyectar(51))
        self.assertEqual(i.se_vacia(), 50)


class P07Contradiccion(unittest.TestCase):
    def test_detecta_la_prediccion_incumplida_y_nombra_solo_lo_que_pudo_fallar(self):
        # Lo que ya estaba antes de actuar iba incluido en el -2: ni una fuga vieja, ni un medidor mal puesto, ni una
        # medición equivocada de la entrada explican que ahora baje 1 por minuto. Una entrada nueva iría al revés.
        i = despues_de_actuar()
        self.assertEqual(cambios(i.explicaciones()), CUATRO)
        # No pueden ser todos ciertos a la vez si además no había otra entrada antes, o si la que hubiera sigue igual: con
        # las dos cosas en duda cabe una entrada vieja, sin declarar, que se cortó justo al actuar.
        juntos = frozenset().union(*CUATRO) | {NO_MOVIO_ENTRADA, NO_MOVIO_OTRA_SALIDA, "«desagüe» no cambió por su cuenta (tramo 2)"}
        self.assertEqual(i.contradicciones(), {juntos | {OTRA_ENTRADA}, juntos | {SIN_ENTRADA_NUEVA, NO_MOVIO_OTRA_ENTRADA}})

    def test_si_se_cumple_no_inventa_un_problema(self):
        i = despues_de_actuar([(12, 80), (14, 80), (16, 80)])
        self.assertEqual(i.contradicciones(), set())
        self.assertEqual(i.explicaciones(), [frozenset()])

    def test_si_sube_en_vez_de_bajar_cambian_los_sospechosos(self):
        i = despues_de_actuar([(12, 82), (14, 84)])
        self.assertEqual(cambios(i.explicaciones()), CUATRO - {frozenset({SIN_SALIDA_NUEVA})} | {frozenset({SIN_ENTRADA_NUEVA})})

    def test_si_la_accion_fija_un_valor_lo_viejo_tambien_cuenta(self):
        # Se cierra el desagüe esperando +3 y solo sube 2. Como «cerrar» quita todo lo que salía por ahí, ahora sí importa
        # cuánto salía (se esperaban 86 y 92): quizá entraban 2 y no 3 (medición mala), o 1 ya se iba por otro lado, o el medidor ya se desviaba.
        i = recipiente()
        i.medir("entrada", 3)
        i.aplicar("cerrar desagüe")
        i.leer(12, 84), i.leer(14, 88)
        self.assertEqual(cambios(i.explicaciones()), CUATRO | {frozenset({s}) for s in (EXACTA, OTRA_SALIDA, MEDIDOR)})


class P08ATMS(unittest.TestCase):
    def setUp(self):
        i = self.i = recipiente()
        i.medir("entrada", 3)
        i.concluir("balance 1", "balance", -2)
        i.concluir("salían 5", "desagüe", 5)
        i.aplicar("desagüe -2")
        i.concluir("entran 3", "entrada", 3)
        i.concluir("el medidor marcará 80", "lectura", 80, t=16)
        i.concluir("habrá 80", "agua", 80, t=16)

    def test_antes_de_mirar_todo_se_sostiene(self):
        self.assertEqual({c: self.i.estado(c)[0] for c in self.i.conclusiones}, dict.fromkeys(self.i.conclusiones, "se sostiene"))

    def test_retira_lo_que_dependia_de_lo_que_fallo_y_conserva_lo_demas(self):
        for t, v in ((12, 78), (14, 76), (16, 74)):
            self.i.leer(t, v)
        estado = self.i.estado
        self.assertEqual(estado("balance 1")[0], "se sostiene")
        self.assertEqual(estado("salían 5")[0], "se sostiene")
        self.assertEqual(estado("el medidor marcará 80")[0], "retirada")
        # Siguen entrando 3, salvo que lo que cambió sea la entrada.
        que, donde = estado("entran 3")
        self.assertEqual((que, cambios(donde)), ("depende", CUATRO - {frozenset({SIGUE_ENTRADA})}))
        # Si lo que falla es el medidor, el agua sí se quedó en 80: esa conclusión no se tira, queda condicionada.
        self.assertEqual(estado("habrá 80"), ("depende", [frozenset({SIN_DESVIO_NUEVO})]))
        # En el ATMS: a la primera ya no le queda ningún conjunto de supuestos sin contradicción; a la segunda sí.
        self.assertEqual((self.i.apoyos("el medidor marcará 80"), len(self.i.apoyos("habrá 80"))), (set(), 1))

    def test_una_conclusion_con_dos_apoyos_sobrevive_si_cae_uno(self):
        # Que salen 5 se sabe por la cuenta (3 + 2) y, aparte, por haberlo medido.
        i = recipiente()
        i.medir("entrada", 3), i.medir("desagüe", 5)
        i.concluir("salen 5", "desagüe", 5)
        cuenta, directo = {CONSTANTES, EXACTA, MEDIDOR, OTRA_ENTRADA, OTRA_SALIDA}, {CONSTANTES, "la medición 2 («desagüe») es exacta"}
        self.assertEqual(i.apoyos("salen 5"), {frozenset(cuenta), frozenset(directo)})
        self.assertTrue(i.sostiene("salen 5", i.supuestos - {EXACTA}))
        self.assertFalse(i.sostiene("salen 5", i.supuestos - {EXACTA, "la medición 2 («desagüe») es exacta"}))

    def test_el_atms_coincide_con_volver_a_calcular_cada_caso(self):
        for t, v in ((12, 78), (14, 76), (16, 74)):
            self.i.leer(t, v)
        i = self.i
        for quitar in i.explicaciones():
            quedan = i.supuestos - quitar
            for c in i.conclusiones:
                self.assertEqual(i.sostiene(c, quedan), i.recalcular(c, quedan), (c, quitar))


class P09CrecimientoEstructural(unittest.TestCase):
    # Tras la contradicción: lo que daría cada medición si esa fuera la verdad, y cuánto cuesta llegar a saberlo.
    VERDADES = {SIN_SALIDA_NUEVA: ({"agua": 74, "entrada": 3, "desagüe": 3}, ("otra salida", 1), 9),
                SIGUE_ENTRADA: ({"agua": 74, "entrada": 2, "desagüe": 3}, ("entrada", 2), 4),
                SE_CUMPLIO: ({"agua": 74, "entrada": 3, "desagüe": 4}, ("desagüe", 4), 9),
                SIN_DESVIO_NUEVO: ({"agua": 80, "entrada": 3, "desagüe": 3}, ("desvío del medidor", -1), 1)}

    def test_mientras_haya_varias_explicaciones_no_agrega_ninguna(self):
        self.assertEqual(despues_de_actuar().piezas(), {})

    def test_pide_las_tres_mediciones_porque_con_dos_no_alcanza(self):
        self.assertEqual(despues_de_actuar().que_medir(causa=True), [frozenset({"agua", "entrada", "desagüe"})])

    def test_llega_a_cada_verdad_y_se_detiene_en_cuanto_la_sabe(self):
        for supuesto, (mundo, (pieza, tamano), costo) in self.VERDADES.items():
            with self.subTest(supuesto):
                i = despues_de_actuar()
                gasto = sum(i.sistema.costos[q] for q in aclarar(i, mundo))
                self.assertEqual(cambios(i.explicaciones()), {frozenset({supuesto})})
                self.assertEqual(i.vale(pieza), (tamano, tamano))
                self.assertEqual(gasto, costo)

    def test_no_agrega_nada_si_la_prediccion_se_cumple(self):
        i = despues_de_actuar([(12, 80), (14, 80), (16, 80)])
        self.assertIsNone(i.siguiente(causa=True))
        self.assertEqual(i.piezas(), {})

    def test_con_la_fuga_en_el_modelo_la_accion_cambia_y_la_prediccion_se_cumple(self):
        i = despues_de_actuar()
        for que, v in (("agua", 74), ("entrada", 3), ("desagüe", 3)):
            i.medir(que, v)
        self.assertEqual(i.piezas(), {"otra salida": (1, 1)})
        self.assertEqual(i.proyectar(20), (70, 70))             # 74 - 1 * 4
        d = i.decidir(CONSTANTE)                                # 3 + 1 - 3 - 1 = 0
        self.assertEqual((d.acciones, d.costo), (["entrada +1"], 5))
        i.aplicar("entrada +1")
        i.leer(18, 74), i.leer(20, 74)
        self.assertEqual(cambios(i.explicaciones()), {frozenset({SIN_SALIDA_NUEVA})})

    def test_los_decimales_no_se_confunden_con_un_cambio(self):     # 0.1 por minuto exacto, aunque 0.1 no sea exacto en binario
        i = recipiente([(0, 0.7), (1, 0.6), (2, 0.5), (3, 0.4)])
        self.assertEqual((i.explicaciones(), i.vale("balance")), ([frozenset()], (F(-1, 10),) * 2))

    def test_dos_cambios_a_la_vez(self):
        # Entrada 2.5 y desagüe 3.5: balance -1. Ningún cambio solo cuadra con las tres mediciones. Con dos, hay tres formas:
        # bajó la entrada (3 a 2.5) y el desagüe quedó 0.5 arriba de lo pedido; o siempre entraron 2.5 (primera medición
        # mala), salían 4.5 y el desagüe bajó 1 en vez de 2; o entraban 3.5, salían 5.5, y la entrada bajó 1.
        i = despues_de_actuar()
        for que, v in (("agua", 74), ("entrada", F(5, 2)), ("desagüe", F(7, 2))):
            i.medir(que, v)
        self.assertEqual(cambios(i.explicaciones()), {frozenset(par) for par in (
            {SIGUE_ENTRADA, SE_CUMPLIO}, {EXACTA, SE_CUMPLIO}, {EXACTA, SIGUE_ENTRADA})})


class P10Insuficiencia(unittest.TestCase):
    def test_sin_forma_de_medir_los_flujos_lo_dice_y_conserva_lo_que_sabe(self):
        i = recipiente(costos={"agua": 1})
        self.assertIsNone(i.que_medir(["entrada"]))
        self.assertEqual((i.vale("balance"), i.vale("desagüe")), ((-2, -2), (2, None)))

    def test_si_no_puede_separar_las_causas_las_deja_todas(self):
        i = despues_de_actuar()
        i.sistema.costos = {"agua": 1}
        self.assertIsNone(i.que_medir(causa=True))
        i.medir("agua", 74)
        self.assertEqual(cambios(i.explicaciones()), CUATRO - {frozenset({SIN_DESVIO_NUEVO})})

    def test_no_hace_falta_la_causa_si_todas_llevan_a_la_misma_accion(self):
        # Con la entrada 1 arriba no baja con ninguna. Cerrar cuesta menos, pero no es seguro: si bajar el desagüe fue lo que
        # abrió la fuga, cerrarlo del todo puede agrandarla.
        i = despues_de_actuar()
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, ["entrada +1"])
        # Para dejarlo constante falta un dato, el de 1: si el medidor falla no hay que hacer nada; si no, con cualquiera
        # de las otras tres causas faltan 1 por minuto y se arregla igual. Conocer la causa costaría 9.
        d = i.decidir(CONSTANTE)
        self.assertEqual((d.acciones, d.medir), ([], [frozenset({"agua"})]))
        i.medir("agua", 74)
        self.assertEqual(len(cambios(i.explicaciones())), 3)
        self.assertEqual(i.decidir(CONSTANTE).acciones, ["entrada +1"])

    def test_si_los_flujos_no_son_constantes_no_proyecta_ni_recomienda(self):
        # Fuga del 10 % del nivel por minuto: ninguna recta pasa por estas lecturas. Eso es del nivel 1.
        i = recipiente([(0, 100), (1, 90), (2, 81), (3, 72.9)])
        self.assertEqual(i.explicaciones(), [frozenset({CONSTANTES})])
        self.assertIsNone(i.proyectar(4))
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, [])
        self.assertEqual(i.sin_pieza(), [frozenset({CONSTANTES})])
        self.assertEqual(i.vale("balance"), (F(-271, 30),) * 2)     # el promedio sí se conoce: (72.9 - 100) / 3

    def test_si_ninguna_accion_alcanza_lo_dice(self):
        i = recipiente(acciones={"mantener": Accion(0), "entrada +1": Accion(5, cambia={"entrada": 1})})
        d = i.decidir(CONSTANTE)
        self.assertEqual((d.acciones, d.costo, d.medir), ([], None, []))


class OtrosNombres(unittest.TestCase):
    """El mismo problema con otras palabras da la misma respuesta. Demuestra que el núcleo no mira los nombres."""
    DOMINIOS = {"cafetería": ("pedidos pendientes", "pedidos recibidos", "pedidos entregados"),
                "justicia": ("expedientes pendientes", "denuncias recibidas", "expedientes resueltos"),
                "sin sentido": ("zz", "b", "a")}

    def recorrido(self, acumulacion, entra, sale):
        traduce = {"agua": acumulacion, "entrada": entra, "desagüe": sale}
        acciones = {n: Accion(a.costo, {traduce[f]: v for f, v in a.cambia.items()}, {traduce[f]: v for f, v in a.fija.items()})
                    for n, a in AGUA["acciones"].items()}
        i = Investigacion(Sistema(acumulacion, [entra], [sale], {traduce[c]: v for c, v in AGUA["costos"].items()}, acciones), LECTURAS)
        pedidas, mundo = [i.siguiente([entra, sale])], {acumulacion: 74, entra: 3, sale: 3}
        i.medir(entra, 3)
        elegidas = [i.decidir(CONSTANTE).acciones, i.decidir(QUE_NO_BAJE).acciones]
        i.aplicar("desagüe -2")
        for t, v in ((12, 78), (14, 76), (16, 74)):
            i.leer(t, v)
        sospechosos = len(cambios(i.explicaciones()))
        pedidas += aclarar(i, mundo)
        vuelta = {v: k for k, v in traduce.items()}
        return [vuelta[p] for p in pedidas], elegidas, sospechosos, i.piezas(), i.decidir(CONSTANTE).acciones

    def test_la_misma_investigacion(self):
        agua = self.recorrido("agua", "entrada", "desagüe")
        self.assertEqual(agua, (["entrada", "agua", "entrada", "desagüe"], [["desagüe -2"], ["cerrar desagüe"]], 4,
                                {"otra salida": (1, 1)}, ["entrada +1"]))
        for dominio, nombres in self.DOMINIOS.items():
            with self.subTest(dominio):
                self.assertEqual(self.recorrido(*nombres), agua)


class ProblemasGenerados(unittest.TestCase):
    """Problemas al azar con una o dos entradas y una o dos salidas, contra la referencia independiente."""
    SEMILLAS = range(60)

    @staticmethod
    def abrir(p):
        acciones = {n: Accion(*a) for n, a in p.acciones.items()}
        return Investigacion(Sistema(p.nombre, p.entradas, p.salidas, p.costos, acciones), p.lecturas)

    def test_balance_minimos_medicion_y_flujo_que_falta(self):
        for semilla in self.SEMILLAS:
            with self.subTest(semilla=semilla):
                p = ref.generar(semilla)
                i = self.abrir(p)
                self.assertEqual(i.vale("balance"), (ref.balance(p.flujos, p.entradas),) * 2)
                for f in p.flujos:
                    self.assertEqual(i.vale(f), (ref.minimo_posible(p, f), None))
                self.assertEqual(i.que_medir(list(p.flujos)), [ref.medicion_mas_barata(p)])
                for f in ref.medicion_mas_barata(p):
                    i.medir(f, p.flujos[f])
                self.assertEqual({f: i.vale(f) for f in p.flujos}, {f: (v, v) for f, v in p.flujos.items()})

    def test_accion_mas_barata(self):
        for semilla in self.SEMILLAS:
            p = ref.generar(semilla)
            i = self.abrir(p)
            for f in ref.medicion_mas_barata(p):
                i.medir(f, p.flujos[f])
            for lo, hi in ((0, 0), (0, None), (None, 0)):
                with self.subTest(semilla=semilla, objetivo=(lo, hi)):
                    d = i.decidir(Objetivo(lo, hi, p.horizonte))
                    self.assertEqual((d.costo, frozenset(d.acciones)), ref.mejor_accion(p, lo, hi))

    def test_encuentra_lo_que_paso_al_actuar(self):
        nombres = {"otra_salida": "otra salida", "otra_entrada": "otra entrada", "medidor": "desvío del medidor"}
        for semilla in self.SEMILLAS:
            p = ref.generar(semilla)
            i = self.abrir(p)
            for f in ref.medicion_mas_barata(p):
                i.medir(f, p.flujos[f])
            # Solo acciones que suman o restan: con las que fijan un valor hay más sospechosos (ver P07) y otra fórmula.
            accion = next((a for a, (_, cambia, _) in p.acciones.items()
                           if cambia and min(ref.con_accion(p.flujos, p.acciones[a]).values()) >= 0), "nada")
            ref.provocar(p, accion, semilla)
            marcas, mediciones = ref.mundo(p, accion, 3)
            i.aplicar(accion)
            for t, v in marcas:
                i.leer(t, v)
            with self.subTest(semilla=semilla, suceso=p.suceso):
                posibles = {nombres.get(c, f): v for (c, f), v in ref.explicaciones_posibles(p, accion).items()}
                encontradas = {}
                for e in i.explicaciones():
                    encontradas.update({q: v[0] for q, v in i.piezas(e).items()})
                self.assertEqual(encontradas, posibles)
                gasto = sum(p.costos[q] for q in aclarar(i, mediciones))
                self.assertEqual(gasto, ref.costo_de_aclarar(p, accion))
                clase, flujo, tamano = p.suceso
                cierto = {} if clase == "nada" else {nombres.get(clase, flujo): posibles[nombres.get(clase, flujo)]}
                self.assertEqual({q: v[0] for q, v in i.piezas().items()}, cierto)
                self.assertEqual((i.efecto(), i.efecto(total=True), i.cambio_fisico()), ref.atribucion(p, accion))

    def test_el_atms_nunca_sostiene_lo_que_ya_no_se_sigue(self):
        for semilla in range(10):
            p = ref.generar(semilla)
            i = self.abrir(p)
            for f in ref.medicion_mas_barata(p):
                i.medir(f, p.flujos[f])
            ref.provocar(p, "nada", semilla)
            marcas, _ = ref.mundo(p, "nada", 3)
            i.aplicar("nada")
            for q in [*p.flujos, "balance"]:
                i.concluir(q, q, i.vale(q)[0])
            i.concluir("marcará", "lectura", i.vale("lectura", t=marcas[-1][0])[0], t=marcas[-1][0])
            i.leer(*marcas[-1])
            with self.subTest(semilla=semilla, suceso=p.suceso):
                for c in i.conclusiones:
                    for e in i.explicaciones():
                        self.assertEqual(i.sostiene(c, i.supuestos - e), i.recalcular(c, i.supuestos - e), (c, e))


if __name__ == "__main__":
    unittest.main()
