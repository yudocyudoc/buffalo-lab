"""Reproduce GPT-T2P-H1..H3 sobre el checkout indicado. Uso: python reproducir.py RAIZ_REPO"""
import copy, json, sys, tempfile, shutil
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, str(Path(sys.argv[1]) / "tests"))
from buffalo_lab import proyeccion as P, registro_proyeccion as RP
from buffalo_lab.registro import Registro
import test_persistencia_t2 as T
salida = {}
def nuevo(contrato=None, actor=T.PERSONA):
    d = Path(tempfile.mkdtemp()) / "exp"
    reg = Registro.crear(d, "t2-d1", "x", T.MADUREZ)
    rec = RP.registrar_contrato(reg, actor, T.CID, contrato or T.CONTRATO)
    return reg
# H1
reg = nuevo()
p0 = RP.registrar_proyeccion(reg, T.CREF)["ref"]
c0 = reg.elemento(p0)["contenido"]
sol = P.solicitud_para(T.CONTRATO, c0["resultado"], c0["diseno"], T.CONTRATO["menu"]); sol["id"] = f"{T.CID}.sol-u1-1"
inc = RP.incorporar_lectura(reg, T.IMPORTADOR, T.CREF, T.lectura_para(sol, z=3, id="lec-anticipada", raiz="raiz-anticipada"))
p1 = RP.registrar_proyeccion(reg, T.CREF)
r1 = reg.elemento(p1["ref"])["contenido"]["resultado"]
s = RP.registrar_solicitud(reg, p1["ref"])
p2 = RP.registrar_proyeccion(reg, T.CREF)
r2 = reg.elemento(p2["ref"])["contenido"]["resultado"] if p2["ref"] else None
rec = RP.reconstruir(Registro.abrir(reg.directorio))
salida["H1"] = dict(lectura_registrada=inc["ref"], solicitud_ref_en_lectura=reg.elemento(inc["ref"])["contenido"].get("solicitud_ref"),
    p1_F=r1["F"], p1_diag=[d["estado"] for d in r1["diagnosticos"]], solicitud=s["ref"],
    p2_F=r2 and r2["F"], p2_diag=r2 and [d["estado"] for d in r2["diagnosticos"]], p2_cobertura=r2 and r2["cobertura"],
    reabierto_F=rec["calculo"]["F"], reabierto_estado=rec["calculo"]["estado"], diagnosticos=rec["diagnosticos"])
# H2A
reg = nuevo(actor=T.LLM)
rA = RP.reconstruir(reg, T.CREF)
c = copy.deepcopy(T.CONTRATO); c["pregunta"].update(s_q=1, intervencion=1)
regb = nuevo(c, actor=T.LLM); rB = RP.reconstruir(regb, T.CREF)
salida["H2A"] = dict(admision=rA["admision_contrato"], autorizada=rA["autorizacion"]["conclusion_autorizada"], recomendacion=rA["adquisicion"]["recomendacion"],
    signo0_admision=rB["admision_contrato"], signo0_estado=rB["calculo"]["estado"], signo0_autorizada=rB["autorizacion"]["conclusion_autorizada"])
# H2B
reg = nuevo(); ep = RP.episodio_registrado(reg, T.CREF, lambda s: T.lectura_para(s, "A1"), T.IMPORTADOR)
el = {k: v for k, v in reg.elemento(T.CREF).items() if k not in ("version", "registrado_en", "autor", "admision")}
el["contenido"] = dict(copy.deepcopy(T.CONTRATO), presupuesto=3)
v2 = reg.proponer(T.PERSONA, reg.cabecera["id"], reg.revision, "v2", [el])["resultado"]
cache = RP.registrar_proyeccion(reg, T.CREF)
ep2 = RP.episodio_registrado(reg, T.CREF, lambda s: T.lectura_para(s, "A1"), T.IMPORTADOR)
rB2 = RP.reconstruir(reg, T.CREF)
salida["H2B"] = dict(v2=v2, cache=cache, episodio2_parada=ep2["parada"], reconstruir_autorizada=rB2["autorizacion"]["conclusion_autorizada"],
    al_dia=rB2["proyeccion_registrada_al_dia"], admision=rB2["admision_contrato"], diagnosticos=rB2["diagnosticos"])
# H3
reg = nuevo(); ep = RP.episodio_registrado(reg, T.CREF, lambda s: T.lectura_para(s, "A1"), T.IMPORTADOR)
alt = copy.deepcopy(ep["recibo_lectura"]); alt["elementos"][0]["admision"] = "admitido"
ops = reg.directorio / "operaciones.jsonl"; ls = ops.read_text().splitlines()
i = next(n for n, l in enumerate(ls) if '"tipo": "lectura"' in l and '"lote"' in l)
op = json.loads(ls[i]); op["recibo"]["elementos"][0]["admision"] = "admitido"; ls[i] = json.dumps(op, ensure_ascii=False, sort_keys=True)
ops.write_text("\n".join(ls) + "\n")
salida["H3"] = dict(verificar_recibo_alterado=RP.verificar_recibo(reg, alt),
    reconstruir_tras_alterar_archivo=RP.reconstruir(Registro.abrir(reg.directorio))["diagnosticos"])
print(json.dumps(salida, ensure_ascii=False, indent=1, default=str))
