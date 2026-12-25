"""¿Conviene contratar? Lleva las tablas a `prototipos/contratacion`, sin tocarlo, y devuelve qué evaluó y qué le falta.

Los tiempos de cobro y preparación y la fila del pico se sacan de comandas y sensor antes de empezar: la pieza los pedía como mediciones
nuevas. Lo que ningún registro dice es cuántos ven la fila y se van; eso se devuelve como dato crítico.
"""
import numpy as np
import pandas as pd

from . import caja_y_barra as cb
from ..contexto import pregunta
from ..respuesta import Respuesta, version

ARCHIVOS = ("buffalo/piezas/contratar.py", "buffalo/piezas/caja_y_barra.py", "prototipos/contratacion")
ABRE, CIERRA, B = 7, 20, 52
OPCIONES = ("contratar para caja", "contratar para barra")
NOMBRE = {"contratar_caja": OPCIONES[0], "contratar_barra": OPCIONES[1], "mover_a_caja": "una persona de barra a caja", "mover_a_barra": "una persona de caja a barra"}
# lo que la pieza dice que podría invertir la decisión -> (cómo se dice, quién puede contestarlo)
DEPENDE = {"quienes_miran": ("cuántos ven la fila y siguen de largo", "medir"), "cambio_entorno": ("si el pico seguirá como en los registros", "probar"),
           "espera_aleja": ("cuántos clientes volverían si se espera menos", "probar"), "encargado_ajusta": ("si al bajar la fila se recortaría gente", "dueño"),
           "fatiga": ("si el equipo aguanta con más clientes", "probar")}
MEDIR = {"contar_salidas": "cuántos se van de la fila o la ven y siguen de largo", "contar_fila": "cuánta gente hay formada en el pico", "cronometrar": "cuánto tardan un cobro y una preparación"}
MOTIVOS = {"contexto": "compara días iguales de la semana; no lee el clima", "precios": "usa el margen que dé el dueño", "inventario": "no lo lee", "resenas": "no las lee"}


class Caso:
    """El contrato de `prototipos/contratacion/CONTRATO.md` con lo que hay en las tablas. No inventa mediciones: devuelve None."""

    def __init__(self, T, dueno, desde, hasta):
        self.T, self.dueno, self.desde, self.hasta, self.pidio = T, dueno, desde, hasta, []
        t = T["turnos"]
        t = t[(t.fecha >= desde) & (pd.to_datetime(t.fecha).dt.dayofweek < 6)]
        hora = lambda x: int(round(pd.to_timedelta(x + ":00").total_seconds() / 900))
        personal, dias = {k: np.zeros(B) for k in ("caja", "barra")}, t.fecha.nunique()
        for (_, p), g in t[t.persona_id != "suplente"].groupby(["persona_id", "puesto"]):
            if len(g) >= dias / 2:
                personal[p][max(hora(g.entrada.mode()[0]) - ABRE * 4, 0):hora(g.salida.mode()[0]) - ABRE * 4] += 1
        a, z = dueno["hora_pico"]
        pico = np.zeros(B, bool)
        pico[int((a - ABRE) * 4):int((z - ABRE) * 4)] = True
        self.negocio = {"pregunta": "¿Conviene contratar a otra persona en el pico?", "pico": pico.tolist(), "personal": {k: np.maximum(v, 1).tolist() for k, v in personal.items()},
                        "turno_movible": None, "horas_minimas_turno": 4, "costo_turno": float(dueno["costo_turno"]), "margen_ticket": [float(v) for v in dueno["margen_ticket"]],
                        "costo_observar_dia": float(dueno.get("costo_observar_dia") or 0), "espera_extra_aceptable": float(dueno.get("espera_extra_aceptable", np.inf)), "no_mide_desistir": True}

    def registros(self):
        p = self.T["pos"]
        p = p[(p.fecha >= self.desde) & (pd.to_datetime(p.fecha).dt.dayofweek < 6)]
        k = p.groupby("ticket_id").agg(fecha=("fecha", "first"), hora=("hora", "first"))
        j = ((pd.to_timedelta(k.hora + ":00").dt.total_seconds() - ABRE * 3600) // 900).astype(int).clip(0, B - 1)
        dias = sorted(k.fecha.unique())
        X = np.zeros((len(dias), B))
        np.add.at(X, (k.fecha.map({d: i for i, d in enumerate(dias)}).values, j.values), 1)
        w = pd.to_datetime(pd.Series(dias)).dt.dayofweek.values
        normal = np.array([np.median(X[w == q].sum(1)) for q in w])
        bien = X.sum(1) >= .5 * normal
        for d in self.dueno.get("_dias_sin_registrar", []):
            bien &= np.array([not d[0] <= q <= d[1] for q in dias])
        s = self.T["sensor"]
        e = s.groupby(["fecha", ((pd.to_timedelta(s.hora + ":00").dt.total_seconds() - ABRE * 3600) // 900).astype(int)]).entradas.sum().unstack(fill_value=0)
        E = e.reindex(index=dias, columns=range(B), fill_value=0).values.astype(float)
        self.dias_usados = int(bien.sum())
        return {"tickets": X[bien], "entradas": E[bien], "dia_semana": w[bien], "pedidos": self.T["comandas"].query("fecha >= @self.desde").groupby("ticket_id").size().tolist()}

    def ya_medido(self):
        """Lo que la pieza pediría medir y ya está en comandas y sensor, con la forma del contrato."""
        c, s, a, z = self.T["comandas"], self.T["sensor"], *self.dueno["hora_pico"]
        cobro = cb.cobros_sin_ocio(c, self.T["pos"], s, hasta=self.hasta) / 60
        prep = cb.preparaciones(c, self.desde, self.hasta).s.values / 60
        seg = lambda h: pd.to_timedelta(h).dt.total_seconds()
        entre = lambda t, h: t[(t.fecha >= self.desde) & (pd.to_datetime(t.fecha).dt.dayofweek < 6) & (h[t.index] >= a * 3600) & (h[t.index] < z * 3600)]
        fila = entre(s, seg(s.hora + ":00")).groupby("fecha").personas_en_fila.mean()
        k = entre(c, seg(c.hora_emision))
        x = k[cb.sola(c)[k.index]]
        espera = float((seg(x.hora_cierre) - seg(x.hora_emision)).mean()) / 60
        pend = k.groupby("fecha").size() * espera / ((z - a) * 60)                    # Little: bebidas por minuto por lo que tarda cada una
        dias = fila.index.intersection(pend.index)
        out = {}
        if len(cobro) >= 30 and len(prep) >= 30:
            out["cronometrar"] = {"cobro": cobro.tolist(), "preparacion": prep.tolist()}
        if len(dias) >= 6:
            out["contar_fila"] = [{"formados": float(fila[d]), "pendientes": float(pend[d])} for d in dias]
        return out

    def preguntar(self, clave):
        return {True: "sí", False: "no"}.get(self.dueno.get(clave), "no sé")

    def observar(self, fuente, dias=3):
        self.pidio.append(fuente)
        return None


def responde(ctx):
    v = version(*ARCHIVOS)
    del_dueno = {"margen_ticket": "saber cuántos tickets pagan el turno", "costo_turno": "comparar lo que cuesta con lo que deja", "hora_pico": "saber cuándo haría falta la persona"}
    faltan = [pregunta(k, p, True, OPCIONES) for k, p in del_dueno.items() if ctx.dueno.get(k) is None]
    hacen = ("pos", "comandas", "sensor", "turnos")
    faltan += [pregunta(t, "saber cuánta gente llega y quién atiende", True, OPCIONES, "negocio") for t in hacen if t not in ctx.inventario]
    motivos = MOTIVOS
    if faltan:
        lista = ", ".join(f["dato"] for f in faltan)
        return Respuesta("contratar", False, f"no puede decir si conviene contratar: falta {lista}", ctx.periodo(), ctx.que_hizo({t: motivos.get(t, "no se abrió: antes falta " + lista) for t in ctx.inventario}), falta=faltan, version=v)
    from prototipos.contratacion import investigar as inv
    T = {t: ctx.tabla(t) for t in hacen}
    fin = T["pos"].fecha.max()
    reg = ctx.previas["registros"].datos if "registros" in ctx.previas else {}
    ocho = (pd.Timestamp(fin) - pd.Timedelta(days=55)).strftime("%Y-%m-%d")
    desde = max(ocho, reg.get("cambio", {}).get("completo_desde", ocho))
    c = Caso(T, {**ctx.dueno, "_dias_sin_registrar": [(t["desde"], t["hasta"]) for t in reg.get("sin_registrar", [])]}, desde, fin)
    x = inv.Investigacion(c, 0)
    x.empezar()
    ya = c.ya_medido()
    for f, dato in ya.items():                                  # lo que hace `usar`, sin cobrar días ni observadores: nadie salió a medir
        x.usadas.append(f)
        x._incorpora(f, f, dato)
    x.buscar_evidencia()
    x.proyectar()
    d = x.decision
    evaluo = {NOMBRE.get(a, a): q for a, q in d.get("tabla", {}).items() if a != "nada"}
    vetadas = [NOMBRE.get(a, a) for a, q in d.get("tabla", {}).items() if q.get("vetada")]
    abiertas = [a for a in evaluo if a not in vetadas] or list(OPCIONES)
    falta = [pregunta(MEDIR.get(f, f), "sin contarlo no se sabe si alguien se va por la espera", True, abiertas, "medir") for f in dict.fromkeys(c.pidio)]
    for q in d.get("depende_de", []):
        dato, quien = DEPENDE.get(q["de"], (q["de"].replace("_", " "), "probar"))
        otra = NOMBRE.get(q.get("convendria"), q.get("convendria"))
        falta.append(pregunta(dato, q["por_que"], True, sorted({*abiertas, *([otra] if otra in evaluo else [])}), quien))
    if ctx.dueno.get("espera_extra_aceptable") is None:
        falta.append(pregunta("espera_extra_aceptable", "descartar cambios que alarguen demasiado la espera"))
    propone, contra = [], []
    if d["conclusion"] == "cambiar":
        propone = [NOMBRE.get(d["accion"], d["accion"])]
    if d["conclusion"] in ("nada_compensa", "conviene_mantener") and d["alcanza_para_decidir"]:
        contra = list(evaluo)
    contra += [a for a in vetadas if a not in contra]            # alargan la espera más de lo que el dueño acepta
    dice = {"cambiar": f"Con lo que hay convendría {propone[0] if propone else ''}", "nada_compensa": "Ningún cambio de personal compensa", "conviene_mantener": "Conviene dejar el personal como está",
            "falta_evidencia": "Con lo que hay no se puede decir si conviene contratar", "sin_modelo": "Ningún modelo reproduce lo medido; no se puede opinar"}[d["conclusion"]]
    n = x.cuenta["ventas_por_recuperar"]
    dice += f". Una persona más se paga con {n[0]:.0f} a {n[1]:.0f} tickets de más al día; hoy hay {x.cuenta['tickets_en_pico']:.0f} en el pico"
    return Respuesta("contratar", d["conclusion"] != "sin_modelo", dice + ".", [desde, fin], ctx.que_hizo(motivos), descuenta=["día de la semana"], no_descuenta=["lluvia", "festivos"],
                     datos={"conclusion": d["conclusion"], "cuenta": x.cuenta, "explicaciones_en_pie": x.en_pie(), "dias_usados": c.dias_usados, "sacado_de_los_registros": sorted(ya), "descartadas": x.descartados}, evaluo=evaluo, propone=propone, desaconseja=contra,
                     falta=falta, azar={"semilla": 0, "repeticiones": inv.CANDIDATOS}, version=v)
