"""El mismo recipiente con otras condiciones: casos A a H; I, algo cambia a la vez que la intervención; J, no hay pieza.

Las respuestas se hicieron a mano antes de correrlos; la cuenta va al lado. El recipiente es el de `test_nivel0`:
de 100 a 80 litros en diez minutos, y salvo que se diga otra cosa entran 3 y salen 5.
"""
import json
from pathlib import Path
import unittest
from fractions import Fraction as F

from prototipos.nivel0 import correr
from prototipos.nivel0.nucleo import Accion, Investigacion, Objetivo, Sistema

from tests.test_nivel0 import (AGUA, CONSTANTE, CONSTANTES, CUATRO, EXACTA, LECTURAS, MEDIDOR, NO_MOVIO_ENTRADA,
                               NO_MOVIO_OTRA_ENTRADA, NO_MOVIO_OTRA_SALIDA, OTRA_SALIDA, QUE_NO_BAJE,
                               SE_CUMPLIO, SIGUE_ENTRADA, SIN_DESVIO_NUEVO, SIN_ENTRADA_NUEVA, SIN_SALIDA_NUEVA, cambios,
                               despues_de_actuar, recipiente)

SIN_ERROR = "el medidor no tiene un error fijo"
NADIE_MAS_LO_MOVIO = "«desagüe» no cambió por su cuenta (tramo 2)"


def solo(*supuestos):
    return frozenset(supuestos)


def investigar(i, mundo, tope=9):
    """Mide lo que pida, en el orden en que lo pida. Puede repetir una medición: sirve para dudar de la anterior."""
    pedidas = []
    while (pedir := i.siguiente(causa=True)) and len(pedidas) < tope:
        pedidas.append(pedir)
        i.medir(pedir, mundo[pedir])
    return pedidas


class A_MedirLaSalidaEsMasBarato(unittest.TestCase):
    def test_cambia_el_orden_y_llega_a_lo_mismo(self):
        i = recipiente(costos={"agua": 1, "entrada": 5, "desagüe": 3})
        self.assertEqual(i.siguiente(["entrada", "desagüe"]), "desagüe")
        i.medir("desagüe", 5)
        self.assertEqual(i.vale("entrada"), (3, 3))                 # E - 5 = -2
        i.aplicar("desagüe -2")
        for t, v in ((12, 78), (14, 76), (16, 74)):
            i.leer(t, v)
        self.assertEqual(investigar(i, {"agua": 74, "entrada": 3, "desagüe": 3}), ["agua", "desagüe", "entrada"])
        self.assertEqual(i.piezas(), {"otra salida": (1, 1)})


class B_NoSePuedeTocarElDesague(unittest.TestCase):
    ACCIONES = {n: a for n, a in AGUA["acciones"].items() if "desagüe" not in n}

    def test_encuentra_otra_intervencion(self):                     # -2 + 1 = -1 no alcanza; -2 + 2 = 0
        i = recipiente(acciones=self.ACCIONES)
        for objetivo in (CONSTANTE, QUE_NO_BAJE):
            d = i.decidir(objetivo)
            self.assertEqual((d.acciones, d.costo, d.medir), (["entrada +2"], 10, []))


class C_ElMedidorSeDesvia(unittest.TestCase):
    def test_si_empieza_al_intervenir_no_toca_nada_mas(self):
        i = despues_de_actuar()
        self.assertEqual(i.decidir(CONSTANTE).medir, [solo("agua")])
        i.medir("agua", 80)
        self.assertEqual(i.explicaciones(), [solo(SIN_DESVIO_NUEVO)])
        d = i.decidir(CONSTANTE)
        self.assertEqual((d.acciones, d.costo), (["mantener"], 0))
        self.assertEqual((i.vale("lectura", t=20), i.proyectar(20)), ((70, 70), (80, 80)))

    # Peor: el medidor se desvía desde el principio. Entran 5, salen 5 y siempre hay 100 litros, pero marca 2 menos cada
    # minuto. Si se baja el desagüe en 2, el agua sube 2 por minuto y el medidor marca 80, 80, 80: «se cumplió».
    def desde_el_principio(self, medir_entrada=True, **cambios):
        i = recipiente(**cambios)
        if medir_entrada:
            i.medir("entrada", 5)
        return i

    def test_desde_el_principio_las_lecturas_solas_no_lo_delatan(self):
        i = self.desde_el_principio()
        i.aplicar("desagüe -2")
        for t in (12, 14, 16):
            i.leer(t, 80)
        self.assertEqual(i.explicaciones(), [frozenset()])

    def test_antes_de_actuar_dice_de_que_depende_y_cuanto_cuesta_comprobarlo(self):
        i = self.desde_el_principio()
        # Bajar 2 deja balance cero solo si la caída es real. Y si parte ya se iba por otro lado, quizá del desagüe no
        # salgan ni 2. Lo que pase al intervenir no se puede comprobar antes.
        self.assertEqual(i.de_que_depende("desagüe -2", CONSTANTE),
                         {MEDIDOR: "agua", OTRA_SALIDA: "desagüe", CONSTANTES: None, SIGUE_ENTRADA: None, SE_CUMPLIO: None, NADIE_MAS_LO_MOVIO: None,
                          SIN_ENTRADA_NUEVA: None, SIN_SALIDA_NUEVA: None, NO_MOVIO_ENTRADA: None,
                          NO_MOVIO_OTRA_ENTRADA: None, NO_MOVIO_OTRA_SALIDA: None})
        # Cerrar no depende del medidor: sin desagüe el agua no baja, marque lo que marque.
        self.assertEqual(i.de_que_depende("cerrar desagüe", QUE_NO_BAJE),
                         {OTRA_SALIDA: "desagüe", CONSTANTES: None, SE_CUMPLIO: None, NADIE_MAS_LO_MOVIO: None, SIN_SALIDA_NUEVA: None,
                          NO_MOVIO_OTRA_SALIDA: None})

    def test_al_comprobarlo_no_interviene(self):
        i = self.desde_el_principio()
        i.medir("agua", 100)                                        # marca 80 y hay 100
        self.assertEqual(cambios(i.explicaciones()), {solo(MEDIDOR), solo(SIN_ERROR), solo("la medición 2 («agua») es exacta")})
        d = i.decidir(CONSTANTE)                                    # si se desvía, salen 5; si no, salen 7
        self.assertEqual((d.acciones, d.medir), ([], [solo("desagüe")]))
        i.medir("desagüe", 5)
        self.assertEqual(i.piezas(), {"desvío del medidor": (-2, -2)})
        self.assertEqual(i.decidir(CONSTANTE).acciones, ["mantener"])

    def test_sin_haber_medido_la_entrada_hacen_falta_las_dos_juntas(self):
        # Ninguna de las dos sola distingue nada; juntas sí: entra lo mismo que sale, o entran 2 menos.
        i = self.desde_el_principio(medir_entrada=False)
        i.medir("agua", 100)
        self.assertEqual(i.decidir(CONSTANTE).medir, [solo("entrada", "desagüe")])


class D_LaIntervencionSeHizoAMedias(unittest.TestCase):
    def test_identifica_el_incumplimiento(self):                    # se pidió bajar de 5 a 3 y quedó en 4
        i = despues_de_actuar()
        self.assertEqual(investigar(i, {"agua": 74, "entrada": 3, "desagüe": 4}), ["agua", "entrada", "desagüe"])
        # Quedó en 4 porque se cumplió a medias, o se cumplió y otro cambio lo subió 1: los datos son los mismos.
        self.assertCountEqual(i.explicaciones(), [solo(SE_CUMPLIO), solo(NADIE_MAS_LO_MOVIO)])
        self.assertEqual((i.piezas(), i.efecto()), ({"desagüe": (4, 4)}, (1, 2)))
        self.assertEqual(i.decidir(CONSTANTE).acciones, ["entrada +1"])     # 3 + 1 - 4


class E_FallanDosCosasALaVez(unittest.TestCase):
    # Al intervenir la entrada sube a 4 y se abre una salida de 2: 4 - 3 - 2 = -1, igual que con una sola falla de 1.
    MUNDO = {"agua": 74, "entrada": 4, "desagüe": 3}

    def test_antes_de_medir_ninguna_de_sus_explicaciones_es_la_cierta(self):
        self.assertEqual(cambios(despues_de_actuar().explicaciones()), CUATRO)

    def test_al_medir_la_entrada_pasa_a_parejas(self):
        # Llama e1, e2 a las dos mediciones de la entrada (3 y 4). Balance -1 y desagüe esperado = entrada de antes. Cuadran:
        # subió la entrada y quedó en 5 el desagüe, o hay salida de 2; e1 mala: entraban 4 y el desagüe quedó en 5, o hay
        # salida de 1, o entraban 5 y bajó a 4; e2 mala: la entrada bajó a 2, o el desagüe quedó en 4, o hay salida de 1.
        i = despues_de_actuar()
        i.medir("agua", 74), i.medir("entrada", 4)
        e1, e2 = EXACTA, "la medición 3 («entrada») es exacta"
        self.assertEqual(cambios(i.explicaciones()), {
            solo(SIGUE_ENTRADA, SE_CUMPLIO), solo(SIGUE_ENTRADA, SIN_SALIDA_NUEVA), solo(e1, SE_CUMPLIO), solo(e1, SIN_SALIDA_NUEVA),
            solo(e1, SIGUE_ENTRADA), solo(e2, SIGUE_ENTRADA), solo(e2, SE_CUMPLIO), solo(e2, SIN_SALIDA_NUEVA)})

    def test_sigue_midiendo_aunque_no_pueda_garantizar_que_lo_aclare(self):
        # Repetir la entrada (4) descarta que e2 estuviera mala; el desagüe (3) descarta las de 4 y 5.
        i = despues_de_actuar()
        self.assertEqual(investigar(i, self.MUNDO), ["agua", "entrada", "entrada", "desagüe"])
        self.assertEqual(i.piezas(), {"entrada": (4, 4), "otra salida": (2, 2)})

    def test_dos_fallas_que_se_tapan(self):
        # Salida nueva de 1 y medidor que se desvía +1: marca 80, 80, 80 y hay 74. Tres fallas únicas también cuadran, y son
        # falsas: la medición está mala, el medidor tiene un error fijo de 6, o se desvía desde el principio (3/8).
        i = despues_de_actuar([(12, 80), (14, 80), (16, 80)])
        self.assertEqual(i.explicaciones(), [frozenset()])
        i.medir("agua", 74)
        self.assertEqual(cambios(i.explicaciones()), {solo(MEDIDOR), solo(SIN_ERROR), solo("la medición 2 («agua») es exacta")})
        self.assertIn(solo(SIN_SALIDA_NUEVA, SIN_DESVIO_NUEVO), i.alternativas())   # al menos, no la esconde

    def test_con_una_explicacion_unica_dice_que_otras_cuadrarian_con_una_falla_mas(self):
        i = despues_de_actuar()
        investigar(i, {"agua": 74, "entrada": 3, "desagüe": 3})
        self.assertEqual(cambios(i.explicaciones()), {solo(SIN_SALIDA_NUEVA)})
        # Ya se iba 1 por otro lado desde antes: del desagüe salían 4, se pidió que bajara a 2 y quedó en 3.
        self.assertIn(solo(OTRA_SALIDA, SE_CUMPLIO), i.alternativas())


class F_SinMedicionesAdicionales(unittest.TestCase):
    def test_separa_lo_decidible_de_lo_que_no_se_puede_saber(self):
        i = recipiente(costos={})
        self.assertEqual((i.vale("balance"), i.vale("entrada"), i.vale("desagüe")), ((-2, -2), (0, None), (2, None)))
        self.assertIsNone(i.que_medir(["entrada"]))
        self.assertEqual([i.decidir(o).acciones for o in (CONSTANTE, QUE_NO_BAJE)], [["desagüe -2"], ["cerrar desagüe"]])
        i.aplicar("desagüe -2")
        for t, v in ((12, 78), (14, 76), (16, 74)):
            i.leer(t, v)
        self.assertEqual(cambios(i.explicaciones()), CUATRO)
        self.assertIsNone(i.que_medir(causa=True))
        self.assertIsNone(i.siguiente(causa=True))
        # Cerrar no es seguro: si hay fuga y no entra nada, sigue bajando. Subir la entrada en 1 sirve en todas.
        self.assertEqual([i.decidir(o).acciones for o in (CONSTANTE, QUE_NO_BAJE)], [[], ["entrada +1"]])


class G_OtrosNombresYUnidades(unittest.TestCase):
    def test_en_mililitros_y_segundos_con_el_reloj_corrido(self):
        # 1 litro por minuto = 1000 / 60 mililitros por segundo. Los costos, en otra moneda (x 20).
        v, t, f = 1000, lambda m: 3600 + 60 * m, F(1000, 60)
        acciones = {n: Accion(20 * a.costo, {"q": -c * f if k == "desagüe" else 0 for k, c in a.cambia.items() if k == "desagüe"}
                              and {"q": c * f for k, c in a.cambia.items() if k == "desagüe"}
                              or {"p": c * f for k, c in a.cambia.items()}, {"q": 0} if a.fija else {})
                    for n, a in AGUA["acciones"].items()}
        i = Investigacion(Sistema("x", ["p"], ["q"], {"x": 20, "p": 60, "q": 100}, acciones), [(t(m), v * l) for m, l in LECTURAS])
        self.assertEqual(i.vale("balance"), (-2 * f, -2 * f))
        self.assertEqual(i.siguiente(["p", "q"]), "p")
        i.medir("p", 3 * f)
        self.assertEqual(i.vale("q"), (5 * f, 5 * f))
        self.assertEqual([i.decidir(Objetivo(0, alto, 600)).acciones for alto in (0, None)], [["desagüe -2"], ["cerrar desagüe"]])
        i.aplicar("desagüe -2")
        for m, l in ((12, 78), (14, 76), (16, 74)):
            i.leer(t(m), v * l)
        self.assertEqual(len(cambios(i.explicaciones())), 4)
        self.assertEqual(investigar(i, {"x": 74 * v, "p": 3 * f, "q": 3 * f}), ["x", "p", "q"])
        self.assertEqual(i.piezas(), {"otra salida": (f, f)})
        self.assertEqual(i.decidir(Objetivo(0, 0, 600)).acciones, ["entrada +1"])


class H_CapacidadDeCienLitros(unittest.TestCase):
    def test_descarta_lo_que_se_derrama_dentro_del_horizonte(self):
        # Cerrar sube 3 por minuto desde 80: en 6 minutos 98, en 7 minutos 101.
        i = recipiente()
        i.medir("entrada", 3)
        for horizonte, esperada in ((6, "cerrar desagüe"), (7, "desagüe -2"), (10, "desagüe -2")):
            self.assertEqual(i.decidir(Objetivo(0, None, horizonte, tope=100)).acciones, [esperada])

    def test_sin_saber_cuanto_entra_no_se_arriesga(self):           # cerrar cabría solo si entran 2 o menos
        self.assertEqual(recipiente().decidir(Objetivo(0, None, 10, tope=100)).acciones, ["desagüe -2"])

    def test_la_capacidad_es_del_recipiente_y_no_del_objetivo(self):
        i = recipiente(capacidad=100)
        i.medir("entrada", 3)
        self.assertEqual(i.decidir(QUE_NO_BAJE).acciones, ["desagüe -2"])
        self.assertEqual(i.proyectar(16, accion="cerrar desagüe"), (98, 98))
        self.assertIsNone(i.proyectar(20, accion="cerrar desagüe"))         # 110 no caben

    def test_tambien_sirve_para_inferir(self):
        # Caso C: marca 80 y hay 100. Con un error fijo de 20 habría empezado en 120, y no caben.
        i = recipiente(capacidad=100)
        i.medir("agua", 100)
        self.assertEqual(cambios(i.explicaciones()), {solo(MEDIDOR), solo("la medición 1 («agua») es exacta")})


class I_AlgoMasCambiaALaVez(unittest.TestCase):
    """No atribuir a la intervención el cambio observado sin calcular qué habría pasado sin ella."""
    # Se baja el desagüe en 2 y al mismo tiempo aparece una fuga de 1.
    #                         antes   sin intervenir   interviniendo
    #   la fuga iba a ocurrir   -2          -3              -1          efecto total +2
    #   la provocó intervenir   -2          -2              -1          efecto total +1
    # En las dos el balance observado mejora 1, las lecturas y todas las mediciones son iguales, y el agua sigue bajando.
    MUNDO = {"agua": 74, "entrada": 3, "desagüe": 3}
    DEVOLVER = {**AGUA["acciones"], "desagüe +2": Accion(7, cambia={"desagüe": 2})}

    def con_fuga(self):
        i = despues_de_actuar(acciones=self.DEVOLVER)
        self.assertEqual(investigar(i, self.MUNDO), ["agua", "entrada", "desagüe"])
        return i

    def test_deja_en_pie_las_dos_variantes(self):
        i = self.con_fuga()
        self.assertEqual(set(i.explicaciones()), {solo(SIN_SALIDA_NUEVA), solo(NO_MOVIO_OTRA_SALIDA)})
        self.assertEqual(i.piezas(), {"otra salida": (1, 1)})               # qué hay, se sabe; por qué, no

    def test_separa_cambio_observado_efecto_y_objetivo(self):
        i = self.con_fuga()
        self.assertEqual(i.cambio_fisico(), (1, 1))
        self.assertEqual(i.efecto(), (2, 2))                                # directo: lo que hizo el desagüe
        self.assertEqual(i.efecto(total=True), (1, 2))                      # con lo que pudo provocar
        self.assertEqual(i.sin_intervenir(), (62, 68))                      # 80 - 3 * 6, o 80 - 2 * 6
        self.assertIs(i.se_cumplio(CONSTANTE), False)

    def test_mientras_no_se_sepa_si_falla_el_medidor_no_dice_si_se_cumplio(self):
        self.assertIsNone(despues_de_actuar().se_cumplio(CONSTANTE))
        self.assertIs(despues_de_actuar([(12, 80), (14, 80), (16, 80)]).se_cumplio(CONSTANTE), True)

    def test_medir_mas_no_las_separa_y_dice_que_experimento_si(self):
        i = self.con_fuga()
        self.assertIsNone(i.que_medir(origen=True))
        # Devolver el desagüe a 5: si la fuga la sostiene la intervención, se cierra (-2); si no, sigue (-3).
        self.assertEqual(i.que_probar(), {"desagüe +2": {solo(SIN_SALIDA_NUEVA): (-3, -3), solo(NO_MOVIO_OTRA_SALIDA): (-2, -2)}})

    def test_si_ninguna_accion_disponible_las_separa_lo_dice(self):
        i = despues_de_actuar()
        investigar(i, self.MUNDO)
        self.assertEqual(i.que_probar(), {})

    # Estas tres afirmaban un origen, y la comparación de GPT (R01 y R06) mostró que los datos no lo permiten. Cambiaron.
    def test_si_la_fuga_desaparece_pudo_provocarla_o_terminar_sola(self):
        i = self.con_fuga()
        i.aplicar("desagüe +2")
        i.leer(18, 70), i.leer(20, 66)
        self.assertCountEqual(i.explicaciones(), [solo(NO_MOVIO_OTRA_SALIDA), solo(SIN_SALIDA_NUEVA, "«otra salida» sigue igual (tramo 3)"),
                                                  solo(SIN_SALIDA_NUEVA, "la intervención no movió «otra salida» (tramo 3)")])
        self.assertEqual(i.efecto(total=True, tramo=2), (1, 2))
        # Devolverlo soltó 2 por el desagüe. Si además cerró la fuga de 1, sin devolverlo habría 74 - 4 = 70; si terminó sola, 74.
        self.assertEqual((i.efecto(), i.efecto(total=True), i.sin_intervenir()), ((-2, -2), (-2, -1), (70, 74)))

    def test_despues_no_vuelve_a_proponer_lo_que_ya_provoco_la_fuga(self):
        # Otra vez entran 3 y salen 5. Si la provocó, bajar 2 el desagüe volvería a abrir la fuga: 3 - 3 - 1 = -1; si no, 0.
        # Cerrarlo del todo, no se sabe cuánto abriría. Queda subir la entrada en 2.
        i = self.con_fuga()
        self.assertEqual(i.vale("balance", accion="desagüe +2"), (-3, -2))
        i.aplicar("desagüe +2")
        i.leer(18, 70), i.leer(20, 66)
        self.assertEqual(i.vale("balance", accion="desagüe -2"), (-1, 0))
        for objetivo, barata in ((CONSTANTE, "desagüe -2"), (QUE_NO_BAJE, "cerrar desagüe")):     # $7 y $4, si terminó sola
            d = i.decidir(objetivo)
            self.assertEqual((d.acciones, d.costo), (["entrada +2"], 10))
            self.assertEqual([d.segun[e] for e in i.explicaciones()], [["entrada +2"], [barata], [barata]])

    def test_si_la_fuga_sigue_no_decide(self):                              # iba a ocurrir, o es un daño que ya no se revierte
        i = self.con_fuga()
        i.aplicar("desagüe +2")
        i.leer(18, 68), i.leer(20, 62)
        self.assertEqual(i.explicaciones(), [solo(SIN_SALIDA_NUEVA),
                                             solo(NO_MOVIO_OTRA_SALIDA, "«otra salida» vuelve atrás al deshacer la intervención (tramo 3)")])
        self.assertEqual(i.efecto(total=True, tramo=2), (1, 2))
        self.assertIsNone(i.que_medir(origen=True))

    # Al revés: a la vez que se baja el desagüe empieza a entrar 1 más por otro lado: 82, 84, 86. El balance mejora 3.
    LLUVIA = ((12, 82), (14, 84), (16, 86))

    def test_una_ayuda_ajena_no_se_cobra_como_propia(self):
        i = despues_de_actuar(self.LLUVIA)
        self.assertEqual(i.efecto(), (2, 3))                                # quizá el desagüe bajó 3 y no 2
        investigar(i, {"agua": 86, "entrada": 3, "desagüe": 3})
        self.assertEqual((i.cambio_fisico(), i.efecto(), i.efecto(total=True)), ((3, 3), (2, 2), (2, 3)))
        # Acción de $7, 6 minutos, a $0.50 el litro: 12 litros propios dejan -1; con los 18 observados parecería ganar 2.
        self.assertEqual(i.beneficio(F(1, 2)), (-1, 2))                     # con lo que se sabe no se puede decir si convino

    def test_no_hacer_nada_no_tiene_efecto(self):                           # aparece la fuga y no se tocó nada: -3
        i = recipiente()
        i.medir("entrada", 3)
        i.aplicar("mantener")
        i.leer(12, 74), i.leer(14, 68)
        self.assertEqual((i.cambio_fisico(), i.efecto(total=True)), ((-1, 0), (0, 0)))   # 0 si falla el medidor

    def test_cerrar_vale_lo_que_salia(self):
        i = recipiente()
        i.aplicar("cerrar desagüe")
        i.leer(12, 86)                                                      # sube 3 donde bajaba 2: salían 5
        self.assertEqual((i.cambio_fisico(), i.efecto()), ((5, 5), (5, 5)))


class J_NingunaPiezaAlcanza(unittest.TestCase):
    def test_despues_de_intervenir_reconoce_que_no_tiene_con_que_explicarlo(self):
        # Baja cada vez menos: 78, 77, 76.5. Ningún flujo constante, fuga, error ni desvío constante pasa por ahí.
        i = despues_de_actuar([(12, 78), (14, 77), (16, 76.5)])
        self.assertTrue(i.sin_pieza())
        self.assertEqual(i.sin_pieza(), i.explicaciones())
        self.assertEqual((i.proyectar(20), i.piezas()), (None, {}))
        for objetivo in (CONSTANTE, QUE_NO_BAJE):
            self.assertEqual(i.decidir(objetivo).acciones, [])


class CadaPreguntaTieneSuPrecio(unittest.TestCase):
    def test_tres_preguntas_tres_precios(self):
        i = despues_de_actuar()
        self.assertEqual(i.decidir(CONSTANTE).medir, [solo("agua")])                                # qué hacer: 1
        # Cuánto sirvió: 5 si el desagüe da los 3 pedidos. Si da 4 no se sabrá si falló o si otro cambio lo subió.
        self.assertEqual((i.que_medir(efecto=True), i.que_medir(efecto=True, lo_que_se_pueda=True)), (None, [solo("desagüe")]))
        self.assertEqual(i.que_medir(causa=True), [solo("agua", "entrada", "desagüe")])             # qué ocurrió: 9

    def test_dice_para_que_sirve_cada_medicion(self):
        i = despues_de_actuar()
        todas = i.explicaciones()
        self.assertEqual(i.esperado("agua"), {e: (80, 80) if SIN_DESVIO_NUEVO in e else (74, 74) for e in todas})
        self.assertEqual(i.esperado("entrada"), {e: (2, 2) if e & {SIGUE_ENTRADA, NO_MOVIO_ENTRADA} else (3, 3) for e in todas})
        self.assertEqual(i.esperado("desagüe"), {e: (4, 4) if e & {SE_CUMPLIO, NADIE_MAS_LO_MOVIO} else (3, 3) for e in todas})

    def test_la_medicion_de_antes_no_se_puede_recuperar(self):
        # Los $3 del principio no hacían falta para decidir. Sin ellos, después ya no se sabe la causa a ningún precio:
        # si ahora entran 2 y salen 3, o entraban 3 y bajó, o siempre entraron 2 y el desagüe quedó 1 arriba.
        i = recipiente()
        i.aplicar("desagüe -2")
        for t, v in ((12, 78), (14, 76), (16, 74)):
            i.leer(t, v)
        self.assertIsNone(i.que_medir(causa=True))
        self.assertEqual(i.decidir(CONSTANTE).medir, [solo("agua")])


class CasosEnArchivo(unittest.TestCase):
    def test_el_ejemplo_llega_a_lo_mismo_que_el_caso_i(self):
        caso = json.loads((Path(correr.__file__).parent / "ejemplos" / "fuga.json").read_text(encoding="utf-8"))
        inicio, _, actuo, midio, probo = correr.correr(caso)
        self.assertEqual((inicio["valores"]["balance"], inicio["acciones"]), ([-2, -2], ["bajar desagüe 2"]))
        self.assertEqual((actuo["objetivo_cumplido"], actuo["medir_antes_de_actuar"]), (None, [["agua"]]))
        self.assertEqual((midio["pidio"], midio["gasto"], midio["efecto_total"]), (["agua", "entrada", "desagüe"], 9, [1, 2]))
        self.assertEqual((probo["probo"], probo["efecto_directo"][0]), ("devolver desagüe", -2))
        self.assertIn([NO_MOVIO_OTRA_SALIDA], probo["explicaciones"])
        self.assertIsNone(probo["medir_para_saber_si_lo_provoco"])


if __name__ == "__main__":
    unittest.main()
