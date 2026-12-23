"""Buffalo, la regla y mantener en negocios de mentira del mismo autor. Sirve para encontrar fallos y límites; no valida nada.

    python -m prototipos.contratacion.sdsc.medir 0 24 salida.jsonl [miran]

`miran`: además entrega a Buffalo cuántos miran la fila y siguen de largo, que SDSC no da, para saber cuánto depende de ese dato.
"""
import json
import sys
import tempfile
from multiprocessing import Pool

from . import adaptador, correr, simulado

TOLERA = 0.25 * 78          # turnos


def _que_ve_la_puerta(mundo):
    class ConMiran(adaptador.NegocioSDSC):
        def _negocio(self, p):
            super()._negocio(p)
            self.negocio["no_mide_desistir"] = False

        def _conteos(self, fechas):
            return {d: {**q, "miran": mundo.miran[d]} for d, q in super()._conteos(fechas).items()}
    return ConMiran


def uno(semilla, miran=False):
    with simulado.Servidor(semilla) as s:
        n = s.negocio
        verdad = simulado.valores(n)
        negocio, situacion = n.negocio, n._v["situacion"]
    tope = negocio["espera_extra_aceptable"]
    mejor = max(q["gana"] for q in verdad if q["espera_extra"] <= tope)
    out = {"semilla": semilla, "situacion": situacion, "costo_turno": negocio["costo_turno"], "mejor": mejor,
           "opciones": [[_nombre(q["opcion"]), round(q["gana"]), round(q["espera_extra"], 2)] for q in verdad]}
    for estrategia in ("buffalo",) if miran else ("buffalo", "regla"):
        with simulado.Servidor(semilla) as s, tempfile.TemporaryDirectory() as carpeta:
            e = correr.correr(s.url, simulado.CLAVE, carpeta, estrategia, _que_ve_la_puerta(s.negocio) if miran else adaptador.NegocioSDSC)
        q = next(q for q in verdad if q["opcion"] == e["opcion"])
        pierde = mejor - q["gana"]
        decide = e["conclusion"] not in ("falta_evidencia", "sin_modelo")
        nota = e["conclusion"] if not decide else "mala" if q["espera_extra"] > tope else "exacta" if pierde < 1 else "tolerada" if pierde <= TOLERA * negocio["costo_turno"] else "mala"
        out[estrategia] = {"conclusion": e["conclusion"], "opcion": _nombre(e["opcion"]), "nota": nota, "deja_de_ganar": round(pierde), "gana": round(q["gana"]),
                           "gastado": e["gastado"], "observar": e.get("pesos_de_observar"), "alcanza": e.get("alcanza_para_decidir"), "avisos": e["supuestos_y_avisos"],
                           "umbrales": (e["sensibilidad_miran"] or {}).get("umbrales") if estrategia == "buffalo" else None, "aplico": [d["accion"] for d in e["diario"] if d["paso"] in ("comparacion", "aplicar") and "accion" in d]}
    return out


def _nombre(q):
    return q and " ".join(str(v) for v in q.values())


def _con_miran(semilla):
    return uno(semilla, True)


if __name__ == "__main__":
    with Pool(4) as p, open(sys.argv[3], "w", encoding="utf-8") as f:
        for r in p.imap_unordered(_con_miran if sys.argv[4:] == ["miran"] else uno, range(int(sys.argv[1]), int(sys.argv[2]))):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
