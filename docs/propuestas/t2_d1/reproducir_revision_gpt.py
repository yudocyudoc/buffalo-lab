"""Reproduce H1–H4 de la revisión de GPT sobre el candidato del checkout actual."""
import copy, json, sys
sys.path.insert(0, ".")
from buffalo_lab import proyeccion as P
c0 = json.load(open("tests/t2/caso_banco_material.json"))
def lec(id, u, s, z, sol, **kw):
    d = dict(id=id, raiz=id, solicitud=sol, u=u, s_m=s, z=z, operador="censo_stock_final", momento="posterior_a_salida",
             unidad="pieza", regimen="equipo-y-canal-estables@1", clase="sintetica_de_desarrollo", premisas=[]); d.update(kw)
    return P.sellar(d)
def run(nombre, f):
    try: print(nombre, "->", json.dumps(f(), ensure_ascii=False))
    except Exception as e: print(nombre, "-> excepción", type(e).__name__, e)
c = copy.deepcopy(c0)
# H1a: solicitud con operador/momento/unidad distintos
sol = dict(id="s1", u=1, s_m=6, regimen="equipo-y-canal-estables@1", operador="censo_antes", momento="anterior_a_salida", unidad="kg")
run("H1a solicitud contradice contrato", lambda: (lambda r: [r["F"], r["diagnosticos"][0]["estado"]])(P.proyectar(c, [lec("o", 1, 6, 3, "s1")], [sol])))
# H1b: solicitud con premisa refutada
sol = dict(id="s1", u=1, s_m=6, regimen="equipo-y-canal-estables@1", premisas=[{"id": "estabilidad", "declaracion": "asumida", "estado": "refutada"}])
run("H1b premisa refutada en la solicitud", lambda: (lambda r: [r["F"], r["diagnosticos"][0]["estado"]])(P.proyectar(c, [lec("o", 1, 6, 3, "s1")], [sol])))
# H1c: episodio que devuelve una lectura basal previa autorizada
prev = lec("basal", 0, 6, 4, "sol-basal"); sb = dict(id="sol-basal", u=0, s_m=6, regimen="equipo-y-canal-estables@1")
run("H1c recibo de otra solicitud", lambda: (lambda e: [e["accion"], e["celda_realizada"], e["dentro_de_particion"], e["parada"]])(
    P.episodio(c, c["menu"], 1, lambda s: prev, [prev], [sb])))
# H2
c2 = copy.deepcopy(c0); c2["premisas_fisicas"][0]["estado"] = "refutada"
r = P.proyectar(c2, [lec("o", 1, 6, 3, "s1")], [dict(id="s1", u=1, s_m=6)])
run("H2 refutada", lambda: [r["F"], r["S"], r["estado"], r["cota_fisica"]["disponible"], P.disenar(c2, r, c2["menu"], 1)["adquisicion"]])
c2b = copy.deepcopy(c0); c2b["premisas_fisicas"][0].update(declaracion="a_verificar", estado="desconocida")
r = P.proyectar(c2b)
run("H2 a_verificar/desconocida", lambda: [r["estado"], P.disenar(c2b, r, c2b["menu"], 1)["adquisicion"]])
# H3
c1 = copy.deepcopy(c0); c1["pregunta"].update(s_q=1, intervencion=1)
run("H3 región de otra pregunta", lambda: P.disenar(c0, P.proyectar(c1), c0["menu"], 1)["adquisicion"])
# H4
for nombre, cambio in (("s_m=None", dict(s_m=None)), ("s_m=-1", dict(s_m=-1)), ("u=5", dict(u=5))):
    run(f"H4 {nombre}", lambda cambio=cambio: (lambda d: [d["acciones"]["u1"][k] for k in ("factible", "motivos", "W")] + [d["no_evaluable"] if "no_evaluable" in d else None])(
        P.disenar(c0, P.proyectar(c0), [dict(c0["menu"][1], **cambio)], 3)))
    run(f"H4 {nombre} comparador", lambda cambio=cambio: P.elegir("mas_costosa_factible", c0, P.proyectar(c0), [dict(c0["menu"][1], **cambio)], 3))
