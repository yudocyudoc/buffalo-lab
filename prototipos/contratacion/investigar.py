"""Recorrido completo de una investigación de contratación, sin modelo de lenguaje.

    python -m prototipos.contratacion.investigar 1 carpeta            # hasta fijar la primera proyección
    python -m prototipos.contratacion.investigar 1 carpeta --aplicar  # aplica lo fijado, compara, revisa y fija lo siguiente

La primera orden termina con `proyeccion_1.json` escrita. La segunda se niega a seguir si ese archivo cambió, y se repite hasta
que no quede nada que aplicar.
"""
import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import numpy as np

from . import clientes, cuenta, decidir, informe, modelos, puerta, revision
from .modelos import CAE_SI, RIVALES, Candidatos, cuesta

CANDIDATOS = 2048
MINIMO_EN_PIE = 512          # umbral ESS_op < M_op / 4 para rejuvenecimiento SMC
BUSQUEDAS = 5                # compatibilidad histórica
MINIMO_SEGUIMIENTO = 6       # con menos días, los tickets no enseñan nada y el cambio solo se recomienda
DIAS_CONTAR = 6              # días de conteo después de aplicar, si pagan lo que cuestan
DIAS_COMPROBAR = 3           # los que hacen falta, aunque no lo paguen, para ver si la espera bajó
FUENTES = {
    "contar_fila": "contar cada 5 minutos, tres picos, los grupos formados y los pedidos pendientes",
    "contar_salidas": "contar en tres picos los grupos que dejan la fila y los que miran desde la puerta y siguen de largo",
    "cronometrar": "cronometrar 40 cobros y 40 preparaciones",
}


@dataclass
class Evidencia:
    """Compatibilidad para inyectar evidencia externa en pruebas unitarias."""
    nombre: str
    distancia: Callable


def _limpio(x):
    """Números de numpy a números de JSON."""
    if isinstance(x, dict):
        return {str(k): _limpio(v) for k, v in x.items()}
    if isinstance(x, (list, tuple, np.ndarray)):
        return [_limpio(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return round(float(x), 3)
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x


def _cuantil_w(vals, weights, qs):
    """Cuantiles ponderados por `weights` (0..100). Fallback a percentiles uniformes si el peso total es 0."""
    v = np.asarray(vals, float).reshape(-1)
    w = np.asarray(weights, float).reshape(-1)
    sw = float(w.sum())
    if sw <= 0 or not len(v):
        return [float(q) for q in np.percentile(v, qs)] if len(v) else [0.0 for _ in qs]
    w = w / sw
    idx = np.argsort(v)
    vs, ws = v[idx], w[idx]
    cdf = np.cumsum(ws) - 0.5 * ws
    return [float(np.interp(q / 100.0, cdf, vs)) for q in qs]


def huella(proyeccion):
    return hashlib.sha256(json.dumps(proyeccion, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class Investigacion:
    """`caso` cumple el contrato de CONTRATO.md: negocio, registros(), preguntar(), observar() y probar()."""

    def __init__(self, caso, semilla=0):
        self.caso, self.rng = caso, np.random.default_rng([31, semilla])
        self.negocio = dict(caso.negocio)
        self.diario, self.evidencias, self.supuestos, self.descartados, self.gastos = [], [], [], {}, []
        self.canales_observados = []               # historial único de canales para rejuvenecimiento SMC sin doble conteo
        self._sin_modelo, self._no_cuadra = False, []
        self._mide_miran = False
        self.puesto = "nada"                       # cómo se opera ahora
        self.contado = {}                          # lo contado en el pico con la operación de siempre
        self.usadas, self.agenda = [], []          # agenda: (cómo se operó, días), en orden
        self.historial_continuo = []               # tramos continuos ejecutados para mantener x_t tras SMC
        self.estado_actual = None                  # estado dinámico (C, we) actual por partícula (M_op, Q)
        self.prueba, self.etapa_pendiente = None, None
        self.decision = None
        self.acordado, self.visto = None, {}       # revisión que se fijó al aplicar un cambio, y lo que se vio con él puesto

    def _actualiza_estado_actual(self):
        """Reconstruye `estado_actual` `(C, we)` sobre `self.c` a partir de `historial_continuo`."""
        if not self.historial_continuo:
            self.estado_actual = None
            return
        est, ult_a, ya = None, None, 0
        for acc, d in self.historial_continuo:
            if d <= 0:
                continue
            ya = ya if acc == ult_a else 0
            q = clientes.trayectoria(self.c, acc, d, estado_inicial=est, dias_ya_trabajados=ya)
            est = q["estado_final"]
            ult_a, ya = acc, ya + d
        self.estado_actual = est

    def anota(self, paso, **que):
        self.diario.append({"paso": paso, **_limpio(que)})

    # 1 a 3
    def empezar(self):
        n = self.negocio
        self.anota("pregunta", texto=n["pregunta"], decision="contratar, mover a alguien, cambiar un turno o dejarlo como está",
                   opciones={k: q["hace"] for k, q in n.get("opciones", {}).items()}, no_se_mide=n.get("no_se_mide", []),
                   se_mide_en=f"pesos en {decidir.plazo(n)} días de trabajo frente a no hacer nada",
                   no_empeorar=f"la espera completa en más de {n['espera_extra_aceptable']:g} minutos")
        r = self.caso.registros()
        n.update(self.caso.negocio)              # los registros pueden precisar algo: artículos por ticket, cuánto varía un día a otro
        if "pedidos_grupo" not in n:
            q = np.array(r["pedidos"])
            n["pedidos_grupo"], n["lote"] = float(q.mean()), float((q ** 2).mean() / q.mean())
        self.cuenta = cuenta.cuenta_rapida(n, r)
        if n.get("remotos_pico"):
            self.cuenta["pedidos_por_app_en_pico"] = n["remotos_pico"]
        self.anota("cuenta_rapida", **self.cuenta)
        self.medias = {k: r[k].mean(0) for k in ("tickets", "entradas") if r.get(k) is not None}
        self.dias_de_registro = n["dias_de_registro"] = len(r["tickets"])
        # qué se espera de cada día de la semana en el pico, si se sabe qué día es cada registro
        en_pico, dia = r["tickets"][:, np.array(n["pico"], bool)].sum(1), r.get("dia_semana")
        self.de_ese_dia = {} if dia is None else {int(k): float(en_pico[dia == k].mean()) for k in np.unique(dia)}
        self.c = Candidatos(CANDIDATOS, self.negocio, self.medias, self.rng)
        self.cerca = self.c
        self.canales_observados = [("pos_base", {"con_entradas": "entradas" in self.medias})]
        self._recalcula_pesos(permitir_rejuvenecer=False)
        self.acciones = [a for a in self.c.personal if not (self.cuenta["cierra"] and a.startswith("contratar"))]

    # 4 y 5: actualización bayesiana unificada, SMC Balance Heuristic y compuerta sin_modelo calibrada
    def _recalcula_pesos(self, permitir_rejuvenecer=True):
        """Recalcula `log_peso` completo desde `log_peso_base + sum_c ell_c`, rejuvenece si ESS_op < M_op/4 y evalúa sin_modelo."""
        ll_tot, z_max, z_por_canal, k_obs = decidir.evaluar_canales(self.c, self.canales_observados)
        self.c.log_peso = self.c.log_peso_base[:, None] + np.log(self.c.pesos_q)[None, :] + ll_tot
        if permitir_rejuvenecer and len(self.c) >= 64 and self.c.ess_op() < len(self.c) / 4.0:
            self.c = modelos.rejuvenecer(
                self.c, self.medias, self.rng,
                eval_canales=lambda cand: decidir.evaluar_canales(cand, self.canales_observados)[0],
                mide_miran=self._mide_miran, n_objetivo=CANDIDATOS,
            )
            self._actualiza_estado_actual()
            _, z_max, z_por_canal, k_obs = decidir.evaluar_canales(self.c, self.canales_observados)
        self._verifica_sin_modelo(z_max, z_por_canal, k_obs)

    def _verifica_sin_modelo(self, z_max, z_por_canal, k_obs):
        """Compuerta sin_modelo calibrada (§1.3 #8) con guarda obligatoria de refinamiento local."""
        self.cerca = self.c
        if k_obs == 0 or not z_max.size:
            self._sin_modelo, self._no_cuadra = False, []
            return
        z_adm = decidir.umbral_sin_modelo(k_obs)
        d_min = float(z_max.min())
        if d_min > z_adm and len(self.c) >= 32:
            # Guarda anti-escasez: 1 paso de refinamiento local alrededor de las 32 partículas de menor discrepancia
            z_op = z_max.min(axis=1)
            foco = np.argsort(z_op)[:min(32, len(self.c))]
            ref = modelos.rejuvenecer(
                self.c, self.medias, self.rng,
                eval_canales=lambda cand: decidir.evaluar_canales(cand, self.canales_observados)[0],
                mide_miran=self._mide_miran, foco_idx=foco, n_objetivo=max(len(self.c), CANDIDATOS),
            )
            _, z_max_r, z_por_r, k_obs_r = decidir.evaluar_canales(ref, self.canales_observados)
            d_min_r = float(z_max_r.min())
            if d_min_r < d_min:
                self.c = ref
                self.cerca = ref
                self._actualiza_estado_actual()
                z_max, z_por_canal, k_obs, d_min = z_max_r, z_por_r, k_obs_r, d_min_r
                z_adm = decidir.umbral_sin_modelo(k_obs)
        if d_min > z_adm:
            self._sin_modelo = True
            idx_best = np.unravel_index(int(np.argmin(z_max)), z_max.shape)
            no_c = [nombre for nombre, z_arr in z_por_canal if float(z_arr[idx_best]) > z_adm]
            self._no_cuadra = list(dict.fromkeys(no_c)) or [z_por_canal[-1][0]]
        else:
            self._sin_modelo, self._no_cuadra = False, []

    def _agrega_canales(self, canales_nuevos, nombre_resumen=None):
        """Incorpora canales nuevos a `log_peso` sin re-evaluar canales previos salvo si rejuvenece."""
        antes = self.en_pie()
        ess_antes = max(self.c.ess_op(), 1.0)
        for canal in canales_nuevos:
            self.canales_observados.append(canal)
            ll_c, _ = decidir.evaluar_canal(self.c, canal)
            self.c.log_peso = self.c.log_peso + ll_c
        ess_despues = self.c.ess_op()
        fuera = max(0.0, 1.0 - ess_despues / ess_antes)
        if len(self.c) >= 64 and ess_despues < len(self.c) / 4.0:
            self.c = modelos.rejuvenecer(
                self.c, self.medias, self.rng,
                eval_canales=lambda cand: decidir.evaluar_canales(cand, self.canales_observados)[0],
                mide_miran=self._mide_miran, n_objetivo=CANDIDATOS,
            )
            self._actualiza_estado_actual()
        _, z_max, z_por_canal, k_obs = decidir.evaluar_canales(self.c, self.canales_observados)
        self._verifica_sin_modelo(z_max, z_por_canal, k_obs)
        despues = self.en_pie()
        caidos = [k for k in antes if k not in despues]
        if nombre_resumen:
            for k in caidos:
                self.descartados[k] = "no cuadra con " + nombre_resumen
        return {"modelos_que_dejo_fuera": round(float(fuera), 2), "explicaciones_que_cayeron": caidos}

    def aprende(self, evidencia):
        """Compatibilidad para inyectar una Evidencia directa en pruebas unitarias."""
        self.evidencias.append(evidencia)
        return self._agrega_canales([("evidencia_distancia", {"nombre": evidencia.nombre, "fn": evidencia.distancia})], evidencia.nombre)

    @property
    def quedan_dias(self):
        """Del plazo del dueño, lo que queda después de lo ya hecho."""
        return max(decidir.plazo(self.negocio) - sum(d for _, d in self.agenda), 1)

    @property
    def puestas(self):
        """Días que lleva seguidos la opción puesta: quienes vuelven por ella ya empezaron a volver."""
        dias = 0
        for a, d in reversed(self.agenda):
            if a != self.puesto:
                break
            dias += d
        return {} if self.puesto == "nada" else {self.puesto: dias}

    @property
    def tolera(self):
        """Único límite de pérdida esperada L_max = beta * c_turno * H_0 (constante en toda la sesión)."""
        return decidir.limite_perdida(self.negocio)

    @property
    def eps_cierre(self):
        return decidir.epsilon_cierre(self.negocio)

    @property
    def limites(self):
        """Lo que el negocio deja gastar todavía en observar y aplicar. None: sin límite."""
        return self.caso.limites() if hasattr(self.caso, "limites") else None

    @property
    def hay_modelo(self):
        return (not self._sin_modelo) and bool(self.c.vivos.any())

    def en_pie(self):
        if not self.hay_modelo:
            return []
        r, w_op = self.c.rival(), self.c.pesos_op()
        return [str(r[m][0]) for m in decidir.grupos(r, self.c.vivos, w_op)]

    def estado(self):
        c, r, w_op = self.c, self.c.rival(), self.c.pesos_op()
        pierde = c.base["llegan"] - c.base["pagan"]
        out = {}
        for k in self.en_pie():
            m = c.vivos & (r == k)
            out[k] = {
                "dice": RIVALES[k], "cae_si": CAE_SI[k],
                "miran_y_siguen_por_dia": [round(q, 1) for q in _cuantil_w(c.base["no_entran"][m], w_op[m], [5, 95])],
                "se_pierden_por_dia": [round(q, 1) for q in _cuantil_w(pierde[m], w_op[m], [5, 95])],
            }
        return out

    def _espera_revision(self, peor, i=0):
        """¿Toca respetar la revisión acordada antes de quitar lo que está puesto, o de cambiarlo por la opción `i`?"""
        s = self.acordado
        lleva = self.puestas.get(self.puesto, 0)
        if not s or s["accion"] != self.puesto or lleva >= s["dia"] or peor[i] <= self.tolera:
            return False
        lim = self.limites
        if lim is not None and (not lim["avances"] or lim["dias"] < s["dia"] - lleva):
            return False
        bajo = [v for k, v in self.visto.items() if k != "tickets_pico"]
        return bool(bajo) and min(bajo) < 0

    def _conviene(self, J):
        """Regla terminal única `delta` (§2.1) sobre cualquier cuenta de pesos `(M_op, Q, A)` o `(M_op, A)`."""
        W = self.c.pesos()
        actual = self.acciones.index(self.puesto)
        c_des = decidir.deshacer(self.puesto, self.negocio)
        i, G, D = decidir.delta(J, W, self.permitidas, self.tolera, self.eps_cierre, actual=actual, costo_deshacer=c_des)
        return i, D, G

    def recomienda(self):
        """Una conclusión y, si la hay, una acción. Quedarse sin modelo no es recomendar que todo siga igual."""
        c, n = self.c, self.negocio
        if not self.hay_modelo:
            return {"conclusion": "sin_modelo", "accion": None, "alcanza_para_decidir": False,
                    "no_cuadra": list(self._no_cuadra), "tabla": {}}
        hoy = None
        fuera = decidir.vetadas(c, self.acciones, n["espera_extra_aceptable"])
        self.permitidas = np.array([a not in fuera for a in self.acciones])
        H, r, puestas = self.quedan_dias, c.rival(), self.puestas
        W, w_op = c.pesos(), c.pesos_op()
        actual = self.acciones.index(self.puesto)
        c_des = decidir.deshacer(self.puesto, n)
        g = decidir.grupos(r, c.vivos, w_op)
        J = decidir.vale(c, self.acciones, H, puestas, estado_inicial=self.estado_actual)
        i, D, G = self._conviene(J)
        G_max_pos = decidir.ganancia_max_rival(c, J, W, self.permitidas, actual=actual, costo_deshacer=c_des)
        # Para _espera_revision, riesgo de quitar/cambiar frente a esperar la revisión acordada
        peor_rev = D.copy()
        peor_rev[actual] = G_max_pos
        sostiene = self.acciones[i] != self.puesto and self._espera_revision(peor_rev, i)
        if sostiene:
            hoy, i = self.acciones[i], actual
        masas = c.masas_rivales()
        tabla = {}
        entre_op = lambda x, m: [round(q) for q in _cuantil_w(x[m], w_op[m], [5, 50, 95])]
        entre_mq = lambda x, m: [round(q) for q in _cuantil_w(x[m], W[m], [5, 50, 95])]
        for j, a in enumerate(self.acciones):
            dia = c.valor(a)
            dw = c.efecto(a)["espera"] - c.base["espera"]
            tabla[a] = {
                "pesos_por_dia": {str(r[m][0]): entre_op(dia, m) for m in g},
                "pesos_en_el_plazo": [round(q) for q in _cuantil_w(J[..., j], W, [5, 95])],
                "cambio_en_espera_min": round(_cuantil_w(dw, w_op, [50])[0], 1),
                "vetada": a in fuera,
            }
            if a != "nada":
                mas = clientes.acumulado(c, a, decidir.plazo(n), cuesta(a, n))
                ult = mas[..., decidir.plazo(n)] - mas[..., decidir.plazo(n) - 1]
                tabla[a]["pesos_por_dia_al_final_del_plazo"] = {str(r[m][0]): entre_mq(ult, m) for m in g}
            if a.startswith("contratar"):
                tabla[a]["pesos_por_dia_al_empezar"] = {str(r[m][0]): entre_op(c.valor(a, True), m) for m in g}
        podria = float(D[i]) if self.acciones[i] != "nada" else float(G_max_pos)
        perder_hoy = (float(D[self.acciones.index(hoy)]) if hoy != "nada" else float(G_max_pos)) if hoy else None
        sensibilidad_previos = {
            "limite_perdida": round(float(self.tolera)),
            "ganancia_esperada": round(float(G[i])),
            "dano_esperado": round(float(D[i])),
            "ganancia_max_rival": round(float(G_max_pos)),
            "pesos_rivales": {k: round(float(v), 3) for k, v in masas.items() if v >= 0.001},
        }
        return {"conclusion": "cambiar" if self.acciones[i] != "nada" else "sin_cambio_provisional",
                "accion": self.acciones[i], "alcanza_para_decidir": False,
                "podria_perder": round(podria), "ganancia_esperada": round(float(G[i])),
                "dano_esperado": round(float(D[i])), "ganancia_max_rival": round(float(G_max_pos)),
                "sensibilidad_previos": sensibilidad_previos, "plazo_dias": H, "tabla": tabla,
                "sostiene_hasta_revisar": sostiene, "hoy_dirian": hoy,
                "perderia_hoy": round(perder_hoy) if perder_hoy is not None else None}

    def cierra(self):
        """Revisión obligatoria (§2.3 y §3.3). Solo aquí puede salir en firme «nada compensa» o «conviene mantener»."""
        d = self.decision
        if not self.hay_modelo:
            self.quienes_miran()
            return
        c, H, puestas, i = self.c, self.quedan_dias, self.puestas, self.acciones.index(d["hoy_dirian"] or d["accion"])
        hoy = self.acciones[i]
        d["piezas"] = revision.piezas(c, self.acciones, H, puestas, self._conviene, i, self.tolera)
        depende = [{"de": q["pieza"], "resultado": q["resultado"], "convendria": q.get("convendria"), "desde": q.get("desde"), "por_que": q["por_que"]}
                   for q in d["piezas"] if q["resultado"] != revision.NO_CAMBIA]
        self.quienes_miran()
        q = self.diario[-1] if self.diario[-1]["paso"] == "quienes_miran" else None
        if q and q.get("insumos_que_faltan"):
            depende.append({"de": "quienes_miran", "resultado": revision.NO_SE_PUDO, "por_que": "; ".join(q["insumos_que_faltan"])})
        elif q and (q["cambia"] or q["si_ninguno_comprara"] != hoy):
            otra = next((x for u in q["umbrales"] for x in (u["por_debajo"], u["por_encima"]) if x != hoy), q["si_ninguno_comprara"])
            depende.append({"de": "quienes_miran", "resultado": revision.CAMBIA, "convendria": otra, "por_que": "nadie contó a quienes miran la fila y siguen de largo"})
        cambio = self.cuenta["pico_segunda_mitad_contra_primera"]
        if cambio["fuera_de_lo_habitual"]:
            depende.append({"de": "cambio_entorno", "resultado": revision.NO_SE_PUDO, "por_que": "los registros muestran que el pico está cambiando por su cuenta, y la cuenta supone que sigue como hoy"})
        d["depende_de"] = depende
        if d["hoy_dirian"] and not depende:
            d.update(accion=hoy, conclusion="sin_cambio_provisional" if hoy == "nada" else "cambiar", podria_perder=d["perderia_hoy"], sostiene_hasta_revisar=False, hoy_dirian=None)
        mira = d["accion"] if d["accion"] != "nada" else next((q["convendria"] for q in depende if q.get("convendria") not in (None, "nada")), None)
        if mira and mira != "nada":
            d["haria_falta"] = revision.que_haria_falta(c, mira, H, puestas)
            d["lo_distinguiria"] = revision.que_lo_distinguiria(c, mira, H, puestas)
            lleva = puestas.get(mira, 0)
            vigente = self.acordado and self.acordado["accion"] == mira and lleva < self.acordado["dia"]
            etapas = self.acordado if vigente else decidir.por_etapas(c, mira, H, puestas)[1]
            d["etapas"] = etapas and {**etapas, "lleva": lleva, "faltan": etapas["dia"] - lleva if vigente else etapas["dia"]}
        firme = d["podria_perder"] <= self.tolera
        d["alcanza_para_decidir"] = bool(firme and not depende)
        if d["conclusion"] == "sin_cambio_provisional":
            g_max_pos = d.get("ganancia_max_rival", d["podria_perder"])
            pi_sin = self.c.masas_rivales().get("sin_perdida", 0.0)
            if depende or not firme or g_max_pos > self.eps_cierre:
                d["conclusion"] = "falta_evidencia"
            elif pi_sin >= 0.85 or self.en_pie() == ["sin_perdida"]:
                d["conclusion"] = "conviene_mantener"
            else:
                d["conclusion"] = "nada_compensa"
        elif d["conclusion"] == "cambiar" and not firme:
            # En Fase 2 (§2.3), depender de espera_aleja NO degrada `cambiar` a `falta_evidencia`:
            # solo se degrada si el daño esperado D(a*; W) rebasa L_max (firme == False).
            d["conclusion"] = "falta_evidencia"
            if d["accion"] == self.puesto:
                if d.get("sostiene_hasta_revisar"):
                    d["dejar_puesto"] = self.puesto
                elif "tickets_pico" in self.visto:
                    da = self.visto["tickets_pico"] * float(np.mean(self.negocio["margen_ticket"])) - cuesta(self.puesto, self.negocio)
                    d["dejar_puesto"] = self.puesto if da > 0 else None
                    d["dio_por_dia"] = round(da)
        self.anota("cierre", rivales=self.estado(), descartados=self.descartados, decision=d)

    def quienes_miran(self):
        """Si nadie contó a los que miran y siguen de largo, desde cuántos cambiaría la decisión. Queda escrito antes de avanzar."""
        n = self.negocio
        if not n.get("no_mide_desistir"):
            return
        if self.hay_modelo:
            q = puerta.sensibilidad(self.c, self.acciones, self.permitidas, self.quedan_dias, self.tolera, self.puesto,
                                    min(decidir.DIAS_SEGUIMIENTO, self.quedan_dias), self.dias_de_registro, self.puestas,
                                    estado_inicial=self.estado_actual)
        else:
            q = {"insumos_que_faltan": ["un modelo que reproduzca lo medido; no cuadra: " + "; ".join(self.decision["no_cuadra"])], "tramos": [],
                 "tickets_por_dia_para_pagar_un_turno": self.cuenta["ventas_por_recuperar"]}
        hecho = [d for d in self.diario if d["paso"] == "comparacion"]
        self.anota("quienes_miran", **q, ya_visto_en_ventas=[{"accion": d["accion"], "tickets_de_mas_por_pico": d["observado"]["tickets_pico"]} for d in hecho])

    # 6 y 7
    def _pregunta_util(self):
        """¿Cambiaría la decisión `delta` saber si cabe otra persona en la barra? Solo entonces se pregunta."""
        c, cabe = self.c, self.c.p["puestos_barra"] > max(self.negocio["personal"]["barra"])
        W = c.pesos()
        J = decidir.vale(c, self.acciones, self.quedan_dias, self.puestas, estado_inicial=self.estado_actual)
        actual = self.acciones.index(self.puesto)
        c_des = decidir.deshacer(self.puesto, self.negocio)
        elecciones = set()
        for m in (cabe, ~cabe):
            Wm = np.where((c.vivos & m)[:, None], W, 0.0)
            if float(Wm.sum()) > 1e-9:
                elecciones.add(decidir.delta(J, Wm, self.permitidas, self.tolera, self.eps_cierre, actual=actual, costo_deshacer=c_des)[0])
        return len(elecciones) > 1

    def buscar_evidencia(self):
        """Sigue mientras alguna fuente o etapa reversible valga más que cerrar hoy. Se detiene ante una etapa/prueba por proyectar."""
        self._busca()
        self.cierra()

    def _busca(self):
        self.prueba = None
        self.etapa_pendiente = None
        while True:
            d = self.decision = self.recomienda()
            self.anota("modelos_en_pie", rivales=self.estado() if self.hay_modelo else {}, descartados=self.descartados, decision=d)
            if not self.hay_modelo:
                return
            if "cabe" not in self.usadas and self._pregunta_util():
                self.usadas.append("cabe")
                dice = self.caso.preguntar("cabe_otra_en_barra")
                pregunta = "Si hubiera otra persona en la barra, ¿podría preparar al mismo tiempo?"
                if dice not in ("sí", "no"):
                    self.anota("pregunta_al_dueno", pregunta=pregunta, respuesta=dice)
                else:
                    self.supuestos.append(f"El dueño dice que en la barra {'sí' if dice == 'sí' else 'no'} cabe otra persona. Nadie lo ha comprobado.")
                    sirvio = self._agrega_canales([("pregunta_dueno", {"cabe": dice == "sí"})], "lo que dice el dueño sobre la barra")
                    self.anota("pregunta_al_dueno", pregunta=pregunta, respuesta=dice, sirvio=sirvio)
                    continue
            f = decidir.valor_de_investigar(
                self.c, self.negocio, self.quedan_dias, self.acciones, self.permitidas,
                np.random.default_rng(int(self.rng.integers(2 ** 31))), self.usadas, self.dias_de_registro,
                limites=self.limites, puestas=self.puestas, estado_inicial=self.estado_actual, puesto=self.puesto,
            )
            sigue = decidir.que_sigue(f)
            self.anota("seguir_o_parar", opciones=f, sigue=sigue and sigue["fuente"], quedan_dias=self.quedan_dias, limites=self.limites,
                       a_futuro=["contar hoy cuántos clientes regresan solo da una línea base: no dice si antes volvían más"])
            if not sigue:
                return
            self.usadas.append(sigue["fuente"])
            if sigue["fuente"].startswith("probar:"):
                self.prueba = sigue["fuente"][7:]
                return
            if sigue["fuente"].startswith("etapa:"):
                self.etapa_pendiente = {"accion": sigue["accion"], "dias": sigue["dias"], "alternar": False, "contar": sigue["contar"] or False}
                return
            self.usar(sigue["fuente"])

    def usar(self, fuente):
        q = self.negocio.get("fuentes", decidir.FUENTES)[fuente]
        x = self.caso.observar(fuente, q["dias"])
        self.negocio.update(self.caso.negocio)
        if x is None:
            self.anota("dato_no_disponible", fuente=fuente)
            return
        self.gastos.append({"fuente": fuente, "pesos": q["dias"] * q["observadores"] * self.negocio["costo_observar_dia"], "dias": q["dias"]})
        self.agenda.append(("nada", q["dias"]))
        for base in q["da"]:
            dato = x if len(q["da"]) == 1 else x.get(base)
            if dato:
                self._incorpora(fuente, base, dato)
            else:
                self.anota("dato_no_disponible", fuente=base)

    def _incorpora(self, fuente, base, x):
        """Convierte lo medido en un canal unificado t-Student (sin cajas duras ni doble conteo)."""
        n = len(x)
        if base == "cronometrar":
            datos = {}
            for k, v in x.items():
                if len(v):
                    arr = np.asarray(v, float)
                    mu = float(arr.mean())
                    se_rel = float(arr.std() / np.sqrt(len(arr)) / max(mu, 1e-6))
                    datos[k] = (mu, se_rel)
            visto = {k: round(v[0], 2) for k, v in datos.items()}
            canal = ("cronometrar", datos)
        elif base == "contar_fila":
            m = {k: np.array([d[k] for d in x], float) for k in ("formados", "pendientes")}
            visto = {k: round(float(v.mean()), 2) for k, v in m.items()}
            self.contado.update({k: float(v.mean()) for k, v in m.items()}, dias=n)
            datos = {"dias": n, "accion": None}
            for k, v in m.items():
                s_emp = float(v.std(ddof=1) / max(float(v.mean()), 0.5)) if len(v) > 1 else decidir.ERROR_FILA
                datos[k] = (float(v.mean()), s_emp)
            canal = ("contar_fila", datos)
        else:
            m = {k: float(sum(d[k] for d in x)) for k in ("se_van", "miran") if all(d.get(k) is not None for d in x)}
            visto = {k: round(v / n, 1) for k, v in m.items()}
            if "se_van" in m:
                self.contado["se_van"] = m["se_van"] / n
            if "miran" in m:
                self._mide_miran = True
            canal = ("contar_salidas", {"dias": n, "accion": None, **m})
        sirvio = self._agrega_canales([canal], FUENTES[base])
        self.anota("dato_recibido", fuente=fuente, que=base, visto=visto, sirvio=sirvio, detalle=x if base != "cronometrar" else None)

    # 8
    def proyectar(self):
        """Fija lo que se espera antes de cambiar nada: solo ejecuta una prueba/etapa autorizada o un cambio en firme."""
        d, c, n = self.decision, self.c, self.negocio
        plan = {"conclusion": d["conclusion"], "accion": d["accion"], "supuestos": self.supuestos, "depende_de": d.get("depende_de", []), "piezas": d.get("piezas", [])}
        self.plan = None
        if d["accion"] is None:
            plan["antes_de_decidir"] = "revisar las mediciones que no cuadran o ampliar los modelos"
        elif self.prueba:
            self.plan = {"accion": self.prueba, "dias": 2 * decidir.DIAS_PRUEBA, "alternar": True, "contar": True}
            self.n_con, self.n_sin = decidir.DIAS_PRUEBA, decidir.DIAS_PRUEBA
        elif self.etapa_pendiente:
            self.plan = dict(self.etapa_pendiente)
            self.n_con, self.n_sin = self.plan["dias"], self.dias_de_registro
        elif d["conclusion"] == "cambiar" and d["accion"] not in ("nada", self.puesto):
            lim = self.limites
            self.n_con, self.n_sin = min(decidir.DIAS_SEGUIMIENTO, self.quedan_dias, lim["dias"] if lim else 10 ** 6), self.dias_de_registro
            if self.n_con >= MINIMO_SEGUIMIENTO and (not lim or lim["avances"]):
                self.plan = {"accion": d["accion"], "dias": self.n_con, "alternar": False, "contar": self._cuantos_contar(d["accion"])}
        if self.plan:
            por_que = ("probar antes vale más de lo que cuesta" if self.prueba else
                       "una etapa reversible de 12 días vale más que cerrar hoy" if self.etapa_pendiente else
                       "probar antes cuesta más de lo que evitaría perder según estos modelos; se aplica y se compara con los registros")
            plan["como"] = {**self.plan, "por_que": por_que}
            if decidir.deshacer(self.plan["accion"], n):
                plan["como"]["costo_deshacer"] = decidir.deshacer(self.plan["accion"], n)
            plan["se_espera"] = self._esperado()
        plan.update({k: d[k] for k in ("haria_falta", "lo_distinguiria", "etapas") if d.get(k)})
        plan["revisar_en"] = {"efecto_inmediato": "al terminar esos días" if self.plan else "si cambian la demanda, los precios o el personal",
                              "clientes_que_vuelven": f"a los {d['etapas']['faltan']} días de trabajo más con el cambio puesto" if d.get("etapas") and d["etapas"]["lleva"] else f"a los {d['etapas']['dia']} días de trabajo con el cambio puesto, con los tickets de los últimos {decidir.VENTANA}" if d.get("etapas") else "a los 3 y a los 6 meses, con una línea base tomada hoy"}
        if self.plan and not self.plan["alternar"] and not self.etapa_pendiente:
            self.acordado = {"accion": d["accion"], **{k: d["etapas"][k] for k in ("dia", "tickets_de_mas_por_dia")}} if d.get("etapas") else None
        self.proyeccion = _limpio(plan)
        self.anota("proyeccion_fijada", huella=huella(self.proyeccion))

    def _cuantos_contar(self, accion):
        """Días en que alguien cuenta el pico después de aplicar. 0 si nadie lo contó antes."""
        lim, tope = self.limites, min(DIAS_CONTAR, self.n_con)
        if not self.negocio.get("contar_al_seguir") or "formados" not in self.contado or lim and "contar" not in lim["fuentes"]:
            return False
        candidatos = sorted({min(DIAS_COMPROBAR, tope), tope})
        evaluados = [(d, decidir.valor_de_contar(self.c, self.quedan_dias, accion, self.acciones, self.permitidas, self.rng, self.n_sin,
                                                 (d, self.contado["dias"]), self.n_con)) for d in candidatos]
        mejor_d, vale = max(evaluados, key=lambda q: (q[1], -q[0]))
        dias = mejor_d if vale > 0 else min(DIAS_COMPROBAR, tope) if any(q["de"] in clientes.USADAS for q in self.decision.get("depende_de", [])) else 0
        self.anota("contar_al_seguir", dias=dias, vale=vale)
        return dias or False

    def _medidas(self):
        return decidir.MEDIDAS if self.plan["contar"] else ("tickets_pico",)

    def _diferencia(self, c):
        contados = None if self.plan["alternar"] or not self.plan["contar"] else (self.plan["contar"], self.contado.get("dias", self.n_sin))
        return decidir.diferencia(c, self.plan["accion"], self.n_con, self.n_sin, contados, not self.plan["alternar"])

    def _apartan(self, y, medidas):
        """Desviaciones de cada candidato frente a un resultado y, en la medida que más se aparta."""
        d = self._diferencia(self.c)
        return np.max([np.abs(y[k] - d[k][0]) / d[k][1] for k in medidas], 0)

    def _esperado(self, sorteos=200):
        """Por rival: bandas para leer y parte mínima esperada de encaje."""
        c, r, w_op, out = self.c, self.c.rival(), self.c.pesos_op(), {}
        dif = self._diferencia(c)
        rng = np.random.default_rng(1)
        for m in decidir.grupos(r, c.vivos, w_op):
            idx = np.flatnonzero(m)
            wm = w_op[idx]
            p = wm / wm.sum() if wm.sum() > 0 else np.full(len(idx), 1.0 / len(idx))
            i = rng.choice(idx, sorteos, p=p)
            y = {k: d[i] + s[i] * rng.normal(size=sorteos) for k, (d, s) in dif.items()}
            partes = [np.mean(self._apartan({k: v[q] for k, v in y.items()}, self._medidas())[m] <= decidir.Z) for q in range(sorteos)]
            out[str(r[m][0])] = {"bandas": {k: [round(float(q), 1) for q in np.percentile(y[k], [2.5, 97.5])] for k in self._medidas()},
                                 "parte_minima": round(float(np.percentile(partes, 5)), 3)}
        return out

    # 9 a 11
    def _canales_de_etapa(self, plan, dias, con, n_sin, siempre, medidas, visto):
        """Construye los canales nuevos independientes de una etapa continua o prueba alternada (sin doble conteo)."""
        acc = plan["accion"]
        if plan["alternar"]:
            return [("prueba_alternada", {"accion": acc, "n_con": con, "n_sin": n_sin, "visto": dict(visto), "medidas": list(medidas)})]
        # Etapa continua: tickets como cambio sobre histórico + fila/salidas como NIVEL CRUDO TRATADO (sin restar base)
        canales = []
        tk_vals = [d["tickets_pico"] for d in dias if d["con"] and d.get("tickets_pico") is not None]
        if tk_vals:
            y1 = float(np.mean(tk_vals))
            canales.append(("etapa_tickets", {"accion": acc, "R": len(tk_vals), "n_sin": n_sin, "delta_y": y1 - siempre, "y0": siempre, "y1": y1}))
        fila_dias = [d for d in dias if d["con"] and d.get("formados") is not None and d.get("pendientes") is not None]
        if fila_dias and plan["contar"]:
            n_f = len(fila_dias)
            df = {"dias": n_f, "accion": acc, "novato": True, "nombre": "lo que pasó al aplicarlo"}
            for k in ("formados", "pendientes"):
                arr = np.array([d[k] for d in fila_dias], float)
                s_emp = float(arr.std(ddof=1) / max(float(arr.mean()), 0.5)) if n_f > 1 else decidir.ERROR_FILA
                df[k] = (float(arr.mean()), s_emp)
            canales.append(("contar_fila", df))
        sal_dias = [d for d in dias if d["con"] and d.get("se_van") is not None]
        if sal_dias and plan["contar"]:
            ds = {"dias": len(sal_dias), "accion": acc, "novato": True, "se_van": float(sum(d["se_van"] for d in sal_dias)), "nombre": "lo que pasó al aplicarlo"}
            if all(d.get("miran") is not None for d in sal_dias):
                ds["miran"] = float(sum(d["miran"] for d in sal_dias))
                self._mide_miran = True
            canales.append(("contar_salidas", ds))
        return canales

    def aplicar_y_revisar(self):
        """Compara lo ocurrido con lo fijado y actualiza los modelos sin doble conteo de línea base."""
        dias = self.caso.probar(self.plan["accion"], self.c.personal[self.plan["accion"]], self.plan["dias"], self.plan["alternar"], self.plan["contar"])
        self.negocio.update(self.caso.negocio)
        if dias is None:
            self.anota("cambio_no_aceptado", accion=self.plan["accion"], era_prueba=bool(self.prueba or self.etapa_pendiente))
            if not self.prueba and not self.etapa_pendiente:
                self.acciones.remove(self.plan["accion"])
            return False
        if self.prueba:
            self.gastos.append({"fuente": "probar:" + self.prueba, "pesos": len(dias) * self.negocio["costo_observar_dia"], "dias": len(dias)})
            self.agenda.append(("nada", self.n_sin))
        elif self.plan["contar"]:
            n_c_g = len(dias) if self.plan["contar"] is True else int(self.plan["contar"])
            self.gastos.append({"fuente": "contar_al_seguir", "pesos": n_c_g * self.negocio["costo_observar_dia"], "dias": 0})
        self.agenda.append((self.plan["accion"], self.n_con))
        con = sum(bool(d["con"]) for d in dias)
        self.n_con, self.n_sin = con, len(dias) - con if self.plan["alternar"] else self.n_sin
        siempre = float(self.medias["tickets"][np.array(self.negocio["pico"])].sum())
        for d in dias:
            if d.get("dia_semana") in self.de_ese_dia:
                d["tickets_pico"] += siempre - self.de_ese_dia[d["dia_semana"]]
        media = lambda c_flag, k: np.mean([d[k] for d in dias if d["con"] == c_flag and d.get(k) is not None])
        hay = lambda k: any(d["con"] and d.get(k) is not None for d in dias) if not self.plan["alternar"] else all(d.get(k) is not None for d in dias)
        medidas = [k for k in self._medidas() if hay(k) and (self.plan["alternar"] or k == "tickets_pico" or k in self.contado)]
        antes = {**self.contado, "tickets_pico": siempre}
        visto = {k: float(media(True, k) - (media(False, k) if self.plan["alternar"] else antes[k])) for k in medidas}
        self.visto = {} if self.plan["alternar"] else visto
        plan = dict(self.plan)
        if not plan["alternar"]:
            self.historial_continuo.append((plan["accion"], con))
            self.puesto = plan["accion"]
            self._actualiza_estado_actual()
        canales_etapa = self._canales_de_etapa(plan, dias, con, self.n_sin, siempre, medidas, visto)

        # Evaluar impacto de los canales nuevos sobre la población actual para el registro de `comparacion`
        ll_etapa, z_etapa, _, k_etapa = decidir.evaluar_canales(self.c, canales_etapa)
        r = self.c.rival()
        g_antes = decidir.grupos(r, self.c.vivos, self.c.pesos_op())
        log_post = decidir.log_peso_actual(self.c, g_antes) + ll_etapa
        _, pi_, bf_ = decidir.pesos_rivales(g_antes, log_post)
        mapa_pi = {str(r[m][0]): float(p) for m, p in zip(g_antes, pi_)}
        mapa_bf = {str(r[m][0]): float(b) for m, b in zip(g_antes, bf_)}

        # Incorporar los canales de la etapa (con SMC + guarda de refinamiento local para sin_modelo)
        antes_en_pie = self.en_pie()
        self._agrega_canales(canales_etapa, "lo que pasó al aplicarlo")
        if self._sin_modelo and self.supuestos:
            # Si con lo dicho por el dueño ninguna explicación encaja, soltar primero ese supuesto no comprobado
            self.anota("supuesto_retirado", cual=self.supuestos, motivo="con él, ninguna explicación esperaba lo que pasó")
            self.canales_observados = [ch for ch in self.canales_observados if ch[0] != "pregunta_dueno"]
            self.supuestos = []
            self._recalcula_pesos(permitir_rejuvenecer=True)

        masas_post = self.c.masas_rivales() if self.hay_modelo else {}
        bf_max = max(masas_post.values()) if masas_post else 0.0
        z_adm_et = decidir.umbral_sin_modelo(max(k_etapa, 1))
        por_rival = {}
        for k, q in self.proyeccion["se_espera"].items():
            m_k = self.c.vivos & (r == k)
            parte = float(np.mean(z_etapa[m_k].min(axis=1) <= z_adm_et)) if len(r) == len(self.c) and m_k.any() else (1.0 if masas_post.get(k, 0.0) >= decidir.PESO_MINIMO_RIVAL else 0.0)
            pi_k = masas_post.get(k, mapa_pi.get(k, 0.0)) if self.hay_modelo else 0.0
            bf_k = (pi_k / bf_max) if bf_max > 0 else mapa_bf.get(k, 0.0)
            cae_k = (not self.hay_modelo) or (pi_k < decidir.PESO_MINIMO_RIVAL)
            por_rival[k] = {"versiones_que_encajan": round(parte, 3), "deberian_ser_al_menos": q["parte_minima"],
                            "peso_posterior": round(pi_k, 3), "factor_bayes": round(bf_k, 3),
                            "queda": "cae" if cae_k else "se sostiene"}
        sorpresa = (not self.hay_modelo) or all(q["queda"] == "cae" for q in por_rival.values())
        self.anota("comparacion", huella=huella(self.proyeccion), accion=self.plan["accion"], era_prueba=bool(self.prueba), observado=visto,
                   dias=len(dias), proyectado={k: q["bandas"] for k, q in self.proyeccion["se_espera"].items()}, por_rival=por_rival, sorprende_a_todas=sorpresa, sin_dato=list(self.negocio.get("sin_dato", [])))
        for k in antes_en_pie:
            if k not in self.en_pie():
                self.descartados[k] = "no cuadra con lo que pasó al aplicarlo"
        self.decision = self.recomienda()
        if not self.prueba and not self.etapa_pendiente:
            self.cierra()
        if not self.hay_modelo and not self.plan["alternar"]:
            da = visto["tickets_pico"] * float(np.mean(self.negocio["margen_ticket"])) - cuesta(self.plan["accion"], self.negocio)
            self.decision["dejar_puesto"] = self.plan["accion"] if da > 0 else None
            self.decision["dio_por_dia"] = round(da)
        self.anota("revision", rivales=self.estado() if self.hay_modelo else {}, descartados=self.descartados, decision=self.decision)
        return True

    def avanzar(self):
        """Aplica lo fijado y, si hace falta, fija lo siguiente."""
        era_investigacion = bool(self.prueba or self.etapa_pendiente)
        hecho = self.aplicar_y_revisar()
        self.plan = self.prueba = self.etapa_pendiente = None
        if era_investigacion or not hecho:
            self.buscar_evidencia()
            self.proyectar()
        elif self.decision["conclusion"] == "cambiar" and self.decision["accion"] not in (None, "nada", self.puesto) and self.quedan_dias > (MINIMO_SEGUIMIENTO if self.limites else decidir.DIAS_SEGUIMIENTO):
            self.proyectar()
        else:
            self.proyeccion = {}


def hasta_proyectar(caso, semilla=0):
    x = Investigacion(caso, semilla)
    x.empezar()
    x.buscar_evidencia()
    x.proyectar()
    return x


def main():
    from .casos import NegocioSintetico
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("semilla", type=int)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--aplicar", action="store_true")
    a = p.parse_args()
    a.carpeta.mkdir(parents=True, exist_ok=True)
    x = hasta_proyectar(NegocioSintetico(a.semilla), a.semilla)

    def guarda(nombre, dato):
        (a.carpeta / nombre).write_text(json.dumps(dato, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    def cierra_vuelta(k):
        """Deja escrito lo decidido y, si hay algo que aplicar, lo que se espera de ello."""
        guarda("investigacion.json", x.diario)
        (a.carpeta / f"informe_{k}.md").write_text(informe.escribe(x.diario, x.proyeccion, bool(x.plan)), encoding="utf-8")
        if x.plan:
            guarda(f"proyeccion_{k}.json", {"huella": huella(x.proyeccion), **x.proyeccion})
        print(f"Vuelta {k}:", x.decision["conclusion"], x.decision["accion"] or "", "| por aplicar:", (x.prueba and "prueba de " + x.prueba) or (x.plan and x.plan["accion"]) or "nada")
    if not a.aplicar:
        cierra_vuelta(1)
        return
    k = 1
    while x.plan:
        fijada = a.carpeta / f"proyeccion_{k}.json"
        escrita = json.loads(fijada.read_text(encoding="utf-8"))
        marca = escrita.pop("huella")
        if huella(escrita) != marca or marca != huella(x.proyeccion):
            raise SystemExit("La proyección guardada no es la que da la investigación: no se compara.")
        x.avanzar()
        k += 1
        if not (a.carpeta / f"informe_{k}.md").exists():
            cierra_vuelta(k)
            return
    print("No queda nada que aplicar.")


if __name__ == "__main__":
    main()
