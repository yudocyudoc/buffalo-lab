"""Cuenta rápida: cuántas ventas habría que recuperar para pagar el turno y cuántas podrían estarse perdiendo.

No simula ni atribuye causas. Cierra sola si ni el techo alcanza; si no, dice qué hueco queda.
"""
import numpy as np

BLOQUE = 15


def _razon(a, b, rng, vueltas=2000):
    """Cociente de sumas por día, con intervalo por remuestreo de días."""
    i = rng.integers(0, len(a), (vueltas, len(a)))
    r = a[i].sum(1) / np.maximum(b[i].sum(1), 1e-9)
    return float(a.sum() / b.sum()), [float(q) for q in np.percentile(r, [2.5, 97.5])]


def cuenta_rapida(negocio, por_dia, semilla=0):
    """por_dia: {"tickets": (días, bloques), "entradas": igual o None}."""
    rng = np.random.default_rng(semilla)
    pico = np.array(negocio["pico"], bool)
    T = por_dia["tickets"]
    en_pico = T[:, pico].sum(1)
    lo, hi = negocio["margen_ticket"]
    # la contratación más barata que se ofrece: si ni esa se paga, ninguna
    costo = min([q["costo"] for a, q in negocio.get("opciones", {}).items() if a.startswith("contratar")], default=negocio["costo_turno"])
    necesita = [costo / hi, costo / lo]
    # nadie puede vender más de lo que una persona adicional alcanza a sacar al mejor ritmo visto
    por_persona = np.percentile(T[:, pico] / np.array(negocio["personal"]["caja"])[pico], 95)
    techo = float(por_persona * pico.sum())
    out = {
        "tickets_en_pico": round(float(en_pico.mean()), 1),
        "ventas_por_recuperar": [round(q, 1) for q in necesita],
        "como_parte_del_pico": [round(q / en_pico.mean(), 3) for q in necesita],
        "techo": round(techo, 1),
        "techo_es": "lo que otra persona podría cobrar en el pico al mejor ritmo visto, si hubiera clientes para ello",
    }
    a, b = en_pico[:len(T) // 2], en_pico[len(T) // 2:]
    z = (b.mean() - a.mean()) / np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
    out["pico_segunda_mitad_contra_primera"] = {"cambio": round(float(b.mean() / a.mean() - 1), 3), "fuera_de_lo_habitual": bool(abs(z) > 2.6)}
    if por_dia.get("entradas") is not None:
        E = por_dia["entradas"]
        valle, _ = _razon(E[:, ~pico].sum(1), T[:, ~pico].sum(1), rng)
        faltan = E[:, pico].sum(1) / valle - en_pico
        i = rng.integers(0, len(faltan), (2000, len(faltan)))
        q = np.percentile(faltan[i].mean(1), [2.5, 97.5])
        out["entran_y_no_compran_de_mas"] = {"grupos_por_dia": round(float(faltan.mean()), 1), "entre": [round(float(v), 1) for v in q],
                                             "cuidado": "también sale así si en el pico los grupos son más grandes, y no cuenta a quien no llegó a entrar"}
    if techo < necesita[0]:
        out["cierra"] = "No alcanza: ni cobrando sin parar una persona más pagaría su turno."
    else:
        out["cierra"] = None
        out["hueco"] = "No se sabe cuántos se van por la espera ni si otra persona los recuperaría."
    return out
