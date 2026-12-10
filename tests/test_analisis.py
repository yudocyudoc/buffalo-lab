"""Criterios de aceptación de SPEC-006 v0.4 (F01 a F14 y controles G07-S6 a G10-S6 de los cambios a-c),
con modelos, entregas y planes fabricados.

Ningún dato del mundo: las entregas de prueba se generan con la semántica pública del contrato y
capacidades inventadas. Uso: python -m unittest tests.test_analisis -v
"""
import copy
import itertools
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from buffalo_lab.conformidad import bateria
from buffalo_lab.conformidad.semantica import simular_brazo
from buffalo_lab.registro import COMPUERTAS_V01, Registro

try:
    import pysd  # noqa: F401
    from buffalo_lab import analisis
    from buffalo_lab.analisis import ACTOR, FRASE, ErrorDeAnalisis
    from buffalo_lab.ejecutor import Almacen, Ejecutor, contrato_spec003, resultados_de
except ImportError:  # pragma: no cover
    pysd = None

PERSONA = {"clase": "persona", "id": "investigador"}
LLM = {"clase": "funcion_llm", "id": "proponente", "funcion": "proponente", "modelo_llm": "claude"}
MADUREZ = {"nivel_actual": 3, "nivel_objetivo": 4, "afecta_personas": False}
NA = {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}}
MDL = bateria.MODELO.read_text(encoding="utf-8")
_claves = itertools.count()

# Datos fabricados para desarrollo, no del mundo.
LLEGADAS = {1: [4, 6, 5, 7, 3, 0, 2, 8, 1, 5] * 6, 2: [3, 5, 2, 6, 4, 4, 1, 7, 2, 3] * 6,
            3: [5] + [2] * 58 + [5]}
BRAZOS = {"referencia": {"pendientes": "v_pend_ref", "entregados": "v_ent_ref"},
          "intervencion": {"pendientes": "v_pend_int", "entregados": "v_ent_int"}}
INTERVENCION = {"origenes": {"Incremento maquina": "sup-inc-m@1", "Incremento personal": "sup-inc-p@1"},
                "valores": {"REF": {"Incremento maquina": 0, "Incremento personal": 0},
                            "MAQ": {"Incremento maquina": 2, "Incremento personal": 0},
                            "PER": {"Incremento maquina": 0, "Incremento personal": 2},
                            "AMB": {"Incremento maquina": 2, "Incremento personal": 2}}}
TODAS = ["REF", "MAQ", "PER", "AMB"]


def el(eid, tipo, contenido, atributos=None, motivo="Elemento de prueba fabricado"):
    return {"id": eid, "tipo": tipo, "motivo": motivo, "atributos": atributos or NA, "contenido": contenido}


def supuesto(eid, valor=None, intervalo=None, derivado_de=None):
    inc = {"forma": "intervalo", "minimo": intervalo[0], "maximo": intervalo[1]} if intervalo else {"forma": "puntual"}
    proc = {"tipo": "derivado", "derivado_de": derivado_de} if derivado_de else {"tipo": "declarado"}
    contenido = {"enunciado": f"Supuesto {eid}", "unidad": "pedidos/minuto"}
    if valor is not None:
        contenido["valor"] = valor
    return el(eid, "supuesto", contenido, {"procedencia": proc, "incertidumbre": inc,
                                           "soporte": {"estado": "BOUNDED" if intervalo else "ASSUMED"}})


def csv_e1(jornadas):
    return "jornada,minuto,pedidos_aceptados\n" + "".join(f"{j},{m},{a}\n" for j in jornadas for m, a in enumerate(LLEGADAS[j]))


def csv_e2(capacidad_por_jornada, parciales=None):
    """`parciales`: {jornada: minutos recibidos}; esas jornadas solo traen sus primeros minutos."""
    filas = []
    for j, cap in capacidad_por_jornada.items():
        entregados, cierre = simular_brazo(LLEGADAS[j], [cap] * 60)
        recibidos = (parciales or {}).get(j, 60)
        filas += [f"{j},{m},{e:g},{p:g}\n" for m, (e, p) in enumerate(zip(entregados, cierre)) if m < recibidos]
    return "jornada,minuto,entregados,pendientes_fin\n" + "".join(filas)


def variables():
    def v(vid, nombre, tipo, fen=None, unidad="pedidos"):
        x = {"id": vid, "nombre": nombre, "tipo": tipo, "unidad": unidad}
        if fen:
            x["correspondencias"] = [{"fenomeno_ref": fen, "relacion": "representa"}]
        return x
    return [v("v_acept", "Aceptados", "constante", "fen-acept@1", "pedidos/minuto"),
            v("v_ent_ref", "Entregados ref", "flujo", "fen-entregados@1", "pedidos/minuto"),
            v("v_ent_int", "Entregados int", "flujo", "fen-entregados@1", "pedidos/minuto"),
            v("v_pend_ref", "Pendientes ref", "stock", "fen-pendientes@1"),
            v("v_pend_int", "Pendientes int", "stock", "fen-pendientes@1"),
            v("v_d_ent", "Delta entregados total", "auxiliar", "fen-m-ent@1"),
            v("v_d_fin", "Delta pendientes final", "auxiliar", "fen-m-fin@1"),
            v("v_d_max", "Delta pendientes maximo", "auxiliar", "fen-m-max@1")]


COLAS = [{"mecanismo": "cola_de_servicio", "roles": {"pendientes": "v_pend_ref", "aceptados": "v_acept", "entregados": "v_ent_ref"}},
         {"mecanismo": "cola_de_servicio", "roles": {"pendientes": "v_pend_int", "aceptados": "v_acept", "entregados": "v_ent_int"}}]


def registro_nuevo(directorio):
    return Registro.crear(directorio, "prueba-spec006", "Prueba SPEC-006", MADUREZ, compuertas=list(COMPUERTAS_V01),
                          contratos_extra=[contrato_spec003, analisis.contrato_spec006])


def abrir(directorio):
    return Registro.abrir(directorio, compuertas=list(COMPUERTAS_V01),
                          contratos_extra=[contrato_spec003, analisis.contrato_spec006])


class Expediente:
    """Expediente fabricado con dos hipótesis rivales. `intercambiar` cambia las etiquetas: el modelo de
    capacidad de máquina queda bajo la hipótesis llamada PER y viceversa [R10]."""

    def __init__(self, directorio, certificado, intercambiar=False):
        self.reg = registro_nuevo(directorio)
        self.almacen = Almacen(self.reg.directorio)
        self.ejecutor = Ejecutor(self.reg, certificado=certificado)
        self.hip = {"mod-maq": "hip-per@1", "mod-per": "hip-maq@1"} if intercambiar else {"mod-maq": "hip-maq@1", "mod-per": "hip-per@1"}
        lote = [el(f, "fenomeno", {"nombre": n, "descripcion": n}) for f, n in
                (("fen-m-ent", "entregados_total"), ("fen-m-fin", "pendientes_final"), ("fen-m-max", "pendientes_maximo"),
                 ("fen-acept", "pedidos aceptados"), ("fen-entregados", "pedidos entregados por minuto"),
                 ("fen-pendientes", "pedidos pendientes al cierre"))]
        lote += [self.fuente("fuente-e1", csv_e1([1, 2, 3]), [("pedidos_aceptados", "Pedidos aceptados")]),
                 # [0.4a, P1] Cada fuente contrastada trae exactamente las jornadas que su criterio necesita.
                 self.fuente("fuente-e2", csv_e2({1: 3, 2: 3}), [("entregados", "Entregados"), ("pendientes_fin", "Pendientes")]),
                 self.fuente("fuente-e2-j3", csv_e2({3: 3}), [("entregados", "Entregados"), ("pendientes_fin", "Pendientes")]),
                 # Control negativo de P1: las tres jornadas originales de fuente-e2.
                 self.fuente("fuente-e2-3j", csv_e2({1: 3, 2: 3, 3: 3}), [("entregados", "Entregados"), ("pendientes_fin", "Pendientes")]),
                 # Jornada 3 recibida solo en sus primeros 30 minutos.
                 self.fuente("fuente-e2-parcial", csv_e2({1: 3, 2: 3, 3: 3}, parciales={3: 30}),
                             [("entregados", "Entregados"), ("pendientes_fin", "Pendientes")]),
                 self.fuente("fuente-e2-c7", csv_e2({1: 7, 2: 7}), [("entregados", "Entregados"), ("pendientes_fin", "Pendientes")]),
                 self.fuente("fuente-e2-mixta", csv_e2({1: 2, 2: 3}), [("entregados", "Entregados"), ("pendientes_fin", "Pendientes")])]
        pares = [("fuente-e1", "pedidos_aceptados", "fen-acept")] + [
            (f, obs, fen) for f in ("fuente-e2", "fuente-e2-c7", "fuente-e2-mixta", "fuente-e2-j3", "fuente-e2-3j", "fuente-e2-parcial")
            for obs, fen in (("entregados", "fen-entregados"), ("pendientes_fin", "fen-pendientes"))]
        for fuente, obs, fen in pares:
            lote.append(el(f"so-{fuente}-{obs}".replace("_", "-"), "sistema_observacion",
                           {"fenomeno_ref": f"{fen}@1", "observable": {"fuente_ref": f"{fuente}@1", "observable_id": obs},
                            "operador": {"forma": "formal", "expresion": "y_t = x_t"}, "limitaciones": ["Censo fabricado"]}))
        mecanismo = {"hip-maq": "MAQ", "hip-per": "PER"}
        for hid in ("hip-maq", "hip-per"):
            lote.append(el(hid, "hipotesis", {"enunciado": f"Hipótesis {mecanismo[hid]}", "mecanismo_propuesto": mecanismo[hid],
                                              "disposicion": "activa"}))
        lote += [supuesto("sup-m-capm", intervalo=(2, 3)), supuesto("sup-m-capp", valor=10),
                 supuesto("sup-p-capm", valor=10), supuesto("sup-p-capp", intervalo=(2, 3)),
                 supuesto("sup-p-capp-alta", intervalo=(4, 5)), supuesto("sup-frac", valor=2.5),
                 supuesto("sup-inc-m", intervalo=(0, 2)), supuesto("sup-inc-p", intervalo=(0, 2)),
                 supuesto("sup-m-capm-e2", intervalo=(2, 3), derivado_de=["fuente-e2@1"]),
                 # [0.4b] Linaje indirecto: un resumen derivado de la fuente y un parámetro derivado del resumen.
                 supuesto("sup-resumen-e2", valor=3, derivado_de=["fuente-e2@1"])]
        self.proponer(PERSONA, lote)
        lote = [supuesto("sup-m-capm-ind", intervalo=(2, 3), derivado_de=["sup-resumen-e2@1"])]
        self.proponer(PERSONA, lote)
        self.modelo("mod-maq")
        self.modelo("mod-per")

    def proponer(self, actor, elementos):
        recibo = self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"k{next(_claves)}", elementos)
        assert recibo["resultado"] == "registrado", recibo["diagnosticos"]
        return recibo

    def fuente(self, eid, texto, observables):
        sha = self.almacen.guardar(texto.encode("utf-8"))
        return el(eid, "fuente", {"clase": "dataset", "titulo": f"{eid} (fabricada, no es del mundo)",
                                  "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "csv"},
                                  "observables": [{"id": i, "nombre": n} for i, n in observables]},
                  {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "EVIDENCED"}})

    def modelo(self, eid, texto=MDL):
        sha = self.almacen.guardar(texto.encode("utf-8"))
        self.proponer(PERSONA, [el(eid, "modelo", {"rama": "prototipo", "via_origen": "edicion",
                                                   "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "vensim"},
                                                   "variables": variables(), "mecanismos_declarados": copy.deepcopy(COLAS)})])
        return f"{eid}@1"

    def cfg(self, modelo_ref, capm, capp):
        """capm, capp: (supuesto, valores)."""
        return {"hipotesis_ref": self.hip[modelo_ref.split("@")[0]], "entrada": "Aceptados",
                "parametros": {"Capacidad maquina": {"origen": capm[0], "valores": capm[1]},
                               "Capacidad personal": {"origen": capp[0], "valores": capp[1]}},
                "intervencion": copy.deepcopy(INTERVENCION)}

    def plan_datos(self, jornadas=(1, 2), intervenciones=(), per=("sup-p-capp@1", [2, 3]), maq=("sup-m-capm@1", [2, 3]),
                   modelos=None):
        modelos = modelos or {"mod-maq@1": self.cfg("mod-maq@1", maq, ("sup-m-capp@1", [10])),
                              "mod-per@1": self.cfg("mod-per@1", ("sup-p-capm@1", [10]), per)}
        perfiles = [{"fuente_ref": "fuente-e1@1", "observable_id": "pedidos_aceptados", "jornada": j} for j in jornadas]
        return analisis.construir_plan(modelos, perfiles, list(intervenciones), {m: BRAZOS for m in modelos})

    def registrar_plan(self, pid, datos, actor=PERSONA):
        sha = self.almacen.guardar(json.dumps(datos, sort_keys=True).encode("utf-8"))
        derivado = sorted(set(datos["modelos"]) | {p["fuente_ref"] for p in datos["perfiles"]}
                          | {p["origen"] for c in datos["modelos"].values() for p in c["parametros"].values()}
                          | {o for c in datos["modelos"].values() for o in c["intervencion"]["origenes"].values()})
        plan = el(pid, "decision", {"clase": "avance", "enunciado": f"Plan de exploración: {datos['conteo']}",
                                    "justificacion": "Plan fabricado para pruebas de SPEC-006",
                                    "artefacto": {"localizador": f"artefactos/{sha}", "sha256": sha, "formato": "json"}},
                  {"procedencia": {"tipo": "derivado", "derivado_de": derivado}, "incertidumbre": {"forma": "no_aplica"},
                   "soporte": {"estado": "NO_APLICA"}})
        return self.reg.proponer(actor, self.reg.cabecera["id"], self.reg.revision, f"k{next(_claves)}", [plan])


@unittest.skipIf(pysd is None, "PySD no está instalado")
class CriteriosSPEC006(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.certificado = bateria.ejecutar()
        cls._plantillas = tempfile.TemporaryDirectory()
        cls.plantilla = {}
        for intercambiar in (False, True):
            directorio = Path(cls._plantillas.name) / f"exp-{intercambiar}"
            x = Expediente(directorio, cls.certificado, intercambiar)
            datos = x.plan_datos(intervenciones=TODAS)
            assert x.registrar_plan("plan-completo", datos)["resultado"] == "registrado"
            fallos = analisis.correr_plan(x.reg, x.ejecutor, "plan-completo@1")
            assert not fallos, fallos
            cls.plantilla[intercambiar] = (directorio, x.hip)

    @classmethod
    def tearDownClass(cls):
        cls._plantillas.cleanup()

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.x = self.copia(False)

    def copia(self, intercambiar):
        origen, hip = self.plantilla[intercambiar]
        destino = Path(self._tmp.name) / f"exp-{intercambiar}"
        shutil.copytree(origen, destino)
        x = Expediente.__new__(Expediente)
        x.reg = abrir(destino)
        x.almacen = Almacen(x.reg.directorio)
        x.ejecutor = Ejecutor(x.reg, certificado=self.certificado)
        x.hip = hip
        return x

    def plan_corrido(self, x, pid, **kw):
        datos = x.plan_datos(**kw)
        recibo = x.registrar_plan(pid, datos)
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        return f"{pid}@1", analisis.correr_plan(x.reg, x.ejecutor, f"{pid}@1"), datos

    def estados(self, x, recibo):
        self.assertEqual(recibo["resultado"], "registrado", recibo["diagnosticos"])
        salida = {}
        for item in recibo["elementos"]:
            c = x.reg.elemento(item["ref"])["contenido"]
            salida[c["hipotesis_ref"]] = (c["estado"], c["discriminante"], c.get("nota", ""))
        return salida

    def codigos(self, recibo):
        return {d["codigo"] for d in recibo["diagnosticos"] if d["nivel"] == "error"}

    # F01 [R01]
    def test_F01_sin_plan_no_hay_envolvente(self):
        with self.assertRaises(ErrorDeAnalisis) as ctx:
            analisis.envolventes(self.x.reg, "plan-inexistente@1")
        self.assertEqual({d["codigo"] for d in ctx.exception.diagnosticos}, {"SPEC006-PLAN"})

    # F02 [R01]
    def test_F02_planes_invalidos(self):
        x = self.x
        sin_maximo = x.plan_datos(maq=("sup-m-capm@1", [2]))
        no_observado = x.plan_datos(jornadas=(1, 9))
        conteo = x.plan_datos()
        conteo["escenarios"].pop()
        duplicado = x.plan_datos()
        duplicado["escenarios"][1] = dict(copy.deepcopy(duplicado["escenarios"][0]), id="duplicado")
        self.assertEqual(len(duplicado["escenarios"]), duplicado["conteo"]["reproduccion"])
        for nombre, datos in (("sin máximo", sin_maximo), ("perfil no observado", no_observado),
                              ("conteo", conteo), ("duplicado compensa omitido", duplicado)):
            with self.subTest(caso=nombre):
                recibo = x.registrar_plan(f"plan-{len(nombre)}-{next(_claves)}", datos)
                self.assertEqual(self.codigos(recibo), {"SPEC006-PLAN"}, recibo["diagnosticos"])

    # F03 [R01, R02]
    def test_F03_plan_valido_y_sus_corridas(self):
        x = self.x
        corridas = analisis.corridas_del_plan(x.reg, "plan-completo@1")
        datos = analisis.datos_de_plan(x.reg.vista(), x.almacen, x.reg.elemento("plan-completo@1"))
        self.assertEqual(set(corridas), {e["id"] for e in datos["escenarios"]})
        self.assertEqual(datos["conteo"], {"reproduccion": 8, "prediccion": 32})
        self.assertEqual(analisis.escenarios_esperados(datos), analisis.escenarios_esperados(datos))
        for eid, corrida in corridas.items():
            self.assertIn("plan-completo@1", corrida["atributos"]["procedencia"]["derivado_de"])
            self.assertEqual(resultados_de(x.reg, corrida)["plan"], {"ref": "plan-completo@1", "escenario_id": eid})

    # F04 [R06]
    def test_F04_envolventes(self):
        x = self.x
        r = analisis.envolventes(x.reg, "plan-completo@1")
        self.assertEqual(r["recibo"]["resultado"], "registrado", r["recibo"]["diagnosticos"])
        self.assertEqual(r["omitidas"], [])
        self.assertEqual(len(r["recibo"]["elementos"]), 2 * 4 * 3)
        corridas = analisis.corridas_del_plan(x.reg, "plan-completo@1")
        for item in r["recibo"]["elementos"]:
            cifra = x.reg.elemento(item["ref"])
            self.assertNotIn("valor", cifra["contenido"])
            inc = cifra["atributos"]["incertidumbre"]
            self.assertIn(FRASE, inc["descripcion"])
            citadas = [corridas_ for corridas_ in cifra["atributos"]["procedencia"]["derivado_de"] if corridas_.startswith("corr-")]
            self.assertEqual(len(citadas), 4)  # 2 valores × 2 perfiles
            nombre = {"v_d_ent": "Delta entregados total", "v_d_fin": "Delta pendientes final",
                      "v_d_max": "Delta pendientes maximo"}[cifra["contenido"]["variable"]["variable_id"]]
            valores = [resultados_de(x.reg, x.reg.elemento(c))["salidas"][nombre][-1] for c in citadas]
            self.assertEqual((inc["minimo"], inc["maximo"]), (min(valores), max(valores)))

    def _envolvente_valida(self):
        cifras, _ = analisis.calcular_envolventes(self.x.reg, "plan-completo@1")
        return next(c for c in cifras if c["contenido"]["escenario"] == "MAQ-menos-REF"
                    and c["contenido"]["variable"]["variable_id"] == "v_d_ent" and c["contenido"]["variable"]["modelo_ref"] == "mod-maq@1")

    def proponer_cifra(self, cifra, actor=ACTOR):
        return self.x.reg.proponer(actor, self.x.reg.cabecera["id"], self.x.reg.revision, f"k{next(_claves)}", [cifra])

    # F05, F05b [R07]
    def test_F05_limites_movidos_frase_y_cobertura(self):
        base = self._envolvente_valida()
        self.assertGreater(base["atributos"]["incertidumbre"]["maximo"], base["atributos"]["incertidumbre"]["minimo"])
        movida = copy.deepcopy(base)
        movida["id"] = "env-movida"
        movida["atributos"]["incertidumbre"]["maximo"] += 1
        sin_frase = copy.deepcopy(base)
        sin_frase["id"] = "env-sin-frase"
        sin_frase["atributos"]["incertidumbre"]["descripcion"] = "Envolvente."
        # Cobertura: cita solo las corridas del menor valor y ajusta los límites a ellas.
        x = self.x
        parcial = copy.deepcopy(base)
        parcial["id"] = "env-parcial"
        citadas = [r for r in parcial["atributos"]["procedencia"]["derivado_de"] if r.startswith("corr-")]
        deltas = {r: resultados_de(x.reg, x.reg.elemento(r))["salidas"]["Delta entregados total"][-1] for r in citadas}
        menores = [r for r in citadas if deltas[r] == min(deltas.values())]
        parcial["atributos"]["procedencia"]["derivado_de"] = ["plan-completo@1"] + menores
        parcial["atributos"]["incertidumbre"].update(minimo=min(deltas.values()), maximo=min(deltas.values()),
                                                     valores_alcanzados=[min(deltas.values())])  # falsificación coherente
        for nombre, cifra, mensaje in (("límite movido", movida, "límites"), ("sin frase", sin_frase, "frase obligatoria"),
                                       ("cobertura", parcial, "no cubre el plan completo")):
            with self.subTest(caso=nombre):
                recibo = self.proponer_cifra(cifra)
                self.assertEqual(self.codigos(recibo), {"SPEC006-ENVOLVENTE"})
                self.assertIn(mensaje, recibo["diagnosticos"][0]["mensaje"])
        self.assertEqual(self.proponer_cifra(base)["resultado"], "registrado")

    # F06 [R07]
    def test_F06_corridas_mezcladas(self):
        cifras, _ = analisis.calcular_envolventes(self.x.reg, "plan-completo@1")
        a = next(c for c in cifras if c["contenido"]["escenario"] == "MAQ-menos-REF" and c["contenido"]["variable"]["modelo_ref"] == "mod-maq@1")
        otra_hip = next(c for c in cifras if c["contenido"]["escenario"] == "MAQ-menos-REF" and c["contenido"]["variable"]["modelo_ref"] == "mod-per@1")
        otra_int = next(c for c in cifras if c["contenido"]["escenario"] == "PER-menos-REF" and c["contenido"]["variable"]["modelo_ref"] == "mod-maq@1")
        for nombre, otra in (("dos hipótesis", otra_hip), ("dos intervenciones", otra_int)):
            with self.subTest(caso=nombre):
                mezcla = copy.deepcopy(a)
                mezcla["id"] = f"env-mezcla-{next(_claves)}"
                mezcla["atributos"]["procedencia"]["derivado_de"] += [r for r in otra["atributos"]["procedencia"]["derivado_de"]
                                                                       if r.startswith("corr-")][:1]
                self.assertEqual(self.codigos(self.proponer_cifra(mezcla)), {"SPEC006-ENVOLVENTE"})

    # F07 [R07]
    def test_F07_aviso_de_conteos(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-frac", jornadas=(1,), intervenciones=["MAQ"],
                                                maq=("sup-frac@1", [2.5]))
        self.assertEqual(fallos, {})
        cifras, omitidas = analisis.calcular_envolventes(x.reg, plan_ref)
        frac = next(c for c in cifras if c["contenido"]["variable"]["modelo_ref"] == "mod-maq@1")
        self.assertIn("SPEC002-CONTEO", frac["atributos"]["incertidumbre"]["descripcion"])
        sin_aviso = copy.deepcopy(frac)
        sin_aviso["atributos"]["incertidumbre"]["descripcion"] = sin_aviso["atributos"]["incertidumbre"]["descripcion"].replace(
            " Aviso SPEC002-CONTEO: alguna corrida tiene conteos no enteros.", "")
        self.assertEqual(self.codigos(self.proponer_cifra(sin_aviso)), {"SPEC006-ENVOLVENTE"})
        self.assertEqual(self.proponer_cifra(frac)["resultado"], "registrado")

    # F07b [R07]
    def test_F07b_plan_incompleto_sin_envolventes(self):
        x = self.x
        texto = MDL.replace("MIN(Capacidad int, Pendientes int / TIME STEP + Aceptados)",
                            "MIN(Capacidad int, Pendientes int / TIME STEP + Aceptados) + 0 * LN(ABS(Capacidad personal + Incremento personal - 4))")
        self.assertNotEqual(texto, MDL)
        x.modelo("mod-per-nan", texto)
        modelos = {"mod-maq@1": x.cfg("mod-maq@1", ("sup-m-capm@1", [2, 3]), ("sup-m-capp@1", [10])),
                   "mod-per-nan@1": dict(x.cfg("mod-per@1", ("sup-p-capm@1", [10]), ("sup-p-capp@1", [2, 3])))}
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-nan", jornadas=(1,), intervenciones=TODAS, modelos=modelos)
        self.assertTrue(fallos)
        self.assertTrue(all({d["codigo"] for d in ds} == {"SPEC003-COLA"} for ds in fallos.values()), fallos)
        r = analisis.envolventes(x.reg, plan_ref)
        self.assertEqual(r["recibo"]["resultado"], "registrado", r["recibo"]["diagnosticos"])
        omitidas = {(o["hipotesis_ref"], o["intervencion"]) for o in r["omitidas"]}
        hip_per = x.hip["mod-per"]
        self.assertEqual(omitidas, {(hip_per, "PER"), (hip_per, "AMB")})
        registradas = {(x.reg.elemento(i["ref"])["contenido"]["variable"]["modelo_ref"], x.reg.elemento(i["ref"])["contenido"]["escenario"])
                       for i in r["recibo"]["elementos"]}
        self.assertIn(("mod-per-nan@1", "MAQ-menos-REF"), registradas)
        self.assertNotIn(("mod-per-nan@1", "PER-menos-REF"), registradas)
        # Una envolvente propuesta a mano para la combinación incompleta también se rechaza.
        cifras, _ = analisis.calcular_envolventes(x.reg, plan_ref)
        modelo_ok = next(c for c in cifras if c["contenido"]["variable"]["modelo_ref"] == "mod-per-nan@1")
        forzada = copy.deepcopy(modelo_ok)
        forzada["id"] = "env-forzada"
        forzada["contenido"]["escenario"] = "PER-menos-REF"
        corridas = analisis.corridas_del_plan(x.reg, plan_ref)
        datos = analisis.datos_de_plan(x.reg.vista(), x.almacen, x.reg.elemento(plan_ref))
        hechas = [f"{corridas[e['id']]['id']}@{corridas[e['id']]['version']}" for e in datos["escenarios"]
                  if e["intervencion"] == "PER" and e["hipotesis_ref"] == hip_per and e["id"] in corridas]
        forzada["atributos"]["procedencia"]["derivado_de"] = [plan_ref] + hechas
        self.assertTrue(hechas, "debe haber corridas PER completadas para que solo falle la regla de plan incompleto")
        nombre = {"v_d_ent": "Delta entregados total", "v_d_fin": "Delta pendientes final",
                  "v_d_max": "Delta pendientes maximo"}[forzada["contenido"]["variable"]["variable_id"]]
        valores = [resultados_de(x.reg, x.reg.elemento(r))["salidas"][nombre][-1] for r in hechas]
        forzada["atributos"]["incertidumbre"].update(minimo=min(valores), maximo=max(valores),
                                                     valores_alcanzados=sorted(set(valores)))  # falsificación coherente
        recibo = self.proponer_cifra(forzada)
        self.assertEqual(self.codigos(recibo), {"SPEC006-ENVOLVENTE"})
        self.assertIn("plan incompleto", recibo["diagnosticos"][0]["mensaje"])

    # F08 [R08]
    def test_F08_tabla(self):
        x = self.x
        analisis.envolventes(x.reg, "plan-completo@1")
        filas = analisis.tabla(x.reg, "plan-completo@1")
        self.assertEqual(len(filas), 4 * 3)
        for f in filas:
            self.assertEqual(f["costo"], {"REF": 0, "MAQ": 3, "PER": 1, "AMB": 4}[f["intervencion"]])
            self.assertEqual(len(f["envolventes"]), 2)
            if f["intervencion"] == "REF":
                self.assertEqual({(e["minimo"], e["maximo"]) for e in f["envolventes"].values()}, {(0.0, 0.0)})
                self.assertFalse(f["separadas"])

    # F09 [R03]
    def test_F09_entrega_que_solo_informa_entradas(self):
        x = self.x
        r = analisis.aporte(x.reg, "plan-completo@1", "fuente-e1@1")
        self.assertEqual(r["distinguen"], [])
        estados = self.estados(x, r["recibo"])
        self.assertEqual(set(estados), {"hip-maq@1", "hip-per@1"})
        for estado, discriminante, nota in estados.values():
            self.assertEqual((estado, discriminante), ("insuficiente", False))
            self.assertIn("entradas", nota)
        self.assertEqual(analisis.aporte(x.reg, "plan-completo@1", "fuente-e2@1")["distinguen"], ["entregados", "pendientes_fin"])

    # F10 [R04]
    def test_F10_una_reproduce_y_la_otra_no(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-f10", per=("sup-p-capp-alta@1", [4, 5]))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2@1", fallos))
        self.assertEqual(estados[x.hip["mod-maq"]][:2], ("compatible", True))
        self.assertEqual(estados[x.hip["mod-per"]][:2], ("contradicho", True))
        return estados

    # F11 [R04]
    def test_F11_ambas_reproducen(self):
        estados = self.estados(self.x, analisis.contrastar(self.x.reg, "plan-completo@1", "fuente-e2@1"))
        self.assertEqual({e[:2] for e in estados.values()}, {("compatible", False)})
        for _, _, nota in estados.values():
            self.assertIn("no identifica el mecanismo", nota)

    # F11b [R04]
    def test_F11b_ninguna_reproduce(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-f11b", per=("sup-p-capp-alta@1", [4, 5]))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2-c7@1", fallos))
        self.assertEqual({e[:2] for e in estados.values()}, {("contradicho", False)})

    # F11c [R04]
    def test_F11c_cambios_en_el_primer_y_ultimo_minuto(self):
        x = self.x
        _, cierre = simular_brazo(LLEGADAS[3], [3] * 60)
        self.assertEqual((cierre[0], cierre[58], cierre[59]), (2, 0, 2))
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-f11c", jornadas=(3,))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2-j3@1", fallos))
        self.assertEqual(estados[x.hip["mod-maq"]][0], "compatible")

    # F11d [R04]
    def test_F11d_ajuste_por_jornada_no_reproduce(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-f11d", per=("sup-p-capp-alta@1", [4, 5]))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2-mixta@1", fallos))
        self.assertEqual(estados[x.hip["mod-maq"]][0], "contradicho")

    # F11e [R01, R04]
    def test_F11e_plan_sin_la_rival(self):
        x = self.x
        rival = "hip-per" if x.hip["mod-maq"] == "hip-maq@1" else "hip-maq"
        x.proponer(PERSONA, [el(rival, "hipotesis", {"enunciado": "Rival suspendida", "mecanismo_propuesto": "PER" if rival == "hip-per" else "MAQ",
                                                     "disposicion": "suspendida"})])
        solo = {"mod-maq@1": x.cfg("mod-maq@1", ("sup-m-capm@1", [2, 3]), ("sup-m-capp@1", [10]))}
        recibo = x.registrar_plan("plan-sin-rival", x.plan_datos(modelos=solo))
        self.assertEqual(self.codigos(recibo), {"SPEC006-PLAN"})
        self.assertIn(rival, " ".join(d["mensaje"] for d in recibo["diagnosticos"]))

    # F11f [R04]
    def test_F11f_rival_con_corrida_pendiente(self):
        x = self.x
        datos = x.plan_datos(per=("sup-p-capp-alta@1", [4, 5]))
        self.assertEqual(x.registrar_plan("plan-f11f", datos)["resultado"], "registrado")
        pendiente = next(e["id"] for e in datos["escenarios"] if e["modelo_ref"] == "mod-per@1"
                         and e["parametros"]["Capacidad personal"] == 4)
        fallos = analisis.correr_plan(x.reg, x.ejecutor, "plan-f11f@1", solo={e["id"] for e in datos["escenarios"]} - {pendiente})
        self.assertEqual(fallos, {})
        estados = self.estados(x, analisis.contrastar(x.reg, "plan-f11f@1", "fuente-e2@1", fallos))
        self.assertEqual(estados[x.hip["mod-maq"]][:2], ("compatible", False))
        self.assertEqual(estados[x.hip["mod-per"]][:2], ("insuficiente", False))
        self.assertIn(pendiente, estados[x.hip["mod-per"]][2])
        self.assertIn("no es evidencia en contra", estados[x.hip["mod-per"]][2])

    # F11h [R02, R04]
    def test_F11h_corrida_rechazada_no_es_evidencia(self):
        x = self.x
        texto = MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                            "MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados) + 0 * LN(ABS(Capacidad personal - 4))")
        x.modelo("mod-per-nan4", texto)
        modelos = {"mod-maq@1": x.cfg("mod-maq@1", ("sup-m-capm@1", [2, 3]), ("sup-m-capp@1", [10])),
                   "mod-per-nan4@1": x.cfg("mod-per@1", ("sup-p-capm@1", [10]), ("sup-p-capp-alta@1", [4, 5]))}
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-f11h", modelos=modelos)
        self.assertTrue(fallos)
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2@1", fallos))
        self.assertEqual(estados[x.hip["mod-maq"]][:2], ("compatible", False))
        self.assertEqual(estados[x.hip["mod-per"]][:2], ("insuficiente", False))
        self.assertIn("SPEC003-COLA", estados[x.hip["mod-per"]][2])

    # F11g [R04]
    def test_F11g_lote_con_una_sola_evaluacion(self):
        x = self.x
        evaluacion = el("eval-sola", "evaluacion_hipotesis",
                        {"hipotesis_ref": x.hip["mod-maq"], "dimension": "empirica", "estado": "compatible", "discriminante": False,
                         "base_refs": ["plan-completo@1", "fuente-e2@1"], "nota": analisis.NOTA_R05},
                        {"procedencia": {"tipo": "derivado", "derivado_de": ["plan-completo@1"]}, "incertidumbre": {"forma": "no_aplica"},
                         "soporte": {"estado": "NO_APLICA"}})
        recibo = x.reg.proponer(ACTOR, x.reg.cabecera["id"], x.reg.revision, f"k{next(_claves)}", [evaluacion])
        self.assertEqual(self.codigos(recibo), {"SPEC006-INCOMPLETO"})

    # F12 [R05]
    def test_F12_reproduccion_dentro_de_la_muestra(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-f12", maq=("sup-m-capm-e2@1", [2, 3]))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2@1", fallos))
        nota = estados[x.hip["mod-maq"]][2]
        for texto in ("Compatibilidad observacional", "no identifica el mecanismo", "condicionada a los escenarios", "dentro de la muestra"):
            self.assertIn(texto, nota)
        self.assertNotIn("dentro de la muestra", estados[x.hip["mod-per"]][2])

    # F13 [R09]
    def test_F13_canal(self):
        x = self.x
        cifra = self._envolvente_valida()
        self.assertEqual(self.codigos(self.proponer_cifra(cifra, actor=LLM)), {"SPEC006-CANAL"})
        evals = [el(f"eval-persona-{h.split('@')[0]}", "evaluacion_hipotesis",
                    {"hipotesis_ref": h, "dimension": "empirica", "estado": "insuficiente", "discriminante": False,
                     "base_refs": ["plan-completo@1", "fuente-e1@1"]}) for h in ("hip-maq@1", "hip-per@1")]
        recibo = x.reg.proponer(PERSONA, x.reg.cabecera["id"], x.reg.revision, f"k{next(_claves)}", evals)
        self.assertIn("SPEC006-CANAL", self.codigos(recibo))

    # F14 [R10]
    def test_F14_simetria_ante_el_intercambio_de_etiquetas(self):
        resultados = {}
        for intercambiar in (False, True):
            x = self.copia(True) if intercambiar else self.x
            por_modelo = {}
            plan_ref, fallos, _ = self.plan_corrido(x, "plan-sim", per=("sup-p-capp-alta@1", [4, 5]))
            for nombre, fuente in (("F10", "fuente-e2@1"), ("F11b", "fuente-e2-c7@1"), ("F11d", "fuente-e2-mixta@1")):
                calculo = analisis.evaluar_reproduccion(x.reg, plan_ref, fuente, fallos)
                for modelo in ("mod-maq", "mod-per"):
                    por_modelo[(nombre, modelo)] = (calculo["estados"][x.hip[modelo]]["estado"], calculo["discriminante"])
            calculo = analisis.evaluar_reproduccion(x.reg, "plan-completo@1", "fuente-e2@1")
            for modelo in ("mod-maq", "mod-per"):
                por_modelo[("F11", modelo)] = (calculo["estados"][x.hip[modelo]]["estado"], calculo["discriminante"])
            r = analisis.aporte(x.reg, "plan-completo@1", "fuente-e1@1")
            for item in r["recibo"]["elementos"]:
                c = x.reg.elemento(item["ref"])["contenido"]
                modelo = next(m for m, h in x.hip.items() if h == c["hipotesis_ref"])
                por_modelo[("F09", modelo)] = (c["estado"], c["discriminante"])
            env = analisis.envolventes(x.reg, "plan-completo@1")
            for item in env["recibo"]["elementos"]:
                cifra = x.reg.elemento(item["ref"])
                inc = cifra["atributos"]["incertidumbre"]
                por_modelo[("F04", cifra["contenido"]["variable"]["modelo_ref"], cifra["contenido"]["escenario"],
                            cifra["contenido"]["variable"]["variable_id"])] = (inc["minimo"], inc["maximo"])
            for fila in analisis.tabla(x.reg, "plan-completo@1"):
                por_modelo[("F08", fila["intervencion"], fila["metrica"])] = fila["separadas"]
            # F11c: primer y último minuto.
            plan_c, fallos_c, _ = self.plan_corrido(x, "plan-sim-c", jornadas=(3,))
            calculo = analisis.evaluar_reproduccion(x.reg, plan_c, "fuente-e2-j3@1", fallos_c)
            for modelo in ("mod-maq", "mod-per"):
                por_modelo[("F11c", modelo)] = calculo["estados"][x.hip[modelo]]["estado"]
            # F11f: corrida pendiente de la rival.
            datos_f = x.plan_datos(per=("sup-p-capp-alta@1", [4, 5]))
            x.registrar_plan("plan-sim-f", datos_f)
            pendiente = next(e["id"] for e in datos_f["escenarios"] if e["modelo_ref"] == "mod-per@1"
                             and e["parametros"]["Capacidad personal"] == 4)
            analisis.correr_plan(x.reg, x.ejecutor, "plan-sim-f@1", solo={e["id"] for e in datos_f["escenarios"]} - {pendiente})
            calculo = analisis.evaluar_reproduccion(x.reg, "plan-sim-f@1", "fuente-e2@1")
            for modelo in ("mod-maq", "mod-per"):
                por_modelo[("F11f", modelo)] = (calculo["estados"][x.hip[modelo]]["estado"], calculo["discriminante"])
            # F11h y F07b: corridas rechazadas por el ejecutor.
            nan4 = MDL.replace("MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados)",
                               "MIN(Capacidad ref, Pendientes ref / TIME STEP + Aceptados) + 0 * LN(ABS(Capacidad personal - 4))")
            nan_int = MDL.replace("MIN(Capacidad int, Pendientes int / TIME STEP + Aceptados)",
                                  "MIN(Capacidad int, Pendientes int / TIME STEP + Aceptados) + 0 * LN(ABS(Capacidad personal + Incremento personal - 4))")
            x.modelo("mod-per-nan4", nan4)
            x.modelo("mod-per-nan", nan_int)
            maq = x.cfg("mod-maq@1", ("sup-m-capm@1", [2, 3]), ("sup-m-capp@1", [10]))
            plan_h, fallos_h, _ = self.plan_corrido(x, "plan-sim-h", modelos={
                "mod-maq@1": maq, "mod-per-nan4@1": x.cfg("mod-per@1", ("sup-p-capm@1", [10]), ("sup-p-capp-alta@1", [4, 5]))})
            calculo = analisis.evaluar_reproduccion(x.reg, plan_h, "fuente-e2@1", fallos_h)
            por_modelo[("F11h", "mod-maq")] = (calculo["estados"][x.hip["mod-maq"]]["estado"], calculo["discriminante"])
            por_modelo[("F11h", "mod-per")] = (calculo["estados"][x.hip["mod-per"]]["estado"], calculo["discriminante"])
            plan_b, _, _ = self.plan_corrido(x, "plan-sim-b", jornadas=(1,), intervenciones=TODAS, modelos={
                "mod-maq@1": maq, "mod-per-nan@1": x.cfg("mod-per@1", ("sup-p-capm@1", [10]), ("sup-p-capp@1", [2, 3]))})
            cifras_b, omitidas_b = analisis.calcular_envolventes(x.reg, plan_b)
            por_modelo[("F07b",)] = sorted((next(m for m, h in x.hip.items() if h == o["hipotesis_ref"]), o["intervencion"])
                                           for o in omitidas_b)
            # F05b: una envolvente que no cubre el plan se rechaza.
            cifras, _ = analisis.calcular_envolventes(x.reg, "plan-completo@1")
            parcial = copy.deepcopy(next(c for c in cifras if c["contenido"]["variable"]["modelo_ref"] == "mod-maq@1"
                                         and c["contenido"]["escenario"] == "MAQ-menos-REF"))
            parcial["id"] = "env-parcial-sim"
            parcial["atributos"]["procedencia"]["derivado_de"] = parcial["atributos"]["procedencia"]["derivado_de"][:2]
            recibo = x.reg.proponer(ACTOR, x.reg.cabecera["id"], x.reg.revision, f"k{next(_claves)}", [parcial])
            por_modelo[("F05b",)] = self.codigos(recibo)
            resultados[intercambiar] = por_modelo
        self.assertEqual(resultados[False], resultados[True])
        # Los resultados no son triviales: hay casos discriminantes, no discriminantes e incompletos.
        self.assertEqual(resultados[False][("F10", "mod-maq")], ("compatible", True))
        self.assertEqual(resultados[False][("F11f", "mod-per")], ("insuficiente", False))
        self.assertEqual(resultados[False][("F07b",)], [("mod-per", "AMB"), ("mod-per", "PER")])
        self.assertEqual(resultados[False][("F05b",)], {"SPEC006-ENVOLVENTE"})


    # ------------------------------------------------------------------
    # SPEC-006 0.4, cambios a-c. Los controles G07-S6 a G10-S6 prueban solo capacidades de SPEC-006
    # (cobertura de R04, linaje de R05, valores alcanzados de R06-R07); no implementan E3, E4 ni E7.
    # ------------------------------------------------------------------

    def calculo(self, x, plan_ref, fuente, fallos=None):
        return analisis.evaluar_reproduccion(x.reg, plan_ref, fuente, fallos)

    # [0.4a, P1] Control negativo: las tres jornadas originales de fuente-e2 y un plan que solo evalúa dos.
    def test_cobertura_tres_jornadas_y_plan_de_dos(self):
        x = self.x
        estados = self.estados(x, analisis.contrastar(x.reg, "plan-completo@1", "fuente-e2-3j@1"))
        self.assertEqual({e[:2] for e in estados.values()}, {("insuficiente", False)})
        for _, _, nota in estados.values():
            self.assertIn("Jornadas recibidas y no evaluadas: 3;", nota)
            self.assertIn("recibidas 1, 2, 3; completas 1, 2, 3; evaluadas 1, 2.", nota)
        s = self.calculo(x, "plan-completo@1", "fuente-e2-3j@1")["estados"][x.hip["mod-maq"]]
        self.assertEqual((s["jornadas_recibidas"], s["jornadas_completas"], s["jornadas_evaluadas"], s["jornadas_no_evaluadas"]),
                         (["1", "2", "3"], ["1", "2", "3"], ["1", "2"], ["3"]))
        # La misma hipótesis sí es compatible frente a una fuente con exactamente las jornadas del plan (F11).
        self.assertEqual(self.calculo(x, "plan-completo@1", "fuente-e2@1")["estados"][x.hip["mod-maq"]]["estado"], "compatible")

    # [0.4a] Una jornada recibida parcialmente sigue visible y no permite concluir cobertura completa.
    def test_cobertura_jornada_parcialmente_recibida(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-parcial", jornadas=(1, 2, 3))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2-parcial@1", fallos))
        self.assertEqual({e[:2] for e in estados.values()}, {("insuficiente", False)})
        nota = estados[x.hip["mod-maq"]][2]
        self.assertIn("recibidas 1, 2, 3; completas 1, 2; evaluadas 1, 2.", nota)
        self.assertIn("3 (recibida incompleta)", nota)
        # Con el plan de dos jornadas pasa lo mismo: la jornada parcial no desaparece.
        s = self.calculo(x, "plan-completo@1", "fuente-e2-parcial@1")["estados"][x.hip["mod-maq"]]
        self.assertEqual((s["estado"], s["jornadas_recibidas"], s["jornadas_completas"], s["jornadas_no_evaluadas"]),
                         ("insuficiente", ["1", "2", "3"], ["1", "2"], ["3"]))

    # [0.4a] Semántica existencial: un conjunto compartido que reproduce todas las jornadas basta, aunque
    # otro conjunto de la misma hipótesis no esté evaluado.
    def test_cobertura_compatibilidad_existencial(self):
        x = self.x
        datos = x.plan_datos(per=("sup-p-capp-alta@1", [4, 5]))
        self.assertEqual(x.registrar_plan("plan-exist", datos)["resultado"], "registrado")
        pendiente = next(e["id"] for e in datos["escenarios"] if e["modelo_ref"] == "mod-maq@1"
                         and e["parametros"]["Capacidad maquina"] == 2 and next(iter(e["series"].values()))["jornada"] == 2)
        fallos = analisis.correr_plan(x.reg, x.ejecutor, "plan-exist@1", solo={e["id"] for e in datos["escenarios"]} - {pendiente})
        s = self.calculo(x, "plan-exist@1", "fuente-e2@1", fallos)["estados"][x.hip["mod-maq"]]
        self.assertEqual(s["estado"], "compatible")
        self.assertTrue(s["sin_evaluar"])  # el otro conjunto sigue sin evaluar, y no invalida la compatibilidad
        self.assertEqual(s["jornadas_evaluadas"], ["1", "2"])

    # G07-S6 [0.4a] Fuente con capacidad 2 y 3 (C2); plan solo con la jornada 1.
    def test_G07_S6_jornada_recibida_no_evaluada(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-g07", jornadas=(1,), per=("sup-p-capp-alta@1", [4, 5]))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2-mixta@1", fallos))
        # MAQ con capacidad 2 reproduce la jornada 1, pero la jornada 2 recibida no se evaluó: nunca compatible.
        self.assertEqual(estados[x.hip["mod-maq"]][:2], ("insuficiente", False))
        self.assertIn("Jornadas recibidas y no evaluadas: 2;", estados[x.hip["mod-maq"]][2])
        # G07b [P2]: PER ya falla en la jornada evaluada y aun así queda insuficiente, no contradicho.
        self.assertEqual(estados[x.hip["mod-per"]][:2], ("insuficiente", False))
        calculo = self.calculo(x, plan_ref, "fuente-e2-mixta@1", fallos)
        self.assertEqual(calculo["estados"][x.hip["mod-per"]]["mejor_desviacion"], 119)
        self.assertEqual(calculo["estados"][x.hip["mod-maq"]]["mejor_desviacion"], 0)

    # G08-S6 [0.4a] C2 con ambas jornadas: ningún vector compartido reproduce las dos; no se combinan vectores.
    def test_G08_S6_ambas_jornadas_sin_vector_compartido(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-g08", per=("sup-p-capp-alta@1", [4, 5]))
        calculo = self.calculo(x, plan_ref, "fuente-e2-mixta@1", fallos)
        estados = calculo["estados"]
        self.assertEqual({h: s["estado"] for h, s in estados.items()}, {x.hip["mod-maq"]: "contradicho", x.hip["mod-per"]: "contradicho"})
        self.assertFalse(calculo["discriminante"])
        # Mejor desviación conjunta del revisor y del oráculo (constantes copiadas; el oráculo no se importa).
        self.assertEqual((estados[x.hip["mod-maq"]]["mejor_desviacion"], estados[x.hip["mod-per"]]["mejor_desviacion"]), (60, 119))

    # G09-S6 [0.4b] Parámetro que cita un resumen derivado de la fuente contrastada.
    def test_G09_S6_linaje_indirecto(self):
        x = self.x
        plan_ref, fallos, _ = self.plan_corrido(x, "plan-g09", maq=("sup-m-capm-ind@1", [2, 3]))
        estados = self.estados(x, analisis.contrastar(x.reg, plan_ref, "fuente-e2@1", fallos))
        nota = estados[x.hip["mod-maq"]][2]
        self.assertIn("Posible reutilización dentro de la muestra (indirecto; coincidencia exacta de versión)", nota)
        self.assertIn("el origen sup-m-capm-ind@1 alcanza la fuente fuente-e2@1, y la fuente contrastada es fuente-e2@1", nota)
        self.assertIn("ruta sup-m-capm-ind@1 → sup-resumen-e2@1 → fuente-e2@1", nota)
        self.assertIn("no afirma dependencia estadística", nota)
        self.assertNotIn("dentro de la muestra", estados[x.hip["mod-per"]][2])
        # Un supuesto derivado directamente de la fuente es «directo» (F12).
        plan_d, fallos_d, _ = self.plan_corrido(x, "plan-g09d", maq=("sup-m-capm-e2@1", [2, 3]))
        nota_d = self.estados(x, analisis.contrastar(x.reg, plan_d, "fuente-e2@1", fallos_d))[x.hip["mod-maq"]][2]
        self.assertIn("(directo; coincidencia exacta de versión)", nota_d)
        self.assertIn("ruta sup-m-capm-e2@1 → fuente-e2@1", nota_d)

    # G10-S6 [0.4c] Valores alcanzados: conjunto ordenado y sin duplicados de los deltas finales.
    def test_G10_S6_valores_alcanzados(self):
        x = self.x
        r = analisis.envolventes(x.reg, "plan-completo@1")
        self.assertEqual(r["recibo"]["resultado"], "registrado", r["recibo"]["diagnosticos"])
        con_repetidos = 0
        for item in r["recibo"]["elementos"]:
            cifra = x.reg.elemento(item["ref"])
            inc = cifra["atributos"]["incertidumbre"]
            citadas = [c for c in cifra["atributos"]["procedencia"]["derivado_de"] if c.startswith("corr-")]
            nombre = {"v_d_ent": "Delta entregados total", "v_d_fin": "Delta pendientes final",
                      "v_d_max": "Delta pendientes maximo"}[cifra["contenido"]["variable"]["variable_id"]]
            valores = [resultados_de(x.reg, x.reg.elemento(c))["salidas"][nombre][-1] for c in citadas]
            self.assertEqual(inc["valores_alcanzados"], sorted(set(valores)))
            self.assertIn(analisis.FRASE_ALCANZADOS, inc["descripcion"])
            con_repetidos += len(set(valores)) < len(valores)
        self.assertGreater(con_repetidos, 0, "el plan debe producir deltas repetidos para ejercitar la deduplicación")

    # F05c [0.4c] Valores alcanzados alterados o ausentes en una envolvente nueva.
    def test_F05c_valores_alcanzados_alterados_o_ausentes(self):
        base = self._envolvente_valida()
        alcanzados = base["atributos"]["incertidumbre"]["valores_alcanzados"]
        self.assertGreaterEqual(len(alcanzados), 2)
        inc = base["atributos"]["incertidumbre"]
        casos = {"uno de más": alcanzados + [(inc["minimo"] + inc["maximo"]) / 2 + 0.25],
                 "uno de menos": alcanzados[1:], "uno cambiado": [alcanzados[0] + 0.5] + alcanzados[1:],
                 "duplicado": alcanzados + [alcanzados[-1]], "desordenado": list(reversed(alcanzados))}
        for nombre, valores in casos.items():
            with self.subTest(caso=nombre):
                cifra = copy.deepcopy(base)
                cifra["id"] = f"env-va-{len(nombre)}-{next(_claves)}"
                cifra["atributos"]["incertidumbre"]["valores_alcanzados"] = valores
                recibo = self.proponer_cifra(cifra)
                self.assertEqual(self.codigos(recibo), {"SPEC006-ENVOLVENTE"}, recibo["diagnosticos"])
                self.assertIn("valores alcanzados", recibo["diagnosticos"][0]["mensaje"])
        sin_campo = copy.deepcopy(base)
        sin_campo["id"] = "env-sin-alcanzados"
        del sin_campo["atributos"]["incertidumbre"]["valores_alcanzados"]
        recibo = self.proponer_cifra(sin_campo)
        self.assertEqual(self.codigos(recibo), {"SPEC006-ENVOLVENTE"})
        self.assertIn("debe registrar sus valores alcanzados", recibo["diagnosticos"][0]["mensaje"])
        sin_advertencia = copy.deepcopy(base)
        sin_advertencia["id"] = "env-sin-advertencia"
        inc_sa = sin_advertencia["atributos"]["incertidumbre"]
        inc_sa["descripcion"] = inc_sa["descripcion"].replace(analisis.FRASE_ALCANZADOS, "")
        recibo = self.proponer_cifra(sin_advertencia)
        self.assertEqual(self.codigos(recibo), {"SPEC006-ENVOLVENTE"})
        self.assertIn("puede no estar entre los valores alcanzados", recibo["diagnosticos"][0]["mensaje"])
        self.assertEqual(self.proponer_cifra(base)["resultado"], "registrado")

    # F05c [0.4c, P4] La obligación vale también en un expediente con cabecera 0.2.0.
    def test_F05c_obligacion_independiente_de_la_cabecera(self):
        x = self.x
        ruta = x.reg.directorio / "cabecera.json"
        cabecera = json.loads(ruta.read_text(encoding="utf-8"))
        cabecera["version_esquema"] = "0.2.0"
        ruta.write_text(json.dumps(cabecera, ensure_ascii=False, indent=2), encoding="utf-8")
        x.reg = abrir(x.reg.directorio)
        self.assertEqual(x.reg.cabecera["version_esquema"], "0.2.0")
        sin_campo = copy.deepcopy(self._envolvente_valida())
        del sin_campo["atributos"]["incertidumbre"]["valores_alcanzados"]
        self.assertEqual(self.codigos(self.proponer_cifra(sin_campo)), {"SPEC006-ENVOLVENTE"})

    # F05d [0.4c, P4] Lectura histórica: una envolvente sin el campo se sigue verificando contra su plan.
    def test_F05d_envolvente_historica_sin_valores_alcanzados(self):
        x = self.x
        historica = copy.deepcopy(self._envolvente_valida())
        del historica["atributos"]["incertidumbre"]["valores_alcanzados"]
        inc_h = historica["atributos"]["incertidumbre"]
        inc_h["descripcion"] = inc_h["descripcion"].replace(analisis.FRASE_ALCANZADOS, "")  # anterior a 0.4
        vista = x.reg.vista()
        datos = analisis.datos_de_plan(vista, x.almacen, x.reg.elemento("plan-completo@1"))
        self.assertEqual(analisis.verificar_envolvente(x.reg, vista, historica, "env-historica@1", "plan-completo@1", datos), [])
        alterada = copy.deepcopy(self._envolvente_valida())
        alterada["atributos"]["incertidumbre"]["valores_alcanzados"].append(10**6)
        self.assertEqual({d["codigo"] for d in analisis.verificar_envolvente(
            x.reg, vista, alterada, "env-alterada@1", "plan-completo@1", datos)}, {"SPEC006-ENVOLVENTE"})


@unittest.skipIf(pysd is None, "PySD no está instalado")
class LinajeSPEC006(unittest.TestCase):
    """[0.4b] Recorrido en anchura del linaje, sin el ejecutor: coincidencia por id, versión y ciclos."""

    @staticmethod
    def nodo(clave, tipo="supuesto", fuente_ref=None, derivado_de=()):
        eid, version = clave.rsplit("@", 1)
        proc = {"tipo": "derivado" if derivado_de else "declarado"}
        if fuente_ref:
            proc["fuente_ref"] = fuente_ref
        if derivado_de:
            proc["derivado_de"] = list(derivado_de)
        return clave, {"id": eid, "version": int(version), "tipo": tipo, "atributos": {"procedencia": proc}}

    def vista(self, *nodos):
        return type("Vista", (), {"por_clave": dict(nodos)})()

    def datos(self, origen):
        return {"modelos": {"m@1": {"parametros": {"p": {"origen": origen}}, "intervencion": {"origenes": {}}}}}

    def test_G09c_coincidencia_entre_versiones_distintas(self):
        v = self.vista(self.nodo("f@1", "fuente"), self.nodo("f@2", "fuente"), self.nodo("res@1", derivado_de=["f@1"]),
                       self.nodo("par@1", derivado_de=["res@1"]))
        (h,) = analisis.linaje_de_muestra(v, self.datos("par@1"), ["m@1"], "f@2")
        self.assertEqual((h["alcanzada"], h["contrastada"], h["coincidencia"], h["alcance"], h["ruta"]),
                         ("f@1", "f@2", "otra_version", "indirecto", ["par@1", "res@1", "f@1"]))
        nota = analisis._nota_linaje([h])
        self.assertIn("coincidencia de fuente entre versiones distintas", nota)
        self.assertIn("alcanza la fuente f@1, y la fuente contrastada es f@2", nota)

    def test_G09b_ciclo_sin_advertencia_espuria(self):
        v = self.vista(self.nodo("a@1", derivado_de=["b@1"]), self.nodo("b@1", derivado_de=["a@1"]),
                       self.nodo("f@1", "fuente"))
        self.assertIsNone(analisis.ruta_a_fuente(v.por_clave, "a@1", "f@1"))
        self.assertEqual(analisis.linaje_de_muestra(v, self.datos("a@1"), ["m@1"], "f@1"), [])

    def test_ruta_mas_corta_y_fuente_ref(self):
        v = self.vista(self.nodo("f@1", "fuente"), self.nodo("x@1", derivado_de=["f@1"]),
                       self.nodo("par@1", fuente_ref="f@1", derivado_de=["x@1"]))
        self.assertEqual(analisis.ruta_a_fuente(v.por_clave, "par@1", "f@1"), ["par@1", "f@1"])
        # Otra fuente con id distinto no cuenta.
        self.assertIsNone(analisis.ruta_a_fuente(v.por_clave, "par@1", "g@1"))


if __name__ == "__main__":
    unittest.main()
