"""Modelos rivales: el mismo flujo de trabajo con distintas restricciones, y las acciones que se comparan.

Un «candidato» es un juego de parámetros junto con las llegadas que harían falta para producir los tickets observados.
La proporción de candidatos que apoya algo no es una probabilidad: depende de los rangos de partida.
"""
import numpy as np

from . import clientes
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


def _minutos(s, M):
    return jo.BLOQUE * (((s["formados"] + s["en_caja"]) * M).sum(1) / np.maximum((s["pagan"] * M).sum(1), 1e-6)
                        + (s["pendientes"] * M).sum(1) / np.maximum((s["entregan"] * M).sum(1), 1e-6))


def _resume(s, pico, negocio):
    P = pico[None]
    f = {k: (s[k] * P).sum(1) for k in ("llegan", "no_entran", "abandonan", "pagan", "pedidos", "entregan")}
    f.update({k: (s[k] * P).sum(1) / pico.sum() for k in ("formados", "pendientes", "en_cola", "uso_caja", "uso_barra")})
    f["tickets_dia"] = s["pagan"].sum(1)
    f["tickets_resto"] = (s["pagan"] * (~P)).sum(1)
    f["espera_fila"] = f["formados"] * pico.sum() * jo.BLOQUE / np.maximum(f["pagan"], 1e-6)
    f["espera_barra"] = f["pendientes"] * pico.sum() * jo.BLOQUE / np.maximum(f["entregan"], 1e-6)
    f["espera"] = f["espera_fila"] + f["espera_barra"]
    # espera total vivida en el día y por franja (pico vs resto): quienes visitan en el pico recuerdan la espera del pico
    f["minutos"] = _minutos(s, np.ones_like(P))
    f["minutos_pico"] = _minutos(s, P)
    f["minutos_resto"] = _minutos(s, ~P) if (~pico).any() else f["minutos_pico"]
    # lo que cuenta quien mira la barra: todos los pedidos sin entregar o solo los que nadie ha empezado
    f["pendientes_a_la_vista"] = f["en_cola"] if negocio.get("pendientes_sin_empezar") else f["pendientes"]
    return f


class Candidatos:
    """Juegos de parámetros con sus llegadas. `distancia` dice cuánto se aparta cada uno de la evidencia; encaja si es 1 o menos."""

    def __init__(self, n, negocio, registros, rng, centro=None):
        self.negocio, self.pico = negocio, np.array(negocio["pico"], bool)
        self.personal = acciones(negocio)
        y = registros["tickets"]                         # media por bloque
        p = sortear(n * (4 if centro is None else 2), negocio, rng, centro)
        # La caja no puede cobrar más de lo que da. La barra sí puede ir por debajo de lo que se cobra durante un rato:
        # para eso se acumulan los pedidos. Solo se descarta de antemano lo que no saldría ni con mucha holgura.
        caja, barra = (np.array(negocio["personal"][k], float) for k in ("caja", "barra"))
        ritmo, self.remotos = y / jo.BLOQUE, None if negocio.get("remotos") is None else np.array(negocio["remotos"], float)
        manos = np.minimum(barra[None], p["puestos_barra"][:, None])
        ok = np.all(ritmo[None] * p["cobro"][:, None] < 1.03 * caja[None], 1)
        ok &= (ritmo * negocio["pedidos_grupo"] + (0 if self.remotos is None else self.remotos / jo.BLOQUE))[self.pico].mean() * p["preparacion"] < 1.6 * manos[:, self.pico].mean(1)
        i = np.flatnonzero(ok if ok.any() else np.ones_like(ok))[:n]          # si nada pasa, que lo diga la comparación y no un error
        p = {k: v[i] for k, v in p.items()}
        self.llegadas, s = jo.llegadas_que_explican(p, y, negocio["personal"], negocio["lote"], remotos=self.remotos)
        entradas = registros.get("entradas")
        if entradas is not None:
            # personas por grupo sale del nivel de las entradas; el factor del pico, de lo que falta por explicar
            dentro, valle = s["llegan"] - s["no_entran"], ~self.pico
            p["personas_grupo"] = entradas[valle].sum() / dentro[:, valle].sum(1)
            p["personas_pico"] = entradas[self.pico].sum() / dentro[:, self.pico].sum(1) / p["personas_grupo"]
        self.p = p
        self.base = _resume(s, self.pico, negocio)
        self.base["ajuste"] = np.sqrt(((s["pagan"] - y[None]) ** 2).mean(1)) / y.mean()
        self.margen = rng.uniform(*negocio["margen_ticket"], len(i))
        self.distancia = np.zeros(len(i))
        self.log_peso = None
        self.reaccion = clientes.sortear(len(i), rng)
        self._olvida()

    def __len__(self):
        return len(self.margen)

    def _olvida(self):
        """Borra lo simulado por acción; se vuelve a calcular cuando haga falta."""
        self._efecto, self._curva, self._pesos, self._de_mas, self._en_pico = {}, {}, {}, {}, {}

    def resume(self, s):
        return _resume(s, self.pico, self.negocio)

    @property
    def vivos(self):
        return self.distancia <= 1

    def quedan(self, cuales):
        """Conserva solo algunos candidatos."""
        self.p = {k: v[cuales] for k, v in self.p.items()}
        self.base = {k: v[cuales] for k, v in self.base.items()}
        self.reaccion = {k: v[cuales] for k, v in self.reaccion.items()}
        self._efecto, self._curva = ({a: {k: v[cuales] for k, v in e.items()} for a, e in x.items()} for x in (self._efecto, self._curva))
        self._pesos, self._de_mas, self._en_pico = ({a: v[cuales] for a, v in x.items()} for x in (self._pesos, self._de_mas, self._en_pico))
        self.llegadas, self.margen, self.distancia = self.llegadas[cuales], self.margen[cuales], self.distancia[cuales]
        if self.log_peso is not None:
            self.log_peso = self.log_peso[cuales]
        return self

    def suma(self, otro):
        """Junta dos poblaciones; lo simulado por acción se vuelve a calcular cuando haga falta."""
        une = lambda a, b: {k: np.concatenate([a[k], b[k]]) for k in a}
        self.p, self.base, self.reaccion = une(self.p, otro.p), une(self.base, otro.base), une(self.reaccion, otro.reaccion)
        self._olvida()
        self.llegadas = np.concatenate([self.llegadas, otro.llegadas])
        self.margen = np.concatenate([self.margen, otro.margen])
        self.distancia = np.concatenate([self.distancia, otro.distancia])
        self.log_peso = None
        return self

    def efecto(self, accion, novato=False):
        """Un día con la acción y las mismas llegadas. novato: la persona contratada, en sus primeras semanas."""
        if accion == "nada":
            return self.base
        clave = (accion, novato and accion.startswith("contratar"))
        if clave not in self._efecto:
            p = self.p if clave[1] else {**self.p, "ritmo_nuevo": np.ones(len(self))}
            self._efecto[clave] = self.resume(jo.simular(p, self.llegadas, self.personal[accion], self.negocio["lote"], remotos=self.remotos))
        return self._efecto[clave]

    def rival(self):
        """Qué explicación representa cada candidato."""
        perdida = 1 - self.base["pagan"] / np.maximum(self.base["llegan"], 1e-9)
        en_barra = self.base["uso_barra"] >= self.base["uso_caja"]
        cabe = self.p["puestos_barra"] >= max(self.negocio["personal"]["barra"]) + 1
        return np.where(perdida < PERDIDA_MINIMA, "sin_perdida",
                        np.where(~en_barra, "caja", np.where(cabe, "barra", "equipo")))

    def valor(self, accion, novato=False):
        """Pesos por día frente a no hacer nada con los clientes de hoy. Lo que se decide usa `decidir.total`, que cuenta a los que vuelven."""
        mas = self.efecto(accion, novato)["tickets_dia"] - self.base["tickets_dia"]
        return mas * self.margen - cuesta(accion, self.negocio)

    def centro(self, por_rival=40):
        """Los que mejor encajan de cada rival, para buscar cerca sin perder ninguno por el camino."""
        r = self.rival()
        i = np.concatenate([np.flatnonzero(r == k)[np.argsort(self.distancia[r == k])[:por_rival]] for k in np.unique(r)])
        return {**{k: v[i] for k, v in self.p.items()}, "_rival": r[i]}
