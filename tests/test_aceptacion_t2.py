"""Aceptación de T2/D1 (SPEC-009 0.1.1) en el PR T2-1.

Tres referencias, ninguna importada por el producto ni importada aquí como código:
- tests/t2/expectativas_d1.json: transcripción de la SPEC por el implementador (congelada antes del producto);
- oraculo/spec009_t2_d1/r1/expectativas.json: oráculo independiente de gpt-web (solo se leen sus datos);
- oraculo/spec009_t2_d1/astra_fase3/corte.py: se ejecuta en un proceso aparte y solo para lo que cubre.
"""
from __future__ import annotations

import copy
import hashlib
import itertools
import json
import subprocess
import sys
import unittest
from pathlib import Path

from buffalo_lab import proyeccion as P

RAIZ = Path(__file__).resolve().parent.parent
T2 = RAIZ / "tests" / "t2"
ORACULO = RAIZ / "oraculo" / "spec009_t2_d1"
CONTRATO = json.loads((T2 / "caso_banco_material.json").read_text(encoding="utf-8"))
EXPECTATIVAS = json.loads((T2 / "expectativas_d1.json").read_text(encoding="utf-8"))
CONV = EXPECTATIVAS["convenciones"]
CASOS = {c["id"]: c for c in EXPECTATIVAS["casos"]}
R1 = json.loads((ORACULO / "r1" / "expectativas.json").read_text(encoding="utf-8"))
R1_CASOS = {c["case"]: c for c in R1["cases"]}
TODAS = ["A0", "A1", "B3", "B4"]


# --------------------------------------------------------------------------
# Construcción de entradas del producto a partir de las expectativas
# --------------------------------------------------------------------------

def lectura(id, u, s_m, z, solicitud=None, **kw):
    base = dict(CONV["lectura_por_defecto"])
    base.update(id=id, raiz=kw.pop("raiz", id), solicitud=solicitud or f"sol-{id}", u=u, s_m=s_m, z=z)
    base.update(kw)
    return P.sellar(base)


def solicitud(id, u, s_m, regimen=None):
    return dict(id=id, u=u, s_m=s_m, regimen=regimen or CONTRATO["pregunta"]["regimen"])


def construir(e: dict):
    """Devuelve (contrato, lecturas, solicitudes, menú, presupuesto, límite) para las entradas de un caso."""
    c = copy.deepcopy(CONTRATO)
    menu, presupuesto = copy.deepcopy(c["menu"]), e.get("presupuesto", c["presupuesto"])
    c["pregunta"].update(e.get("pregunta", {}))
    if "menu" in e:
        menu = [dict(m, disponibilidad="conocida") for m in e["menu"]]
    for i, v in e.get("menu_costos", {}).items():
        next(m for m in menu if m["id"] == i)["costo"] = v
    for i, v in e.get("menu_disponibilidad", {}).items():
        next(m for m in menu if m["id"] == i)["disponibilidad"] = v
    for i, v in e.get("menu_premisas", {}).items():
        next(m for m in menu if m["id"] == i)["premisas"] = v
    lecturas, solicitudes = [], []
    crudas = list(e.get("lecturas", []))
    rep = e.get("lecturas_repetidas")
    if rep:
        crudas += [dict(rep["plantilla"], id=f"o-r{k:03d}", raiz=f"r{k:03d}") for k in range(1, rep["n"] + 1)]
    for r in crudas:
        r = dict(r)
        autorizada = r.pop("autorizada", True)
        sol = r.pop("solicitud", None)
        lec = lectura(r.pop("id"), r.pop("u"), r.pop("s_m"), r.pop("z"), **r)
        if autorizada:
            sol = sol or {"u": lec["u"], "s_m": lec["s_m"]}
            solicitudes.append(solicitud(lec["solicitud"], sol["u"], sol["s_m"], lec["regimen"]))
        lecturas.append(lec)
    solicitudes += [solicitud(s["id"], s["u"], s["s_m"]) for s in e.get("solicitudes_extra", [])]
    return c, lecturas, solicitudes, menu, presupuesto, e.get("limite_leyes")


def entregar_fija(z):
    def entregar(sol):
        return lectura(f"lec-{sol['id']}", sol["u"], sol["s_m"], z, solicitud=sol["id"], raiz=f"raiz-{sol['id']}")
    return entregar


def ejecutar(caso: dict) -> dict:
    """Ejecuta el producto sobre un caso y devuelve región, diseño y, si lo hay, el episodio."""
    c, lecs, sols, menu, pres, lim = construir(caso["entradas"])
    out = {"contrato": c, "menu": menu}
    if "episodio" in caso["entradas"]:
        ep = P.episodio(c, menu, pres, entregar_fija(caso["entradas"]["episodio"]["entrega"]["z"]), lecs, sols)
        out.update(region=ep["despues"], antes=ep["antes"], diseno=ep["diseno"], episodio=ep)
    else:
        out["region"] = P.proyectar(c, lecs, sols, limite_leyes=lim)
        out["diseno"] = P.disenar(c, out["region"], menu, pres)
    return out


# --------------------------------------------------------------------------
# Comparación con las expectativas transcritas (T2-01…T2-24 del PR T2-1)
# --------------------------------------------------------------------------

def comprobar(t: unittest.TestCase, caso: dict, out: dict):
    esp, reg, dis, ep = caso["esperado"], out["region"], out["diseno"], out.get("episodio")
    diag = {d["lectura"]: d for d in reg["diagnosticos"]}
    simples = {"F": "F", "E": "E", "S": "S", "estado": "estado", "magnitud_identificada": "magnitud_identificada",
               "testigos_E": "testigos_E", "testigos_S": "testigos_S", "certificado_vacio": "certificado_vacio",
               "conjunto_exacto_completo": "conjunto_exacto_completo",
               "evidencia_incompleta": "evidencia_incompleta", "mecanismo_identificado": "mecanismo_identificado"}
    for k, campo in simples.items():
        if k in esp:
            t.assertEqual(reg[campo], esp[k], k)
    if "cero_alcanzado" in esp:
        t.assertEqual(0 in reg["E"], esp["cero_alcanzado"])
    if "lecturas_usadas" in esp:
        t.assertEqual(len(reg["lecturas_usadas"]), esp["lecturas_usadas"])
    for i, estado in esp.get("diagnosticos", {}).items():
        t.assertEqual(diag[i]["estado"], estado, i)
    if "cobertura_pendiente" in esp:
        t.assertEqual(reg["cobertura"]["pendiente"], esp["cobertura_pendiente"])
    exc = esp.get("excluidas")
    if isinstance(exc, dict):
        t.assertEqual(sorted(reg["exclusiones"]), sorted(exc))
        for ley, v in exc.items():
            t.assertTrue(any(x["previsto"] == v["previsto"] and x["observado"] == v["observado"]
                             and x["residuo"] == v["observado"] - v["previsto"] for x in reg["exclusiones"][ley]), ley)
    elif isinstance(exc, list):
        t.assertEqual(sorted(reg["exclusiones"]), exc)
    for ley, ids in esp.get("excluida_por", {}).items():
        t.assertEqual(sorted(x["lectura"] for x in reg["exclusiones"][ley]), sorted(ids), ley)
    for i, v in esp.get("valor_original_conservado", {}).items():
        t.assertEqual(diag[i]["valor_original"], v)
    for p in esp.get("premisas_asumidas", []):
        t.assertIn(p, reg["premisas_asumidas"])
    if "no_evaluadas" in esp:
        t.assertEqual(reg["estado_ejecucion"]["no_evaluadas"], esp["no_evaluadas"])
    if esp.get("signo_identificado") is False:
        t.assertNotIn(reg["estado"], (P.SIGNO_IDENTIFICADO, P.EFECTO_NULO))
        t.assertIsNone(reg["S"])
    if "cota_fisica" in esp:
        t.assertEqual(reg["cota_fisica"]["disponible"], esp["cota_fisica"])
    if "causa_automatica" in esp:
        t.assertFalse(any("causa" in k for k in reg), "no se emite causa automática")
    # Diseño de la adquisición.
    for i, a in esp.get("acciones", {}).items():
        got = dis["acciones"][i]
        for k in ("factible", "W", "costo", "informativa"):
            if k in a:
                t.assertEqual(got[k], a[k], f"{i}.{k}")
        if "motivos" in a:
            t.assertEqual(got["motivos"], a["motivos"], i)
        if "particion" in a:
            t.assertEqual({y: c["leyes"] for y, c in got["particion"].items()}, a["particion"], i)
    for k in ("adquisicion", "recomendacion", "cooptimas", "no_evaluable"):
        if k in esp:
            t.assertEqual(dis.get(k), esp[k], k)
    if ep is None:
        for k in ("W", "costo"):
            if k in esp:
                t.assertEqual(dis[k], esp[k], k)
        if "costo_consumido" in esp:
            t.assertEqual(0, esp["costo_consumido"])
        if "parada" in esp:
            t.assertEqual(dis["adquisicion"], esp["parada"])
    else:
        for k in ("accion", "costo_consumido", "celda_realizada", "dentro_de_particion", "parada"):
            if k in esp:
                t.assertEqual(ep[k], esp[k], k)
        if "F_antes" in esp:
            t.assertEqual(out["antes"]["F"], esp["F_antes"])
        if "fisicamente_admisible" in esp:
            t.assertEqual(ep["diagnostico_lectura"]["estado"] == P.USADA, esp["fisicamente_admisible"])
        # La solicitud se registra antes de abrir la lectura, con la región previa y las predicciones.
        sol = ep["solicitud"]
        t.assertEqual(sol["region_previa_huella"], P.huella(sol["region_previa"]))
        t.assertEqual(sol["predicciones"], out["diseno"]["acciones"][sol["accion"]]["particion"])


DIRECTOS = [i for i, c in CASOS.items()
            if c["pr"] == "T2-1" and i not in ("T2-18", "T2-23", "T2-24")]


class AceptacionTranscrita(unittest.TestCase):
    """Casos de §9 transcritos en tests/t2/expectativas_d1.json."""

    def test_casos(self):
        self.assertEqual(len(DIRECTOS), 33)
        for i in DIRECTOS:
            with self.subTest(caso=i):
                comprobar(self, CASOS[i], ejecutar(CASOS[i]))

    def test_T2_18_permutacion_y_renombrado(self):
        e = CASOS["T2-18"]["entradas"]
        ren, orden = e["renombrado"], e["orden_leyes"]
        for i in e["aplicar_a"]:
            with self.subTest(caso=i):
                base = ejecutar(CASOS[i])
                c, lecs, sols, menu, pres, lim = construir(CASOS[i]["entradas"])
                fam = {l["id"]: l for l in c["familia"]}
                c["familia"] = [dict(fam[x], id=ren[x]) for x in orden]
                lecs = list(reversed(lecs))
                if "episodio" in CASOS[i]["entradas"]:
                    z = CASOS[i]["entradas"]["episodio"]["entrega"]["z"]
                    ep = P.episodio(c, menu, pres, entregar_fija(z), lecs, sols)
                    reg, dis = ep["despues"], ep["diseno"]
                    self.assertEqual(ep["accion"], base["episodio"]["accion"])
                    self.assertEqual(ep["celda_realizada"], base["episodio"]["celda_realizada"])
                else:
                    reg = P.proyectar(c, lecs, sols, limite_leyes=lim)
                    dis = P.disenar(c, reg, menu, pres)
                b = base["region"]
                self.assertEqual((reg["E"], reg["S"], reg["estado"]), (b["E"], b["S"], b["estado"]))
                self.assertEqual(reg["F"], sorted(ren[x] for x in b["F"]))
                self.assertEqual(reg["testigos_E"], {k: sorted(ren[x] for x in v) for k, v in b["testigos_E"].items()})
                self.assertEqual(sorted(reg["exclusiones"]), sorted(ren[x] for x in b["exclusiones"]))
                for x, v in b["exclusiones"].items():
                    self.assertEqual(sorted(map(json.dumps, reg["exclusiones"][ren[x]])), sorted(map(json.dumps, v)))
                bd = base["diseno"]
                self.assertEqual((dis["recomendacion"], dis["cooptimas"], dis["W"]),
                                 (bd["recomendacion"], bd["cooptimas"], bd["W"]))
                for a, acc in bd["acciones"].items():
                    self.assertEqual(dis["acciones"][a]["W"], acc["W"])
                    self.assertEqual({y: sorted(ren[x] for x in cel["leyes"]) for y, cel in acc["particion"].items()},
                                     {y: cel["leyes"] for y, cel in dis["acciones"][a]["particion"].items()})
                self.assertNotEqual(reg["familia_huella"], base["region"]["familia_huella"])

    def test_T2_23_cota_fisica_exhaustiva(self):
        n = 0
        for l, s, u in itertools.product(CONTRATO["familia"], range(7), P.NIVELES):
            z, d = P.cierre(l["f"], u, s), P.salida(l["f"], u, s)
            self.assertTrue(0 <= z <= s and d + z == s)
            n += 1
        self.assertEqual(n, CASOS["T2-23"]["esperado"]["combinaciones"])
        # La cota sigue disponible con la familia vacía, y no si se refuta una premisa física.
        c, lecs, sols, *_ = construir(CASOS["T2-09"]["entradas"])
        self.assertTrue(P.proyectar(c, lecs, sols)["cota_fisica"]["disponible"])
        c["premisas_fisicas"][0]["estado"] = "refutada"
        self.assertFalse(P.proyectar(c, lecs, sols)["cota_fisica"]["disponible"])

    def test_T2_24_empates(self):
        caso = CASOS["T2-24"]
        esp = caso["esperado"]
        out = ejecutar(caso)
        self.assertEqual((out["diseno"]["cooptimas"], out["diseno"]["W"], out["diseno"]["costo"]),
                         (esp["cooptimas"], esp["W"], esp["costo"]))
        self.assertEqual(out["diseno"]["recomendacion"], esp["cooptimas"][0])
        c, lecs, sols, menu, pres, _ = construir(caso["entradas"])
        variantes = {
            "orden_leyes_invertido": (dict(c, familia=list(reversed(c["familia"]))), menu),
            "orden_menu_invertido": (c, list(reversed(menu))),
        }
        for nombre, (cv, mv) in variantes.items():
            with self.subTest(variante=nombre):
                reg = P.proyectar(cv, lecs, sols)
                dis = P.disenar(cv, reg, mv, pres)
                self.assertEqual(sorted(dis["cooptimas"]), sorted(esp["cooptimas"]))
                self.assertEqual(reg["S"], out["region"]["S"])
                for a in esp["cooptimas"]:
                    self.assertEqual(dis["acciones"][a]["particion"], out["diseno"]["acciones"][a]["particion"])
                self.assertEqual(dis["recomendacion"], [m["id"] for m in mv if m["id"] in esp["cooptimas"]][0])

    def test_comparadores(self):
        cmp_ = EXPECTATIVAS["comparadores"]
        for esc in cmp_["escenarios"]:
            with self.subTest(presupuesto=esc["presupuesto"], s_m=esc["s_m"]):
                c = copy.deepcopy(CONTRATO)
                menu = [dict(m, s_m=esc["s_m"]) for m in c["menu"]]
                res = P.comparar(c, menu, esc["presupuesto"])
                for pol, accion in esc["accion"].items():
                    self.assertEqual(res["politicas"][pol]["accion"], accion, pol)
                if "referencia_fuera_de_presupuesto" in esc:
                    self.assertEqual(res["referencia_fuera_de_presupuesto"], esc["referencia_fuera_de_presupuesto"])
                for pol, r in res["politicas"].items():
                    for ley, rama in r["ramas"].items():
                        self.assertFalse(rama["falso_descarte"], (pol, ley))
                        self.assertFalse(rama["certificacion_falsa"], (pol, ley))


# --------------------------------------------------------------------------
# Contraste con el oráculo r1 de gpt-web (datos de su expectativas.json)
# --------------------------------------------------------------------------

ESTADOS_R1 = {"sign_open": {P.SIGNO_ABIERTO}, "sign_robust": {P.SIGNO_IDENTIFICADO, P.EFECTO_NULO},
              "family_incompatible": {P.FAMILIA_INCOMPATIBLE}, "enumeration_incomplete": {P.INCOMPLETO}}
ADQ_R1 = {"acquire": "recomendada", "question_resolved": "pregunta_resuelta",
          "family_incompatible": "revision_humana", "no_informative_feasible_action": "sin_accion_informativa"}


def contrato_r1(q, ids=TODAS, pendientes=()):
    c = copy.deepcopy(CONTRATO)
    s, ref, it = q
    c["pregunta"].update(s_q=s, referencia=ref, intervencion=it)
    fam = {l["id"]: l for l in c["familia"]}
    orden = [i for i in ids if i not in pendientes] + [i for i in ids if i in pendientes]
    c["familia"] = [fam[i] for i in orden]
    return c, (len(orden) - len(pendientes)) if pendientes else None


def filas_r1(rows):
    """Traduce las banderas de fixture de r1 a lecturas concretas que fallan la capa correspondiente."""
    lecs, sols = [], []
    for r in rows:
        extra = {"raiz": r["root"]} if "root" in r else {}
        if r.get("transport") is False:
            extra["regimen"] = "otro@1"
        lec = lectura(r["id"], r["u"], r["s"], r["z"], **extra)
        if r.get("integrity") is False:
            lec = dict(lec, z=lec["z"])
            lec["huella"] = "0" * 64
        if r.get("authorized", True):
            u, s = (r["u"], r["s"] + 1) if r.get("pertinent") is False else (r["u"], r["s"])
            sols.append(solicitud(lec["solicitud"], u, s, lec["regimen"]))
        lecs.append(lec)
    return lecs, sols


def menu_r1(actions):
    m = []
    for a in actions:
        x = dict(id=a["id"], u=a["u"], s_m=a.get("s"), costo=a.get("cost"),
                 disponibilidad="conocida" if a.get("s") is not None and a.get("feasible", False) else "desconocida")
        if not a.get("transport", False):
            x["premisas"] = [{"id": "transporte", "declaracion": "asumida", "estado": "refutada"}]
        m.append(x)
    return m


class ContrasteOraculoR1(unittest.TestCase):
    def test_manifiestos(self):
        for carpeta in ("r1", "astra_fase3"):
            for linea in (ORACULO / carpeta / "MANIFIESTO.sha256").read_text().splitlines():
                h, nombre = linea.split(maxsplit=1)
                datos = (ORACULO / carpeta / nombre.strip()).read_bytes()
                self.assertEqual(hashlib.sha256(datos).hexdigest(), h, f"{carpeta}/{nombre}")

    def test_proyecciones(self):
        casos = [c for c in R1["cases"] if c["kind"] == "projection"]
        self.assertEqual(len(casos), 19)
        for caso in casos:
            with self.subTest(caso=caso["case"]):
                inp, esp = caso["input"], caso["expected"]
                c, lim = contrato_r1(tuple(inp["q"]), pendientes=inp["pending"])
                lecs, sols = filas_r1(inp["rows"])
                reg = P.proyectar(c, lecs, sols, limite_leyes=lim)
                self.assertIn(reg["estado"], ESTADOS_R1[esp["status"]])
                self.assertEqual((reg["F"], reg["E"], reg["S"]), (esp["F"], esp["E"], esp["S"]))
                if esp["F"] is not None:
                    self.assertEqual(reg["testigos_E"], esp["effect_witnesses"])
                    self.assertEqual(reg["testigos_S"], esp["sign_witnesses"])
                    self.assertEqual(reg["delta_por_ley"], esp["delta_by_law"])
                else:
                    self.assertEqual(reg["estado_ejecucion"]["no_evaluadas"], esp["pending"])
                    self.assertEqual(reg["supervivientes_evaluadas"], esp["evaluated_survivors"]["F"])
                self.assertEqual(sorted(reg["exclusiones"]), sorted(esp["exclusions"]))
                for ley, xs in esp["exclusions"].items():
                    self.assertEqual(sorted((x["lectura"], x["previsto"], x["observado"], -x["residuo"])
                                            for x in reg["exclusiones"][ley]),
                                     sorted((x["id"], x["predicted"], x["observed"], x["residual"]) for x in xs))
                usado = {d["lectura"]: d["estado"] == P.USADA for d in reg["diagnosticos"]}
                for d in esp["diagnostics"]:
                    self.assertEqual(usado[d["id"]], d["used"], d)

    def test_adquisiciones_y_comparadores(self):
        casos = [c for c in R1["cases"] if c["kind"] == "acquisition"]
        self.assertEqual(len(casos), 14)
        for caso in casos:
            with self.subTest(caso=caso["case"]):
                inp, esp = caso["input"], caso["expected"]
                c, _ = contrato_r1(tuple(inp["q"]), ids=inp["ids"]) if inp["ids"] else contrato_r1(tuple(inp["q"]))
                menu = menu_r1(inp["actions"])
                if inp["ids"]:
                    reg = P.proyectar(c, [], [])
                else:  # familia vacía: una lectura que contradice las cuatro leyes (cierre 4 en u1).
                    lecs, sols = filas_r1([{"id": "vacia", "u": 1, "s": 6, "z": 4}])
                    reg = P.proyectar(c, lecs, sols)
                dis = P.disenar(c, reg, menu, inp["budget"])
                self.assertEqual(dis["adquisicion"], ADQ_R1[esp["status"]])
                self.assertEqual(dis["recomendacion"], esp["chosen"])
                self.assertEqual(dis["cooptimas"], esp["cooptimal"])
                for a in esp["actions"]:
                    got = dis["acciones"][a["id"]]
                    if esp["status"] in ("acquire", "no_informative_feasible_action"):
                        self.assertEqual(got["W"], a["W"], a["id"])
                        self.assertEqual({y: cel["leyes"] for y, cel in got["particion"].items()},
                                         {y: cel["F"] for y, cel in a["cells"].items()}, a["id"])
                    self.assertEqual(got["factible"], not a["reasons"], a["id"])
                cmp_ = caso["comparators"]
                pol = {"always_basal": "basal", "most_expensive_feasible": "mas_costosa_factible", "minimax": "minimax"}
                for k, p in pol.items():
                    esperado = cmp_[k]["id"] if cmp_[k] else None
                    self.assertEqual(P.elegir(p, c, reg, menu, inp["budget"]), esperado, k)

    def test_renombrado_T2_18(self):
        esp = R1_CASOS["T2-18"]
        ren = esp["input"]["rename"]
        c = copy.deepcopy(CONTRATO)
        c["familia"] = [dict(l, id=ren[l["id"]]) for l in c["familia"]]
        lecs, sols = filas_r1([{"id": "x", "u": 1, "s": 6, "z": 3}])
        reg = P.proyectar(c, lecs, sols)
        self.assertEqual((reg["F"], reg["E"], reg["S"]),
                         (esp["expected"]["F_after_z3"], esp["expected"]["E"], esp["expected"]["S"]))
        self.assertEqual(P.disenar(c, P.proyectar(c), c["menu"], 1)["recomendacion"], esp["expected"]["chosen"])

    def test_tabla_fisica_T2_23(self):
        tabla = R1_CASOS["T2-23"]["expected"]["table"]
        f = {l["id"]: l["f"] for l in CONTRATO["familia"]}
        for ley, filas in tabla.items():
            for s, fila in enumerate(filas):
                self.assertEqual([P.cierre(f[ley], u, s) for u in P.NIVELES], fila, (ley, s))


# --------------------------------------------------------------------------
# Contraste externo con corte.py de Astra (proceso aparte; solo lo que cubre)
# --------------------------------------------------------------------------

class ContrasteAstra(unittest.TestCase):
    def test_ensayo_D1(self):
        carpeta = ORACULO / "astra_fase3"
        codigo = ("import json, sys; sys.path.insert(0, sys.argv[1]); import corte; "
                  "print(json.dumps(corte.ensayo()))")
        res = subprocess.run([sys.executable, "-I", "-B", "-c", codigo, str(carpeta)], capture_output=True,
                             text=True, check=True)
        astra = json.loads(res.stdout)
        c = copy.deepcopy(CONTRATO)
        self.assertEqual(sorted([l["f"][1], l["f"][2]] for l in c["familia"]), sorted(astra["familia_inicial"]))
        self.assertEqual(P.proyectar(c)["E"], astra["delta_inicial"])
        dis = P.disenar(c, P.proyectar(c), c["menu"], 1)
        self.assertEqual(dict(peor_numero_de_signos=dis["W"], costo=dis["costo"],
                              nivel=dis["acciones"][dis["recomendacion"]]["u"]), astra["adquisicion"])
        for z, clave in ((3, "tras_cierre_3"), (5, "tras_cierre_5")):
            lecs, sols = filas_r1([{"id": "sonda", "u": 1, "s": 6, "z": z}])
            self.assertEqual(P.proyectar(c, lecs, sols)["E"], astra[clave])
        c1 = copy.deepcopy(c)
        c1["pregunta"].update(intervencion=1, s_q=1)
        self.assertEqual(P.proyectar(c1)["E"], astra["sin_excitar"])
        lecs, sols = filas_r1([{"id": "s3", "u": 1, "s": 6, "z": 3}, {"id": "s5", "u": 1, "s": 6, "z": 5}])
        self.assertEqual(len(P.proyectar(c, lecs, sols)["F"]), astra["contradiccion"])
        lecs, sols = filas_r1([{"id": "b", "u": 0, "s": 6, "z": 4}, {"id": "m", "u": 1, "s": 6, "z": 3},
                               {"id": "m2", "u": 1, "s": 6, "z": 3}])
        resultados = {json.dumps(P.proyectar(c, list(p), sols)["F"]) for p in itertools.permutations(lecs)}
        self.assertEqual(len(resultados), 1)
        self.assertEqual(astra["ordenes_verificados"], 6)


# --------------------------------------------------------------------------
# Controles dirigidos del componente (Q6, integridad, contrato)
# --------------------------------------------------------------------------

class Controles(unittest.TestCase):
    def setUp(self):
        self.c = copy.deepcopy(CONTRATO)

    def test_raices_independientes_frente_a_idempotencia(self):
        a = lectura("o1", 1, 6, 3, raiz="b")
        b = lectura("o2", 1, 6, 3, raiz="c")
        sols = [solicitud("sol-o1", 1, 6), solicitud("sol-o2", 1, 6)]
        reg = P.proyectar(self.c, [a, b, copy.deepcopy(a)], sols)
        self.assertEqual(reg["lecturas_usadas"], ["o1", "o2"])
        self.assertEqual(len(reg["diagnosticos"]), 2)

    def test_identidad_con_contenido_distinto_es_conflicto(self):
        a = lectura("o1", 1, 6, 3)
        b = lectura("o1", 1, 6, 5)
        reg = P.proyectar(self.c, [a, b], [solicitud("sol-o1", 1, 6)])
        self.assertEqual(reg["F"], TODAS)
        self.assertEqual({d["estado"] for d in reg["diagnosticos"]}, {"conflicto_de_identidad"})

    def test_huella_alterada(self):
        a = dict(lectura("o1", 1, 6, 3), z=5)
        reg = P.proyectar(self.c, [a], [solicitud("sol-o1", 1, 6)])
        self.assertEqual(reg["diagnosticos"][0]["estado"], "integridad_fallida")
        self.assertEqual(reg["F"], TODAS)

    def test_lectura_fuera_de_particion_en_episodio(self):
        ep = P.episodio(self.c, self.c["menu"], 1, entregar_fija(4))
        self.assertFalse(ep["dentro_de_particion"])
        self.assertEqual(ep["despues"]["estado"], P.FAMILIA_INCOMPATIBLE)
        self.assertEqual(ep["parada"], "revision_humana")
        self.assertEqual(ep["diseno"]["adquisicion"], "recomendada")

    def test_lectura_rechazada_en_episodio_consumo_y_sin_filtro(self):
        def entregar(sol):
            return lectura("x", sol["u"], sol["s_m"], 3, solicitud=sol["id"], unidad="kg")
        ep = P.episodio(self.c, self.c["menu"], 1, entregar)
        self.assertEqual(ep["costo_consumido"], 1)
        self.assertEqual(ep["despues"]["F"], TODAS)
        self.assertIsNone(ep["celda_realizada"])
        self.assertEqual(ep["parada"], "una_adquisicion_por_episodio")

    def test_premisa_a_verificar_en_accion_es_no_evaluable(self):
        menu = copy.deepcopy(self.c["menu"])
        menu[1]["premisas"] = [{"id": "estabilidad", "declaracion": "a_verificar", "estado": "desconocida"}]
        dis = P.disenar(self.c, P.proyectar(self.c), menu, 1)
        self.assertEqual(dis["acciones"]["u1"]["motivos"], ["transporte_sin_verificar"])
        self.assertTrue(dis["no_evaluable"])

    def test_region_incompleta_no_se_disena(self):
        reg = P.proyectar(self.c, limite_leyes=3)
        self.assertEqual(P.disenar(self.c, reg, self.c["menu"], 3)["adquisicion"], "no_evaluable")

    def test_contrato_mal_formado(self):
        for cambio in (lambda c: c["familia"].append(dict(c["familia"][0])),
                       lambda c: c["familia"][0].update(f=[2, -1, 0]),
                       lambda c: c["operador"].update(tolerancia=1),
                       lambda c: c["pregunta"].pop("s_q")):
            c = copy.deepcopy(CONTRATO)
            cambio(c)
            with self.assertRaises(P.ErrorDeContrato):
                P.proyectar(c)
        with self.assertRaises(P.ErrorDeContrato):
            P.disenar(self.c, P.proyectar(self.c), [dict(self.c["menu"][0], costo=-1)], 1)
        with self.assertRaises(P.ErrorDeContrato):
            P.proyectar(self.c, [lectura("o", 1, 6, 3, premisas=[{"id": "p", "declaracion": "x", "estado": "y"}])],
                        [solicitud("sol-o", 1, 6)])

    def test_familia_original_no_se_modifica(self):
        antes = copy.deepcopy(self.c)
        lecs, sols = filas_r1([{"id": "s", "u": 1, "s": 6, "z": 3}])
        P.episodio(self.c, self.c["menu"], 1, entregar_fija(3), lecs, sols)
        self.assertEqual(self.c, antes)


# --------------------------------------------------------------------------
# Revisión diferencial de GPT sobre c5ce817 (GPT-T2-H1…H4): controles negativos y positivos
# --------------------------------------------------------------------------

class RevisionGPT(unittest.TestCase):
    def setUp(self):
        self.c = copy.deepcopy(CONTRATO)

    def _una(self, sol, **kw):
        reg = P.proyectar(self.c, [lectura("o", 1, 6, 3, solicitud=sol["id"], **kw)], [sol])
        return reg, reg["diagnosticos"][0]

    # H1: la solicitud y la entrega deben corresponder.
    def test_H1_solicitud_que_contradice_el_contrato(self):
        for campo, valor in (("operador", "censo_antes"), ("momento", "anterior_a_salida"), ("unidad", "kg")):
            with self.subTest(campo=campo):
                reg, d = self._una(dict(solicitud("s1", 1, 6), **{campo: valor}))
                self.assertEqual(d["estado"], "solicitud_incoherente")
                self.assertEqual(reg["F"], TODAS)
        # Control positivo: declarar explícitamente lo mismo que el contrato, o heredarlo, autoriza.
        op = CONTRATO["operador"]
        reg, d = self._una(dict(solicitud("s1", 1, 6), operador=op["id"], momento=op["momento"], unidad=op["unidad"]))
        self.assertEqual((d["estado"], reg["F"]), (P.USADA, ["B3", "B4"]))

    def test_H1_premisas_de_la_solicitud(self):
        refutada = {"id": "estabilidad", "declaracion": "asumida", "estado": "refutada"}
        reg, d = self._una(dict(solicitud("s1", 1, 6), premisas=[refutada]))
        self.assertEqual((d["estado"], reg["F"]), ("no_transportable", TODAS))
        # La lectura no retira una condición de la autorización declarándola verificada.
        reg, d = self._una(dict(solicitud("s1", 1, 6), premisas=[refutada]),
                           premisas=[dict(refutada, estado="verificada")])
        self.assertEqual(d["estado"], "no_transportable")
        # Control positivo: asumida y desconocida en la solicitud permite una conclusión condicionada.
        reg, d = self._una(dict(solicitud("s1", 1, 6), premisas=[dict(refutada, estado="desconocida")]))
        self.assertEqual((d["estado"], reg["F"]), (P.USADA, ["B3", "B4"]))
        self.assertIn("estabilidad", reg["premisas_asumidas"])

    def test_H1_solicitud_del_episodio_conserva_premisas(self):
        ep = P.episodio(self.c, self.c["menu"], 1, entregar_fija(3))
        self.assertEqual(ep["solicitud"]["premisas"], self.c["menu"][1]["premisas"])
        self.assertIn("disponibilidad_material_incluida_en_costo", ep["despues"]["premisas_asumidas"])

    def test_H1_recibo_que_no_corresponde_a_la_solicitud(self):
        basal = lectura("basal", 0, 6, 4)
        previa = [solicitud("sol-basal", 0, 6)]
        for nombre, entregar in (("lectura previa", lambda sol: basal),
                                 ("otra solicitud", lambda sol: lectura("nueva", 1, 6, 3, solicitud="sol-basal"))):
            with self.subTest(caso=nombre):
                ep = P.episodio(self.c, self.c["menu"], 1, entregar, [basal], previa)
                self.assertEqual(ep["parada"], "recibo_no_corresponde")
                self.assertIsNone(ep["celda_realizada"])
                self.assertEqual(ep["despues"]["F"], TODAS)
                self.assertIn(ep["solicitud"]["id"], ep["despues"]["cobertura"]["pendiente"])
        # Control positivo: una lectura nueva de la solicitud emitida es la celda realizada.
        ep = P.episodio(self.c, self.c["menu"], 1, entregar_fija(3), [basal], previa)
        self.assertEqual((ep["celda_realizada"], ep["parada"]), ("3", "pregunta_resuelta"))

    # H2: una premisa física bloqueante impide acreditar la respuesta.
    def test_H2_premisa_fisica_bloqueante(self):
        for declaracion, estado in (("asumida", "refutada"), ("a_verificar", "refutada"), ("a_verificar", "desconocida")):
            with self.subTest(declaracion=declaracion, estado=estado):
                c = copy.deepcopy(CONTRATO)
                c["premisas_fisicas"][0].update(declaracion=declaracion, estado=estado)
                reg = P.proyectar(c, [lectura("o", 1, 6, 3)], [solicitud("sol-o", 1, 6)])
                self.assertFalse(reg["alcance"]["conclusion_autorizada"])
                self.assertEqual((reg["F"], reg["S"]), (["B3", "B4"], [-1]))  # cálculo contrafactual conservado
                self.assertFalse(reg["cota_fisica"]["disponible"])
                self.assertEqual(P.disenar(c, reg, c["menu"], 1)["adquisicion"], "no_evaluable")
                self.assertEqual(P.disenar(c, P.proyectar(c), c["menu"], 1)["adquisicion"], "no_evaluable")
                vacia = P.proyectar(c, [lectura("o", 1, 6, 4)], [solicitud("sol-o", 1, 6)])
                self.assertEqual(vacia["F"], [])
                self.assertFalse(vacia["certificado_vacio"])
                self.assertIsNone(P.episodio(c, c["menu"], 1, entregar_fija(3))["accion"])
        # Controles positivos: asumida y desconocida (supuesto del caso) o verificada.
        for estado in ("desconocida", "verificada"):
            with self.subTest(positivo=estado):
                c = copy.deepcopy(CONTRATO)
                c["premisas_fisicas"][0].update(declaracion="asumida", estado=estado)
                reg = P.proyectar(c, [lectura("o", 1, 6, 3)], [solicitud("sol-o", 1, 6)])
                self.assertTrue(reg["alcance"]["conclusion_autorizada"])
                self.assertEqual(P.disenar(c, reg, c["menu"], 1)["adquisicion"], "pregunta_resuelta")
                self.assertTrue(P.proyectar(c, [lectura("o", 1, 6, 4)], [solicitud("sol-o", 1, 6)])["certificado_vacio"])

    # H3: la región debe ser de la misma pregunta, familia y operador.
    def test_H3_region_de_otro_contrato(self):
        c1 = copy.deepcopy(self.c)
        c1["pregunta"].update(s_q=1, intervencion=1)
        cf = copy.deepcopy(self.c)
        cf["familia"] = cf["familia"][:3]
        co = copy.deepcopy(self.c)
        co["operador"]["momento"] = "otro"
        for nombre, otro in (("pregunta", c1), ("familia", cf), ("operador", co)):
            with self.subTest(distinto=nombre):
                with self.assertRaises(P.ErrorDeContrato):
                    P.disenar(self.c, P.proyectar(otro), self.c["menu"], 1)
                with self.assertRaises(P.ErrorDeContrato):
                    P.elegir("minimax", self.c, P.proyectar(otro), self.c["menu"], 1)
        # Controles positivos: cada región con su propio contrato.
        self.assertEqual(P.disenar(c1, P.proyectar(c1), c1["menu"], 1)["adquisicion"], "pregunta_resuelta")
        self.assertEqual(P.disenar(self.c, P.proyectar(self.c), self.c["menu"], 1)["recomendacion"], "u1")
        # El orden de la familia no cambia su identidad: una región de la familia permutada sigue valiendo.
        cp = dict(copy.deepcopy(self.c), familia=list(reversed(self.c["familia"])))
        self.assertEqual(P.disenar(self.c, P.proyectar(cp), self.c["menu"], 1)["recomendacion"], "u1")

    # Remanente H2/H3 (segunda revisión de GPT): la región está ligada a la física y a sus premisas.
    def test_H2_H3_region_con_otro_contexto_fisico(self):
        c2 = copy.deepcopy(self.c)
        c2["premisas_fisicas"][0]["estado"] = "refutada"
        con_lectura = P.proyectar(self.c, [lectura("o", 1, 6, 3)], [solicitud("sol-o", 1, 6)])
        for nombre, region in (("con lectura u1 z3", con_lectura), ("sin lectura", P.proyectar(self.c))):
            with self.subTest(region=nombre):
                with self.assertRaises(P.ErrorDeContrato):
                    P.disenar(c2, region, c2["menu"], 1)
                with self.assertRaises(P.ErrorDeContrato):
                    P.elegir("minimax", c2, region, c2["menu"], 1)
        cf = copy.deepcopy(self.c)
        cf["fisica"]["ley"] = "otra"
        with self.assertRaises(P.ErrorDeContrato):
            P.disenar(cf, P.proyectar(self.c), cf["menu"], 1)
        # Controles positivos: recalcular desde la evidencia con el contrato vigente, contrato intacto y premisas
        # físicas en otro orden.
        self.assertEqual(P.disenar(c2, P.proyectar(c2), c2["menu"], 1)["adquisicion"], "no_evaluable")
        self.assertEqual(P.disenar(self.c, con_lectura, self.c["menu"], 1)["adquisicion"], "pregunta_resuelta")
        cm = copy.deepcopy(self.c)
        cm["premisas_fisicas"].append({"id": "frontera_estable", "declaracion": "asumida", "estado": "desconocida"})
        cp = copy.deepcopy(cm)
        cp["premisas_fisicas"].reverse()
        self.assertEqual(P.disenar(cm, P.proyectar(cp), cm["menu"], 1)["recomendacion"], "u1")

    # H4: acciones sin stock conocido o fuera del dominio físico.
    def test_H4_disponibilidad_y_dominio_de_las_acciones(self):
        reg = P.proyectar(self.c)
        menu = [dict(self.c["menu"][1], s_m=None)]
        dis = P.disenar(self.c, reg, menu, 3)
        self.assertEqual((dis["acciones"]["u1"]["factible"], dis["acciones"]["u1"]["motivos"]),
                         (False, ["disponibilidad_desconocida"]))
        self.assertTrue(dis["no_evaluable"])
        self.assertIsNone(P.elegir("mas_costosa_factible", self.c, reg, menu, 3))
        for cambio in ({"s_m": -1}, {"u": 5}, {"s_m": "6"}, {"u": None}):
            with self.subTest(cambio=cambio):
                with self.assertRaises(P.ErrorDeContrato):
                    P.disenar(self.c, reg, [dict(self.c["menu"][1], **cambio)], 3)
                with self.assertRaises(P.ErrorDeContrato):
                    P.elegir("mas_costosa_factible", self.c, reg, [dict(self.c["menu"][1], **cambio)], 3)
        # Control positivo: la misma acción con stock conocido es factible e informativa.
        dis = P.disenar(self.c, reg, [self.c["menu"][1]], 3)
        self.assertEqual((dis["acciones"]["u1"]["factible"], dis["recomendacion"]), (True, "u1"))


if __name__ == "__main__":
    unittest.main()
