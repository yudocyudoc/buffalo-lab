"""PR 4 de T0/T1 · compromiso estructurado, E1–E3, cobertura, momentos y vocabulario (SPEC-008 0.2.2).

Las pruebas de registro trabajan sobre copias temporales del expediente cerrado, extraído del commit
exacto de las regresiones HX (tests.test_historico); la extracción de referencia nunca se modifica.
El registro se abre con los contratos instalados como en el producto (Q1): compuertas v0.1, SPEC-003,
SPEC-006, SPEC-005 (mundo.instalar), SPEC-007 (informe.instalar) y SPEC-008 (adjudicacion.instalar).
La compuerta de modelos de SPEC-002 no se instala porque exige ejecutar la batería de PySD y estas
pruebas no registran modelos.

Fixtures sintéticos: se registran como tales (procedencia declarada, incertidumbre `ficticio`, soporte
ASSUMED) y nunca se presentan como observaciones. G01 normativo registra los bytes exactos de E4 con
procedencia conforme a R04a; no es una reproducción de los metadatos históricos (PLAN_PR4 3.1).

Uso: python -m unittest tests.test_adjudicacion -v
"""
import csv
import hashlib
import io
import json
import re
import shutil
import tempfile
import unittest
from pathlib import Path

from buffalo_lab import adjudicacion, analisis, informe, mundo
from buffalo_lab.adjudicacion import ErrorDeAdjudicacion
from buffalo_lab.ejecutor import Almacen, contrato_spec003
from buffalo_lab.registro import COMPUERTAS_V01, MOTOR_ADJUDICACION, Registro
from tests import test_historico as hx

PERSONA = {"clase": "persona", "id": "investigador"}
RAIZ = Path(__file__).resolve().parent.parent

# Huellas declaradas por el custodio, transcritas del material histórico con independencia de los bytes
# examinados (PLAN_PR4 3.1): expedientes/caf-411eee5c4607/sesiones/sesion_17_e4.py en el commit
# 0ae4aa6593d517dc510c41b7ba0438c7562e4238, líneas 4–6 («SHA-256 declarados por el custodio»).
# La prueba test_huellas_transcritas las contrasta con ese texto, no con los bytes de E4.
REFERENCIA_HUELLA = "expedientes/caf-411eee5c4607/sesiones/sesion_17_e4.py@0ae4aa6, líneas 4–6"
HUELLA_CSV = "0db418ae9ca036bd739256103c1c2846ba9974ba2cd69712d14b4f38aa8e85d4"
HUELLA_JSON = "42614c7cd1730660aeddb5a16f7a6b31862903acfcf9ec02ea68ddf9b673bc14"
# Huellas de los fixtures equivalentes del oráculo r3 (fixtures/casos.json): se transcriben para
# comprobar que los bytes construidos aquí son los mismos; el oráculo no se importa ni se lee.
SHA_G03 = "b9a22583cdc01de743ba2d4243d0af473162cc442d3ff0ac7b8b3d3b916aa0bc"
SHA_C4 = "aa9c433247a59fde16b7e3d6b7c893f294bac14e1a45551e12318fc52981e8c0"
SHA_K12 = "7421ce321351da12cb83fbeafca641b6de4ad7a87f6da47dd35ca04c543a0399"

CSV_HIST = "fuente-e4-experimento@1"
JSON_HIST = "fuente-e4-resultado@1"
PRED = ["pred-hip-maq@2", "pred-hip-per@2"]
RIVALES = [{"hipotesis_ref": "hip-maq@2", "modelo_refs": ["mod-maq@6"]},
           {"hipotesis_ref": "hip-per@2", "modelo_refs": ["mod-per@6"]}]
OBSERVABLES_E4 = ([{"id": o, "nombre": o} for o in ("brazo", "jornada", "minuto")]
                  + [{"id": o, "nombre": o, "unidad": "pedidos"} for o in ("pedidos_aceptados", "entregados", "pendientes_fin")])
SOLICITUD = "fuente-solicitud-1@1"
COLUMNAS = {"brazo": "brazo", "jornada": "jornada", "minuto": "minuto", "entradas": "pedidos_aceptados",
            "entregados": "entregados", "pendientes": "pendientes_fin"}
CLAVES_RECIBO = {"referencia": "referencia", "intervencion": "intervencion_resultados"}
# [SPEC-008 0.2.3, S4] Vocabulario contrastable de premisas de T1.
EQ = "contexto_comun.entradas_identicas_entre_brazos"
INIT = "contexto_comun.estado_inicial_declarado"
INI_IGUAL = "contexto_comun.estado_inicial_igual_entre_brazos"  # [0.2.4 D2]


def premisa(texto, declaracion="asumida", ambito="familia"):
    """[S4] Premisa declarada de una condición informativa: declaración y ámbito explícitos."""
    return {"premisa": texto, "declaracion": declaracion, "ambito": ambito}


def alcance_justificacion(via, agregado, operador=">", valor=0, brazo="referencia", premisas=(), objeto=None,
                          caracter=None):
    """[S5] Alcance propio de una decisión de clase justificacion_matematica: predicado autorizado, premisas
    requeridas con su ámbito, carácter y conclusión (vía y métrica, o trayectorias para E4)."""
    return {"predicado": {"brazo": brazo, "agregado": agregado, "operador": operador, "valor": valor},
            "premisas_requeridas": [{"premisa": p["premisa"], "ambito": p["ambito"]} for p in premisas],
            "caracter": caracter or ("necesaria" if via == "E3" else "suficiente"),
            "conclusion": {"via": via, "objeto": objeto or ("entregados_total" if via == "E3" else "trayectorias")}}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def filas_csv(contenido: bytes):
    return list(csv.DictReader(io.StringIO(contenido.decode("utf-8"), newline="")))


def csv_de(filas, orden=None):
    f = io.StringIO(newline="")
    w = csv.DictWriter(f, fieldnames=["brazo", "jornada", "minuto", "pedidos_aceptados", "entregados", "pendientes_fin"],
                       lineterminator="\n")
    w.writeheader()
    w.writerows(orden(filas) if orden else filas)
    return f.getvalue().encode()


def perfiles_de(contenido: bytes, brazos=None):
    brazos = brazos or {"referencia": "referencia", "intervencion": "intervencion"}
    rol = {v: k for k, v in brazos.items()}
    grupos = {}
    for r in filas_csv(contenido):
        grupos.setdefault((rol[r["brazo"]], int(r["jornada"])), {})[int(r["minuto"])] = int(r["pedidos_aceptados"])
    return [{"brazo": b, "jornada": j, "valores": [v[t] for t in sorted(v)]} for (b, j), v in sorted(grupos.items())]


def trayectoria(entradas, capacidad, q=0):
    salida = []
    for a in entradas:
        d = min(q + a, capacidad)
        q = q + a - d
        salida.append((d, q))
    return salida


def filas_sinteticas(perfiles: dict, capacidades: dict):
    filas = []
    for (rol, jornada), entradas in sorted(perfiles.items(), key=lambda kv: (kv[0][0], kv[0][1])):
        for t, (d, q) in enumerate(trayectoria(entradas, capacidades[(rol, jornada)])):
            filas.append({"brazo": rol, "jornada": jornada, "minuto": t, "pedidos_aceptados": entradas[t],
                          "entregados": d, "pendientes_fin": q})
    return filas


def abrir(directorio):
    """Registro con los contratos instalados como en el producto (Q1)."""
    reg = Registro.abrir(directorio, compuertas=list(COMPUERTAS_V01),
                         contratos_extra=[contrato_spec003, analisis.contrato_spec006])
    mundo.instalar(reg)
    informe.instalar(reg)
    adjudicacion.instalar(reg)
    return reg


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls._tmp = tempfile.mkdtemp(prefix="adj-")
        cls.original = hx.extraer(Path(cls._tmp) / "ref")
        cls.huella_original = hx.huella_arbol(cls.original)
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls._tmp, ignore_errors=True)

    def tearDown(self):
        self.assertEqual(hx.huella_arbol(self.original), self.huella_original, "la extracción de referencia no cambia")

    def copia(self):
        type(self).n += 1
        destino = Path(self._tmp) / f"c{type(self).n}"
        shutil.copytree(self.original, destino)
        return abrir(destino)

    # ---------------- apoyo de registro ----------------

    def proponer(self, reg, actor, elementos, ok=True):
        huella = sha(json.dumps(elementos, sort_keys=True).encode())[:16]
        r = reg.proponer(actor, reg.cabecera["id"], reg.revision, f"k-{reg.revision}-{elementos[0]['id']}-{huella}", elementos)
        if ok:
            self.assertEqual(r["resultado"], "registrado", r["diagnosticos"])
        return r

    @staticmethod
    def bytes_hist(reg, ref):
        return (Path(reg.directorio) / "artefactos" / reg.elemento(ref)["contenido"]["artefacto"]["sha256"]).read_bytes()

    @staticmethod
    def fuente_el(reg, eid, titulo, contenido, formato, procedencia, soporte="EVIDENCED", forma="no_aplica",
                  observables=True):
        s = Almacen(reg.directorio).guardar(contenido)
        el = {"id": eid, "tipo": "fuente", "motivo": f"Fuente de prueba {eid}",
              "atributos": {"procedencia": procedencia, "incertidumbre": {"forma": forma}, "soporte": {"estado": soporte}},
              "contenido": {"clase": "dataset" if formato == "csv" else "registro", "titulo": titulo,
                            "cobertura": "fuente de prueba del PR 4 sobre una copia del expediente",
                            "artefacto": {"localizador": f"artefactos/{s}", "sha256": s, "formato": formato}}}
        if observables and formato == "csv":
            el["contenido"]["observables"] = [dict(o) for o in OBSERVABLES_E4]
        return el

    def fuente_importada(self, reg, eid, contenido, formato="csv", origen_ref=CSV_HIST):
        el = self.fuente_el(reg, eid, "E4_experimento.csv" if formato == "csv" else "E4_resultado.json", contenido,
                            formato, {"tipo": "importado", "fuente_ref": origen_ref})
        self.proponer(reg, mundo.IMPORTADOR, [el])
        return f"{eid}@1"

    def fuente_fixture(self, reg, eid, contenido, formato="csv"):
        el = self.fuente_el(reg, eid, f"Fixture sintético {eid}", contenido, formato, {"tipo": "declarado"},
                            soporte="ASSUMED", forma="ficticio")
        self.proponer(reg, PERSONA, [el])
        return f"{eid}@1"

    def compromiso(self, csv_ref, contenido_csv, recibo_ref=None, huella_csv=None, huella_json=None,
                   preds=None, rivales=None, metrica="entregados_total", jornada=6, brazos=None,
                   identicas=True, perfiles=None, testigos=None, afirmaciones=None, extra_fuentes=(),
                   experimento="exp-01@3", sellado=None, horizonte=60):
        brazos = brazos or {"referencia": "referencia", "intervencion": "intervencion"}
        mascara = [{"brazo": b, "jornada": jornada, "desde": 0, "hasta": horizonte - 1} for b in ("referencia", "intervencion")]
        fuente = {"fuente_ref": csv_ref}
        if huella_csv:
            fuente["huella_externa"] = {"sha256": huella_csv, "declarada_por": "custodio del experimento",
                                        "referencia": REFERENCIA_HUELLA}
        fuentes = [fuente]
        roles = [{"fuente_ref": csv_ref, "roles": ["contrastar"]}]
        if recibo_ref:
            fuente["recibo"] = {"fuente_ref": recibo_ref, "jornada": jornada, "claves": dict(CLAVES_RECIBO)}
            fj = {"fuente_ref": recibo_ref}
            if huella_json:
                fj["huella_externa"] = {"sha256": huella_json, "declarada_por": "custodio del experimento",
                                        "referencia": REFERENCIA_HUELLA}
            fuentes.append(fj)
            roles.append({"fuente_ref": recibo_ref, "roles": ["contrastar"]})
        for f in extra_fuentes:
            fuentes.append({"fuente_ref": f})
            roles.append({"fuente_ref": f, "roles": ["contrastar"]})
        datos = {
            "pregunta": {"texto": "¿Qué predicción sellada coincide con el delta observado?", "ficha_problema_ref": "ficha-problema@2"},
            "familia": {"rivales": rivales if rivales is not None else [dict(r) for r in RIVALES]},
            "contexto_comun": {
                "brazos": brazos, "columnas": dict(COLUMNAS),
                "entradas": {"perfiles": perfiles if perfiles is not None else perfiles_de(contenido_csv, brazos)},
                "entradas_identicas_entre_brazos": identicas, "estado_inicial": {"pendientes": 0},
                "reloj": {"paso": {"valor": 1, "unidad": "minuto"}, "horizonte": horizonte,
                          "correspondencia": "flujo_durante_el_paso_estado_al_final"}},
            "afirmaciones": afirmaciones or [{
                "id": "af-delta", "tipo": "prediccion_escalar",
                "observables": [{"fuente_ref": csv_ref, "observable_id": o, "mascara": mascara}
                                for o in ("entregados", "pendientes_fin")],
                "parametros": "compartidos", "dominio": {"alcance": "finito_exhaustivo", "vectores": []},
                "prediccion_refs": list(preds or PRED), "metrica": metrica, "experimento_ref": experimento}],
            "regla_aceptacion": {"intervalos": "cerrados", "tolerancias": []},
            "fuentes": fuentes, "roles_datos": roles,
            "aplicabilidad": [{"predicado": "Entradas idénticas en ambos brazos", "forma": "comprobacion_sobre_datos",
                               "comprobacion": "contexto_comun.entradas_identicas_entre_brazos"}]}
        if testigos:
            datos["familia"]["testigos"] = testigos
        if sellado:
            datos["afirmaciones"][0]["sellado"] = sellado
        return datos

    def registrar_compromiso(self, reg, datos, eid="dec-compromiso-pr4", ok=True, derivado=None):
        s = Almacen(reg.directorio).guardar(json.dumps(datos, sort_keys=True, ensure_ascii=False).encode())
        dec = {"id": eid, "tipo": "decision", "motivo": "Compromiso de prueba del PR 4",
               "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": derivado or ["hip-maq@2", "hip-per@2"]},
                             "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
               "contenido": {"clase": "compromiso", "enunciado": "Compromiso de prueba", "justificacion": "PR 4",
                             "artefacto": {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}}}
        r = self.proponer(reg, PERSONA, [dec], ok=ok)
        return r if not ok else f"{eid}@{reg.historial(eid)[-1]['version']}"

    def registrar_justificacion(self, reg, eid, alcance, enunciado="Justificación matemática de prueba", clase=None):
        """[S5] Decisión vigente de clase justificacion_matematica con su alcance estructurado (o de otra clase,
        sin alcance, para los controles de acreditación)."""
        contenido = {"clase": clase or "justificacion_matematica", "enunciado": enunciado,
                     "justificacion": "docs/propuestas/T0_T1_TRAZABILIDAD.md §4"}
        if clase is None:
            contenido["alcance"] = alcance
        self.proponer(reg, PERSONA, [{
            "id": eid, "tipo": "decision", "motivo": "Justificación matemática de una condición informativa",
            "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                          "soporte": {"estado": "NO_APLICA"}},
            "contenido": contenido}])
        return f"{eid}@{reg.historial(eid)[-1]['version']}"

    def adjudicar(self, reg, cref, afirmacion="af-delta"):
        antes = reg.revision
        r = adjudicacion.adjudicar(reg, cref, afirmacion)
        self.assertEqual(r["resultado"], "registrado", r["diagnosticos"])
        self.assertEqual(reg.revision, antes + 1)
        el = reg.elemento(r["elementos"][0]["ref"])
        self.assertEqual(el["autor"], MOTOR_ADJUDICACION)
        detalle = json.loads(Almacen(reg.directorio).leer(el["contenido"]["artefacto"]["sha256"]))
        return el["contenido"], detalle, r

    def g01(self, reg):
        """G01 normativo: bytes exactos de E4 registrados por el canal importador con procedencia importado."""
        csv_b, json_b = self.bytes_hist(reg, CSV_HIST), self.bytes_hist(reg, JSON_HIST)
        csv_ref = self.fuente_importada(reg, "fuente-g01-csv", csv_b)
        json_ref = self.fuente_importada(reg, "fuente-g01-json", json_b, "json", JSON_HIST)
        datos = self.compromiso(csv_ref, csv_b, json_ref, HUELLA_CSV, HUELLA_JSON,
                                sellado={"solicitud_ref": SOLICITUD, "acuse_ref": json_ref, "clave_hash": "prediccion_sha256"})
        return self.registrar_compromiso(reg, datos, derivado=["hip-maq@2", "hip-per@2", csv_ref]), csv_ref, json_ref

    def fixture_c4(self, reg, orden="predicciones_antes", con_valores=True):
        """G10: fixture sintético C4 (+60) con envolventes fabricadas que registran valores alcanzados."""
        perfil = [4] * 60
        filas = filas_sinteticas({("intervencion", 6): perfil, ("referencia", 6): perfil},
                                 {("intervencion", 6): 4, ("referencia", 6): 3})
        contenido = csv_de(filas)
        exp = {"id": "exp-g10", "tipo": "experimento", "motivo": "Experimento de prueba (fixture)",
               "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                             "soporte": {"estado": "NO_APLICA"}},
               "contenido": {"ambito": "virtual", "intervencion": "Fixture C4", "hipotesis_refs": ["hip-maq@2", "hip-per@2"],
                             "criterios": {k: {"nivel": "medio"} for k in ("capacidad_discriminante", "costo", "riesgo_personas",
                                                                             "reversibilidad", "tiempo", "consecuencias_error")}}}
        elementos = []
        for nombre, mod, hip, lo, hi, vals in (("maq", "mod-maq@6", "hip-maq@2", 0, 0, [0]),
                                                ("per", "mod-per@6", "hip-per@2", 50, 89, [50, 51, 76, 77, 84, 89])):
            inc = {"forma": "intervalo", "minimo": lo, "maximo": hi,
                   "descripcion": "Envolvente fabricada para el fixture C4; no es un resultado del plan histórico."}
            if con_valores:
                inc["valores_alcanzados"] = vals
            elementos.append({"id": f"env-g10-{nombre}", "tipo": "cifra", "motivo": "Envolvente fabricada (fixture)",
                              "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": inc,
                                            "soporte": {"estado": "ASSUMED"}},
                              "contenido": {"unidad": "pedidos", "escenario": "intervencion-menos-referencia",
                                            "periodo": {"inicio": 0, "fin": 59, "unidad_tiempo": "minuto"},
                                            "variable": {"modelo_ref": mod, "variable_id": "v_delta_entregados_total"}}})
            elementos.append({"id": f"pred-g10-{nombre}", "tipo": "prediccion", "motivo": "Predicción fabricada (fixture)",
                              "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [f"env-g10-{nombre}@1"]},
                                            "incertidumbre": dict(inc), "soporte": {"estado": "ASSUMED"}},
                              "contenido": {"experimento_ref": "exp-g10@1", "hipotesis_ref": hip, "sellada": False,
                                            "cifra_ref": f"env-g10-{nombre}@1", "enunciado": "Predicción del fixture C4"}})
        fuente = self.fuente_el(reg, "fixture-c4", "Fixture sintético C4", contenido, "csv", {"tipo": "declarado"},
                                soporte="ASSUMED", forma="ficticio")
        self.proponer(reg, PERSONA, [exp])
        if orden == "predicciones_antes":
            self.proponer(reg, PERSONA, elementos)
            self.proponer(reg, PERSONA, [fuente])
        elif orden == "fuente_antes":
            self.proponer(reg, PERSONA, [fuente])
            self.proponer(reg, PERSONA, elementos)
        else:  # mismo lote: misma revisión
            self.proponer(reg, PERSONA, elementos + [fuente])
        datos = self.compromiso("fixture-c4@1", contenido, preds=["pred-g10-maq@1", "pred-g10-per@1"], experimento="exp-g10@1")
        return self.registrar_compromiso(reg, datos, derivado=["hip-maq@2", "hip-per@2", "fixture-c4@1"]), contenido


# --------------------------------------------------------------------------
# G01, procedencia histórica, G03, G10, K07, K11, K12, K19, K20
# --------------------------------------------------------------------------

class Regresiones(Base):

    def test_huellas_transcritas(self):
        """La huella del custodio se contrasta con el texto histórico, no con los bytes de E4 (3.1)."""
        texto = hx._git("show", f"{hx.HX_COMMIT}:expedientes/caf-411eee5c4607/sesiones/sesion_17_e4.py").stdout.decode()
        lineas = texto.splitlines()[3:6]
        self.assertIn("SHA-256 declarados por el custodio", lineas[0])
        self.assertIn(f"E4_resultado.json  {HUELLA_JSON}", lineas[1])
        self.assertIn(f"E4_experimento.csv {HUELLA_CSV}", lineas[2])

    def test_G01_normativo(self):
        reg = self.copia()
        cref, csv_ref, json_ref = self.g01(reg)
        c, d, r = self.adjudicar(reg, cref)
        ev = c["evaluaciones"]
        self.assertEqual(r["operaciones"], [])
        self.assertEqual(ev["E1"]["estado"], "cumple")
        self.assertIn("coincide con la huella declarada por custodio del experimento", ev["E1"]["nota"])
        self.assertEqual({e: ev[e]["uso_autorizado"] for e in ev}, {e: "empirico_autenticado" for e in ev})
        self.assertEqual(c["origenes"], [{"fuente_ref": csv_ref, "origen": "empirico"},
                                         {"fuente_ref": json_ref, "origen": "empirico"}])
        self.assertEqual(ev["E2"]["estado"], "cumple")
        self.assertEqual(d["E2"]["certificados"], [])
        self.assertEqual(ev["E3"]["estado"], "cumple")
        self.assertEqual(d["E3"]["valor"], 0)
        self.assertEqual(d["E3"]["agregados"]["referencia"],
                         {"entregados_total": 180, "pendientes_final": 83, "pendientes_maximo": 84})
        por = {p["prediccion_ref"]: p for p in d["E3"]["por_prediccion"]}
        self.assertEqual((por["pred-hip-maq@2"]["estado"], por["pred-hip-maq@2"]["en_envolvente"]), ("cumple", True))
        self.assertEqual((por["pred-hip-per@2"]["estado"], por["pred-hip-per@2"]["en_envolvente"]), ("no_cumple", False))
        # H1: sellado acreditado por la solicitud y el acuse del custodio (SPEC-005 R11, R12).
        self.assertEqual({p["sellado"] for p in por.values()}, {"sellada_conforme_spec005_r11"})
        self.assertEqual({p["sellada_en_registro"] for p in por.values()}, {False})
        self.assertIn("auxiliares y existenciales", ev["E3"]["nota"])
        # Q3: envolventes históricas sin valores alcanzados: se omite, nunca false.
        self.assertTrue(all("en_valores_alcanzados" not in p and "valores_alcanzados" not in p for p in por.values()))
        self.assertTrue(ev["E3"]["en_envolvente"])
        self.assertNotIn("en_valores_alcanzados", ev["E3"])
        self.assertIn("se desconoce si el valor está entre ellos", ev["E3"]["nota"])
        # K11-mom: predicción prospectiva; compromiso y regla retrospectivos.
        self.assertEqual(ev["E3"]["momentos"], {"momento_prediccion": "prospectivo", "momento_compromiso": "retrospectivo",
                                                "momento_regla": "retrospectivo", "diagnostico": False})
        self.assertIn("no acredita desconocimiento previo", ev["E3"]["nota"])
        self.assertIn(adjudicacion.VERSION_CODIGO, ev["E3"]["nota"])
        for e in ("E4", "E5", "E6", "E7"):
            self.assertEqual(ev[e]["estado"], "fuera_de_alcance")
        cob = ev["E3"]["cobertura_filas"]
        self.assertEqual(cob["filas_fuera_de_alcance"], 120)
        self.assertEqual(cob["recibidas_fuera_de_alcance"],
                         [{"brazo": "intervencion", "jornada": 6, "minutos": [[0, 59]]},
                          {"brazo": "referencia", "jornada": 6, "minutos": [[0, 59]]}])
        self.assertEqual(cob["recibidas_fuera_de_mascara"], [])
        for o in cob["observables"]:
            self.assertTrue(o["cobertura_completa"])
            self.assertEqual(o["usadas_para_agregados"], o["esperadas"])
            self.assertEqual(o["evaluadas_trayectoria"], [])

    def test_G01_procedencia_historica(self):
        """Metadatos originales: procedencia «declarado» da origen sintético (3.1), sin excepciones por id."""
        reg = self.copia()
        csv_b = self.bytes_hist(reg, CSV_HIST)
        cref = self.registrar_compromiso(reg, self.compromiso(CSV_HIST, csv_b, JSON_HIST, HUELLA_CSV, HUELLA_JSON),
                                         derivado=["hip-maq@2", "hip-per@2", CSV_HIST])
        c, d, _ = self.adjudicar(reg, cref)
        ev = c["evaluaciones"]
        self.assertEqual(ev["E1"]["estado"], "cumple")
        self.assertEqual({o["origen"] for o in c["origenes"]}, {"sintetico"})
        self.assertEqual(ev["E3"]["uso_autorizado"], "diagnostico_matematico")
        self.assertEqual(ev["E2"]["estado"], "cumple")
        self.assertEqual(ev["E3"]["estado"], "cumple")
        self.assertEqual(ev["E3"]["momentos"]["momento_prediccion"], "prospectivo")
        self.assertEqual({p["sellado"] for p in d["E3"]["por_prediccion"]}, {"anterior_sin_sellado_acreditado"})

    def test_G03_alterado(self):
        reg = self.copia()
        filas = filas_csv(self.bytes_hist(reg, CSV_HIST))
        for f in filas:
            if f["brazo"] == "intervencion" and f["minuto"] in ("0", "1"):
                f["entregados"], f["pendientes_fin"] = {"0": ("2", "2"), "1": ("4", "1")}[f["minuto"]]
        contenido = csv_de(filas)
        self.assertEqual(sha(contenido), SHA_G03)
        fref = self.fuente_fixture(reg, "fixture-g03", contenido)
        cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, JSON_HIST, HUELLA_CSV, HUELLA_JSON),
                                         derivado=["hip-maq@2", fref])
        c, d, _ = self.adjudicar(reg, cref)
        ev = c["evaluaciones"]
        self.assertEqual(ev["E1"]["estado"], "no_cumple")
        self.assertIn("dato no autenticado", ev["E1"]["nota"])
        e1 = {x["fuente_ref"]: x for x in d["E1"]}
        self.assertEqual((e1[fref]["integridad_interna"], e1[fref]["huella_externa"]), (True, False))
        self.assertEqual(ev["E2"]["estado"], "cumple")
        self.assertEqual(ev["E3"]["estado"], "cumple")
        self.assertEqual(d["E3"]["valor"], 0)
        self.assertEqual(ev["E3"]["uso_autorizado"], "diagnostico_matematico")
        self.assertEqual({o["fuente_ref"]: o["origen"] for o in c["origenes"]}[fref], "sintetico")

    def test_G10_envolvente_sin_valor_alcanzado(self):
        reg = self.copia()
        cref, contenido = self.fixture_c4(reg)
        self.assertEqual(sha(contenido), SHA_C4)
        c, d, _ = self.adjudicar(reg, cref)
        ev = c["evaluaciones"]
        self.assertEqual(d["E3"]["valor"], 60)
        self.assertEqual(ev["E3"]["estado"], "cumple")
        self.assertIs(ev["E3"]["en_envolvente"], True)
        self.assertIs(ev["E3"]["en_valores_alcanzados"], False)
        por = {p["prediccion_ref"]: p for p in d["E3"]["por_prediccion"]}
        self.assertEqual((por["pred-g10-per@1"]["en_envolvente"], por["pred-g10-per@1"]["en_valores_alcanzados"]), (True, False))
        self.assertEqual(por["pred-g10-maq@1"]["estado"], "no_cumple")
        self.assertIn("coincidencia con la envolvente sin valor alcanzado", ev["E3"]["nota"])
        self.assertEqual({p["sellado"] for p in por.values()}, {"anterior_sin_sellado_acreditado"})
        self.assertNotIn("sellada conforme", ev["E3"]["nota"])
        self.assertIn("no es adecuación estructural", ev["E3"]["nota"])
        self.assertEqual(ev["E4"]["estado"], "fuera_de_alcance")
        self.assertEqual(ev["E3"]["uso_autorizado"], "diagnostico_matematico")
        self.assertEqual(ev["E3"]["momentos"]["momento_prediccion"], "prospectivo")
        self.assertEqual(ev["E2"]["estado"], "cumple")

    def test_K07_retrospectivo(self):
        reg = self.copia()
        cref, _ = self.fixture_c4(reg, orden="fuente_antes")
        c, d, _ = self.adjudicar(reg, cref)
        self.assertEqual(c["evaluaciones"]["E3"]["momentos"]["momento_prediccion"], "retrospectivo")
        self.assertIn("No es un acierto prospectivo", c["evaluaciones"]["E3"]["nota"])
        self.assertEqual({p["sellado"] for p in d["E3"]["por_prediccion"]}, {"comparacion_diagnostica"})
        self.assertNotIn("no acredita desconocimiento previo", c["evaluaciones"]["E3"]["nota"])

    def test_K07_misma_revision_es_retrospectivo(self):
        """Regla estricta: «anterior» es una revisión menor, no igual (R15a)."""
        reg = self.copia()
        cref, _ = self.fixture_c4(reg, orden="mismo_lote")
        c, _, _ = self.adjudicar(reg, cref)
        self.assertEqual(c["evaluaciones"]["E3"]["momentos"]["momento_prediccion"], "retrospectivo")

    def test_K12_crlf(self):
        for variante in ("empirico", "sintetico"):
            with self.subTest(variante=variante):
                reg = self.copia()
                contenido = self.bytes_hist(reg, CSV_HIST).replace(b"\n", b"\r\n")
                self.assertEqual(sha(contenido), SHA_K12)
                fref = (self.fuente_importada(reg, "fuente-k12", contenido) if variante == "empirico"
                        else self.fuente_fixture(reg, "fixture-k12", contenido))
                cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, JSON_HIST, HUELLA_CSV, HUELLA_JSON),
                                                 derivado=["hip-maq@2", fref])
                c, d, _ = self.adjudicar(reg, cref)
                ev = c["evaluaciones"]
                self.assertEqual({o["fuente_ref"]: o["origen"] for o in c["origenes"]}[fref], variante)
                self.assertEqual(ev["E1"]["estado"], "no_cumple")
                self.assertEqual({ev[e]["uso_autorizado"] for e in ev}, {"diagnostico_matematico"})
                self.assertEqual(ev["E2"]["estado"], "cumple")
                self.assertEqual(ev["E3"]["estado"], "cumple")
                self.assertEqual(d["E3"]["valor"], 0)

    def test_K19_solo_integridad_interna(self):
        for variante, uso in (("empirico", "empirico_sin_huella_externa"), ("sintetico", "diagnostico_matematico")):
            with self.subTest(variante=variante):
                reg = self.copia()
                contenido = self.bytes_hist(reg, CSV_HIST)
                fref = (self.fuente_importada(reg, "fuente-k19", contenido) if variante == "empirico"
                        else self.fuente_fixture(reg, "fixture-k19", contenido))
                cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido), derivado=["hip-maq@2", fref])
                c, d, _ = self.adjudicar(reg, cref)
                ev = c["evaluaciones"]
                self.assertEqual(ev["E1"]["estado"], "cumple")
                self.assertIn("solo integridad interna", ev["E1"]["nota"])
                self.assertEqual(ev["E1"]["uso_autorizado"], uso)
                self.assertEqual((ev["E2"]["estado"], ev["E3"]["estado"], d["E3"]["valor"]), ("cumple", "cumple", 0))

    def test_K20_integridad_interna(self):
        reg = self.copia()
        cref, csv_ref, _ = self.g01(reg)
        ruta = Path(reg.directorio) / reg.elemento(csv_ref)["contenido"]["artefacto"]["localizador"]
        filas = filas_csv(ruta.read_bytes())
        filas[60]["entregados"] = "2"
        ruta.write_bytes(csv_de(filas))  # solo en esta copia
        c, d, r = self.adjudicar(reg, cref)
        ev = c["evaluaciones"]
        self.assertEqual(r["operaciones"], ["SPEC008-OPERACION"])
        self.assertEqual(ev["E1"]["estado"], "no_cumple")
        self.assertEqual({ev[e]["estado"] for e in ("E2", "E3", "E4", "E5", "E6", "E7")}, {"no_evaluado"})
        self.assertEqual({ev[e]["uso_autorizado"] for e in ev}, {"ninguno"})
        self.assertEqual(set(d) & {"E2", "E3", "cobertura_filas", "momentos"}, set(), "ningún resultado se conserva")
        for e in ("E2", "E3"):
            self.assertEqual(set(ev[e]), {"estado", "uso_autorizado", "nota"})


# --------------------------------------------------------------------------
# T0: el compromiso en el recorrido efectivo de registro y adjudicación (Q1)
# --------------------------------------------------------------------------

class Compromiso(Base):

    def base(self):
        reg = self.copia()
        contenido = self.bytes_hist(reg, CSV_HIST)
        return reg, contenido, self.compromiso(CSV_HIST, contenido, JSON_HIST, HUELLA_CSV, HUELLA_JSON)

    def rechazado(self, reg, datos, fragmento):
        antes = reg.revision
        r = self.registrar_compromiso(reg, datos, ok=False)
        self.assertEqual(r["resultado"], "rechazado_en_entrada")
        codigos = {d["codigo"] for d in r["diagnosticos"]}
        self.assertIn("SPEC008-COMPROMISO", codigos, r["diagnosticos"])
        self.assertTrue(any(fragmento in d["mensaje"] for d in r["diagnosticos"]), r["diagnosticos"])
        self.assertEqual(reg.revision, antes)

    def test_valido_se_registra_y_queda_admitido(self):
        reg, _, datos = self.base()
        cref = self.registrar_compromiso(reg, datos)
        self.assertEqual(reg.admision(cref), "admitido")

    def test_T0_negativos(self):
        casos = []
        d = lambda: json.loads(json.dumps(self.base_datos))  # noqa: E731
        reg, _, self.base_datos = self.base()
        x = d(); del x["aplicabilidad"]; casos.append((x, "aplicabilidad"))
        x = d(); x["pregunta"]["ficha_problema_ref"] = "ficha-problema@9"; casos.append((x, "referencia inexistente"))
        x = d(); x["familia"]["rivales"][0]["hipotesis_ref"] = "mod-maq@6"; casos.append((x, "no hipotesis"))
        x = d(); del x["afirmaciones"][0]["prediccion_refs"]; casos.append((x, "prediccion_refs"))
        x = d(); x["afirmaciones"][0]["observables"][0]["fuente_ref"] = "fuente-e4-resultado@1"
        casos.append((x, "no declara el observable"))
        x = d(); x["afirmaciones"][0]["metrica"] = "pendientes_final"; casos.append((x, "no es el delta de pendientes_final"))
        x = d(); x["familia"]["rivales"] = x["familia"]["rivales"][:1]; casos.append((x, "no es una rival"))
        x = d(); x["familia"]["testigos"] = [{
            "modelo_ref": "mod-per@6", "afirmacion_ref": "af-delta",
            "observables": [{"fuente_ref": CSV_HIST, "observable_id": "entregados"}],
            "dominio": {"alcance": "finito_exhaustivo", "vectores": []}, "conclusion_diferente": "otra",
            "base": {"tipo": "contraejemplo", "ref": "plan-e2@1"}}]
        casos.append((x, "es el modelo de una rival"))
        x = d(); x["familia"]["testigos"] = [{
            "modelo_ref": "mod-maq@5", "afirmacion_ref": "af-delta",
            "observables": [{"fuente_ref": CSV_HIST, "observable_id": "pedidos_aceptados"}],
            "dominio": {"alcance": "finito_exhaustivo", "vectores": []}, "conclusion_diferente": "otra",
            "base": {"tipo": "contraejemplo", "ref": "plan-e2@1"}}]
        casos.append((x, "es el modelo de una rival"))
        x = d(); x["afirmaciones"][0]["observables"][0]["mascara"][0]["hasta"] = 29; casos.append((x, "jornada completa"))
        x = d(); x["contexto_comun"]["entradas"]["perfiles"][0]["valores"][0] = 9; casos.append((x, "perfiles de la jornada 6 difieren"))
        x = d(); x["roles_datos"] = x["roles_datos"][:1]; casos.append((x, "falta el rol de datos"))
        x = d(); x["sobrante"] = 1; casos.append((x, "forma"))
        for datos, fragmento in casos:
            with self.subTest(fragmento=fragmento):
                self.rechazado(reg, datos, fragmento)

    def test_testigo_que_amplia_el_alcance(self):
        reg, _, datos = self.base()
        datos["familia"]["testigos"] = [{
            "modelo_ref": "mod-maq@5", "afirmacion_ref": "af-delta",
            "observables": [{"fuente_ref": CSV_HIST, "observable_id": "pedidos_aceptados"}],
            "dominio": {"alcance": "finito_exhaustivo", "vectores": []}, "conclusion_diferente": "otra",
            "base": {"tipo": "contraejemplo", "ref": "plan-e2@1"}}]
        datos["familia"]["rivales"] = [{"hipotesis_ref": "hip-maq@2", "modelo_refs": ["mod-maq@6"]},
                                       {"hipotesis_ref": "hip-per@2", "modelo_refs": ["mod-per@6"]}]
        # mod-maq@5 comparte id con un modelo rival: también se rechaza por esa regla.
        self.rechazado(reg, datos, "amplía el alcance")

    def test_artefacto_ausente_o_ilegible(self):
        reg, _, _ = self.base()
        dec = {"id": "dec-sin-artefacto", "tipo": "decision", "motivo": "Compromiso sin artefacto en el almacén",
               "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": ["hip-maq@2"]},
                             "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
               "contenido": {"clase": "compromiso", "enunciado": "x", "justificacion": "x",
                             "artefacto": {"localizador": "artefactos/" + "d" * 64, "sha256": "d" * 64, "formato": "json"}}}
        r = self.proponer(reg, PERSONA, [dec], ok=False)
        self.assertIn("SPEC008-COMPROMISO", {d["codigo"] for d in r["diagnosticos"]})
        s = Almacen(reg.directorio).guardar(b"{no es json")
        dec["contenido"]["artefacto"] = {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}
        r = self.proponer(reg, PERSONA, [dec], ok=False)
        self.assertIn("SPEC008-COMPROMISO", {d["codigo"] for d in r["diagnosticos"]})

    def test_adjudicar_revalida_aunque_el_contrato_no_este_instalado(self):
        """Un compromiso inválido que entró sin el contrato no se adjudica: adjudicar() vuelve a validarlo."""
        reg, _, datos = self.base()
        reg.contratos_extra.remove(adjudicacion.contrato_spec008)
        datos["pregunta"]["ficha_problema_ref"] = "ficha-problema@9"
        cref = self.registrar_compromiso(reg, datos)
        antes = reg.revision
        with self.assertRaises(ErrorDeAdjudicacion) as e:
            adjudicacion.adjudicar(reg, cref, "af-delta")
        self.assertEqual({d["codigo"] for d in e.exception.diagnosticos}, {"SPEC008-COMPROMISO"})
        self.assertEqual(reg.revision, antes)
        # Con el contrato instalado, tampoco entra una adjudicación hecha a mano sobre ese compromiso.
        adjudicacion.instalar(reg)
        evals = {f"E{i}": {"estado": "fuera_de_alcance", "uso_autorizado": "diagnostico_matematico"} for i in range(1, 8)}
        el = {"id": "adj-manual", "tipo": "adjudicacion", "motivo": "Adjudicación a mano",
              "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                            "soporte": {"estado": "NO_APLICA"}},
              "contenido": {"compromiso_ref": cref, "afirmacion_id": "af-delta", "evaluaciones": evals,
                            "origenes": [{"fuente_ref": CSV_HIST, "origen": "sintetico"}]}}
        r = self.proponer(reg, dict(MOTOR_ADJUDICACION), [el], ok=False)
        self.assertIn("SPEC008-COMPROMISO", {d["codigo"] for d in r["diagnosticos"]})

    def test_Q5_atribucion_se_registra(self):
        """Q5 tras el PR 6: la atribución ya se adjudica. Vía E3 sola con las predicciones históricas: Δ observado
        dentro de la envolvente de MAQ y fuera de la de PER, condición informativa de la vía E3 cumplida y
        justificada por una decisión vigente. E6 cumple a favor de MAQ, solo predictiva y con alcance de
        preferencia condicionada; E4 y E5 quedan fuera de alcance (sin vectores, sin vía E4). La adecuación sin
        plan sigue con E4 no_evaluado (el detalle lo prueba tests/test_diagnostico.py)."""
        reg, _, datos = self.base()
        # [S5] La justificación es una decisión de clase justificacion_matematica cuyo alcance autoriza el predicado.
        jref = self.registrar_justificacion(reg, "dec-just-q5", alcance_justificacion(
            "E3", "pendientes_final", premisas=[premisa("conservación")]))
        obs = datos["afirmaciones"][0]["observables"]
        datos["afirmaciones"] += [
            {"id": "af-adecuacion", "tipo": "adecuacion", "observables": obs, "parametros": "compartidos",
             "experimento_ref": "exp-01@3", "dominio": {"alcance": "finito_exhaustivo", "vectores": [{"modelo_ref": "mod-maq@6", "valores": {"Capacidad maquina": 3, "Holgura personal": 1}},
                                            {"modelo_ref": "mod-per@6", "valores": {"Capacidad personal": 3, "Holgura maquina": 1}}]}},
            {"id": "af-atribucion", "tipo": "atribucion", "observables": obs, "parametros": "compartidos",
             "experimento_ref": "exp-01@3", "prediccion_refs": list(PRED), "metrica": "entregados_total",
             "dominio": {"alcance": "finito_exhaustivo", "vectores": []},
             "condiciones_informativas": [{"via": "E3", "predicado": {"brazo": "referencia", "jornada": 6,
                                                                       "agregado": "pendientes_final", "operador": ">",
                                                                       "valor": 0, "unidad": "pedidos"},
                                           "justificacion": {"ref": jref, "premisas": [premisa("conservación")]}}]}]
        cref = self.registrar_compromiso(reg, datos)
        c, d, _ = self.adjudicar(reg, cref, "af-atribucion")
        ev = c["evaluaciones"]
        self.assertEqual((d["tipo"], ev["E6"]["estado"], ev["E6"]["favorece"], ev["E6"]["alcance"]),
                         ("atribucion", "cumple", "hip-maq@2", "preferencia_condicionada"))
        self.assertEqual(ev["E6"]["condicionada_a"]["naturaleza"], "solo_predictiva")
        self.assertEqual(ev["E6"]["condicionada_a"]["condiciones"][0]["valor_observado"], 83)
        self.assertEqual((ev["E4"]["estado"], ev["E5"]["estado"]), ("fuera_de_alcance", "fuera_de_alcance"))
        self.assertFalse(set(c) & set(adjudicacion.INDICADORES))
        c, d, _ = self.adjudicar(reg, cref, "af-adecuacion")
        self.assertEqual((d["tipo"], c["evaluaciones"]["E4"]["estado"]), ("adecuacion", "no_evaluado"))
        self.assertEqual(c["evaluaciones"]["E5"]["estado"], "fuera_de_capacidad")  # sin testigos (R10.1)
        _, d, _ = self.adjudicar(reg, cref, "af-delta")
        self.assertEqual(d["tipo"], "prediccion_escalar")


# --------------------------------------------------------------------------
# R16, R03, cobertura (K03, K04, K13), faltas, A08/A09 y equivalencia de E2
# --------------------------------------------------------------------------

class Propiedades(Base):

    def test_R16_orden_de_rivales_y_de_predicciones(self):
        reg = self.copia()
        contenido = self.bytes_hist(reg, CSV_HIST)
        a = self.registrar_compromiso(reg, self.compromiso(CSV_HIST, contenido, JSON_HIST, HUELLA_CSV), eid="dec-a")
        b = self.registrar_compromiso(reg, self.compromiso(CSV_HIST, contenido, JSON_HIST, HUELLA_CSV,
                                                           preds=list(reversed(PRED)), rivales=list(reversed(RIVALES))),
                                      eid="dec-b")
        ca, da, _ = self.adjudicar(reg, a)
        cb, db, _ = self.adjudicar(reg, b)
        quitar = lambda ev: {e: {k: v for k, v in x.items() if k != "nota"} for e, x in ev.items()}  # noqa: E731
        self.assertEqual(quitar(ca["evaluaciones"]), quitar(cb["evaluaciones"]))
        clave = lambda d: sorted(d["E3"]["por_prediccion"], key=lambda p: p["prediccion_ref"])  # noqa: E731
        self.assertEqual(clave(da), clave(db))

    def test_R16_orden_y_etiquetas_de_brazos_en_la_fuente(self):
        reg = self.copia()
        original = self.bytes_hist(reg, CSV_HIST)
        filas = filas_csv(original)
        invertido = csv_de(filas, orden=lambda fs: [f for f in fs if f["brazo"] == "intervencion"]
                           + [f for f in fs if f["brazo"] == "referencia"])
        etiquetas = {"referencia": "b", "intervencion": "a"}
        renombrado = csv_de([dict(f, brazo=etiquetas[f["brazo"]]) for f in filas])
        resultados = []
        for eid, contenido, brazos in (("fixture-r16-0", original, None), ("fixture-r16-1", invertido, None),
                                       ("fixture-r16-2", renombrado, {"referencia": "b", "intervencion": "a"})):
            fref = self.fuente_fixture(reg, eid, contenido)
            cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, brazos=brazos), eid=f"dec-{eid}",
                                             derivado=["hip-maq@2", fref])
            c, d, _ = self.adjudicar(reg, cref)
            resultados.append(({e: (v["estado"], v["uso_autorizado"]) for e, v in c["evaluaciones"].items()},
                               d["E2"], d["E3"]["agregados"], d["E3"]["valor"], d["cobertura_filas"]["recibidas_fuera_de_alcance"]))
        self.assertEqual(resultados[0], resultados[1])
        self.assertEqual(resultados[0], resultados[2])

    def test_R03_sin_nombres_del_caso(self):
        fuente = (RAIZ / "buffalo_lab" / "adjudicacion.py").read_text(encoding="utf-8")
        for patron in (r"\bMAQ\b", r"\bPER\b", r"\bAMB\b", r"hip-", r"mod-", r"caf-", r"fuente-e\d",
                       r"pedidos_aceptados", r"\bpendientes_fin\b", r"import mundo", r"from \.mundo", r"oraculo"):
            self.assertIsNone(re.search(patron, fuente), patron)

    # ---------------- cobertura ----------------

    CTX = {"columnas": dict(COLUMNAS), "brazos": {"referencia": "referencia", "intervencion": "intervencion"},
           "reloj": {"horizonte": 60}}

    def filas_e4(self, contenido):
        filas, mal = adjudicacion.leer_filas(contenido, self.CTX)
        self.assertEqual(mal, [])
        return filas

    def test_K13_cobertura_mascara_parcial(self):
        filas = self.filas_e4(hx_bytes(self.original, HUELLA_CSV))
        obs = [{"fuente_ref": "f@1", "observable_id": "entregados",
                "mascara": [{"brazo": "intervencion", "jornada": 6, "desde": 0, "hasta": 29}]}]
        cob = adjudicacion.cobertura(filas, obs, self.CTX, "trayectoria")
        o = cob["observables"][0]
        self.assertTrue(o["cobertura_completa"])
        self.assertEqual(o["evaluadas_trayectoria"], [{"brazo": "intervencion", "jornada": 6, "minutos": [[0, 29]]}])
        self.assertEqual(cob["recibidas_fuera_de_alcance"],
                         [{"brazo": "intervencion", "jornada": 6, "minutos": [[30, 59]]},
                          {"brazo": "referencia", "jornada": 6, "minutos": [[0, 59]]}])
        self.assertEqual(cob["filas_fuera_de_alcance"], 90)

    def test_K03_cobertura_observable_no_recibido(self):
        filas = filas_csv(hx_bytes(self.original, HUELLA_CSV))
        for f in filas:
            f["pendientes_fin"] = ""
        filas = self.filas_e4(csv_de(filas))
        mascara = [{"brazo": b, "jornada": 6, "desde": 0, "hasta": 59} for b in ("referencia", "intervencion")]
        obs = [{"fuente_ref": "f@1", "observable_id": o, "mascara": mascara} for o in ("entregados", "pendientes_fin")]
        cob = adjudicacion.cobertura(filas, obs, self.CTX, "trayectoria")
        pend = cob["observables"][1]
        self.assertTrue(pend["no_recibido"])
        self.assertEqual((pend["recibidas"], pend["evaluadas_trayectoria"]), ([], []))
        self.assertFalse(cob["observables"][0]["no_recibido"])

    def test_K04_filas_fuera_de_la_mascara(self):
        reg = self.copia()
        original = self.bytes_hist(reg, CSV_HIST)
        filas = filas_csv(original)
        extra = csv_de(filas + [dict(f, jornada="5") for f in filas])
        resultados = []
        for eid, contenido in (("fixture-k04-a", original), ("fixture-k04-b", extra)):
            fref = self.fuente_fixture(reg, eid, contenido)
            cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido), eid=f"dec-{eid}", derivado=["hip-maq@2", fref])
            c, d, _ = self.adjudicar(reg, cref)
            resultados.append((c, d))
        (ca, da), (cb, db) = resultados
        self.assertEqual({e: v["estado"] for e, v in ca["evaluaciones"].items()},
                         {e: v["estado"] for e, v in cb["evaluaciones"].items()})
        self.assertEqual(da["E3"]["valor"], db["E3"]["valor"])
        self.assertEqual(db["cobertura_filas"]["recibidas_fuera_de_mascara"],
                         [{"brazo": "intervencion", "jornada": 5, "minutos": [[0, 59]]},
                          {"brazo": "referencia", "jornada": 5, "minutos": [[0, 59]]}])
        self.assertEqual(db["cobertura_filas"]["filas_fuera_de_alcance"], 240)
        self.assertEqual(da["cobertura_filas"]["recibidas_fuera_de_mascara"], [])

    # ---------------- tres clases de falta (3.2) ----------------

    def test_faltas_ausencia(self):
        reg = self.copia()
        filas = filas_csv(self.bytes_hist(reg, CSV_HIST))
        for f in filas:
            if f["brazo"] == "referencia":
                f["pendientes_fin"] = ""
        contenido = csv_de(filas)
        fref = self.fuente_fixture(reg, "fixture-ausencia", contenido)
        cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido), derivado=["hip-maq@2", fref])
        c, d, r = self.adjudicar(reg, cref)
        ev = c["evaluaciones"]
        self.assertEqual(r["operaciones"], [])
        self.assertEqual(ev["E2"]["estado"], "parcial")
        # [S1, R06a] Cada agregado exige solo sus celdas: entregados_total no necesita los pendientes ausentes y E3
        # compara la predicción (antes de 0.2.3 quedaba no_evaluado). Los agregados de pendientes de la referencia
        # quedan sin valor.
        self.assertEqual(ev["E3"]["estado"], "cumple", ev["E3"]["nota"])
        self.assertEqual(set(d["agregados"]["referencia:6"]), {"entregados_total"})
        pend = [o for o in ev["E3"]["cobertura_filas"]["observables"] if o["observable_id"] == "pendientes_fin"][0]
        self.assertFalse(pend["cobertura_completa"])

    def test_faltas_dato_mal_formado(self):
        reg = self.copia()
        for i, (campo, valor) in enumerate((("entregados", "x"), ("minuto", "60"), ("brazo", "otro"), ("entregados", "3.5"))):
            with self.subTest(campo=campo, valor=valor):
                filas = filas_csv(self.bytes_hist(reg, CSV_HIST))
                filas[10][campo] = valor
                contenido = csv_de(filas)
                fref = self.fuente_fixture(reg, f"fixture-mal-{i}", contenido)
                perfiles = perfiles_de(self.bytes_hist(reg, CSV_HIST))
                cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, perfiles=perfiles), eid=f"dec-mal-{i}",
                                                 derivado=["hip-maq@2", fref])
                c, d, r = self.adjudicar(reg, cref)
                ev = c["evaluaciones"]
                self.assertEqual(r["operaciones"], ["SPEC008-OPERACION"])
                self.assertEqual((ev["E1"]["estado"], ev["E2"]["estado"], ev["E3"]["estado"]),
                                 ("cumple", "no_evaluado", "no_evaluado"))
                self.assertIn("no evidencia científica negativa", ev["E2"]["nota"])
        filas = filas_csv(self.bytes_hist(reg, CSV_HIST))
        contenido = csv_de(filas + [filas[3]])
        _, mal = adjudicacion.leer_filas(contenido, self.CTX)
        self.assertTrue(any("fila repetida" in m for m in mal))

    def test_faltas_violacion_fisica_con_certificado(self):
        reg = self.copia()
        filas = filas_csv(self.bytes_hist(reg, CSV_HIST))
        filas[5]["pendientes_fin"] = str(int(filas[5]["pendientes_fin"]) + 1)
        contenido = csv_de(filas)
        fref = self.fuente_fixture(reg, "fixture-viol", contenido)
        cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido), derivado=["hip-maq@2", fref])
        c, d, r = self.adjudicar(reg, cref)
        self.assertEqual(r["operaciones"], [])
        self.assertEqual(c["evaluaciones"]["E2"]["estado"], "no_cumple")
        self.assertEqual(d["E2"]["certificados"][0], {"regla": "conservacion", "brazo": "referencia", "jornada": 6, "minuto": 5})
        self.assertIn(c["evaluaciones"]["E3"]["estado"], ("cumple", "no_cumple"), "E3 se sigue calculando")

    def test_precedencia_no_cumple_antes_que_parcial(self):
        perfiles = {("referencia", 6): [2, 2, 2], ("intervencion", 6): [2, 2, 2]}
        filas = {("referencia", 6, 0): {"entradas": 2, "entregados": 1, "pendientes": 0},  # balance roto
                 ("referencia", 6, 1): {"entradas": 2, "entregados": None, "pendientes": None}}
        e2 = adjudicacion.evaluar_e2(filas, perfiles, {}, 3, False)
        self.assertEqual((e2["estado"], e2["cobertura_completa"]), ("no_cumple", False))
        self.assertEqual(adjudicacion.resolver_estado(evaluado=True, fallo=True, completa=False), "no_cumple")
        self.assertEqual(adjudicacion.resolver_estado(evaluado=True, fallo=False, completa=False), "parcial")
        self.assertEqual(adjudicacion.resolver_estado(evaluado=False, fallo=False, completa=False), "no_evaluado")
        self.assertEqual(adjudicacion.resolver_estado(evaluado=True, fallo=True, completa=True, capacidad=False),
                         "fuera_de_capacidad")

    # ---------------- A08: contexto común, estado inicial, perfil declarado ----------------

    def test_A08_contexto_comun(self):
        base = {("referencia", 6): [2, 1, 0], ("intervencion", 6): [2, 1, 0]}

        def filas_de(perfiles, cap=1, q0=None):
            filas = {}
            for (rol, j), a in perfiles.items():
                for t, (d, q) in enumerate(trayectoria(a, cap, (q0 or {}).get((rol, j), 0))):
                    filas[(rol, j, t)] = {"entradas": a[t], "entregados": d, "pendientes": q}
            return filas

        distintas = {("referencia", 6): [2, 1, 0], ("intervencion", 6): [3, 0, 0]}
        e2 = adjudicacion.evaluar_e2(filas_de(distintas), distintas, {}, 3, True)
        self.assertEqual(e2["estado"], "no_cumple")
        self.assertEqual({c["regla"] for c in e2["certificados"]}, {"entradas_distintas_entre_brazos"})
        self.assertEqual(adjudicacion.evaluar_e2(filas_de(distintas), distintas, {}, 3, False)["estado"], "cumple")
        incorrecto = {("referencia", 6): [1, 1, 0], ("intervencion", 6): [2, 1, 0]}
        e2 = adjudicacion.evaluar_e2(filas_de(base), incorrecto, {}, 3, False)
        self.assertEqual(e2["certificados"][0]["regla"], "entrada_distinta_del_contexto")
        q1 = filas_de(base, q0={("referencia", 6): 1})
        self.assertEqual(adjudicacion.evaluar_e2(q1, base, {}, 3, True)["certificados"][0]["regla"], "estado_inicial")
        self.assertEqual(adjudicacion.evaluar_e2(q1, base, {("referencia", 6): 1}, 3, True)["estado"], "cumple")
        sin_contexto = adjudicacion.evaluar_e2(filas_de(base), {("referencia", 6): [2, 1, 0]}, {}, 3, False)
        self.assertEqual((sin_contexto["estado"], sin_contexto["grupos_sin_contexto"]), ("parcial", [["intervencion", 6]]))
        neg = filas_de(base)
        neg[("intervencion", 6, 1)] = {"entradas": 1, "entregados": 3, "pendientes": -1}
        reglas = {c["regla"] for c in adjudicacion.evaluar_e2(neg, base, {}, 3, False)["certificados"]}
        self.assertTrue({"negatividad", "entregas_mayores_que_lo_disponible"} <= reglas)
        recibo = {"referencia": {"entregados_total": 3, "pendientes_final": 0, "pendientes_maximo": 1},
                  "intervencion": {"entregados_total": 3, "pendientes_final": 0, "pendientes_maximo": 1}}
        self.assertEqual(adjudicacion.evaluar_e2(filas_de(base), base, {}, 3, True, recibo, 6)["estado"], "cumple")
        recibo["referencia"]["entregados_total"] = 4
        e2 = adjudicacion.evaluar_e2(filas_de(base), base, {}, 3, True, recibo, 6)
        self.assertEqual(e2["certificados"][0]["regla"], "recibo_distinto_del_csv")

    # ---------------- A09: origen derivado ----------------

    def test_A09_origen(self):
        reg = self.copia()
        contenido = self.bytes_hist(reg, CSV_HIST)
        vista = lambda: reg.vista()  # noqa: E731
        casos = {}
        el = self.fuente_el(reg, "a09-canal", "Fuente importada por una persona", contenido, "csv",
                            {"tipo": "importado", "fuente_ref": CSV_HIST})
        self.proponer(reg, PERSONA, [el]); casos["a09-canal@1"] = "sintetico"
        el = self.fuente_el(reg, "a09-soporte", "E4_experimento.csv", contenido, "csv",
                            {"tipo": "importado", "fuente_ref": CSV_HIST}, soporte="ASSUMED")
        self.proponer(reg, mundo.IMPORTADOR, [el]); casos["a09-soporte@1"] = "sintetico"
        ficticia = self.fuente_fixture(reg, "a09-base-ficticia", b"x,y\n1,2\n")
        el = self.fuente_el(reg, "a09-ficticio-heredado", "E4_experimento.csv", contenido, "csv",
                            {"tipo": "importado", "fuente_ref": ficticia})
        self.proponer(reg, mundo.IMPORTADOR, [el]); casos["a09-ficticio-heredado@1"] = "sintetico"
        corrida = next(k for k in reg.vista().por_clave if k.startswith("corr-"))
        el = self.fuente_el(reg, "a09-simulado-heredado", "Serie derivada de una corrida", contenido, "csv",
                            {"tipo": "derivado", "derivado_de": [corrida]})
        self.proponer(reg, PERSONA, [el]); casos["a09-simulado-heredado@1"] = "simulado"
        casos[self.fuente_importada(reg, "a09-empirico", contenido)] = "empirico"
        casos[CSV_HIST] = "sintetico"  # procedencia histórica «declarado»
        v = vista()
        for ref, esperado in casos.items():
            with self.subTest(ref=ref):
                self.assertEqual(adjudicacion.origen_de(v, v.por_clave[ref]), esperado)
        tabla = [("empirico", True, True, "empirico_autenticado"), ("empirico", True, None, "empirico_sin_huella_externa"),
                 ("empirico", True, False, "diagnostico_matematico"), ("sintetico", True, True, "diagnostico_matematico"),
                 ("simulado", True, None, "diagnostico_matematico"), ("sintetico", True, False, "diagnostico_matematico"),
                 ("empirico", False, True, "ninguno")]
        for origen, interna, externa, uso in tabla:
            self.assertEqual(adjudicacion.uso_autorizado(origen, interna, externa), uso)
        self.assertEqual(adjudicacion.uso_global(["empirico_autenticado", "empirico_sin_huella_externa"]),
                         "empirico_sin_huella_externa")

    # ---------------- Q7: control de equivalencia con mundo ----------------

    def test_Q7_equivalencia_con_mundo_en_E4(self):
        contenido = hx_bytes(self.original, HUELLA_CSV)
        filas = self.filas_e4(contenido)
        for nombre, datos in (("original", filas), ("incoherente", dict(filas))):
            if nombre == "incoherente":
                datos[("referencia", 6, 7)] = dict(datos[("referencia", 6, 7)], pendientes=datos[("referencia", 6, 7)]["pendientes"] + 1)
            perfiles = {(rol, 6): [datos[(rol, 6, t)]["entradas"] for t in range(60)] for rol in ("referencia", "intervencion")}
            e2 = adjudicacion.evaluar_e2(datos, perfiles, {}, 60, True)
            coherente_mundo = True
            for rol in ("referencia", "intervencion"):
                try:
                    mundo.comprobar_coherencia(*[[datos[(rol, 6, t)][k] for t in range(60)]
                                                 for k in ("entradas", "entregados", "pendientes")], rol)
                except mundo.ErrorDeEntrega:
                    coherente_mundo = False
            with self.subTest(caso=nombre):
                self.assertEqual(e2["estado"] == "cumple", coherente_mundo)
                self.assertEqual(coherente_mundo, nombre == "original")

    def test_rangos_y_momento(self):
        self.assertEqual(adjudicacion.rangos({("a", 1, 0), ("a", 1, 1), ("a", 1, 3), ("b", 2, 5)}),
                         [{"brazo": "a", "jornada": 1, "minutos": [[0, 1], [3, 3]]},
                          {"brazo": "b", "jornada": 2, "minutos": [[5, 5]]}])
        self.assertEqual(adjudicacion.momento(4, 5), "prospectivo")
        self.assertEqual(adjudicacion.momento(5, 5), "retrospectivo")
        self.assertEqual(adjudicacion.comparar_prediccion(0, [0, 0], None), {"estado": "cumple", "en_envolvente": True, "valor": 0})
        self.assertEqual(adjudicacion.comparar_prediccion(89, [50, 89], [50, 89])["en_valores_alcanzados"], True)


class Correcciones(Base):
    """Incremento tras el dictamen sobre 7931af2: H1 (correspondencia de E3 y sellado), H2 (E2 por
    prerrequisitos), H3 (invariantes del registro) y K04 con contexto fijo."""

    # ---------------- H1 ----------------

    def test_H1_prediccion_de_60_minutos_frente_a_observacion_de_30(self):
        reg = self.copia()
        filas = [f for f in filas_csv(self.bytes_hist(reg, CSV_HIST)) if int(f["minuto"]) < 30]
        contenido = csv_de(filas)
        corto, _ = adjudicacion.leer_filas(contenido, {"columnas": dict(COLUMNAS), "reloj": {"horizonte": 30},
                                                       "brazos": {"referencia": "referencia", "intervencion": "intervencion"}})
        ags = adjudicacion.agregados(corto, 30)
        delta = ags[("intervencion", 6)]["entregados_total"] - ags[("referencia", 6)]["entregados_total"]
        self.assertEqual(delta, 0, "mismo delta que G01: solo el periodo distingue")
        fref = self.fuente_fixture(reg, "fixture-30min", contenido)
        r = self.registrar_compromiso(reg, self.compromiso(fref, contenido, horizonte=30), ok=False,
                                      derivado=["hip-maq@2", fref])
        self.assertEqual(r["resultado"], "rechazado_en_entrada")
        self.assertTrue(any(d["codigo"] == "SPEC008-COMPROMISO" and "no son la misma magnitud" in d["mensaje"]
                            for d in r["diagnosticos"]), r["diagnosticos"])

    def test_H1_experimento_y_unidad(self):
        reg = self.copia()
        contenido = self.bytes_hist(reg, CSV_HIST)
        r = self.registrar_compromiso(reg, self.compromiso(CSV_HIST, contenido, experimento="exp-01@2"), ok=False)
        self.assertTrue(any("es del experimento exp-01@3" in d["mensaje"] for d in r["diagnosticos"]), r["diagnosticos"])
        el = self.fuente_el(reg, "fixture-sin-unidad", "Fixture sin unidades", contenido, "csv", {"tipo": "declarado"},
                            soporte="ASSUMED", forma="ficticio")
        el["contenido"]["observables"] = [{"id": o["id"], "nombre": o["nombre"]} for o in OBSERVABLES_E4]
        self.proponer(reg, PERSONA, [el])
        r = self.registrar_compromiso(reg, self.compromiso("fixture-sin-unidad@1", contenido), ok=False,
                                      derivado=["hip-maq@2", "fixture-sin-unidad@1"])
        self.assertTrue(any("no declara la unidad" in d["mensaje"] for d in r["diagnosticos"]), r["diagnosticos"])

    def test_H1_sellado_no_acreditado(self):
        """Un acuse que no devuelve el hash de la solicitud no acredita el sellado; la comparación se conserva."""
        reg = self.copia()
        csv_b, json_b = self.bytes_hist(reg, CSV_HIST), self.bytes_hist(reg, JSON_HIST)
        csv_ref = self.fuente_importada(reg, "fuente-h1-csv", csv_b)
        json_ref = self.fuente_importada(reg, "fuente-h1-json", json_b, "json", JSON_HIST)
        for i, (sol, clave, motivo) in enumerate(((SOLICITUD, "jornada", "no devuelve el hash"),
                                                  (csv_ref, "prediccion_sha256", "no devuelve el hash"))):
            with self.subTest(motivo=motivo, solicitud=sol):
                datos = self.compromiso(csv_ref, csv_b, json_ref, HUELLA_CSV, HUELLA_JSON,
                                        sellado={"solicitud_ref": sol, "acuse_ref": json_ref, "clave_hash": clave})
                cref = self.registrar_compromiso(reg, datos, eid=f"dec-h1-{i}", derivado=["hip-maq@2", csv_ref])
                c, d, _ = self.adjudicar(reg, cref)
                self.assertEqual({p["sellado"] for p in d["E3"]["por_prediccion"]}, {"anterior_sin_sellado_acreditado"})
                self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple")

    def test_H1b_correspondencia_de_la_solicitud_y_del_acuse(self):
        reg = self.copia()
        csv_b, json_b = self.bytes_hist(reg, CSV_HIST), self.bytes_hist(reg, JSON_HIST)
        sol_b = self.bytes_hist(reg, SOLICITUD)
        # Solicitudes y acuses de prueba, registrados antes de la fuente contrastada.
        sin_preds = self.fuente_el(reg, "h1b-solicitud-sin-preds", "Solicitud sin derivar de las predicciones", sol_b, "json",
                                   {"tipo": "derivado", "derivado_de": ["exp-01@3"]}, soporte="NO_APLICA", observables=False)
        otra = json.loads(sol_b)
        otra["metrica"] = "pendientes_final"
        otra_b = json.dumps(otra, sort_keys=True, separators=(",", ":")).encode()
        otra_metrica = self.fuente_el(reg, "h1b-solicitud-otra-metrica", "Solicitud con otra métrica", otra_b, "json",
                                      {"tipo": "derivado", "derivado_de": ["exp-01@3"] + PRED}, soporte="NO_APLICA",
                                      observables=False)
        self.proponer(reg, PERSONA, [sin_preds, otra_metrica])
        acuse_otra = json.loads(json_b)
        acuse_otra["prediccion_sha256"] = sha(otra_b)
        acuse_otra_ref = self.fuente_importada(reg, "fuente-h1b-acuse-otra", json.dumps(acuse_otra).encode(), "json", JSON_HIST)
        acuse_persona = self.fuente_fixture(reg, "fixture-h1b-acuse-persona", json_b, "json")
        csv_ref = self.fuente_importada(reg, "fuente-h1b-csv", csv_b)
        json_ref = self.fuente_importada(reg, "fuente-h1b-json", json_b, "json", JSON_HIST)
        casos = [("h1b-solicitud-sin-preds@1", json_ref, "no deriva de esta predicción"),
                 ("h1b-solicitud-otra-metrica@1", acuse_otra_ref, "la solicitud no declara el mismo"),
                 (SOLICITUD, acuse_persona, "no llegó por el canal del custodio"),
                 (SOLICITUD, json_ref, None)]
        for i, (sol, acuse, motivo) in enumerate(casos):
            with self.subTest(motivo=motivo):
                datos = self.compromiso(csv_ref, csv_b, json_ref, HUELLA_CSV, HUELLA_JSON,
                                        extra_fuentes=[acuse] if acuse != json_ref else (),
                                        sellado={"solicitud_ref": sol, "acuse_ref": acuse, "clave_hash": "prediccion_sha256"})
                cref = self.registrar_compromiso(reg, datos, eid=f"dec-h1b-{i}", derivado=["hip-maq@2", csv_ref])
                c, d, _ = self.adjudicar(reg, cref)
                clases = {p["sellado"] for p in d["E3"]["por_prediccion"]}
                if motivo is None:
                    self.assertEqual(clases, {"sellada_conforme_spec005_r11"})
                else:
                    self.assertEqual(clases, {"anterior_sin_sellado_acreditado"})
                    self.assertTrue(all(motivo in p["sellado_motivo"] for p in d["E3"]["por_prediccion"]),
                                    d["E3"]["por_prediccion"])
                self.assertEqual(c["evaluaciones"]["E3"]["estado"], "cumple", "la comparación matemática se conserva")

    # ---------------- H2 ----------------

    def test_H2_E2_por_prerrequisitos(self):
        perfiles = {("referencia", 6): [2, 2, 2], ("intervencion", 6): [2, 2, 2]}
        base = {("referencia", 6, 0): {"entradas": 2, "entregados": 1, "pendientes": 1},
                ("referencia", 6, 1): {"entradas": 2, "entregados": 2, "pendientes": 1},
                ("referencia", 6, 2): {"entradas": 2, "entregados": 2, "pendientes": 1}}
        for rol in ("intervencion",):
            for t in range(3):
                base[(rol, 6, t)] = dict(base[("referencia", 6, t)])
        self.assertEqual(adjudicacion.evaluar_e2(base, perfiles, {}, 3, True)["estado"], "cumple")
        # Fila parcialmente recibida con pendientes negativos: violación demostrada.
        parcial_neg = dict(base)
        parcial_neg[("referencia", 6, 1)] = {"entradas": 2, "entregados": None, "pendientes": -1}
        e2 = adjudicacion.evaluar_e2(parcial_neg, perfiles, {}, 3, True)
        self.assertEqual((e2["estado"], e2["cobertura_completa"]), ("no_cumple", False))
        self.assertEqual(e2["certificados"][0], {"regla": "negatividad", "brazo": "referencia", "jornada": 6, "minuto": 1,
                                                 "observable": "pendientes"})
        # Grupo sin contexto con violación demostrable (balance desde el segundo minuto).
        extra = dict(base)
        extra.update({("referencia", 5, 0): {"entradas": 3, "entregados": 1, "pendientes": 2},
                      ("referencia", 5, 1): {"entradas": 3, "entregados": 1, "pendientes": 9},
                      ("referencia", 5, 2): {"entradas": 3, "entregados": 1, "pendientes": 11}})
        e2 = adjudicacion.evaluar_e2(extra, perfiles, {}, 3, True)
        self.assertEqual(e2["estado"], "no_cumple")
        self.assertEqual({(c["regla"], c["jornada"], c["minuto"]) for c in e2["certificados"]}, {("conservacion", 5, 1)})
        self.assertEqual(e2["grupos_sin_contexto"], [["referencia", 5]])
        # Grupo sin contexto sin violación demostrada: sin certificado, pero E2 no declara completa la fuente (D4).
        extra[("referencia", 5, 1)] = {"entradas": 3, "entregados": 1, "pendientes": 4}
        extra[("referencia", 5, 2)] = {"entradas": 3, "entregados": 1, "pendientes": 6}
        e2 = adjudicacion.evaluar_e2(extra, perfiles, {}, 3, True)
        self.assertEqual((e2["estado"], e2["certificados"], e2["cobertura_completa"]), ("parcial", [], False))
        # Sin contexto, el minuto 0 no se juzga contra un estado inicial que nadie declaró.
        extra[("referencia", 5, 0)] = {"entradas": 3, "entregados": 0, "pendientes": 7}
        extra[("referencia", 5, 1)] = {"entradas": 3, "entregados": 1, "pendientes": 9}
        extra[("referencia", 5, 2)] = {"entradas": 3, "entregados": 1, "pendientes": 11}
        self.assertEqual(adjudicacion.evaluar_e2(extra, perfiles, {}, 3, True)["certificados"], [])
        # Cobertura incompleta con un certificado válido: no_cumple, no parcial.
        incompleta = {k: v for k, v in base.items() if k != ("intervencion", 6, 2)}
        incompleta[("referencia", 6, 2)] = {"entradas": 2, "entregados": 2, "pendientes": 5}
        e2 = adjudicacion.evaluar_e2(incompleta, perfiles, {}, 3, True)
        self.assertEqual((e2["estado"], e2["cobertura_completa"]), ("no_cumple", False))

    # ---------------- K04 con contexto fijo ----------------

    def test_K04_contexto_fijo(self):
        """El contexto solo declara la jornada 6; la fuente trae además la 5, fuera de la máscara. E3 (alcance de
        la afirmación) no cambia; E2 (alcance de la fuente) examina la jornada 5 sin contexto: sin violación queda
        `parcial` (D4), con una violación demostrada `no_cumple`."""
        reg = self.copia()
        original = self.bytes_hist(reg, CSV_HIST)
        filas = filas_csv(original)
        perfiles = perfiles_de(original)
        resultados = []
        for eid, contenido in (("fixture-k04f-a", original), ("fixture-k04f-b", csv_de(filas + [dict(f, jornada="5") for f in filas]))):
            fref = self.fuente_fixture(reg, eid, contenido)
            cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, perfiles=perfiles), eid=f"dec-{eid}",
                                             derivado=["hip-maq@2", fref])
            resultados.append(self.adjudicar(reg, cref)[:2])
        (ca, da), (cb, db) = resultados
        estados = lambda c: {e: v["estado"] for e, v in c["evaluaciones"].items() if e != "E2"}  # noqa: E731
        self.assertEqual(estados(ca), estados(cb))
        self.assertEqual((ca["evaluaciones"]["E2"]["estado"], cb["evaluaciones"]["E2"]["estado"]), ("cumple", "parcial"))
        self.assertEqual(db["E2"]["certificados"], [])
        self.assertEqual(db["E2"]["grupos_sin_contexto"], [["intervencion", 5], ["referencia", 5]])
        self.assertIn("Grupos sin contexto declarado", cb["evaluaciones"]["E2"]["nota"])
        self.assertEqual(da["E3"], db["E3"])
        # Con una violación en la jornada sin contexto, E2 (por fuente) la certifica; E3 no cambia.
        viol = [dict(f, jornada="5") for f in filas]
        viol[10]["pendientes_fin"] = str(int(viol[10]["pendientes_fin"]) + 1)
        contenido = csv_de(filas + viol)
        fref = self.fuente_fixture(reg, "fixture-k04f-c", contenido)
        cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, perfiles=perfiles), eid="dec-k04f-c",
                                         derivado=["hip-maq@2", fref])
        cc, dc = self.adjudicar(reg, cref)[:2]
        self.assertEqual(cc["evaluaciones"]["E2"]["estado"], "no_cumple")
        self.assertEqual(dc["E2"]["certificados"][0]["jornada"], 5)
        self.assertEqual(dc["E3"], da["E3"])

    # ---------------- H3 ----------------

    def test_H3_invariantes_en_propuestas_directas(self):
        reg = self.copia()
        contenido = self.bytes_hist(reg, CSV_HIST)
        datos = self.compromiso(CSV_HIST, contenido, JSON_HIST, HUELLA_CSV, HUELLA_JSON)
        obs = datos["afirmaciones"][0]["observables"]
        datos["afirmaciones"].append({"id": "af-atribucion", "tipo": "atribucion", "observables": obs,
                                      "parametros": "compartidos", "experimento_ref": "exp-01@3",
                                      "dominio": {"alcance": "finito_exhaustivo", "vectores": [{"modelo_ref": "mod-maq@6", "valores": {"Capacidad maquina": 3, "Holgura personal": 1}},
                                            {"modelo_ref": "mod-per@6", "valores": {"Capacidad personal": 3, "Holgura maquina": 1}}]},
                                      "condiciones_informativas": [{"via": "E4", "predicado": {
                                          "brazo": "referencia", "jornada": 6, "agregado": "pendientes_maximo", "operador": ">",
                                          "valor": 0, "unidad": "pedidos"}, "justificacion": {
                                          "ref": "plan-e2@1", "premisas": [premisa("capacidad constante")]}}]})
        cref = self.registrar_compromiso(reg, datos)

        def propuesta(afirmacion="af-delta", **cambios):
            evals = {e: {"estado": "fuera_de_alcance", "uso_autorizado": "diagnostico_matematico"} for e in adjudicacion.EVALUACIONES}
            for e in ("E1", "E2", "E3"):
                evals[e] = {"estado": "cumple", "uso_autorizado": "diagnostico_matematico"}
            for e, v in cambios.items():
                evals[e] = v
            return {"id": f"adj-directa-{len(cambios)}-{afirmacion}", "tipo": "adjudicacion", "motivo": "Propuesta directa",
                    "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                                  "soporte": {"estado": "NO_APLICA"}},
                    "contenido": {"compromiso_ref": cref, "afirmacion_id": afirmacion, "evaluaciones": evals,
                                  "origenes": [{"fuente_ref": CSV_HIST, "origen": "sintetico"},
                                               {"fuente_ref": JSON_HIST, "origen": "sintetico"}]}}

        def con(el, **cambios):
            el = json.loads(json.dumps(el))
            el["contenido"].update(cambios)
            el["id"] += "-" + "-".join(sorted(cambios))
            return el

        ninguno = {"estado": "no_evaluado", "uso_autorizado": "ninguno", "nota": "integridad interna"}
        casos = [
            ("afirmación inexistente", propuesta("af-otra"), "SPEC008-COMPROMISO"),
            ("atribución con E4 y E6 fuera de alcance", propuesta("af-atribucion"), "SPEC008-ALCANCE"),
            ("E4 positiva", propuesta(E4={"estado": "cumple", "uso_autorizado": "diagnostico_matematico"}), "SPEC008-ALCANCE"),
            ("E7 positiva", propuesta(E7={"estado": "parcial", "uso_autorizado": "diagnostico_matematico"}), "SPEC008-ALCANCE"),
            ("E3 fuera de alcance", propuesta(E3={"estado": "fuera_de_alcance", "uso_autorizado": "diagnostico_matematico"}),
             "SPEC008-ALCANCE"),
            ("uso empírico con origen sintético",
             propuesta(**{e: {"estado": "cumple" if e in ("E1", "E2", "E3") else "fuera_de_alcance",
                              "uso_autorizado": "empirico_autenticado"} for e in adjudicacion.EVALUACIONES}), "SPEC008-ALCANCE"),
            ("K20 con resultados conservados",
             propuesta(E1={"estado": "no_cumple", "uso_autorizado": "ninguno"},
                       E2={"estado": "cumple", "uso_autorizado": "ninguno"},
                       **{e: dict(ninguno) for e in ("E3", "E4", "E5", "E6", "E7")}), "SPEC008-ALCANCE"),
            ("K20 con resumen de E3",
             propuesta(E1={"estado": "no_cumple", "uso_autorizado": "ninguno"},
                       E3=dict(ninguno, en_envolvente=True),
                       **{e: dict(ninguno) for e in ("E2", "E4", "E5", "E6", "E7")}), "SPEC008-ALCANCE"),
            # H3b
            ("origen registrado distinto del derivado",
             con(propuesta(), origenes=[{"fuente_ref": CSV_HIST, "origen": "simulado"}, {"fuente_ref": JSON_HIST, "origen": "sintetico"}]),
             "SPEC008-ALCANCE"),
            ("falta la fuente del recibo", con(propuesta(), origenes=[{"fuente_ref": CSV_HIST, "origen": "sintetico"}]), "SPEC008-ALCANCE"),
            ("fuente no exigida", con(propuesta(), origenes=[{"fuente_ref": CSV_HIST, "origen": "sintetico"},
                                                             {"fuente_ref": JSON_HIST, "origen": "sintetico"},
                                                             {"fuente_ref": SOLICITUD, "origen": "sintetico"}]), "SPEC008-ALCANCE"),
            ("E5 fuera de alcance con campo de resultado",
             propuesta(E5={"estado": "fuera_de_alcance", "uso_autorizado": "diagnostico_matematico", "en_envolvente": True}),
             "SPEC008-ALCANCE"),
            ("E4 fuera de alcance con cobertura",
             propuesta(E4={"estado": "fuera_de_alcance", "uso_autorizado": "diagnostico_matematico", "cobertura_realizaciones": {}}),
             "SPEC008-ALCANCE"),
            ("indicador estructurado de E4", con(propuesta(), rival_compatible=False), "SPEC008-ALCANCE"),
        ]
        for nombre, el, codigo in casos:
            with self.subTest(caso=nombre):
                antes = reg.revision
                r = self.proponer(reg, dict(MOTOR_ADJUDICACION), [el], ok=False)
                self.assertEqual(r["resultado"], "rechazado_en_entrada")
                self.assertIn(codigo, {d["codigo"] for d in r["diagnosticos"]}, r["diagnosticos"])
                self.assertEqual(reg.revision, antes)
        # Controles positivos: una adjudicación estructuralmente correcta y un K20 correcto se aceptan.
        self.proponer(reg, dict(MOTOR_ADJUDICACION), [propuesta()])
        k20 = propuesta(E1={"estado": "no_cumple", "uso_autorizado": "ninguno", "nota": "integridad interna"},
                        **{e: dict(ninguno) for e in ("E2", "E3", "E4", "E5", "E6", "E7")})
        k20["id"] = "adj-directa-k20"
        self.proponer(reg, dict(MOTOR_ADJUDICACION), [k20])


def hx_bytes(directorio, sha256):
    return (Path(directorio) / "artefactos" / sha256).read_bytes()


if __name__ == "__main__":
    unittest.main()
