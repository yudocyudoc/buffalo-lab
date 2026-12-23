"""Modelos rivales: el mismo flujo de trabajo con distintas restricciones, y las acciones que se comparan.

Un «candidato» es un juego de parámetros junto con las llegadas que harían falta para producir los tickets observados.
La proporción de candidatos que apoya algo no es una probabilidad: depende de los rangos de partida.
"""
import numpy as np

from . import jornada as jo

MOLESTIA = 0.1            # lo que cuesta cambiar un puesto o un turno, como parte del costo de contratar; juicio, el dueño puede fijarlo
PERDIDA_MINIMA = 0.03     # por debajo, la pérdida por espera se trata como «casi nada»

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
    """Personal por bloque de cada acción posible. Una acción que deja un puesto vacío no existe."""
    base = {k: np.array(v, float) for k, v in negocio["personal"].items()}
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
    return negocio["costo_turno"] * (1.0 if accion.startswith("contratar") else MOLESTIA)


def sortear(n, negocio, rng, centro=None):
    """Candidatos al azar en los rangos, o alrededor de los que siguen en pie."""
    p = {}
    eleccion = rng.integers(0, len(centro["cobro"]), n) if centro is not None else None
    for k, q in jo.PARAMETROS.items():
        if k == "personas_grupo":
            continue
        lo, hi = q.minimo, q.maximo
        if k == "puestos_barra":
            lo, hi = max(negocio["personal"]["barra"]), max(negocio["personal"]["barra"]) + 1
            # la mitad con sitio para otra persona y la mitad sin él: es una pregunta de sí o no
            p[k] = centro[k][eleccion] if centro is not None else rng.choice([lo, hi], n).astype(float)
            continue
        f, g = (np.log, np.exp) if q.log else (float, np.asarray)
        if centro is None:
            p[k] = g(rng.uniform(f(lo), f(hi), n))
        else:
            v = np.log(centro[k]) if q.log else centro[k]
            p[k] = np.clip(g(v[eleccion] + rng.normal(0, 0.5 * v.std() + 1e-3, n)), lo, hi)
    p["pedidos_grupo"] = np.full(n, negocio["pedidos_grupo"])
    return p


def _resume(s, pico):
    P = pico[None]
    f = {k: (s[k] * P).sum(1) for k in ("llegan", "no_entran", "abandonan", "pagan", "pedidos", "entregan")}
    f.update({k: (s[k] * P).sum(1) / pico.sum() for k in ("formados", "pendientes", "uso_caja", "uso_barra")})
    f["tickets_dia"] = s["pagan"].sum(1)
    f["espera_fila"] = f["formados"] * pico.sum() * jo.BLOQUE / np.maximum(f["pagan"], 1e-6)
    f["espera_barra"] = f["pendientes"] * pico.sum() * jo.BLOQUE / np.maximum(f["entregan"], 1e-6)
    f["espera"] = f["espera_fila"] + f["espera_barra"]
    return f


class Candidatos:
    """Juegos de parámetros, sus llegadas y lo que daría cada acción."""

    def __init__(self, n, negocio, registros, rng, centro=None):
        self.negocio, self.pico = negocio, np.array(negocio["pico"], bool)
        y = registros["tickets"]                         # media por bloque
        p = sortear(n * (4 if centro is None else 2), negocio, rng, centro)
        # sin capacidad para lo que ya se vende en el mejor tramo, no hay nada que simular
        caja, barra = (np.array(negocio["personal"][k], float) for k in ("caja", "barra"))
        ritmo = y / jo.BLOQUE
        ok = np.all(ritmo[None] * p["cobro"][:, None] < 1.03 * caja[None], 1)
        ok &= np.all(ritmo[None] * negocio["pedidos_grupo"] * p["preparacion"][:, None]
                     < 1.03 * np.minimum(barra[None], p["puestos_barra"][:, None]), 1)
        i = np.flatnonzero(ok)[:n]
        p = {k: v[i] for k, v in p.items()}
        lote = negocio["lote"]
        self.llegadas, s = jo.llegadas_que_explican(p, y, negocio["personal"], lote)
        # personas por grupo sale del nivel de las entradas; el factor del pico, de lo que falta por explicar
        entradas = registros.get("entradas")
        if entradas is not None:
            dentro = s["llegan"] - s["no_entran"]
            valle = ~self.pico
            p["personas_grupo"] = entradas[valle].sum() / dentro[:, valle].sum(1)
            p["personas_pico"] = entradas[self.pico].sum() / dentro[:, self.pico].sum(1) / p["personas_grupo"]
        else:
            p["personas_grupo"] = np.full(len(i), np.nan)
        self.p = p
        malo = np.abs(s["pagan"] - y[None])
        self.ajuste = np.sqrt((malo ** 2).mean(1)) / y.mean()
        self.base = _resume(s, self.pico)
        self.margen = rng.uniform(*negocio["margen_ticket"], len(i))
        self.efecto = {}
        self._simula_acciones(lote)
        self.vivos = np.ones(len(i), bool)
        self.motivos = {}

    def _simula_acciones(self, lote):
        """Cada acción con las mismas llegadas: efecto inmediato. Las contrataciones, además, ya con práctica."""
        for a, per in acciones(self.negocio).items():
            if a == "nada":
                self.efecto[a] = self.base
                continue
            self.efecto[a] = _resume(jo.simular({**self.p, "ritmo_nuevo": np.ones_like(self.margen)}, self.llegadas, per, lote), self.pico)
            if a.startswith("contratar"):
                self.efecto[a + "/primeras_semanas"] = _resume(jo.simular(self.p, self.llegadas, per, lote), self.pico)

    def rival(self):
        """Qué explicación representa cada candidato."""
        perdida = 1 - self.base["pagan"] / np.maximum(self.base["llegan"], 1e-9)
        en_barra = self.base["uso_barra"] >= self.base["uso_caja"]
        cabe = self.p["puestos_barra"] >= max(self.negocio["personal"]["barra"]) + 1
        return np.where(perdida < PERDIDA_MINIMA, "sin_perdida",
                        np.where(~en_barra, "caja", np.where(cabe, "barra", "equipo")))

    def descarta(self, bien, motivo):
        """Quita lo que no encaja y anota qué evidencia quitó a cada rival."""
        r = self.rival()
        for k in RIVALES:
            antes = (self.vivos & (r == k)).sum()
            if antes and not (self.vivos & bien & (r == k)).any():
                self.motivos[k] = motivo
        self.vivos &= bien

    def valor(self, accion, plazo=""):
        """Pesos por día frente a no hacer nada, sin contar clientes que regresen más."""
        mas = self.efecto[accion + plazo]["tickets_dia"] - self.base["tickets_dia"]
        return mas * self.margen - cuesta(accion, self.negocio)

    def centro(self):
        return {k: v[self.vivos] for k, v in self.p.items()}
