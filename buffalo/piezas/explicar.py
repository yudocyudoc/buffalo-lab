"""Por qué cambió: lleva las tablas al motor de `prototipos/inferencia`, sin tocarlo.

El motor pide fuentes de una en una porque cada una le cuesta. Aquí ya existen y son gratis, así que se le entregan todas las que
sabe leer antes de empezar: con caso-01 cerraba sin haber pedido la lluvia, que estaba disponible.
"""
import json
import tempfile
from pathlib import Path

import pandas as pd

from .. import cruces
from ..contexto import pregunta
from ..respuesta import Respuesta, version

ARCHIVOS = ("buffalo/piezas/explicar.py", "buffalo/cruces.py", "prototipos/inferencia")
LEE = {"comandas": "comandas", "sensor": "sensor_entrada", "contexto": "contexto"}
NO_LEE = {"turnos": "el motor no acepta turnos", "precios": "el motor no acepta precios; solo ve el importe medio del ticket", "inventario": "el motor no lo lee", "resenas": "el motor no las lee"}


def responde(ctx):
    from prototipos.inferencia import investigar as inv
    v = version(*ARCHIVOS)
    if "pos" not in ctx.inventario:
        return Respuesta("explicar", False, "no puede: faltan las ventas", ctx.periodo(), ctx.que_hizo({t: "no alcanza sin ventas" for t in ctx.inventario}), version=v,
                         falta=[pregunta("ventas", "buscar por qué cambiaron", True, "todas", "negocio")])
    pos = ctx.tabla("pos")
    inicio = pos.fecha.min()
    with tempfile.TemporaryDirectory() as c:
        c = Path(c)
        (c / "fuentes").mkdir()
        x = pos.assign(importe=pos.cantidad * pos.precio_unitario).groupby("fecha").agg(tickets=("ticket_id", "nunique"), importe=("importe", "sum"))
        x = x.reindex(pd.date_range(inicio, pos.fecha.max()).strftime("%Y-%m-%d"), fill_value=0)
        x.to_csv(c / "ventas.csv", index_label="fecha")
        for t, f in LEE.items():
            if t in ctx.inventario:
                ctx.tabla(t).to_csv(c / "fuentes" / f"{f}.csv", index=False)
        (c / "respuestas.json").write_text(json.dumps(ctx.dueno.get("encargado") or {}, ensure_ascii=False), encoding="utf-8")
        caso, responder, entregar = inv.desde_carpeta(c, inicio)
        for t, f in LEE.items():
            if t in ctx.inventario:
                caso.recibir_fuente({"accion": "entregar", "fuente": f, "costo": 0, "motivo": "ya existe y no cuesta", "para": inv.REDUCE}, entregar(f))
        r = inv.investigar(caso, responder, entregar)
    fin, reg = pos.fecha.max(), ctx.previas["registros"].datos if "registros" in ctx.previas else {}
    cr = cruces.todos(ctx, reg.get("cambio", {}).get("desde"), fin, reg.get("sin_registrar", []))
    causas = [c.replace(" (sin evaluar: no se conocen los precios)", " (el motor no lo evaluó; abajo está la fecha del cambio de precio)" if "precios" in ctx.inventario else "") if "precio" in c else c
              for c in r.get("causas_posibles_de_que_entre_menos_gente") or []]
    dice = "; ".join(f"{c['que']} ({'seguro' if c['certeza'] == 'firme' else 'posible'}, desde el {c['desde']['mejor']})" for c in r["conclusiones"]) or r["estado"]
    falta = [pregunta(q["dato"], q["motivo"], False, (), "medir") for q in r["que_medir"] if q["dato"] != "los cortes de caja" and cruces.EXISTE.get(q["dato"], ("",))[0] not in ctx.inventario]
    falta += [] if ctx.dueno.get("encargado") else [pregunta("encargado", "separar causas que en los registros se ven igual")]
    if any(q["dato"] == "los cortes de caja" for q in r["que_medir"]) and not ctx.dueno.get("cortes_caja"):
        falta.append(pregunta("cortes_caja", "saber si en ese tramo faltó registrar o faltó dinero"))
    motivos = {**NO_LEE, "inventario": "el motor no lo lee y no dice por qué viene menos gente"}
    return Respuesta("explicar", True, dice[0].upper() + dice[1:] + f". Quedan {len(r['explicaciones_en_pie'])} explicaciones que los registros no separan.", [inicio, fin], ctx.que_hizo(motivos),
                     descuenta=["día de la semana"] + (["lluvia", "festivos"] if "contexto" in ctx.inventario else []), no_descuenta=["precios", "turnos"] + ([] if "contexto" in ctx.inventario else ["lluvia", "festivos"]),
                     datos={"conclusiones": r["conclusiones"], "en_pie": r["explicaciones_en_pie"], "causas_posibles": causas, "cruces": cr, "observado": r["observado"],
                            "no_se_puede_saber": r["no_se_puede_saber"], "pedidas_sin_respuesta": r["pedidas_sin_respuesta"]},
                     falta=falta, azar={"semilla": 0, "repeticiones": cruces.SORTEOS}, version=v)
