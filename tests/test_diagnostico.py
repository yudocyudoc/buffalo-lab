"""PR 5 de T0/T1 · planes de diagnóstico, E4, realizaciones compatibles, exclusiones y testigos (SPEC-008 0.2.2).

Las pruebas trabajan sobre copias del expediente cerrado (`0ae4aa6`), como las del PR 4. Sobre una copia
base se registran, con la compuerta real de SPEC-002, dos modelos testigo de prueba (EMPATE, m = p, y un
segundo testigo para A19) y dos supuestos de diagnóstico de intervalo [2, 5] (Q7). Ninguno se añade al
expediente histórico. Cada familia de casos (fuente, compromiso, planes de diagnóstico y corridas PySD)
se registra una vez en una instantánea inmutable; cada prueba trabaja sobre su propia copia (Q9).

Los casos de atribución del oráculo r3 se prueban en su variante de adecuación (mismos datos, dominio y
observables de trayectoria): E4 por modelo, indicadores y, como componente, E5 (Q1). Las adaptaciones de
los modelos abstractos del oráculo (K16, A01, A13, A23, K21c) se indican en cada prueba: no son
reproducciones exactas de sus entradas. E6, E7 y Δ en E4 quedan para el PR 6; K09 para el PR 7.

Uso: python -m unittest tests.test_diagnostico -v
"""
import copy
import json
import os
import shutil
import time
import unittest
from pathlib import Path

from buffalo_lab import adjudicacion, analisis, diagnostico
from buffalo_lab.adjudicacion import ErrorDeAdjudicacion
from buffalo_lab.ejecutor import Almacen
from buffalo_lab.registro import MOTOR_ADJUDICACION
from tests import instantaneas
from tests.medicion import medir
from tests.test_adjudicacion import (CSV_HIST, HUELLA_CSV, JSON_HIST, PERSONA, SHA_G03, SHA_K12, Base, abrir, csv_de, filas_csv,
                                     filas_sinteticas, perfiles_de, sha)

try:
    import pysd  # noqa: F401
    from buffalo_lab import compuerta_modelos
    from buffalo_lab.conformidad import bateria
    from buffalo_lab.ejecutor import ErrorDeEjecucion, Ejecutor
except ImportError:  # pragma: no cover
    pysd = None

RAIZ = Path(__file__).resolve().parent
# Huellas de los fixtures equivalentes del oráculo r3 (fixtures/*.csv), transcritas para comprobar que
# los bytes construidos aquí son los mismos; el oráculo no se importa ni se lee.
SHA_C1 = "59c40c4695b4c607a1e58f3be5cf909b3e25d9bc8685a95c15d62a744d933857"
SHA_C2 = "3afb66b648bc3891573e6b27bc97d57df216bf382f093551e50ec157774f4825"
SHA_K03 = "748cc41466b3ab56e0514b71a216ecb4e8d7cc6f7b1c2b41bb1c0cc7cfd1dd4c"
SHA_K06 = "4a317c2161ef57501da3b5d1c49a3de7b50987e59747971d10676a5e306bbc8d"
SHA_K15 = "49b4852c89913da984789b92943d6fcf0fb42fbe34214783885a276577484a70"
SHA_A08 = "7da97dda37debffb9ab6ec2bda94e9d5c9057f2ba5a9b161ea5b183dad1c02f9"

MAQ, PER, EMP, EMP_B = "mod-maq@6", "mod-per@6", "mod-empate@1", "mod-empate-b@1"
BRAZOS_VAR = {"referencia": {"entregados": "v_ent_ref", "pendientes": "v_pend_ref"},
              "intervencion": {"entregados": "v_ent_int", "pendientes": "v_pend_int"}}
INTERVENCION = {"origenes": {"Incremento maquina": "sup-cambio-maquina@2", "Incremento personal": "sup-cambio-personal@2"},
                "valores": {"REF": {"Incremento maquina": 0, "Incremento personal": 0},
                            "PER": {"Incremento maquina": 0, "Incremento personal": 2}}}
# Origen de cada parámetro: supuesto histórico si lo admite; si no, el supuesto de diagnóstico [2, 5] (Q7).
ORIGENES = {"Capacidad maquina": ("sup-maq-capacidad-maquina@6", (3, 3), "sup-diag-capacidad-maquina@1"),
            "Holgura personal": ("sup-maq-holgura-personal@3", (1, 2), None),
            "Capacidad personal": ("sup-per-capacidad-personal@6", (3, 3), "sup-diag-capacidad-personal@1"),
            "Holgura maquina": ("sup-per-holgura-maquina@3", (1, 2), None)}
TESTIGO_BASE = {"conclusion_diferente": "La colimitación de máquina y personal explicaría los observables sin "
                                        "que el personal sea la restricción única.",
                "base": {"tipo": "contraejemplo", "ref": "fuente-e0-contrato@1"}}


def maq(c=3, h=1):
    return {"modelo_ref": MAQ, "valores": {"Capacidad maquina": c, "Holgura personal": h}}


def per(c=3, h=1):
    return {"modelo_ref": PER, "valores": {"Capacidad personal": c, "Holgura maquina": h}}


def mascara(jornadas=(6,), roles=("referencia", "intervencion"), desde=0, hasta=59):
    return [{"brazo": r, "jornada": j, "desde": desde, "hasta": hasta} for r in roles for j in jornadas]


def afirmacion(aid, fuente_ref, vectores, alcance="finito_exhaustivo", observables=("entregados", "pendientes_fin"),
               mascaras=None, parametros="compartidos", por_modelo=None, experimento="exp-01@3"):
    mascaras = mascaras or {}
    a = {"id": aid, "tipo": "adecuacion", "parametros": parametros,
         "observables": [{"fuente_ref": fuente_ref, "observable_id": o, "mascara": mascaras.get(o, mascara())}
                         for o in observables],
         "dominio": {"alcance": alcance, "vectores": vectores}}
    if por_modelo:
        a["dominio"]["alcance_por_modelo"] = por_modelo
    if any(m["brazo"] == "intervencion" for o in a["observables"] for m in o["mascara"]):
        a["experimento_ref"] = experimento
    return a


def decl_testigo(aid, fuente_ref, modelo=EMP, alcance="finito_exhaustivo", observables=("entregados", "pendientes_fin"), c=3):
    return dict(copy.deepcopy(TESTIGO_BASE), modelo_ref=modelo, afirmacion_ref=aid,
                observables=[{"fuente_ref": fuente_ref, "observable_id": o} for o in observables],
                dominio={"alcance": alcance, "vectores": [{"modelo_ref": modelo, "valores": {"Capacidad maquina": c}}]})


def guardar_artefacto_experimental(nombre, elemento, detalle):
    """[PR 6] Con `BUFFALO_ARTEFACTOS`, conserva la adjudicación y su detalle (artefactos experimentales de la
    ejecución, que Actions sube asociados al SHA). Sin la variable no hace nada."""
    destino = os.environ.get("BUFFALO_ARTEFACTOS")
    if destino:
        ruta = Path(destino) / f"{nombre}.json"
        n = 1
        while ruta.exists():
            n += 1
            ruta = Path(destino) / f"{nombre}.{n}.json"
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps({"adjudicacion": elemento, "detalle": detalle}, ensure_ascii=False, indent=1,
                                   sort_keys=True), encoding="utf-8")


def por_modelo(detalle):
    return {m["modelo_ref"]: m for m in detalle["E4"]["modelos"]}


@unittest.skipIf(pysd is None, "PySD no está instalado")
class BaseDiag(Base):
    """Instantáneas inmutables por familia; cada prueba trabaja sobre su copia (Q9)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        t = time.perf_counter()
        cls.certificado = bateria.ejecutar()
        cls.tiempos = {"pysd_bateria": time.perf_counter() - t}
        cls.instantaneas = {}
        cls.base = None

    @classmethod
    def tearDownClass(cls):
        tiempos = ", ".join(f"{k} {v:.1f} s" for k, v in sorted(cls.tiempos.items()))
        print(f"\n[medición {cls.__name__}] {tiempos}")
        super().tearDownClass()

    @classmethod
    def _medir(cls, clave, t0):
        cls.tiempos[clave] = cls.tiempos.get(clave, 0.0) + time.perf_counter() - t0

    # ---------------- copia base: testigos y supuestos de diagnóstico ----------------

    def _base(self):
        if type(self).base is None:
            # [PR 5.1] La copia base es común a todas las clases: con el almacén activo se reutiliza entre procesos.
            with medir("almacen"):
                previa = instantaneas.obtener("base", self.huella_original, self._construir_base, Path(self._tmp))
            if previa is None:
                destino = Path(self._tmp) / "base"
                self._construir_base(destino)
                previa = (destino, {})
            type(self).base = previa[0]
        return type(self).base

    def _construir_base(self, destino):
        shutil.copytree(self.original, destino)
        reg = abrir(destino)
        compuerta_modelos.instalar(reg, self.certificado)
        t0 = time.perf_counter()
        for eid, archivo in (("mod-empate", "empate.mdl"), ("mod-empate-b", "empate_b.mdl")):
            self.proponer(reg, PERSONA, [self.modelo_testigo(reg, eid, RAIZ / "fixtures" / "modelos" / archivo)])
        self._medir("registro_testigos_spec002", t0)
        for eid, fen in (("sup-diag-capacidad-maquina", "fen-capacidad-maquina@2"),
                         ("sup-diag-capacidad-personal", "fen-capacidad-personal@2")):
            self.proponer(reg, PERSONA, [{
                "id": eid, "tipo": "supuesto", "motivo": "Supuesto de diagnóstico de prueba (Q7)",
                "atributos": {"procedencia": {"tipo": "declarado"},
                              "incertidumbre": {"forma": "intervalo", "minimo": 2, "maximo": 5,
                                                "descripcion": "Intervalo permitido para los planes de diagnóstico de "
                                                               "prueba; un dominio finito de valores enteros no lo agota."},
                              "soporte": {"estado": "BOUNDED"}},
                "contenido": {"enunciado": f"Capacidad de diagnóstico entre 2 y 5 ({eid}).", "fenomeno_ref": fen,
                              "unidad": "pedidos/minuto"}}])
        return {}

    def modelo_testigo(self, reg, eid, ruta):
        """Modelo pareado sin hipótesis: el mismo manifiesto que mod-maq@6 sin holgura (capacidad de
        personal igual a la de máquina). Pasa por la compuerta real de SPEC-002 al registrarse."""
        base = copy.deepcopy(reg.elemento(MAQ))
        s = Almacen(reg.directorio).guardar(ruta.read_bytes())
        c = base["contenido"]
        c["artefacto"] = {"formato": "vensim", "localizador": f"artefactos/{s}", "sha256": s}
        c["variables"] = [v for v in c["variables"] if v["id"] != "v_holgura_personal"]
        c["hipotesis_refs"] = []
        c["supuesto_refs"] = ["sup-maq-capacidad-maquina@6", "sup-cambio-maquina@2", "sup-cambio-personal@2"]
        return {"id": eid, "tipo": "modelo", "motivo": "Modelo testigo de prueba (PR 5, Q7)",
                "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": ["fuente-e0-contrato@1"]},
                              "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                "contenido": c}

    def instantanea(self, nombre, construir):
        """Construye una vez la familia `nombre` sobre la copia base y devuelve (registro de una copia, datos)."""
        if nombre not in type(self).instantaneas:
            def construir_en(destino):
                instantaneas.copiar(self._base(), destino)
                return construir(abrir(destino))
            # [PR 5.1] Con el almacén activo (P3: desactivado por defecto) se reutiliza entre procesos.
            with medir("almacen"):
                previa = instantaneas.obtener(f"{type(self).__qualname__}:{nombre}", self.huella_original,
                                              construir_en, Path(self._tmp))
            if previa is None:
                destino = Path(self._tmp) / f"inst-{nombre}"
                previa = (destino, construir_en(destino))
            type(self).instantaneas[nombre] = previa
        destino, datos = type(self).instantaneas[nombre]
        type(self).n += 1
        copia = Path(self._tmp) / f"c{type(self).n}"
        instantaneas.copiar(destino, copia)
        return abrir(copia), copy.deepcopy(datos)

    # ---------------- compromiso, plan y corridas ----------------

    def familia_e4(self, reg, fuente_ref, contenido, afirmaciones, testigos=(), huella=None, tolerancias=(),
                   eid="dec-compromiso-pr5", jornadas=None, correr=True, omitir=(), perfiles=None):
        datos = self.compromiso(fuente_ref, contenido, huella_csv=huella, testigos=list(testigos) or None,
                                afirmaciones=afirmaciones, perfiles=perfiles)
        datos["regla_aceptacion"]["tolerancias"] = [{"observable_id": o, "valor": v} for o, v in tolerancias]
        t0 = time.perf_counter()
        cref = self.registrar_compromiso(reg, datos, eid=eid, derivado=["hip-maq@2", "hip-per@2", fuente_ref])
        planes = {}
        for a in afirmaciones:
            planes[a["id"]] = self.registrar_plan(reg, cref, datos, a, (jornadas or {}).get(a["id"]))
        self._medir("validacion_y_persistencia_compromisos_planes", t0)
        if correr:
            for aid, (pref, plan) in planes.items():
                self.correr(reg, pref, plan, omitir=omitir)
        return {"cref": cref, "datos": datos, "planes": planes, "fuente": fuente_ref}

    def registrar_plan(self, reg, cref, datos, a, jornadas=None, eid=None, ok=True, alterar=None, quitar=()):
        fam = copy.deepcopy(diagnostico.familia(datos, a))  # las alteraciones no tocan el compromiso
        fuente_ref = a["observables"][0]["fuente_ref"]
        jornadas = jornadas or sorted(diagnostico.jornadas_en_mascara(a))
        perfiles = [{"fuente_ref": fuente_ref, "observable_id": "pedidos_aceptados", "jornada": j, "brazo": "referencia"}
                    for j in jornadas]
        codigo = "PER" if "intervencion" in diagnostico.roles_en_mascara(a) else "REF"
        modelos = {}
        supuestos = set(INTERVENCION["origenes"].values())
        for m, f in fam.items():
            parametros = {}
            for nombre in sorted(f["vectores"][0]):
                historico, (lo, hi), diag = ORIGENES[nombre]
                valores = {v[nombre] for v in f["vectores"]}
                origen = historico if all(lo <= x <= hi for x in valores) else diag
                parametros[nombre] = {"origen": origen}
                supuestos.add(origen)
            modelos[m] = {"entrada": "Aceptados", "parametros": parametros, "intervencion": copy.deepcopy(INTERVENCION)}
        plan = diagnostico.construir_plan_diagnostico(cref, a["id"], fam, modelos, perfiles, codigo,
                                                      {m: copy.deepcopy(BRAZOS_VAR) for m in fam})
        if alterar:
            alterar(plan)
        s = Almacen(reg.directorio).guardar(json.dumps(plan, sort_keys=True, ensure_ascii=False).encode())
        eid = eid or f"plan-diag-{a['id']}"
        dec = {"id": eid, "tipo": "decision", "motivo": f"Plan de diagnóstico de {a['id']} (PR 5)",
               "atributos": {"procedencia": {"tipo": "derivado",
                                             "derivado_de": sorted({cref, fuente_ref, *fam, *supuestos} - set(quitar))},
                             "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
               "contenido": {"clase": "avance", "enunciado": f"Plan de diagnóstico de {a['id']}: "
                                                             f"{len(plan['escenarios'])} corridas.",
                             "justificacion": "SPEC-008 R15; SPEC-006 0.4 d/e",
                             "artefacto": {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}}}
        r = self.proponer(reg, PERSONA, [dec], ok=ok)
        if not ok:
            return r
        return f"{eid}@{reg.historial(eid)[-1]['version']}", plan

    def correr(self, reg, pref, plan, solo=None, omitir=()):
        ids = {e["id"] for e in plan["escenarios"]} if solo is None else set(solo)
        ids -= set(omitir)
        t0 = time.perf_counter()
        fallos = analisis.correr_plan(reg, Ejecutor(reg, certificado=self.certificado), pref, solo=ids)
        self._medir("corridas_pysd_y_registro", t0)
        return fallos

    @staticmethod
    def escenario(plan, modelo, vector, jornada=None):
        return next(e["id"] for e in plan["escenarios"] if e["modelo_ref"] == modelo and e["vector"] == vector
                    and (jornada is None or next(iter(e["series"].values()))["jornada"] == jornada))

    def adj(self, reg, fam, aid, fallos=None):
        t0 = time.perf_counter()
        antes = reg.revision
        r = adjudicacion.adjudicar(reg, fam["cref"], aid, fallos)
        self._medir("adjudicacion", t0)
        self.assertEqual(r["resultado"], "registrado", r["diagnosticos"])
        self.assertEqual(reg.revision, antes + 1)
        el = reg.elemento(r["elementos"][0]["ref"])
        self.assertEqual(el["autor"], MOTOR_ADJUDICACION)
        detalle = json.loads(Almacen(reg.directorio).leer(el["contenido"]["artefacto"]["sha256"]))
        guardar_artefacto_experimental(f"{type(self).__name__}.{self._testMethodName}.{aid}", el, detalle)
        return el, detalle, r

    def comprobar(self, contenido, detalle, esperado: dict, indicadores: dict, e4: str):
        """esperado: {modelo_ref: (estado, compatibles, exclusion_exhaustiva)}."""
        m = por_modelo(detalle)
        self.assertEqual(set(m), set(esperado))
        for ref, (estado, compatibles, exhaustiva) in esperado.items():
            with self.subTest(modelo=ref):
                self.assertEqual(m[ref]["estado"], estado, m[ref]["nota"])
                self.assertEqual(m[ref]["vectores_compatibles"], compatibles)
                self.assertEqual(m[ref]["exclusion_exhaustiva"], exhaustiva)
        self.assertEqual({k: contenido[k] for k in adjudicacion.INDICADORES}, indicadores)
        self.assertEqual(contenido["evaluaciones"]["E4"]["estado"], e4)

    # ---------------- fuentes ----------------

    def bytes_e4(self, reg):
        return self.bytes_hist(reg, CSV_HIST)

    def bytes_alterado(self, reg):
        filas = filas_csv(self.bytes_e4(reg))
        for f in filas:
            if f["brazo"] == "intervencion" and f["minuto"] in ("0", "1"):
                f["entregados"], f["pendientes_fin"] = {"0": ("2", "2"), "1": ("4", "1")}[f["minuto"]]
        contenido = csv_de(filas)
        self.assertEqual(sha(contenido), SHA_G03)
        return contenido

    @staticmethod
    def bytes_c1():
        p = [6] + [0] * 59
        contenido = csv_de(filas_sinteticas({("intervencion", 6): p, ("referencia", 6): p},
                                            {("intervencion", 6): 4, ("referencia", 6): 3}))
        return contenido

    @staticmethod
    def bytes_c2():
        p1, p2 = [4, 6, 5, 7, 3, 0, 2, 8, 1, 5] * 6, [3, 5, 2, 6, 4, 4, 1, 7, 2, 3] * 6
        return csv_de(filas_sinteticas({("referencia", 1): p1, ("referencia", 2): p2},
                                       {("referencia", 1): 2, ("referencia", 2): 3}))


# --------------------------------------------------------------------------
# Familia E4 original (empírica, huella del custodio): G02/G11, K05, K08, K13, K16, K17, K18, A02, A19, A22
# --------------------------------------------------------------------------

class E4Original(BaseDiag):

    def construir(self, reg):
        contenido = self.bytes_e4(reg)
        fref = self.fuente_importada(reg, "fuente-pr5-e4", contenido)
        rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
        afs = [afirmacion("af-g02", fref, rival),
               afirmacion("af-k17", fref, rival, por_modelo={PER: "muestra"}),
               afirmacion("af-k13", fref, rival, mascaras={o: mascara(roles=("intervencion",), hasta=29)
                                                           for o in ("entregados", "pendientes_fin")}),
               afirmacion("af-k16", fref, [maq(2, 1), per(4, 1)]),
               afirmacion("af-a19", fref, rival)]
        testigos = [decl_testigo(a, fref) for a in ("af-g02", "af-k17", "af-k13", "af-k16", "af-a19")]
        testigos.append(decl_testigo("af-a19", fref, modelo=EMP_B))
        fam = self.familia_e4(reg, fref, contenido, afs, testigos, huella=HUELLA_CSV, correr=False)
        for aid, (pref, plan) in fam["planes"].items():
            omitir = set()
            if aid == "af-g02":  # MAQ h2 y PER h2 quedan para cada prueba (K08, K18, A02)
                omitir = {self.escenario(plan, MAQ, 1), self.escenario(plan, PER, 1)}
            if aid == "af-a19":  # el segundo testigo queda pendiente
                omitir = {self.escenario(plan, EMP_B, 0)}
            self.correr(reg, pref, plan, omitir=omitir)
        return fam

    def familia(self):
        return self.instantanea("e4o", self.construir)

    def test_G02_G11_adecuacion(self):
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-g02"]
        self.correr(reg, pref, plan, solo={self.escenario(plan, MAQ, 1), self.escenario(plan, PER, 1)})
        el, d, r = self.adj(reg, fam, "af-g02")
        c = el["contenido"]
        self.comprobar(c, d, {MAQ: ("cumple", [0, 1], False), PER: ("no_cumple", [], True), EMP: ("cumple", [0], False)},
                       {"dominio_compatible_vacio": False, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": True, "realizacion_compatible": True}, "cumple")
        m = por_modelo(d)
        self.assertTrue(m[MAQ]["enumeracion_completa"])
        self.assertTrue(all(v["certificados"] for v in m[PER]["vectores"]))  # certificado por vector (C2)
        ev = c["evaluaciones"]
        self.assertEqual({e: ev[e]["estado"] for e in ("E3", "E6", "E7")}, {e: "fuera_de_alcance" for e in ("E3", "E6", "E7")})
        # [PR 6, Q1] E5 registrado también en la adecuación (G11): el testigo EMPATE es indistinguible.
        self.assertEqual((ev["E5"]["estado"], ev["E5"]["testigos_indistinguibles"]), ("no_cumple", [EMP]))
        self.assertEqual({x["uso_autorizado"] for x in ev.values()}, {"empirico_autenticado"})
        # [C1] Solo la fuente en `origenes`; plan y corridas en base_refs y derivado_de.
        self.assertEqual(c["origenes"], [{"fuente_ref": fam["fuente"], "origen": "empirico"}])
        self.assertIn(pref, ev["E4"]["base_refs"])
        self.assertTrue(any(x.startswith("corr-") for x in el["atributos"]["procedencia"]["derivado_de"]))
        self.assertEqual(ev["E4"]["momentos"]["diagnostico"], True)
        self.assertEqual(ev["E4"]["momentos"]["momento_regla"], "retrospectivo")
        self.assertEqual(r["operaciones"], [])
        # E5 como componente (Q1): con testigo, no_cumple; sin testigo, fuera de capacidad (G11, G11_sin_testigo).
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["testigos_indistinguibles"], [EMP])
        self.assertEqual(diagnostico.evaluar_e5([x for x in d["E4"]["modelos"] if x["rol"] == "rival"])["estado"],
                         "fuera_de_capacidad")

    def test_K08_rival_pendiente(self):
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-g02"]
        self.correr(reg, pref, plan, solo={self.escenario(plan, MAQ, 1)})
        el, d, _ = self.adj(reg, fam, "af-g02")
        m = por_modelo(d)
        self.assertEqual(m[PER]["estado"], "parcial")  # certificado de h1 conservado, h2 pendiente: no exclusión
        self.assertEqual(m[PER]["pendientes"], [1])
        self.assertTrue(m[PER]["vectores"][0]["certificados"])
        self.assertFalse(el["contenido"]["dominio_compatible_vacio"])
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["estado"], "no_cumple")

    def test_K18_existencia_con_pendiente(self):
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-g02"]
        self.correr(reg, pref, plan, solo={self.escenario(plan, PER, 1)})
        el, d, _ = self.adj(reg, fam, "af-g02")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[MAQ]["vectores_compatibles"], m[MAQ]["enumeracion_completa"]),
                         ("cumple", [0], False))
        self.assertIn("enumeración parcial", m[MAQ]["nota"])
        self.assertTrue(m[PER]["exclusion_exhaustiva"])

    def test_A02_fallida(self):
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-g02"]
        self.correr(reg, pref, plan, solo={self.escenario(plan, MAQ, 1)})
        fallos = {self.escenario(plan, PER, 1): [{"codigo": "SPEC003-MOTOR", "mensaje": "fallo inyectado en la prueba"}]}
        el, d, r = self.adj(reg, fam, "af-g02", fallos)
        m = por_modelo(d)
        self.assertEqual((m[PER]["estado"], m[PER]["fallidas"]), ("parcial", [1]))
        self.assertEqual(m[PER]["vectores"][1]["diagnosticos"], {self.escenario(plan, PER, 1): ["fallo inyectado en la prueba"]})
        self.assertIn("SPEC008-OPERACION", r["operaciones"])

    def test_A22_todo_pendiente(self):
        def sin_corridas(reg):
            contenido = self.bytes_e4(reg)
            fref = self.fuente_importada(reg, "fuente-pr5-e4", contenido)
            return self.familia_e4(reg, fref, contenido, [afirmacion("af-a22", fref, [maq(3, 1), per(3, 1)])], correr=False)
        reg, fam = self.instantanea("a22", sin_corridas)
        el, d, _ = self.adj(reg, fam, "af-a22")
        self.comprobar(el["contenido"], d, {MAQ: ("no_evaluado", [], False), PER: ("no_evaluado", [], False)},
                       {k: False for k in adjudicacion.INDICADORES}, "no_evaluado")

    def test_K17_muestra(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k17")
        m = por_modelo(d)
        self.assertEqual((m[PER]["estado"], m[PER]["exclusion_exhaustiva"], m[PER]["exclusion_puntos_explorados"]),
                         ("no_cumple", False, True))
        self.assertIn("puntos explorados", m[PER]["nota"])
        self.assertFalse(m[PER]["enumeracion_completa"])
        self.assertFalse(el["contenido"]["sin_supervivientes_en_busqueda_incompleta"])  # MAQ sobrevive

    def test_K13_mascara_parcial(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k13")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[MAQ]["cobertura_filas"]["completa"]), ("cumple", True))
        self.assertEqual(m[MAQ]["cobertura_filas"]["esperadas"], 60)
        self.assertEqual(d["cobertura_filas"]["filas_fuera_de_alcance"], 90)  # referencia completa y minutos 30–59

    def test_K16_ninguna_rival_un_testigo(self):
        """Adaptación: rivales MAQ (c = 2) y PER (c = 4) con el supuesto de diagnóstico; EMPATE como testigo."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k16")
        self.comprobar(el["contenido"], d, {MAQ: ("no_cumple", [], True), PER: ("no_cumple", [], True),
                                            EMP: ("cumple", [0], False)},
                       {"dominio_compatible_vacio": False, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": False, "realizacion_compatible": True}, "cumple")
        self.assertIn("no favorece a ninguna rival", el["contenido"]["evaluaciones"]["E4"]["nota"])
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["estado"], "no_evaluado")

    def test_A19_testigos_mixtos(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-a19")
        m = por_modelo(d)
        self.assertEqual((m[EMP]["estado"], m[EMP_B]["estado"]), ("cumple", "no_evaluado"))
        e5 = diagnostico.evaluar_e5(d["E4"]["modelos"])
        self.assertEqual((e5["estado"], e5["testigos_indistinguibles"]), ("no_cumple", [EMP]))
        self.assertIn("No refuta a ninguna rival", e5["nota"])

    def test_K05_R16_orden_de_familia(self):
        """Intercambiar el orden de las rivales y de los vectores en el compromiso no cambia E4."""
        def invertido(reg):
            contenido = self.bytes_e4(reg)
            fref = self.fuente_importada(reg, "fuente-pr5-e4", contenido)
            fam = self.familia_e4(reg, fref, contenido,
                                  [afirmacion("af-g02", fref, [per(3, 2), per(3, 1), maq(3, 2), maq(3, 1)])],
                                  [decl_testigo("af-g02", fref)], huella=HUELLA_CSV, correr=False)
            fam["datos"]["familia"]["rivales"].reverse()
            return fam
        reg, fam = self.instantanea("k05", invertido)
        pref, plan = fam["planes"]["af-g02"]
        self.correr(reg, pref, plan)
        el, d, _ = self.adj(reg, fam, "af-g02")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[MAQ]["vectores_compatibles"]), ("cumple", [0, 1]))  # índices en el orden declarado
        self.assertEqual({v["valores"]["Holgura personal"] for v in m[MAQ]["vectores"] if v["estado"] == "compatible"}, {1, 2})
        self.assertEqual(m[PER]["estado"], "no_cumple")

    # ---------------- controles del plan de diagnóstico ----------------

    def test_controles_del_plan(self):
        reg, fam = self.familia()
        datos, cref = fam["datos"], fam["cref"]
        a = next(x for x in datos["afirmaciones"] if x["id"] == "af-g02")

        def rechazo(alterar, texto, eid):
            r = self.registrar_plan(reg, cref, datos, a, eid=eid, ok=False, alterar=alterar)
            self.assertTrue(r["resultado"].startswith("rechazado"), r["resultado"])
            self.assertTrue(any(texto in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])

        def quitar_vector(p):
            p["dominio"][MAQ]["vectores"].pop()
        def duplicar(p):
            p["escenarios"].append(dict(p["escenarios"][0], id="otro"))
        def alcance(p):
            p["dominio"][PER]["alcance"] = "muestra"
        def ajeno(p):
            p["modelos"].pop(EMP)
        def sin_rol(p):
            p["modelos"][EMP]["rol"] = "rival"
        def sin_brazo(p):
            for x in p["perfiles"]:
                x.pop("brazo")
        def intervencion(p):
            p["intervencion"] = "MAQ"
            for cfg in p["modelos"].values():
                cfg["intervencion"]["valores"]["MAQ"] = {"Incremento maquina": 2, "Incremento personal": 0}
            for e in p["escenarios"]:
                e["intervencion"] = "MAQ"
                e["parametros"].update({"Incremento maquina": 2, "Incremento personal": 0})
        def fuera(p):
            p["dominio"][MAQ]["vectores"][0]["Capacidad maquina"] = 2
        def orden(p):
            p["dominio"][MAQ]["vectores"].reverse()
        def fuera_de_supuesto(p):  # Holgura personal (1, 2) con un supuesto que fija 3
            p["modelos"][MAQ]["parametros"]["Holgura personal"]["origen"] = "sup-maq-capacidad-maquina@6"
        def otro_brazo(p):
            p["perfiles"][0]["brazo"] = "intervencion"
        def jornada_repetida(p):
            p["perfiles"].append(dict(p["perfiles"][0]))
        def conteo(p):
            p["conteo"] = {"diagnostico": 1}
        def interv_sobrescribe(p):  # [H2] la intervención daría otro valor a un parámetro comprometido
            cfg = p["modelos"][MAQ]["intervencion"]
            cfg["origenes"]["Holgura personal"] = "sup-maq-holgura-personal@3"
            for codigo in cfg["valores"]:
                cfg["valores"][codigo]["Holgura personal"] = 1
        def interv_entrada(p):
            cfg = p["modelos"][MAQ]["intervencion"]
            cfg["origenes"]["Aceptados"] = "sup-cambio-personal@2"
            for codigo in cfg["valores"]:
                cfg["valores"][codigo]["Aceptados"] = 0
        casos = [(quitar_vector, "dominio del plan no es el del compromiso"), (duplicar, "producto"),
                 (interv_sobrescribe, "deben ser disjuntos"), (interv_entrada, "constante de entrada"),
                 (alcance, "dominio del plan no es el del compromiso"), (ajeno, "familia"), (sin_rol, "rol"),
                 (sin_brazo, "brazo"), (intervencion, "experimento"), (fuera, "dominio del plan no es el del compromiso"),
                 (orden, "dominio del plan no es el del compromiso"), (fuera_de_supuesto, "fuera de su supuesto"),
                 (otro_brazo, "recibe la serie del brazo de referencia"), (jornada_repetida, "jornada repetida"),
                 (conteo, "número declarado")]
        for i, (alterar, texto) in enumerate(casos):
            with self.subTest(control=alterar.__name__):
                rechazo(alterar, texto, f"plan-control-{i}")
        # Un segundo plan vigente para la misma afirmación se rechaza (Q2); una versión nueva del mismo plan no.
        with self.subTest(control="segundo_plan"):
            rechazo(None, "ya hay un plan de diagnóstico vigente", "plan-diag-segundo")
        with self.subTest(control="linaje_del_supuesto_de_intervencion"):
            r = self.registrar_plan(reg, cref, datos, a, eid="plan-control-linaje", ok=False, quitar={"sup-cambio-personal@2"})
            self.assertTrue(any("supuesto de intervención" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])
        with self.subTest(control="sin_compromiso_en_derivado_de"):
            r = self.registrar_plan(reg, cref, datos, a, eid="plan-control-derivado", ok=False, quitar={cref})
            self.assertTrue(any("no incluye el compromiso" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])

    def test_controles_unitarios_del_plan(self):
        """Controles que no se alcanzan con planes construidos por la ayuda: modelo no pareado (en una vista
        alterada en memoria), parámetros efectivos distintos de los del escenario (Q3, corrida simulada con
        otro resultado), cifra derivada de un plan de diagnóstico y series de una fuente con brazos."""
        from unittest import mock
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-g02"]
        almacen = Almacen(reg.directorio)
        with self.subTest(control="modelo_no_pareado"):
            vista = reg.vista()
            dec = vista.por_clave[pref]
            datos = analisis.datos_de_plan(vista, almacen, dec)
            modelo = copy.deepcopy(vista.por_clave[EMP])
            for v in modelo["contenido"]["variables"]:
                v["correspondencias"] = [c for c in v.get("correspondencias", []) if c["relacion"] != "representa"]
            vista.por_clave[EMP] = modelo
            errores = diagnostico.validar_plan_diagnostico(vista, almacen, dec, datos)
            self.assertTrue(any("modelos pareados" in e["mensaje"] for e in errores), errores)
        with self.subTest(control="parametros_efectivos_Q3"):
            real = diagnostico.resultados_de

            def alterado(registro, corrida):
                r = copy.deepcopy(real(registro, corrida))
                for p in r["parametros"].values():
                    if "valor" in p and p["valor"] == 1:
                        p["valor"] = 2
                return r
            with mock.patch.object(diagnostico, "resultados_de", alterado):
                contenido, detalle = adjudicacion.calcular(reg, fam["cref"], "af-g02")
            v0 = por_modelo(detalle)[MAQ]["vectores"][0]
            self.assertEqual(v0["ejecucion"], "fallida")
            self.assertIn("parámetros efectivos", json.dumps(v0["diagnosticos"], ensure_ascii=False))
        with self.subTest(control="cifra_de_un_plan_de_diagnostico"):
            vista = reg.vista()
            cifra = next(el for el in vista.por_clave.values() if el["tipo"] == "cifra"
                         and el["atributos"]["procedencia"].get("tipo") == "derivado"
                         and any(analisis.datos_de_plan(vista, almacen, vista.por_clave.get(r)) is not None
                                 for r in el["atributos"]["procedencia"].get("derivado_de", [])))
            autor = cifra["autor"]
            nueva = copy.deepcopy(cifra)
            for k in ("version", "autor", "admision", "revision", "registrado_en"):
                nueva.pop(k, None)
            nueva["id"] = "cifra-de-plan-de-diagnostico"
            der = [r for r in nueva["atributos"]["procedencia"]["derivado_de"]
                   if analisis.datos_de_plan(vista, almacen, vista.por_clave.get(r)) is None]
            nueva["atributos"]["procedencia"]["derivado_de"] = [pref] + der
            r = reg.proponer(dict(autor), reg.cabecera["id"], reg.revision, f"k-cifra-diag-{reg.revision}", [nueva])
            self.assertTrue(r["resultado"].startswith("rechazado"), r["resultado"])
            self.assertTrue(any("no produce envolventes" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])
        with self.subTest(control="series_con_brazo"):
            fuente = reg.vista().por_clave[fam["fuente"]]
            self.assertIsNone(analisis.serie_de_fuente(almacen, fuente, "pedidos_aceptados", 6))
            serie = analisis.serie_de_fuente(almacen, fuente, "pedidos_aceptados", 6, "referencia")
            self.assertEqual(len(serie), 60)
            ej = Ejecutor(reg, certificado=self.certificado)
            p = {"origen": fam["fuente"], "serie": serie, "observable_id": "pedidos_aceptados", "jornada": 6}
            with self.assertRaises(ErrorDeEjecucion) as cm:
                ej._origen("Aceptados", p)
            self.assertIn("debe declarar su brazo", str(cm.exception))
            ej._origen("Aceptados", dict(p, brazo="referencia"))

    def test_plan_de_prediccion_con_testigo_sigue_rechazado(self):
        reg, fam = self.familia()
        vista = reg.vista()
        plan = next(el for el in vista.por_clave.values() if el["tipo"] == "decision" and el["id"] == "plan-e1")
        datos = analisis.datos_de_plan(vista, Almacen(reg.directorio), plan)
        datos["modelos"][EMP] = dict(copy.deepcopy(datos["modelos"]["mod-maq@3"]))
        datos["modelos"][EMP].pop("hipotesis_ref")
        s = Almacen(reg.directorio).guardar(json.dumps(datos).encode())
        dec = copy.deepcopy(plan)
        for k in ("version", "autor", "admision", "revision", "registrado_en"):
            dec.pop(k, None)
        dec["id"] = "plan-prediccion-con-testigo"
        dec["contenido"]["artefacto"] = {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}
        dec["atributos"]["procedencia"]["derivado_de"].append(EMP)
        r = self.proponer(reg, PERSONA, [dec], ok=False)
        self.assertTrue(r["resultado"].startswith("rechazado"), r["resultado"])
        self.assertTrue(any(x["codigo"] == "SPEC006-PLAN" and "hipotesis_ref" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])

    def test_plan_de_diagnostico_no_produce_contrastes(self):
        reg, fam = self.familia()
        pref, _ = fam["planes"]["af-g02"]
        with self.assertRaises(analisis.ErrorDeAnalisis) as cm:
            analisis.envolventes(reg, pref)
        self.assertIn("no produce", str(cm.exception))

    # ---------------- invariantes del contrato (C1, C2, evidencia) ----------------

    def test_invariantes_del_contrato(self):
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-g02"]
        self.correr(reg, pref, plan, solo={self.escenario(plan, MAQ, 1), self.escenario(plan, PER, 1)})
        contenido, detalle = adjudicacion.calcular(reg, fam["cref"], "af-g02")

        def proponer(cont, det, ok):
            cont = copy.deepcopy(cont)
            s = Almacen(reg.directorio).guardar(json.dumps(det, sort_keys=True).encode())
            cont["artefacto"] = {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}
            el = {"id": f"adj-prueba-{reg.revision}", "tipo": "adjudicacion", "motivo": "propuesta directa",
                  "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [fam["cref"], fam["fuente"]]},
                                "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                  "contenido": cont}
            r = reg.proponer(dict(MOTOR_ADJUDICACION), reg.cabecera["id"], reg.revision, f"k-inv-{reg.revision}-{sha(json.dumps(cont, sort_keys=True).encode())[:12]}", [el])
            self.assertEqual(r["resultado"] == "registrado", ok, r["diagnosticos"])
            return r

        def mutar(f):
            c, d = copy.deepcopy(contenido), copy.deepcopy(detalle)
            f(c, d)
            return c, d
        # Cada caso viola una invariante y se comprueba el mensaje de esa invariante, no solo el código: varias
        # invariantes pueden rechazar a la vez la misma propuesta.
        maq_i = [m["modelo_ref"] for m in detalle["E4"]["modelos"]].index(MAQ)

        def recortar_familia(c, d):
            d["E4"]["modelos"] = [m for m in d["E4"]["modelos"] if m["modelo_ref"] == PER]
            d["E4"]["estado"] = "no_cumple"
            c["evaluaciones"]["E4"]["estado"] = "no_cumple"
            c.update(dominio_compatible_vacio=True, sin_supervivientes_en_busqueda_incompleta=False,
                     rival_compatible=False, realizacion_compatible=False)

        def sin_corrida(c, d):  # un escenario con corrida registrada declarado pendiente
            v = d["E4"]["modelos"][maq_i]["vectores"][0]
            v["escenarios"][next(iter(v["escenarios"]))] = "pendiente"

        def corrida_omitida(c, d):
            ref = d["E4"]["corridas"].pop(0)
            c["evaluaciones"]["E4"]["base_refs"].remove(ref)

        def intercambiar(c, d):
            v0, v1 = d["E4"]["modelos"][maq_i]["vectores"][:2]
            a, b = v0["por_jornada"]["6"]["corrida_ref"], v1["por_jornada"]["6"]["corrida_ref"]
            v0["por_jornada"]["6"]["corrida_ref"], v1["por_jornada"]["6"]["corrida_ref"] = b, a

        def k20_sin_indicadores(c, d):  # sin indicadores superiores, pero con el detalle de E4 conservado
            k20_con_indicadores(c, d)
            for k in adjudicacion.INDICADORES:
                c.pop(k, None)

        def k20_con_indicadores(c, d):
            for e, ev in c["evaluaciones"].items():
                c["evaluaciones"][e] = ({"estado": "no_cumple" if e == "E1" else "no_evaluado", "uso_autorizado": "ninguno",
                                         "nota": "Fallo de integridad interna (propuesta directa de prueba)."})
        casos = {
            "corrida_en_origenes": (lambda c, d: c["origenes"].append({"fuente_ref": d["E4"]["corridas"][0], "origen": "simulado"}),
                                    None),
            "vacio_sin_evidencia": (lambda c, d: c.update(dominio_compatible_vacio=True), None),
            "indicador_sin_sosten": (lambda c, d: d["E4"]["modelos"][maq_i].update(estado="parcial"), "no lo sostiene el detalle"),
            "vacio_y_sin_supervivientes": (lambda c, d: c.update(dominio_compatible_vacio=True,
                                                                 sin_supervivientes_en_busqueda_incompleta=True), None),
            "sin_indicadores": (lambda c, d: c.pop("rival_compatible"), "cuatro indicadores"),
            "no_cumple_sin_certificado": (lambda c, d: [v.update(certificados=[]) for v in d["E4"]["modelos"][2]["vectores"]],
                                          "no_cumple sin certificado"),
            "exhaustiva_en_muestra": (lambda c, d: d["E4"]["modelos"][2].update(alcance_dominio="muestra"), "exclusión exhaustiva"),
            "cumple_sin_vector_completo": (lambda c, d: [v.update(cobertura_completa=False) for v in d["E4"]["modelos"][maq_i]["vectores"]],
                                           "cumple sin vector compatible"),
            "pendientes_que_no_coinciden": (lambda c, d: d["E4"]["modelos"][maq_i].update(pendientes=[0]), "no coinciden"),
            "estado_e4_falso": (lambda c, d: c["evaluaciones"]["E4"].update(estado="parcial"), "no corresponde al detalle"),
            "e5_distinto_del_detalle": (lambda c, d: c["evaluaciones"]["E5"].update(estado="cumple",
                                                                                   alcance="identificada_frente_a_testigos"),
                                        "no es el que deriva el detalle"),
            "plan_ajeno": (lambda c, d: d["E4"].update(plan_ref="plan-e1@1"), "no es el único plan"),
            "plan_fuera_de_base_refs": (lambda c, d: c["evaluaciones"]["E4"]["base_refs"].remove(d["E4"]["plan_ref"]),
                                        "no cita su plan"),
            # [H3] Detalle internamente coherente que no corresponde a lo comprometido: sin la rival y el testigo
            # compatibles, solo la rival excluida y un dominio vacío.
            "familia_recortada": (recortar_familia, "familia comprometida"),
            "vector_omitido": (lambda c, d: d["E4"]["modelos"][maq_i]["vectores"].pop(), "vectores del detalle no son"),
            "corrida_ajena": (lambda c, d: d["E4"]["modelos"][maq_i]["vectores"][0]["por_jornada"]["6"].update(
                corrida_ref="corr-ajena@1"), "no es la corrida de su escenario"),
            # [H3] Referencias legítimas del mismo plan intercambiadas entre dos vectores.
            "corridas_intercambiadas": (intercambiar, "no es la corrida de su escenario"),
            "k20_detalle_con_resultados": (k20_sin_indicadores, "artefacto de detalle conserva resultados"),
            "pendiente_con_corrida": (sin_corrida, "sí tiene corrida registrada"),
            "realizaciones_alteradas": (lambda c, d: d["E4"]["modelos"][maq_i]["realizaciones"].update(compatibles=0),
                                        "resumen de realizaciones"),
            "k20_con_indicadores": (k20_con_indicadores, "no se conserva ningún indicador"),
            "corrida_omitida": (corrida_omitida, "no son las corridas vigentes del plan"),
            "corrida_fuera_de_base_refs": (lambda c, d: c["evaluaciones"]["E4"]["base_refs"].remove(d["E4"]["corridas"][0]),
                                           "no cita en base_refs todas las corridas"),
            "cobertura_alterada": (lambda c, d: d["E4"]["modelos"][maq_i]["cobertura_filas"].update(esperadas=121),
                                   "cobertura de filas no corresponde"),
            "alcance_alterado": (lambda c, d: d["E4"]["modelos"][maq_i].update(alcance_dominio="muestra"),
                                 "rol, hipótesis, alcance o parámetros"),
            "jornada_ajena": (lambda c, d: d["E4"]["modelos"][maq_i]["vectores"][0]["por_jornada"].update({"7": {"estado": "compatible"}}),
                              "jornadas distintas de las de la máscara"),
        }
        self.assertEqual(por_modelo(detalle)[PER], detalle["E4"]["modelos"][2])
        # Tres casos (texto None) los rechazan antes el validador C3 (corrida en `origenes`) o el esquema 0.3.0
        # (combinaciones imposibles de indicadores); la invariante del contrato es entonces una segunda
        # defensa que el registro no llega a necesitar. Los demás solo los detecta el contrato.
        for nombre, (f, texto) in casos.items():
            with self.subTest(invariante=nombre):
                r = proponer(*mutar(f), ok=False)
                codigos = {x["codigo"] for x in r["diagnosticos"]}
                if texto is None:
                    self.assertTrue(codigos & {"C3", "ESQUEMA", "SPEC008-ALCANCE"}, r["diagnosticos"])
                else:
                    self.assertTrue(any(x["codigo"] == "SPEC008-ALCANCE" and texto in x["mensaje"] for x in r["diagnosticos"]),
                                    r["diagnosticos"])
        proponer(contenido, detalle, ok=True)


# --------------------------------------------------------------------------
# E4 alterado: G04, G04b, K15 (dominio vacío); K06, K12 (R16 y R04a)
# --------------------------------------------------------------------------

class E4Alterado(BaseDiag):

    def familia_desde(self, nombre, contenido_de, huella=None, importada=False, perfiles_e4=False):
        def construir(reg):
            contenido = contenido_de(reg)
            fref = (self.fuente_importada(reg, f"fuente-{nombre}", contenido) if importada
                    else self.fuente_fixture(reg, f"fuente-{nombre}", contenido))
            rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
            perfiles = perfiles_de(self.bytes_e4(reg)) if perfiles_e4 else None
            return self.familia_e4(reg, fref, contenido, [afirmacion("af", fref, rival)], [decl_testigo("af", fref)],
                                   huella=huella, perfiles=perfiles)
        return self.instantanea(nombre, construir)

    def test_G04_dominio_vacio(self):
        reg, fam = self.familia_desde("g04", self.bytes_alterado)
        el, d, _ = self.adj(reg, fam, "af")
        c = el["contenido"]
        self.comprobar(c, d, {MAQ: ("no_cumple", [], True), PER: ("no_cumple", [], True), EMP: ("no_cumple", [], True)},
                       {"dominio_compatible_vacio": True, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": False, "realizacion_compatible": False}, "no_cumple")
        self.assertEqual({x["uso_autorizado"] for x in c["evaluaciones"].values()}, {"diagnostico_matematico"})
        self.assertEqual(c["evaluaciones"]["E1"]["estado"], "cumple")
        primera = por_modelo(d)[MAQ]["vectores"][0]["certificados"][0]["fila"]
        self.assertEqual(primera[:3], ["intervencion", 6, 0])
        self.assertIn("revisar", c["evaluaciones"]["E4"]["nota"])
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["estado"], "no_evaluado")

    def test_G04b_con_huella(self):
        reg, fam = self.familia_desde("g04b", self.bytes_alterado, huella=HUELLA_CSV)
        el, d, _ = self.adj(reg, fam, "af")
        c = el["contenido"]
        self.assertEqual(c["evaluaciones"]["E1"]["estado"], "no_cumple")
        self.assertTrue(c["dominio_compatible_vacio"])
        self.assertEqual({x["uso_autorizado"] for x in c["evaluaciones"].values()}, {"diagnostico_matematico"})

    def test_K15_fallo_con_filas_faltantes(self):
        def k15(reg):
            filas = [f for f in filas_csv(self.bytes_alterado(reg)) if f["brazo"] != "intervencion" or int(f["minuto"]) < 30]
            contenido = csv_de(filas)
            self.assertEqual(sha(contenido), SHA_K15)
            return contenido
        reg, fam = self.familia_desde("k15", k15, perfiles_e4=True)
        el, d, _ = self.adj(reg, fam, "af")
        m = por_modelo(d)
        for ref in (MAQ, PER, EMP):
            self.assertEqual((m[ref]["estado"], m[ref]["cobertura_filas"]["completa"]), ("no_cumple", False))
        self.assertTrue(el["contenido"]["dominio_compatible_vacio"])

    def test_K06_brazos_en_orden_inverso(self):
        def k06(reg):
            contenido = csv_de(list(reversed(filas_csv(self.bytes_e4(reg)))))
            self.assertEqual(sha(contenido), SHA_K06)
            return contenido
        reg, fam = self.familia_desde("k06", k06)
        el, d, _ = self.adj(reg, fam, "af")
        self.comprobar(el["contenido"], d, {MAQ: ("cumple", [0, 1], False), PER: ("no_cumple", [], True),
                                            EMP: ("cumple", [0], False)},
                       {"dominio_compatible_vacio": False, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": True, "realizacion_compatible": True}, "cumple")
        self.assertEqual({x["uso_autorizado"] for x in el["contenido"]["evaluaciones"].values()}, {"diagnostico_matematico"})

    def test_K12_crlf_empirico(self):
        def k12(reg):
            contenido = self.bytes_e4(reg).replace(b"\n", b"\r\n")
            self.assertEqual(sha(contenido), SHA_K12)
            return contenido
        reg, fam = self.familia_desde("k12", k12, huella=HUELLA_CSV, importada=True)
        el, d, _ = self.adj(reg, fam, "af")
        c = el["contenido"]
        self.assertEqual((c["evaluaciones"]["E1"]["estado"], c["origenes"][0]["origen"]), ("no_cumple", "empirico"))
        self.assertEqual({x["uso_autorizado"] for x in c["evaluaciones"].values()}, {"diagnostico_matematico"})
        self.assertEqual(por_modelo(d)[MAQ]["vectores_compatibles"], [0, 1])


# --------------------------------------------------------------------------
# C1 (sintético): G06, G06b, K21a/b/c, A06, A21
# --------------------------------------------------------------------------

class C1(BaseDiag):

    def construir(self, reg):
        contenido = self.bytes_c1()
        self.assertEqual(sha(contenido), SHA_C1)
        fref = self.fuente_fixture(reg, "fuente-pr5-c1", contenido)
        rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
        # K21c (adaptación): el testigo solo compromete `entregados` y la máscara de `entregados` es el brazo de
        # referencia, donde EMPATE coincide; sin fallo demostrado en su subconjunto, no puede acreditar compatibilidad.
        k21c = afirmacion("af-k21c", fref, rival, mascaras={"entregados": mascara(roles=("referencia",))})
        afs = [afirmacion("af-g06b", fref, rival), afirmacion("af-k21a", fref, rival), afirmacion("af-k21b", fref, rival),
               k21c, afirmacion("af-q6", fref, rival)]
        testigos = [decl_testigo("af-g06b", fref), decl_testigo("af-k21a", fref), decl_testigo("af-k21b", fref, alcance="muestra"),
                    decl_testigo("af-k21c", fref, observables=("entregados",)), decl_testigo("af-q6", fref, observables=("pendientes_fin",))]
        fam = self.familia_e4(reg, fref, contenido, afs, testigos, correr=False)
        for aid, (pref, plan) in fam["planes"].items():
            self.correr(reg, pref, plan, omitir={self.escenario(plan, EMP, 0)} if aid == "af-k21a" else ())
        return fam

    def familia(self):
        return self.instantanea("c1", self.construir)

    def test_G06_G06b(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-g06b")
        self.comprobar(el["contenido"], d, {MAQ: ("no_cumple", [], True), PER: ("cumple", [0], False),
                                            EMP: ("no_cumple", [], True)},
                       {"dominio_compatible_vacio": False, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": True, "realizacion_compatible": True}, "cumple")
        cert = por_modelo(d)[MAQ]["vectores"][0]["certificados"][0]
        self.assertEqual((cert["fila"], cert["observado"], cert["simulado"]), (["intervencion", 6, 0, "entregados"], 4, 3))
        e5 = diagnostico.evaluar_e5(d["E4"]["modelos"])
        self.assertEqual((e5["estado"], e5["alcance"]), ("cumple", "identificada_frente_a_testigos"))
        self.assertEqual(diagnostico.evaluar_e5([m for m in d["E4"]["modelos"] if m["rol"] == "rival"])["estado"],
                         "fuera_de_capacidad")  # G06

    def test_K21a_A06_testigo_pendiente_o_fallido(self):
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-k21a"]
        for fallos in (None, {self.escenario(plan, EMP, 0): ["fallo inyectado"]}):
            with self.subTest(fallido=bool(fallos)):
                el, d, r = self.adj(self.familia()[0] if fallos else reg, fam, "af-k21a", fallos)
                self.assertEqual(por_modelo(d)[EMP]["estado"], "no_evaluado")
                e5 = diagnostico.evaluar_e5(d["E4"]["modelos"])
                self.assertEqual((e5["estado"], e5["testigos_no_excluidos"]), ("parcial", [EMP]))
                self.assertIn("no es exclusión", e5["nota"])
                self.assertEqual("SPEC008-OPERACION" in r["operaciones"], bool(fallos))

    def test_K21b_testigo_muestra(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k21b")
        self.assertEqual((por_modelo(d)[EMP]["estado"], por_modelo(d)[EMP]["exclusion_exhaustiva"]), ("no_cumple", False))
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["estado"], "parcial")

    def test_K21c_testigo_con_subconjunto(self):
        """Adaptación de K21c (Q6): subconjunto estricto sin fallo demostrado; no acredita compatibilidad."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k21c")
        m = por_modelo(d)
        self.assertEqual((m[EMP]["estado"], m[EMP]["observables_testigo"]), ("parcial", ["entregados"]))
        self.assertEqual(m[EMP]["vectores"][0]["estado"], "indeterminado")
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["testigos_no_excluidos"], [EMP])

    def test_Q6_subconjunto_excluido_por_certificados(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-q6")
        m = por_modelo(d)
        self.assertEqual((m[EMP]["estado"], m[EMP]["exclusion_exhaustiva"]), ("no_cumple", True))
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["estado"], "cumple")

    def test_A21_tolerancia(self):
        def tol(reg):
            contenido = self.bytes_c1()
            fref = self.fuente_fixture(reg, "fuente-pr5-c1", contenido)
            return self.familia_e4(reg, fref, contenido, [afirmacion("af", fref, [maq(3, 1), maq(3, 2), per(3, 1)])],
                                   tolerancias=[("entregados", 1), ("pendientes_fin", 1)])
        reg, fam = self.instantanea("a21", tol)
        el, d, _ = self.adj(reg, fam, "af")
        self.assertEqual((por_modelo(d)[MAQ]["estado"], por_modelo(d)[MAQ]["vectores_compatibles"]), ("cumple", [0, 1]))


# --------------------------------------------------------------------------
# C2 (sintético, una sola rama, dos jornadas): G07, G08/K01, K02, K10, A13
# --------------------------------------------------------------------------

class C2(BaseDiag):

    def construir(self, reg):
        contenido = self.bytes_c2()
        self.assertEqual(sha(contenido), SHA_C2)
        fref = self.fuente_fixture(reg, "fuente-pr5-c2", contenido)
        m2 = {o: mascara(jornadas=(1, 2), roles=("referencia",)) for o in ("entregados", "pendientes_fin")}
        dominio = [maq(2), maq(3), per(4), per(5)]
        afs = [afirmacion("af-g08", fref, dominio, mascaras=m2),
               afirmacion("af-g07", fref, dominio, mascaras=m2),
               afirmacion("af-k02", fref, dominio, mascaras=m2, parametros="libres_por_jornada"),
               afirmacion("af-k10", fref, dominio, mascaras=m2, por_modelo={PER: "muestra"}),
               afirmacion("af-a13", fref, dominio, mascaras=m2),
               afirmacion("af-k02b", fref, dominio, mascaras=m2, parametros="libres_por_jornada"),
               afirmacion("af-k02m", fref, dominio, mascaras=m2, parametros="libres_por_jornada", por_modelo={PER: "muestra"}),
               afirmacion("af-r08", fref, dominio, mascaras=m2),
               afirmacion("af-fm", fref, dominio, mascaras={o: mascara(jornadas=(1,), roles=("referencia",))
                                                            for o in ("entregados", "pendientes_fin")})]
        fam = self.familia_e4(reg, fref, contenido, afs, jornadas={"af-g07": [1], "af-fm": [1, 2]}, correr=False)
        for aid, (pref, plan) in fam["planes"].items():
            omitir = {"af-a13": [(PER, 1, 2), (PER, 1, 1)],
                      "af-k02b": [(MAQ, 1, 2)],  # el único compatible de la jornada 2
                      "af-r08": [(MAQ, 0, 1)]}.get(aid, [])
            omitir = {self.escenario(plan, *x) for x in omitir}
            if aid == "af-fm":  # los escenarios de la jornada 2, fuera de la máscara, quedan sin correr
                omitir = {e["id"] for e in plan["escenarios"] if next(iter(e["series"].values()))["jornada"] == 2}
            self.correr(reg, pref, plan, omitir=omitir)
        return fam

    def familia(self):
        return self.instantanea("c2", self.construir)

    def test_G08_K01_certificado_por_vector(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-g08")
        self.comprobar(el["contenido"], d, {MAQ: ("no_cumple", [], True), PER: ("no_cumple", [], True)},
                       {"dominio_compatible_vacio": True, "sin_supervivientes_en_busqueda_incompleta": False,
                        "rival_compatible": False, "realizacion_compatible": False}, "no_cumple")
        m = por_modelo(d)
        # Cada vector falla en alguna jornada, con su propio certificado; ninguna fila imposible para todos.
        jornadas = {(ref, v["vector"]): sorted({c["fila"][1] for c in v["certificados"]}) for ref in (MAQ, PER)
                    for v in m[ref]["vectores"]}
        self.assertEqual(jornadas[(MAQ, 0)], [2])
        self.assertEqual(jornadas[(MAQ, 1)], [1])
        self.assertEqual(diagnostico.evaluar_e5(d["E4"]["modelos"])["estado"], "fuera_de_capacidad")

    def test_G07_jornada_sin_evaluar(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-g07")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[PER]["estado"]), ("parcial", "no_cumple"))
        self.assertEqual(el["contenido"]["evaluaciones"]["E4"]["estado"], "parcial")
        self.assertEqual(m[MAQ]["vectores"][0]["por_jornada"]["2"], {"estado": "sin_escenario"})
        obs = {o["observable_id"]: o for o in d["cobertura_filas"]["observables"]}
        self.assertEqual(obs["entregados"]["recibidas_y_no_evaluadas"], [{"brazo": "referencia", "jornada": 2, "minutos": [[0, 59]]}])
        self.assertFalse(el["contenido"]["sin_supervivientes_en_busqueda_incompleta"])
        # Las filas de la máscara recibidas y no evaluadas no están «fuera de alcance» (R13).
        self.assertEqual(d["cobertura_filas"]["filas_fuera_de_alcance"], 0)
        # Fuente con columna brazo y un solo brazo: sin brazo declarado no hay serie (SPEC-003 0.3.1).
        almacen, fuente = Almacen(reg.directorio), reg.vista().por_clave[fam["fuente"]]
        self.assertIsNone(analisis.serie_de_fuente(almacen, fuente, "pedidos_aceptados", 1))
        self.assertEqual(len(analisis.serie_de_fuente(almacen, fuente, "pedidos_aceptados", 1, "referencia")), 60)

    def test_K33_jornada_sin_escenario(self):
        """[K33, P6] Una jornada de la máscara sin escenario en el plan solo admite `sin_escenario`: una propuesta
        directa que la declara compatible (sin corrida) se rechaza con SPEC008-ALCANCE; la propuesta calculada,
        con `sin_escenario`, se admite."""
        reg, fam = self.familia()
        contenido, detalle = adjudicacion.calcular(reg, fam["cref"], "af-g07")

        def proponer(det, ok):
            cont = copy.deepcopy(contenido)
            s = Almacen(reg.directorio).guardar(json.dumps(det, sort_keys=True).encode())
            cont["artefacto"] = {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}
            el = {"id": f"adj-k33-{reg.revision}", "tipo": "adjudicacion", "motivo": "propuesta directa (K33)",
                  "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [fam["cref"], fam["fuente"]]},
                                "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                  "contenido": cont}
            clave = f"k33-{reg.revision}-{sha(json.dumps(cont, sort_keys=True).encode())[:12]}"
            r = reg.proponer(dict(MOTOR_ADJUDICACION), reg.cabecera["id"], reg.revision, clave, [el])
            self.assertEqual(r["resultado"] == "registrado", ok, r["diagnosticos"])
            return r
        d = copy.deepcopy(detalle)
        maq_m = next(m for m in d["E4"]["modelos"] if m["modelo_ref"] == MAQ)
        self.assertEqual(maq_m["vectores"][0]["por_jornada"]["2"], {"estado": "sin_escenario"})
        maq_m["vectores"][0]["por_jornada"]["2"] = {"estado": "compatible"}
        r = proponer(d, ok=False)
        self.assertTrue(any(x["codigo"] == "SPEC008-ALCANCE" and "solo se admite sin_escenario" in x["mensaje"]
                            for x in r["diagnosticos"]), r["diagnosticos"])
        proponer(detalle, ok=True)

    def test_K02_libres_por_jornada(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k02")
        m = por_modelo(d)
        self.assertEqual(m[MAQ]["estado"], "cumple")
        self.assertEqual(m[MAQ]["vectores_compatibles"], {"por_jornada": {"1": [0], "2": [1]}, "combinaciones": [[0, 1]],
                                                         "numero_combinaciones": 1})
        self.assertIn("Parámetros por jornada", m[MAQ]["nota"])
        self.assertEqual(m[PER]["estado"], "no_cumple")

    def test_K10_muestra_sin_supervivientes(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k10")
        m = por_modelo(d)
        self.assertEqual((m[PER]["estado"], m[PER]["exclusion_exhaustiva"]), ("no_cumple", False))
        self.assertEqual((el["contenido"]["sin_supervivientes_en_busqueda_incompleta"], el["contenido"]["dominio_compatible_vacio"]),
                         (True, False))

    def test_A13_pendiente(self):
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-a13")
        m = por_modelo(d)
        self.assertEqual((m[PER]["estado"], m[PER]["pendientes"]), ("parcial", [1]))
        self.assertTrue(el["contenido"]["sin_supervivientes_en_busqueda_incompleta"])
        self.assertFalse(el["contenido"]["dominio_compatible_vacio"])

    def test_R08_certificado_con_otra_jornada_sin_ejecutar(self):
        """MAQ c = 2 tiene su certificado en la jornada 2 y la jornada 1 sin corrida: el vector es incompatible,
        pero no está ejecutado. El modelo queda parcial (R08 literal) y no hay dominio vacío; con la jornada 1
        rechazada por el ejecutor, igual."""
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-r08"]
        for fallos in (None, {self.escenario(plan, MAQ, 0, 1): [{"codigo": "SPEC003-EJECUCION", "mensaje": "rechazo simulado"}]}):
            with self.subTest(fallida=fallos is not None):
                reg, fam = self.familia()
                el, d, _ = self.adj(reg, fam, "af-r08", fallos)
                m = por_modelo(d)[MAQ]
                v0 = m["vectores"][0]
                self.assertEqual((v0["estado"], v0["ejecucion"]), ("incompatible", "fallida" if fallos else "pendiente"))
                self.assertEqual(v0["por_jornada"]["2"]["estado"], "incompatible")
                self.assertEqual((m["estado"], m["exclusion_exhaustiva"]), ("parcial", False))
                # Con una realización sin ejecutar, la enumeración no se declara completa (precisión del dictamen).
                self.assertFalse(m["enumeracion_completa"])
                self.assertFalse(el["contenido"]["dominio_compatible_vacio"])
                self.assertTrue(el["contenido"]["sin_supervivientes_en_busqueda_incompleta"])

    def test_K02_libres_por_jornada_controles(self):
        """Sin valor compatible en una jornada, el modelo no cumple (aunque lo tenga en otra); y una
        realización compatible por combinación impide «sin supervivientes» aunque cada vector, como vector
        constante, tenga certificado."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k02b")
        m = por_modelo(d)[MAQ]
        self.assertEqual(m["estado"], "parcial")
        self.assertEqual(m["vectores_compatibles"]["por_jornada"], {"1": [0], "2": []})
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-k02m")
        m = por_modelo(d)
        self.assertEqual(m[MAQ]["estado"], "cumple")
        self.assertEqual([v["estado"] for v in m[MAQ]["vectores"]], ["incompatible", "incompatible"])
        self.assertEqual((el["contenido"]["realizacion_compatible"], el["contenido"]["sin_supervivientes_en_busqueda_incompleta"]),
                         (True, False))

    def test_H1_libres_por_jornada_realizaciones(self):
        """Contraejemplo del dictamen (H1). Fuente C2 con los observables de la jornada 2 vacíos en los minutos
        30–59 (no son los bytes del oráculo): θ2 = MAQ c = 2 es compatible en la jornada 1 e incompatible en la 2
        (certificado en el minuto 0); θ1 = MAQ c = 3 es incompatible en la jornada 1 e indeterminado en la 2.
        Los dos vectores compartidos tienen certificado, pero la combinación libre (θ2, θ1) sigue indeterminada:
        no hay enumeración completa (dominio finito) ni «sin supervivientes» (muestra)."""
        def construir(reg):
            filas = filas_csv(self.bytes_c2())
            for f in filas:
                if f["jornada"] == "2" and int(f["minuto"]) >= 30:
                    f["entregados"] = f["pendientes_fin"] = ""
            contenido = csv_de(filas)
            fref = self.fuente_fixture(reg, "fuente-pr5-h1", contenido)
            m2 = {o: mascara(jornadas=(1, 2), roles=("referencia",)) for o in ("entregados", "pendientes_fin")}
            dominio = [maq(2), maq(3), per(4)]
            return self.familia_e4(reg, fref, contenido, [
                afirmacion("af-h1", fref, dominio, mascaras=m2, parametros="libres_por_jornada"),
                afirmacion("af-h1m", fref, dominio, mascaras=m2, parametros="libres_por_jornada", por_modelo={MAQ: "muestra"})])
        for aid in ("af-h1", "af-h1m"):
            with self.subTest(afirmacion=aid):
                reg, fam = self.instantanea("c2h", construir)
                el, d, _ = self.adj(reg, fam, aid)
                m = por_modelo(d)
                estados = [{j: v["por_jornada"][j]["estado"] for j in ("1", "2")} for v in m[MAQ]["vectores"]]
                self.assertEqual(estados, [{"1": "compatible", "2": "incompatible"}, {"1": "incompatible", "2": "indeterminado"}])
                self.assertEqual([v["estado"] for v in m[MAQ]["vectores"]], ["incompatible", "incompatible"])
                self.assertEqual(m[MAQ]["realizaciones"], {"total": 4, "compatibles": 0, "incompatibles": 3, "indeterminadas": 1,
                                                          "ejecutadas": 4, "ejecutadas_sin_certificado": 1})
                self.assertEqual((m[MAQ]["estado"], m[MAQ]["enumeracion_completa"], m[MAQ]["exclusion_exhaustiva"]),
                                 ("parcial", False, False))
                self.assertEqual(m[PER]["realizaciones"]["ejecutadas_sin_certificado"], 0)  # el contraejemplo discrimina
                self.assertFalse(el["contenido"]["sin_supervivientes_en_busqueda_incompleta"])
                self.assertFalse(el["contenido"]["dominio_compatible_vacio"])

    def test_H3_escenarios_fuera_de_la_mascara(self):
        """[H3] El plan cubre las jornadas 1 y 2 y la máscara solo la 1: los escenarios de la jornada 2 se listan
        fuera de la máscara efectiva, no cuentan como pendientes y la adjudicación se registra. Declararlos
        dentro se rechaza."""
        reg, fam = self.familia()
        el, d, _ = self.adj(reg, fam, "af-fm")
        pref, plan = fam["planes"]["af-fm"]
        m = por_modelo(d)[MAQ]
        v0 = m["vectores"][0]
        self.assertEqual(v0["escenarios_fuera_de_mascara"], [self.escenario(plan, MAQ, 0, 2)])
        self.assertEqual(sorted(v0["por_jornada"]), ["1"])
        self.assertEqual((m["pendientes"], m["estado"]), ([], "cumple"))
        def dentro(v):
            v["escenarios"][v.pop("escenarios_fuera_de_mascara")[0]] = "pendiente"
            v["escenarios_fuera_de_mascara"] = []

        def omitidos(v):  # la lista de escenarios fuera de la máscara no puede ocultar escenarios del plan
            v["escenarios_fuera_de_mascara"] = []
        for i, alterar in enumerate((dentro, omitidos)):
            with self.subTest(control=alterar.__name__):
                c, det = copy.deepcopy(el["contenido"]), copy.deepcopy(d)
                alterar(por_modelo(det)[MAQ]["vectores"][0])
                s = Almacen(reg.directorio).guardar(json.dumps(det, sort_keys=True).encode())
                c["artefacto"] = {"localizador": f"artefactos/{s}", "sha256": s, "formato": "json"}
                prop = {"id": f"adj-prueba-fm-{i}", "tipo": "adjudicacion", "motivo": "propuesta directa",
                        "atributos": {"procedencia": {"tipo": "derivado", "derivado_de": [fam["cref"], fam["fuente"]]},
                                      "incertidumbre": {"forma": "no_aplica"}, "soporte": {"estado": "NO_APLICA"}},
                        "contenido": c}
                r = reg.proponer(dict(MOTOR_ADJUDICACION), reg.cabecera["id"], reg.revision, f"k-fm-{i}-{reg.revision}", [prop])
                self.assertTrue(r["resultado"].startswith("rechazado"), r["resultado"])
                self.assertTrue(any("dentro y fuera de la máscara" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])

    def test_Q5_fallida_precede_a_pendiente(self):
        """PER h1: jornada 1 rechazada por el ejecutor y jornada 2 sin corrida. La realización es fallida
        (estado operativo), no pendiente ni evidencia en contra."""
        reg, fam = self.familia()
        pref, plan = fam["planes"]["af-a13"]
        fallos = {self.escenario(plan, PER, 1, 1): [{"codigo": "SPEC003-EJECUCION", "mensaje": "rechazo simulado"}]}
        el, d, _ = self.adj(reg, fam, "af-a13", fallos)
        m = por_modelo(d)[PER]
        self.assertEqual((m["vectores"][1]["ejecucion"], m["fallidas"], m["pendientes"]), ("fallida", [1], []))
        self.assertEqual(m["vectores"][1]["por_jornada"], {"1": {"estado": "fallida"}, "2": {"estado": "pendiente"}})
        self.assertEqual(m["estado"], "parcial")


# --------------------------------------------------------------------------
# Observable no recibido y filas insuficientes: K03, A07, A01, A13_indeterminado, A23; limitaciones: A08
# --------------------------------------------------------------------------

class Cobertura(BaseDiag):

    def test_K03_A07_no_recibido(self):
        def k03(reg):
            filas = [{k: v for k, v in f.items() if k != "pendientes_fin"} for f in filas_csv(self.bytes_e4(reg))]
            contenido = csv_de(filas)
            self.assertEqual(sha(contenido), SHA_K03)
            fref = self.fuente_fixture(reg, "fuente-pr5-k03", contenido)
            rival = [maq(3, 1), maq(3, 2), per(3, 1), per(3, 2)]
            return self.familia_e4(reg, fref, contenido,
                                   [afirmacion("af-k03", fref, rival, observables=("pendientes_fin",)), afirmacion("af-a07", fref, rival)],
                                   [decl_testigo("af-k03", fref, observables=("pendientes_fin",)), decl_testigo("af-a07", fref)])
        reg, fam = self.instantanea("k03", k03)
        el, d, _ = self.adj(reg, fam, "af-k03")
        self.comprobar(el["contenido"], d, {MAQ: ("no_evaluado", [], False), PER: ("no_evaluado", [], False),
                                            EMP: ("no_evaluado", [], False)},
                       {k: False for k in adjudicacion.INDICADORES}, "no_evaluado")
        self.assertIn("no recibido", por_modelo(d)[MAQ]["nota"])
        # [S1, R06a] Consecuencia esperada de 0.2.3: sin el stock, entregados_total sigue siendo evaluable (180 en
        # ambos brazos, como en el contraste de r4 con r3); los agregados de pendientes quedan sin valor.
        agregados = {g: {"entregados_total": 180} for g in ("referencia:6", "intervencion:6")}
        self.assertEqual(d["agregados"], agregados)
        reg, fam = self.instantanea("k03", k03)
        el, d, _ = self.adj(reg, fam, "af-a07")
        self.comprobar(el["contenido"], d, {MAQ: ("no_evaluado", [], False), PER: ("no_cumple", [], True),
                                            EMP: ("no_evaluado", [], False)},
                       {k: False for k in adjudicacion.INDICADORES}, "parcial")
        self.assertEqual(d["agregados"], agregados)

    def test_A01_A13_A23_filas_insuficientes(self):
        """Adaptación: el modelo abstracto A del oráculo es MAQ (capacidad 2, 3 o 4 con el supuesto de
        diagnóstico); PER h1 entra en el dominio porque toda rival necesita al menos un vector. La fuente
        conserva las entradas de los 60 minutos (las necesita la corrida) y trae los observables solo en los
        minutos 0–19; el fixture A01 del oráculo omite las filas enteras, de modo que no son los mismos bytes."""
        def a01(reg):
            filas = filas_csv(self.bytes_e4(reg))
            for f in filas:
                if int(f["minuto"]) >= 20:
                    f["entregados"] = f["pendientes_fin"] = ""
            contenido = csv_de(filas)
            fref = self.fuente_fixture(reg, "fuente-pr5-a01", contenido)
            fam = self.familia_e4(reg, fref, contenido,
                                  [afirmacion("af-a01", fref, [maq(3), per(3, 1)]),
                                   afirmacion("af-a23", fref, [maq(3), maq(4), maq(2), per(3, 1)])], correr=False)
            pref, plan = fam["planes"]["af-a01"]
            self.correr(reg, pref, plan)
            pref, plan = fam["planes"]["af-a23"]
            self.correr(reg, pref, plan, omitir={self.escenario(plan, MAQ, 1)})
            return fam
        reg, fam = self.instantanea("a01", a01)
        el, d, _ = self.adj(reg, fam, "af-a01")
        m = por_modelo(d)
        self.assertEqual((m[MAQ]["estado"], m[MAQ]["vectores"][0]["estado"]), ("parcial", "indeterminado"))
        self.assertEqual((el["contenido"]["dominio_compatible_vacio"], el["contenido"]["sin_supervivientes_en_busqueda_incompleta"]),
                         (False, False))
        reg, fam = self.instantanea("a01", a01)
        el, d, _ = self.adj(reg, fam, "af-a23")
        m = por_modelo(d)
        self.assertEqual([v["estado"] for v in m[MAQ]["vectores"]], ["indeterminado", "indeterminado", "incompatible"])
        self.assertEqual([v["ejecucion"] for v in m[MAQ]["vectores"]], ["ejecutada", "pendiente", "ejecutada"])
        self.assertEqual(m[MAQ]["estado"], "parcial")
        self.assertFalse(el["contenido"]["sin_supervivientes_en_busqueda_incompleta"])

    def test_A08_limitacion_del_ejecutor(self):
        """A08: los brazos requieren entradas independientes; E4 fuera de capacidad, sin exclusión (Q4).
        Cobertura pendiente del ejecutor pareado, no una regresión completa superada."""
        reg = self.copia()
        p, pi = [6] + [0] * 59, [7] + [0] * 59
        contenido = csv_de(filas_sinteticas({("intervencion", 6): pi, ("referencia", 6): p},
                                            {("intervencion", 6): 4, ("referencia", 6): 3}))
        self.assertEqual(sha(contenido), SHA_A08)
        fref = self.fuente_fixture(reg, "fuente-pr5-a08", contenido)
        datos = self.compromiso(fref, contenido, identicas=False,
                                afirmaciones=[afirmacion("af", fref, [maq(3, 1), per(3, 1)])])
        cref = self.registrar_compromiso(reg, datos, derivado=["hip-maq@2", "hip-per@2", fref])
        r = adjudicacion.adjudicar(reg, cref, "af")
        self.assertEqual(r["resultado"], "registrado", r["diagnosticos"])
        el = reg.elemento(r["elementos"][0]["ref"])
        e4 = el["contenido"]["evaluaciones"]["E4"]
        self.assertEqual(e4["estado"], "fuera_de_capacidad")
        self.assertIn("no exclusión matemática", e4["nota"])
        self.assertFalse(set(adjudicacion.INDICADORES) & set(el["contenido"]))


# --------------------------------------------------------------------------
# Compromiso de adecuación, alcance y atribución
# --------------------------------------------------------------------------

class Compromiso(BaseDiag):

    def test_validacion_de_la_adecuacion(self):
        reg = self.copia()
        contenido = self.bytes_c1()
        fref = self.fuente_fixture(reg, "fuente-pr5-val", contenido)
        casos = {
            "sin_vectores_de_una_rival": (afirmacion("af", fref, [maq(3, 1)]), "no tiene ningún vector"),
            "vector_de_un_modelo_ajeno": (afirmacion("af", fref, [maq(3, 1), per(3, 1), {"modelo_ref": EMP,
                                          "valores": {"Capacidad maquina": 3}}]), "no es un modelo de una rival"),
            "sin_experimento": (dict(afirmacion("af", fref, [maq(3, 1), per(3, 1)]), experimento_ref=None), "experimento"),
            "vector_repetido": (afirmacion("af", fref, [maq(3, 1), maq(3, 1), per(3, 1)]), "vector repetido"),
            "dos_fuentes": (afirmacion("af", fref, [maq(3, 1), per(3, 1)]), "una sola fuente"),
        }
        otra = self.fuente_fixture(reg, "fuente-pr5-val-b", contenido)
        casos["dos_fuentes"][0]["observables"][1]["fuente_ref"] = otra
        for nombre, (a, texto) in casos.items():
            with self.subTest(caso=nombre):
                a = {k: v for k, v in a.items() if v is not None}
                datos = self.compromiso(fref, contenido, afirmaciones=[a], extra_fuentes=[otra] if nombre == "dos_fuentes" else ())
                r = self.registrar_compromiso(reg, datos, eid=f"dec-val-{nombre.replace('_', '-')}", ok=False)
                self.assertTrue(r["resultado"].startswith("rechazado"), r["resultado"])
                self.assertTrue(any(texto in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])

    def test_intervencion_sin_brazo_intervenido(self):
        """Q3: con solo el brazo de referencia en la máscara, el plan usa la referencia."""
        reg = self.copia()
        contenido = self.bytes_c1()
        fref = self.fuente_fixture(reg, "fuente-pr5-ref", contenido)
        a = afirmacion("af", fref, [maq(3, 1), per(3, 1)],
                       mascaras={o: mascara(roles=("referencia",)) for o in ("entregados", "pendientes_fin")})
        fam = self.familia_e4(reg, fref, contenido, [a], correr=False)

        def con_per(p):
            p["intervencion"] = "PER"
            for e in p["escenarios"]:
                e["intervencion"] = "PER"
                e["parametros"].update(p["modelos"][e["modelo_ref"]]["intervencion"]["valores"]["PER"])
        r = self.registrar_plan(reg, fam["cref"], fam["datos"], a, eid="plan-ref-con-per", ok=False, alterar=con_per)
        self.assertTrue(any("sin brazo intervenido" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])

    def test_H2_recibo_experimento_e_intervencion(self):
        """[H2] Con el recibo declarado, el experimento y la intervención que declara deben ser los del plan."""
        reg = self.copia()
        csv_b, json_b = self.bytes_hist(reg, CSV_HIST), self.bytes_hist(reg, JSON_HIST)
        fref = self.fuente_importada(reg, "fuente-pr5-h2", csv_b)
        recibo = json.loads(json_b)
        self.assertEqual((recibo["experiment_id"], recibo["intervencion"]), ("exp-01", "PER"))
        otro = dict(recibo, intervencion="MAQ")
        jref = self.fuente_fixture(reg, "fuente-pr5-h2-recibo", json.dumps(otro, sort_keys=True).encode(), "json")
        a = afirmacion("af", fref, [maq(3, 1), per(3, 1)])
        datos = self.compromiso(fref, csv_b, recibo_ref=jref, afirmaciones=[a])
        cref = self.registrar_compromiso(reg, datos, derivado=["hip-maq@2", "hip-per@2", fref, jref])
        r = self.registrar_plan(reg, cref, datos, a, eid="plan-h2-recibo", ok=False)
        self.assertTrue(any("recibo de la fuente declara la intervención MAQ" in x["mensaje"] for x in r["diagnosticos"]),
                        r["diagnosticos"])
        jref2 = self.fuente_fixture(reg, "fuente-pr5-h2-recibo-b", json.dumps(dict(recibo, experiment_id="exp-99"),
                                                                                sort_keys=True).encode(), "json")
        datos2 = self.compromiso(fref, csv_b, recibo_ref=jref2, afirmaciones=[a])
        cref2 = self.registrar_compromiso(reg, datos2, eid="dec-compromiso-h2b", derivado=["hip-maq@2", "hip-per@2", fref, jref2])
        r = self.registrar_plan(reg, cref2, datos2, a, eid="plan-h2-recibo-b", ok=False)
        self.assertTrue(any("es del experimento exp-99" in x["mensaje"] for x in r["diagnosticos"]), r["diagnosticos"])
        # Control positivo: el recibo histórico (exp-01, PER) corresponde al experimento y al plan.
        datos3 = self.compromiso(fref, csv_b, recibo_ref=JSON_HIST, afirmaciones=[a])
        cref3 = self.registrar_compromiso(reg, datos3, eid="dec-compromiso-h2c", derivado=["hip-maq@2", "hip-per@2", fref, JSON_HIST])
        self.registrar_plan(reg, cref3, datos3, a, eid="plan-h2-recibo-c")

    def test_limitaciones_del_ejecutor(self):
        """Q4: reloj distinto del ejecutor y estado inicial distinto de 0 son limitaciones, no exclusiones."""
        contenido = self.bytes_c1()
        datos = self.compromiso("fuente-x@1", contenido, afirmaciones=[afirmacion("af", "fuente-x@1", [maq(3, 1), per(3, 1)])])
        ctx, a = datos["contexto_comun"], datos["afirmaciones"][0]
        self.assertEqual(diagnostico.limitaciones(ctx, a, {}), [])
        reloj = copy.deepcopy(ctx)
        reloj["reloj"]["paso"] = {"valor": 2, "unidad": "minuto"}
        self.assertTrue(any("reloj" in m for m in diagnostico.limitaciones(reloj, a, {})))
        inicial = copy.deepcopy(ctx)
        inicial["estado_inicial"]["pendientes"] = 2
        self.assertTrue(any("estado inicial" in m for m in diagnostico.limitaciones(inicial, a, {})))

    def test_K14_justificacion_que_no_es_justificacion(self):
        """[PR 6] La atribución ya se registra. Su condición de la vía E4 cita como justificación una fuente, que
        no es un elemento de justificación ni una decisión: E6 se abstiene por R11.2 aunque falte el plan (la
        precedencia de R11 va antes que la vía E4 sin detalle)."""
        reg = self.copia()
        contenido = self.bytes_c1()
        fref = self.fuente_fixture(reg, "fuente-pr5-atr", contenido)
        a = dict(afirmacion("af", fref, [maq(3, 1), per(3, 1)]), tipo="atribucion", condiciones_informativas=[{
            "via": "E4", "predicado": {"brazo": "referencia", "jornada": 6, "agregado": "pendientes_maximo", "operador": ">",
                                       "valor": 0, "unidad": "pedidos"},
            "justificacion": {"ref": "fuente-e0-contrato@1",  # formato 0.2.0 del compromiso (S4)
                              "premisas": [{"premisa": "capacidad constante", "declaracion": "asumida", "ambito": "familia"}]}}])
        cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, afirmaciones=[a]),
                                         derivado=["hip-maq@2", "hip-per@2", fref])
        el, d, _ = self.adj(reg, {"cref": cref}, "af")
        ev = el["contenido"]["evaluaciones"]
        self.assertEqual((ev["E6"]["estado"], d["E6"]["paso_r11"]), ("abstencion", 2))
        self.assertIn("R11.2", ev["E6"]["nota"])
        self.assertEqual((ev["E4"]["estado"], ev["E5"]["estado"], ev["E7"]["estado"]),
                         ("no_evaluado", "fuera_de_capacidad", "cumple"))

    def test_sin_plan_no_evaluado(self):
        reg = self.copia()
        contenido = self.bytes_c1()
        fref = self.fuente_fixture(reg, "fuente-pr5-sp", contenido)
        cref = self.registrar_compromiso(reg, self.compromiso(fref, contenido, afirmaciones=[
            afirmacion("af", fref, [maq(3, 1), per(3, 1)])]), derivado=["hip-maq@2", "hip-per@2", fref])
        r = adjudicacion.adjudicar(reg, cref, "af")
        el = reg.elemento(r["elementos"][0]["ref"])
        self.assertEqual(el["contenido"]["evaluaciones"]["E4"]["estado"], "no_evaluado")
        self.assertIn("plan de diagnóstico", el["contenido"]["evaluaciones"]["E4"]["nota"])


if __name__ == "__main__":
    unittest.main()
