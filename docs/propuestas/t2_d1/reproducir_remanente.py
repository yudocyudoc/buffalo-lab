"""Reproduce el remanente H1 × T2-21 (reentrega idéntica tras emitir la solicitud). Uso: python reproducir_remanente.py RAIZ"""
import copy, json, shutil, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, sys.argv[1]); sys.path.insert(0, str(Path(sys.argv[1]) / "tests"))
from buffalo_lab import registro_proyeccion as RP
from buffalo_lab.registro import Registro
import test_persistencia_t2 as T
class X(T.RevisionGPT_T2P):
    def runTest(self): pass
x = X(); x.setUp()
reg = x.nuevo(); x.anticipada(reg)
cuerpo = reg.elemento("lec-anticipada@1")["contenido"]["cuerpo"]
rev, h = reg.revision, reg.hash_estado
original = reg.lotes[reg.revision_de["lec-anticipada@1"] - 1]["recibo"]
inc = RP.incorporar_lectura(reg, T.IMPORTADOR, T.CREF, copy.deepcopy(cuerpo))
rev_tras_reentrega, h_tras = reg.revision, reg.hash_estado
p = RP.registrar_proyeccion(reg, T.CREF)
res = reg.elemento(p["ref"])["contenido"]["resultado"] if p["ref"] else None
rec = RP.reconstruir(Registro.abrir(reg.directorio))
print(json.dumps(dict(
    nuevo_evento=inc["nuevo_evento"], ref=inc["ref"], mismo_recibo=inc["recibo"] == original,
    reentrega_cambia_el_expediente=(rev_tras_reentrega, h_tras) != (rev, h),
    F=res and res["F"], diagnosticos=res and [(d["lectura"], d["estado"]) for d in res["diagnosticos"]],
    pendiente=res and res["cobertura"]["pendiente"], reabierto_F=rec["calculo"]["F"]), ensure_ascii=False, indent=1))
shutil.rmtree(x.tmp, ignore_errors=True)
