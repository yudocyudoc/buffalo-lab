"""Modelos rivales: el mismo flujo de trabajo con distintas restricciones, y las acciones que se comparan.

Un «candidato» es un juego de parámetros junto con las llegadas que harían falta para producir los tickets observados.
La proporción de candidatos que apoya algo no es una probabilidad: depende de los rangos de partida.
"""
import numpy as np

from scipy.special import ndtr, ndtri

from . import clientes
from . import jornada as jo

MOLESTIA = 0.1            # lo que cuesta cambiar un puesto o un turno, como parte del costo de contratar; juicio, el dueño puede fijarlo
PERDIDA_MINIMA = 0.03     # por debajo, la pérdida inmediata por espera se trata como «casi nada»
BAJA_ESPERA_MINIMA = 0.25 # minutos mínimos de alivio en pico para no etiquetar como «sin_perdida»
CONT_PARAMS = ("cobro", "preparacion", "paciencia", "miran", "azar", "ritmo_nuevo")
MIN_SOPORTE_RIVAL = 0.005 # soporte físico mínimo en t=0 para incluir un rival en R_0

RIVALES = {
    "caja": "Se van clientes por la espera y lo que frena es el cobro.",
    "barra": "Se van clientes por la espera y lo que frena es la preparación, por falta de manos.",
    "equipo": "Se van clientes por la espera y lo que frena es la preparación, por el equipo o el espacio: otra persona no cabe.",
    "sin_perdida": "Hay fila, pero casi nadie se va por ella. Si en el pico hay menos tickets por persona, es por grupos más "
                   "grandes o por gente que no compra por otra razón.",
}
CAE_SI = {
    "caja": "con otra persona en caja, los que se van no bajan; o la gente se junta después de pagar y no antes",
    "barra": "con otra persona en barra, los pedidos pendientes no bajan; o casi no hay pedidos pendientes en el pico",
    "equipo": "dos personas preparan a la vez sin estorbarse y salen más pedidos",
    "sin_perdida": "se cuentan grupos que se van de la fila o de la puerta en más de 3 de cada 100",
}


def acciones(negocio):
    """Personal por bloque de cada acción posible. Una acción que deja un puesto vacío no existe.

    Si el negocio publica sus `opciones`, son esas y ninguna otra.
    """
    base = {k: np.array(v, float) for k, v in negocio["personal"].items()}
    if "opciones" in negocio:
        return {"nada": base, **{a: {k: np.array(v, float) for k, v in q["personal"].items()} for a, q in negocio["opciones"].items()}}
    pico, B = np.array(negocio["pico"], bool), len(negocio["pico"])
    h = np.flatnonzero(pico)
    out = {"nada": dict(base)}
    for desde, hacia in (("barra", "caja"), ("caja", "barra")):
        s = {k: v.copy() for k, v in base.items()}
        s[desde][pico] -= 1
        s[hacia][pico] += 1
        if s[desde].min() >= 1:
            out["mover_a_" + hacia] = s
    movible = negocio.get("turno_movible")
    if movible:
        libres = [j for j in range(movible["desde"], movible["hasta"]) if not pico[j]]
        if len(libres) >= pico.sum():
            for hacia in ("caja", "barra"):
                s = {k: v.copy() for k, v in base.items()}
                s[movible["puesto"]][libres[-int(pico.sum()):]] -= 1
                s[hacia][pico] += 1
                if s[movible["puesto"]].min() >= 1:
                    out["horario_" + hacia] = s
    largo = max(int(negocio["horas_minimas_turno"] * 60 / jo.BLOQUE), len(h))
    ini = max(min(int(h.mean()) - largo // 2 + 1, B - largo), 0)
    for hacia in ("caja", "barra"):
        s = {k: v.copy() for k, v in base.items()}
        s[hacia + "_nuevo"] = np.zeros(B)
        s[hacia + "_nuevo"][ini:ini + largo] = 1
        out["contratar_" + hacia] = s
    return out


def cuesta(accion, negocio):
    """Costo diario para el dueño. Mover gente o turnos no cambia la nómina, pero no es gratis: hay que acordarlo."""
    if accion == "nada":
        return 0.0
    if "opciones" in negocio:
        return negocio["opciones"][accion]["costo"]
    return negocio["costo_turno"] * (1.0 if accion.startswith("contratar") else MOLESTIA)


def _rangos_op(negocio):
    """Límites en espacio transformado (log si q.log, lineal si no) para cada parámetro operativo continuo."""
    out = {}
    for nombre in CONT_PARAMS:
        q = jo.PARAMETROS[nombre]
        lo, hi = negocio.get("rangos", {}).get(nombre, (q.minimo, q.maximo))
        t_lo, t_hi = (np.log(lo), np.log(hi)) if q.log else (float(lo), float(hi))
        out[nombre] = (float(lo), float(hi), float(t_lo), float(t_hi), bool(q.log))
    return out


def _a_espacio_t(p, negocio):
    """Matriz `(N, len(CONT_PARAMS))` en el espacio transformado."""
    rangos = _rangos_op(negocio)
    cols = []
    for k in CONT_PARAMS:
        _, _, _, _, es_log = rangos[k]
        v = np.asarray(p[k], float)
        cols.append(np.log(v) if es_log else v)
    return np.column_stack(cols)


def _log_p0_raw(negocio):
    """Log-densidad constante de la previa uniforme en la caja transformada (incluye 1/2 de puestos_barra)."""
    rangos = _rangos_op(negocio)
    return float(-sum(np.log(t_hi - t_lo) for _, _, t_lo, t_hi, _ in rangos.values()) - np.log(2.0))


def _factibles(p, negocio, y):
    """Filtro físico mínimo de capacidad: la caja no puede cobrar más de lo que da; la barra admite acumulación temporal."""
    caja, barra = (np.array(negocio["personal"][k], float) for k in ("caja", "barra"))
    pico = np.array(negocio["pico"], bool)
    ritmo = y / jo.BLOQUE
    remotos = None if negocio.get("remotos") is None else np.array(negocio["remotos"], float)
    manos = np.minimum(barra[None], p["puestos_barra"][:, None])
    ok = np.all(ritmo[None] * p["cobro"][:, None] < 1.03 * caja[None], 1)
    ok &= (ritmo * negocio["pedidos_grupo"] + (0 if remotos is None else remotos / jo.BLOQUE))[pico].mean() * p["preparacion"] < 1.6 * manos[:, pico].mean(1)
    return ok


def sortear(n, negocio, rng, centro=None):
    """Candidatos al azar en los rangos o, si hay centro, alrededor de los que mejor encajan de cada rival."""
    p, manos = {}, max(negocio["personal"]["barra"])
    if centro is not None:
        k = centro["_rival"]
        eleccion = rng.integers(0, len(k), n)
    for nombre, q in jo.PARAMETROS.items():
        if nombre in ("personas_grupo", "personas_pico"):          # se despejan de las entradas, no se sortean
            continue
        if nombre == "puestos_barra":
            # la mitad con sitio para otra persona y la mitad sin él: es una pregunta de sí o no
            p[nombre] = centro[nombre][eleccion] if centro is not None else rng.choice([manos, manos + 1], n).astype(float)
            continue
        minimo, maximo = negocio.get("rangos", {}).get(nombre, (q.minimo, q.maximo))
        f, g = (np.log, np.exp) if q.log else (np.asarray, np.asarray)
        if centro is None:
            p[nombre] = g(rng.uniform(f(minimo), f(maximo), n))
        else:
            v = f(centro[nombre])
            ancho = {r: 0.6 * v[k == r].std() + 1e-3 for r in np.unique(k)}
            p[nombre] = np.clip(g(v[eleccion] + rng.normal(0, 1, n) * np.array([ancho[r] for r in k[eleccion]])), minimo, maximo)
    p["pedidos_grupo"] = np.full(n, negocio["pedidos_grupo"])
    return p


def _sample_trunc_norm(rng, mu, sd, lo, hi, n):
    """Muestreo exacto vectorizado de N(mu, sd^2) truncada a [lo, hi]."""
    a = ndtr((lo - mu) / sd)
    b = ndtr((hi - mu) / sd)
    if b - a < 1e-12:
        return np.full(n, float(np.clip(mu, lo, hi)))
    u = rng.uniform(a, b, n)
    u = np.clip(u, 1e-15, 1.0 - 1e-15)
    return np.clip(mu + sd * ndtri(u), lo, hi)


def _log_pdf_trunc_norm(x, mu, sd, lo, hi):
    """Log-densidad exacta de N(mu, sd^2) truncada a [lo, hi]."""
    a = ndtr((lo - mu) / sd)
    b = ndtr((hi - mu) / sd)
    Z = max(float(b - a), 1e-15)
    z = (x - mu) / sd
    return -0.5 * z * z - np.log(sd * np.sqrt(2.0 * np.pi) * Z)


def _espera_barra(s, M, p):
    """Tiempo medio en barra de un ticket completo (media k artículos) con paralelismo entre manos efectivas."""
    wq = jo.BLOQUE * (s["en_cola"] * M).sum(1) / np.maximum((s["entregan"] * M).sum(1), 1e-6)
    pagan_M = s["pagan"] * M
    pagan_tot = pagan_M.sum(1)
    b_flujo = (s["manos_barra"] * pagan_M).sum(1) / np.maximum(pagan_tot, 1e-6)
    b_prom = (s["manos_barra"] * M).sum(1) / max(int(M.sum()), 1)
    b_ef = np.where(pagan_tot > 1e-6, b_flujo, b_prom)
    k = np.asarray(p["pedidos_grupo"], float)
    return wq + p["preparacion"] * (1.0 + np.maximum(k - 1.0, 0.0) / np.maximum(b_ef, 1e-6))


def _minutos(s, M, p):
    w_caja = jo.BLOQUE * ((s["formados"] + s["en_caja"]) * M).sum(1) / np.maximum((s["pagan"] * M).sum(1), 1e-6)
    return w_caja + _espera_barra(s, M, p)


def _resume(s, pico, negocio, p):
    P = pico[None]
    f = {k: (s[k] * P).sum(1) for k in ("llegan", "no_entran", "abandonan", "pagan", "pedidos", "entregan")}
    f.update({k: (s[k] * P).sum(1) / pico.sum() for k in ("formados", "pendientes", "en_cola", "uso_caja", "uso_barra")})
    f["tickets_dia"] = s["pagan"].sum(1)
    f["tickets_resto"] = (s["pagan"] * (~P)).sum(1)
    f["espera_fila"] = f["formados"] * pico.sum() * jo.BLOQUE / np.maximum(f["pagan"], 1e-6)
    f["espera_barra"] = _espera_barra(s, P, p)
    f["espera"] = f["espera_fila"] + f["espera_barra"]
    # espera total vivida en el día y por franja (pico vs resto): quienes visitan en el pico recuerdan la espera del pico
    f["minutos"] = _minutos(s, np.ones_like(P), p)
    f["minutos_pico"] = _minutos(s, P, p)
    f["minutos_resto"] = _minutos(s, ~P, p) if (~pico).any() else f["minutos_pico"]
    # lo que cuenta quien mira la barra: en artículos o escalado a tickets si el servidor reporta tickets sin empezar
    escala_pend = float(negocio.get("escala_pendientes", 1.0))
    base_pend = f["en_cola"] if negocio.get("pendientes_sin_empezar") else f["pendientes"]
    f["pendientes_a_la_vista"] = base_pend / escala_pend
    return f


class Candidatos:
    """Juegos de parámetros operativos `(M_op,)` cruzados con la cuadratura de retorno `Q=9` y estado `log_peso (M_op, Q)`."""

    def __init__(self, n, negocio, registros, rng, centro=None, log_prior_rival=None, p_dado=None, log_q_mix=None):
        self.negocio, self.pico = negocio, np.array(negocio["pico"], bool)
        self.personal = acciones(negocio)
        self.remotos = None if negocio.get("remotos") is None else np.array(negocio["remotos"], float)
        y = registros["tickets"]                         # media por bloque
        if p_dado is not None:
            p = {k: np.asarray(v, float).copy() for k, v in p_dado.items()}
            M = len(p["cobro"])
        else:
            # Sortear hasta reunir `n` candidatos físicamente factibles
            lotes, total_ok = [], 0
            for _ in range(8):
                falta = n - total_ok
                if falta <= 0:
                    break
                cand = sortear(max(falta * 4, n * 2) if centro is None else max(falta * 2, n), negocio, rng, centro)
                ok = _factibles(cand, negocio, y)
                idx = np.flatnonzero(ok)[:falta]
                if len(idx):
                    lotes.append({k: v[idx] for k, v in cand.items()})
                    total_ok += len(idx)
            if not lotes:
                cand = sortear(n, negocio, rng, centro)
                p = cand
            else:
                p = {k: np.concatenate([q[k] for q in lotes]) for k in lotes[0]}
            M = len(p["cobro"])
        self.llegadas, s = jo.llegadas_que_explican(p, y, negocio["personal"], negocio["lote"], remotos=self.remotos)
        entradas = registros.get("entradas")
        if entradas is not None:
            # personas por grupo sale del nivel de las entradas; el factor del pico, de lo que falta por explicar
            dentro, valle = s["llegan"] - s["no_entran"], ~self.pico
            p["personas_grupo"] = entradas[valle].sum() / dentro[:, valle].sum(1)
            p["personas_pico"] = entradas[self.pico].sum() / dentro[:, self.pico].sum(1) / p["personas_grupo"]
        self.p = p
        self.base = _resume(s, self.pico, negocio, p)
        self.base["ajuste"] = np.sqrt(((s["pagan"] - y[None]) ** 2).mean(1)) / y.mean()
        # alivio potencial de espera en pico con +1 mano en caja o en barra libre (para clasificar cuello de botella)
        base_per = self.personal["nada"]
        pico_f = self.pico.astype(float)
        p_exp = {**p, "ritmo_nuevo": np.ones(M)}
        p_barra_libre = {**p_exp, "puestos_barra": np.maximum(p["puestos_barra"], base_per["barra"].max() + 1.0)}
        s_c = jo.simular(p_exp, self.llegadas, {**base_per, "caja": base_per["caja"] + pico_f}, negocio["lote"], remotos=self.remotos)
        s_b = jo.simular(p_barra_libre, self.llegadas, {**base_per, "barra": base_per["barra"] + pico_f}, negocio["lote"], remotos=self.remotos)
        self.base["baja_espera_caja"] = np.maximum(self.base["minutos_pico"] - _resume(s_c, self.pico, negocio, p_exp)["minutos_pico"], 0.0)
        self.base["baja_espera_barra"] = np.maximum(self.base["minutos_pico"] - _resume(s_b, self.pico, negocio, p_barra_libre)["minutos_pico"], 0.0)
        self.margen = rng.uniform(*negocio["margen_ticket"], M)
        self.distancia = np.zeros(M)
        self.cuadratura, self.pesos_q = clientes.cuadratura_retorno()
        self._usa_reaccion_fija = False
        self._reaccion = clientes.sortear(M, rng)
        # Previa balanceada fija en t=0 sobre los rivales físicamente factibles R_0
        r = self.rival()
        if log_prior_rival is None:
            presentes = {rv: float((r == rv).mean()) for rv in RIVALES}
            R0 = [rv for rv, fr in presentes.items() if fr >= MIN_SOPORTE_RIVAL]
            if not R0:
                R0 = [rv for rv, fr in presentes.items() if fr > 0]
            self.log_prior_rival = {rv: float(-np.log(len(R0) * presentes[rv])) for rv in R0}
        else:
            self.log_prior_rival = dict(log_prior_rival)
        log_bal = np.array([self.log_prior_rival.get(str(rv), -np.inf) for rv in r], float)
        if log_q_mix is not None:
            log_base_op = _log_p0_raw(negocio) + log_bal - np.asarray(log_q_mix, float)
        else:
            log_base_op = log_bal
        self.log_peso_base = log_base_op
        self.log_peso = log_base_op[:, None] + np.log(self.pesos_q)[None, :]
        self._olvida()

    @property
    def reaccion(self):
        return self._reaccion

    @reaccion.setter
    def reaccion(self, valor):
        self._reaccion = valor
        self._usa_reaccion_fija = True

    def __len__(self):
        return len(self.margen)

    def _olvida(self):
        """Borra lo simulado por acción; se vuelve a calcular cuando haga falta."""
        self._efecto, self._curva, self._pesos, self._de_mas, self._en_pico = {}, {}, {}, {}, {}

    def resume(self, s, p=None):
        return _resume(s, self.pico, self.negocio, self.p if p is None else p)

    @property
    def vivos(self):
        lw = self.log_peso
        ok_w = np.isfinite(lw).any(axis=1) if lw.ndim == 2 else np.isfinite(lw)
        return ok_w & (self.distancia <= 1)

    def pesos(self):
        """Pesos normalizados `W` de forma `(M_op, Q)` que suman 1."""
        lw = np.where((self.distancia <= 1)[:, None], self.log_peso, -np.inf)
        ok = np.isfinite(lw)
        if not ok.any():
            return np.zeros_like(lw)
        mx = float(lw[ok].max())
        w = np.where(ok, np.exp(lw - mx), 0.0)
        s = float(w.sum())
        return w / s if s > 0 else np.zeros_like(lw)

    def pesos_op(self):
        """Marginal posterior sobre partículas operativas `(M_op,)`."""
        return self.pesos().sum(axis=1)

    def ess_op(self):
        """Tamaño efectivo de muestra operativa `1 / sum_m W_op[m]^2`."""
        w = self.pesos_op()
        s2 = float(np.sum(w * w))
        return 1.0 / s2 if s2 > 0 else 0.0

    def masas_rivales(self):
        """Masa posterior `pi_t(r)` de cada rival estructural."""
        w_op, r = self.pesos_op(), self.rival()
        return {rv: float(w_op[r == rv].sum()) for rv in RIVALES}

    def quedan(self, cuales):
        """Conserva solo algunos candidatos."""
        self.p = {k: v[cuales] for k, v in self.p.items()}
        self.base = {k: v[cuales] for k, v in self.base.items()}
        self._reaccion = {k: v[cuales] for k, v in self._reaccion.items()}
        self._efecto, self._curva = ({a: {k: v[cuales] for k, v in e.items()} for a, e in x.items()} for x in (self._efecto, self._curva))
        self._pesos, self._de_mas, self._en_pico = ({a: v[cuales] for a, v in x.items()} for x in (self._pesos, self._de_mas, self._en_pico))
        self.llegadas, self.margen, self.distancia = self.llegadas[cuales], self.margen[cuales], self.distancia[cuales]
        self.log_peso_base = self.log_peso_base[cuales]
        self.log_peso = self.log_peso[cuales]
        return self

    def suma(self, otro):
        """Junta dos poblaciones; lo simulado por acción se vuelve a calcular cuando haga falta."""
        une = lambda a, b: {k: np.concatenate([a[k], b[k]]) for k in a}
        self.p, self.base, self._reaccion = une(self.p, otro.p), une(self.base, otro.base), une(self._reaccion, otro._reaccion)
        self._olvida()
        self.llegadas = np.concatenate([self.llegadas, otro.llegadas])
        self.margen = np.concatenate([self.margen, otro.margen])
        self.distancia = np.concatenate([self.distancia, otro.distancia])
        self.log_peso_base = np.concatenate([self.log_peso_base, otro.log_peso_base])
        self.log_peso = np.concatenate([self.log_peso, otro.log_peso], axis=0)
        return self

    def efecto(self, accion, novato=False):
        """Un día con la acción y las mismas llegadas. novato: la persona contratada, en sus primeras semanas."""
        if accion == "nada":
            return self.base
        clave = (accion, novato and accion.startswith("contratar"))
        if clave not in self._efecto:
            p = self.p if clave[1] else {**self.p, "ritmo_nuevo": np.ones(len(self))}
            self._efecto[clave] = self.resume(jo.simular(p, self.llegadas, self.personal[accion], self.negocio["lote"], remotos=self.remotos), p)
        return self._efecto[clave]

    def rival(self):
        """Qué explicación representa cada candidato (separa cuello de botella de abandono inmediato)."""
        perdida = 1 - self.base["pagan"] / np.maximum(self.base["llegan"], 1e-9)
        dW_c, dW_b = self.base["baja_espera_caja"], self.base["baja_espera_barra"]
        sin_alivio = np.maximum(dW_c, dW_b) < BAJA_ESPERA_MINIMA
        en_barra = self.base["uso_barra"] >= self.base["uso_caja"]
        en_caja = (dW_c > dW_b) | ((perdida >= PERDIDA_MINIMA) & (~en_barra))
        cabe = self.p["puestos_barra"] >= max(self.negocio["personal"]["barra"]) + 1
        return np.where((perdida < PERDIDA_MINIMA) & sin_alivio, "sin_perdida",
                        np.where(en_caja, "caja", np.where(cabe, "barra", "equipo")))

    def valor(self, accion, novato=False):
        """Pesos por día frente a no hacer nada con los clientes de hoy. Lo que se decide usa `decidir.total`, que cuenta a los que vuelven."""
        mas = self.efecto(accion, novato)["tickets_dia"] - self.base["tickets_dia"]
        return mas * self.margen - cuesta(accion, self.negocio)

    def centro(self, por_rival=40):
        """Los que mejor encajan de cada rival, para buscar cerca sin perder ninguno por el camino."""
        r = self.rival()
        w_op = self.pesos_op()
        i = np.concatenate([np.flatnonzero(r == k)[np.argsort(-w_op[r == k])[:por_rival]] for k in np.unique(r)])
        return {**{k: v[i] for k, v in self.p.items()}, "_rival": r[i]}


def rejuvenecer(c, registros, rng, eval_canales=None, mide_miran=False, asignacion=None, foco_idx=None, n_objetivo=None):
    """Rejuvenecimiento SMC con Balance Heuristic exacta (sin sesgo en pi_t(r) ni en `miran` no medido).

    - Construye componentes defensivos `q_j = 0.85 * N_trunc(mu_j, sd_j) + 0.15 * p_0` en el espacio transformado.
    - Si `mide_miran=False`, `miran` se muestrea 100 % desde `p_0` en todos los componentes.
    - Pondera cada nueva partícula con la densidad mezcla completa condicionada a factibilidad `sum_j (M_j / M) * q_j / Z_j`.
    """
    neg = c.negocio
    M_tot = len(c) if n_objetivo is None else int(n_objetivo)
    rangos = _rangos_op(neg)
    manos = float(max(neg["personal"]["barra"]))
    y = registros["tickets"]
    log_p0 = _log_p0_raw(neg)
    w_op = c.pesos_op()
    r_act = c.rival()
    X_t = _a_espacio_t(c.p, neg)
    cabe_act = (c.p["puestos_barra"] >= manos + 1.0).astype(float)

    # Construir lista de componentes (nombre, M_j, mu_j, sd_j, p_cabe_j)
    comps = []
    if foco_idx is not None:
        idx = np.asarray(foco_idx, int)
        wj = np.ones(len(idx), float) / max(len(idx), 1)
        mu = wj @ X_t[idx]
        var = wj @ ((X_t[idx] - mu) ** 2)
        sd = np.array([max(float(np.sqrt(var[d])) * 1.1, 0.08 * (rangos[k][3] - rangos[k][2])) for d, k in enumerate(CONT_PARAMS)])
        p_cabe = float(np.clip(0.85 * (wj @ cabe_act[idx]) + 0.15 * 0.5, 0.05, 0.95))
        comps.append(("foco", M_tot, mu, sd, p_cabe))
    else:
        if asignacion is not None:
            asig = {rv: int(m) for rv, m in asignacion.items() if m > 0 and (r_act == rv).any()}
            M_tot = sum(asig.values())
        else:
            masas = c.masas_rivales()
            activos = [rv for rv, pi in masas.items() if pi >= 1e-3 and (r_act == rv).any()]
            if not activos:
                activos = [rv for rv in RIVALES if (r_act == rv).any()]
            asig = {rv: max(32, int(round(M_tot * masas.get(rv, 1.0 / len(activos))))) for rv in activos}
            dif = M_tot - sum(asig.values())
            if dif != 0:
                mayor = max(asig, key=asig.get)
                asig[mayor] = max(1, asig[mayor] + dif)
        for rv, M_j in asig.items():
            m = r_act == rv
            wm = w_op[m]
            sw = float(wm.sum())
            wj = wm / sw if sw > 0 else np.ones(int(m.sum()), float) / max(int(m.sum()), 1)
            Xm = X_t[m]
            mu = wj @ Xm
            var = wj @ ((Xm - mu) ** 2)
            sd = np.array([max(float(np.sqrt(var[d])) * 1.15, 0.06 * (rangos[k][3] - rangos[k][2])) for d, k in enumerate(CONT_PARAMS)])
            p_cabe = float(np.clip(0.85 * (wj @ cabe_act[m]) + 0.15 * 0.5, 0.05, 0.95))
            comps.append((rv, M_j, mu, sd, p_cabe))

    def _draw_comp(mu, sd, p_cabe, n_draw):
        """Sortea `n_draw` candidatos desde el componente defensivo `0.85 * N_trunc + 0.15 * p_0`."""
        es_base = rng.random(n_draw) < 0.15
        out = {}
        for d, k in enumerate(CONT_PARAMS):
            lo, hi, t_lo, t_hi, es_log = rangos[k]
            if k == "miran" and not mide_miran:
                xt = rng.uniform(t_lo, t_hi, n_draw)
            else:
                xt_g = _sample_trunc_norm(rng, mu[d], sd[d], t_lo, t_hi, n_draw)
                xt_0 = rng.uniform(t_lo, t_hi, n_draw)
                xt = np.where(es_base, xt_0, xt_g)
            out[k] = np.exp(xt) if es_log else xt
        cb_g = rng.random(n_draw) < p_cabe
        cb_0 = rng.random(n_draw) < 0.5
        out["puestos_barra"] = manos + np.where(es_base, cb_0, cb_g).astype(float)
        out["pedidos_grupo"] = np.full(n_draw, float(neg["pedidos_grupo"]))
        return out

    def _log_q_comp(p_all, X_all, mu, sd, p_cabe):
        """Log-densidad exacta `log(0.85 * q_gauss + 0.15 * p_0_raw)` en cada partícula."""
        log_g = np.zeros(len(X_all), float)
        for d, k in enumerate(CONT_PARAMS):
            _, _, t_lo, t_hi, _ = rangos[k]
            if k == "miran" and not mide_miran:
                log_g += -np.log(t_hi - t_lo)
            else:
                log_g += _log_pdf_trunc_norm(X_all[:, d], mu[d], sd[d], t_lo, t_hi)
        es_cabe = p_all["puestos_barra"] >= manos + 0.5
        log_g += np.where(es_cabe, np.log(p_cabe), np.log(1.0 - p_cabe))
        a = np.log(0.85) + log_g
        b = np.log(0.15) + log_p0
        mx = np.maximum(a, b)
        return mx + np.log(np.exp(a - mx) + np.exp(b - mx))

    # Muestrear exactamente M_j factibles por componente y estimar Z_j = P_{q_j}(ok) sin sesgo
    lotes, Z_comp = [], []
    for _, M_j, mu, sd, p_cabe in comps:
        aceptados, n_ok, n_tot = [], 0, 0
        for _ in range(12):
            falta = M_j - n_ok
            if falta <= 0:
                break
            n_try = max(int(falta * 2.5), 64)
            cand = _draw_comp(mu, sd, p_cabe, n_try)
            ok = _factibles(cand, neg, y)
            n_tot += n_try
            idx = np.flatnonzero(ok)
            if len(idx) > falta:
                # Mantener estimación insesgada de Z_j usando el prefijo exacto hasta completar falta
                ultimo = int(idx[falta - 1])
                n_tot = n_tot - n_try + (ultimo + 1)
                idx = idx[:falta]
            if len(idx):
                aceptados.append({k: v[idx] for k, v in cand.items()})
                n_ok += len(idx)
        if not aceptados:
            cand = _draw_comp(mu, sd, p_cabe, M_j)
            aceptados = [cand]
            n_ok, n_tot = M_j, M_j
        lotes.append({k: np.concatenate([q[k] for q in aceptados]) for k in aceptados[0]})
        Z_comp.append(max(n_ok / max(n_tot, 1), 1e-6))

    p_nuevo = {k: np.concatenate([q[k] for q in lotes]) for k in lotes[0]}
    X_nuevo = _a_espacio_t(p_nuevo, neg)
    M_real = len(X_nuevo)

    # Densidad mezcla completa Balance Heuristic: sum_j (M_j / M_real) * q_j_raw / Z_j
    log_terms = []
    for (_, M_j, mu, sd, p_cabe), Z_j in zip(comps, Z_comp):
        log_w_j = np.log(M_j / M_real) - np.log(Z_j)
        log_terms.append(log_w_j + _log_q_comp(p_nuevo, X_nuevo, mu, sd, p_cabe))
    log_terms = np.vstack(log_terms)
    mx = log_terms.max(axis=0)
    log_q_mix = mx + np.log(np.exp(log_terms - mx).sum(axis=0))

    nuevo = Candidatos(M_real, neg, registros, rng, log_prior_rival=c.log_prior_rival, p_dado=p_nuevo, log_q_mix=log_q_mix)
    if eval_canales is not None:
        ll = eval_canales(nuevo)
        nuevo.log_peso = nuevo.log_peso + ll
    return nuevo
