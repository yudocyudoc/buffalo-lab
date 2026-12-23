"""Inferencia inversa: dados unos datos observados, qué combinaciones de piezas pueden producirlos.

Entrega el conjunto de estructuras compatibles, las descartadas con su evidencia, la procedencia de
cada pieza y qué dato separaría a las que siguen en pie. Nunca entrega «el» modelo.
"""
import hashlib
import itertools
import time
from pathlib import Path

import numpy as np
from scipy.stats import chi2, norm

from .fuentes import recomendar
from .piezas import (BIBLIOTECA, INDICE, INTENSIDAD_DE, NOMBRES, NOMBRES_COMODINES, NUCLEO, OBSERVABLES, PARAMETROS,
                     PARAMETROS_DE, SUPUESTOS_NUCLEO, limites, simular)

NK = len(NUCLEO)
ALFA_AJUSTE = 0.01      # error por estructura en la prueba de reproducción
ALFA_COMPARACION = 0.01  # error por estructura al compararla con todas las demás

# Diferencia relativa que se admite entre las fórmulas del motor y las del negocio, además del error de
# medición. Sin ella, una curva de espera algo distinta parecería un mecanismo ausente.
TOLERANCIA = {"visitas": 0.02, "compras": 0.02, "ventas_registradas": 0.02, "clientes_activos": 0.02,
              "personal": 0.02, "espera": 0.12}
DEMANDA = ("visitas", "compras", "ventas_registradas")
# Deriva lenta que se admite en la relación entre fuentes (tamaño de grupo, conversión, conteo de la puerta) sin
# buscarle un mecanismo. Es una diferencia que dura semanas: promediar más días no la borra.
DERIVA, DURACION_DERIVA = 0.03, 60.0
MARGEN_SOSPECHA = 10.0  # elegido con casos_externos.py 3000-3023 y el ensayo 01

VEREDICTOS = {
    "nucleo_basta": "Los datos no exigen ninguna pieza: el núcleo sin cambios los reproduce.",
    "una_combinacion": "Una sola combinación mínima reproduce los datos, entre las exploradas.",
    "no_distinguible": "Varias combinaciones mínimas reproducen los datos: no permiten distinguirlas.",
    "biblioteca_insuficiente": "Ninguna combinación explorada reproduce los datos.",
}


def huella_biblioteca():
    """Hash de las piezas y del motor, para congelarlos antes de una prueba."""
    h = hashlib.sha256()
    for f in ("piezas.py", "inferencia.py", "fuentes.py", "turno.py", "diario.py", "cuenta.py", "fluctuacion.py", "senal.py",
              "cuestionario.py", "investigar.py",
              "catalogo_ensayo_02.json"):
        h.update((Path(__file__).parent / f).read_bytes().replace(b"\r\n", b"\n"))
    return h.hexdigest()


class Problema:
    """Datos observados, con su error, y entradas externas conocidas.

    datos = {"dias": 182, "bloque": 7,
             "entradas": {"precio": [...], "personal_programado": [...], "calendario": [...],
                          "mantenimiento": [días]},
             "observables": {"visitas": {"valores": [... o null], "error_relativo": 0.03,
                                         "error_absoluto": 0, "conteo": true}}}
    Cada valor es la media diaria de un bloque. `conteo` añade la variación de Poisson.
    """

    def __init__(self, datos, tolerancia=None, supuesto=None):
        self.supuesto = supuesto  # respuesta alternativa que se pone a prueba, ver SUPUESTOS
        self.tolerar_deriva = tolerancia is None
        tolerancia = TOLERANCIA if tolerancia is None else tolerancia
        self.dias, self.bloque = int(datos["dias"]), int(datos.get("bloque", 7))
        if self.dias % self.bloque:
            raise ValueError("dias debe ser múltiplo de bloque")
        self.nb = self.dias // self.bloque
        self.confirmados = datos.get("supuestos_confirmados", ())
        self.crudo = {k: v for k, v in datos.get("entradas", {}).items() if v is not None}
        self.entradas = dict(self.crudo)
        if not datos.get("observables"):
            raise ValueError("Hace falta al menos un observable")
        self.obs, self.filas, self.varianza_conteo = {}, [], {}
        for nombre, o in datos["observables"].items():
            if nombre not in OBSERVABLES:
                raise ValueError(f"Observable desconocido: {nombre}")
            y = np.array([np.nan if v is None else v for v in o["valores"]], float)
            if len(y) != self.nb:
                raise ValueError(f"{nombre}: se esperaban {self.nb} valores")
            var = (o.get("error_relativo", 0) * y) ** 2 + o.get("error_absoluto", 0) ** 2
            if not {"error_relativo", "error_absoluto", "conteo"} & set(o):
                raise ValueError(f"{nombre}: falta el error de medición")
            var = var + (tolerancia.get(nombre, 0) * np.maximum(y, 0.1 * np.nanmedian(y))) ** 2
            if nombre == "espera" and tolerancia.get(nombre):
                # la forma de la curva importa más cuanto más se aleja la espera de su punto de partida
                inicio = np.nanmedian(y[:4]) if np.isfinite(y[:4]).any() else np.nanmedian(y)
                lejos = np.abs(np.log(np.maximum(y, 1e-3) / max(inicio, 1e-3)))
                var = var + (0.25 * np.minimum(lejos, 2) * y) ** 2
            if nombre == "personal" and tolerancia.get(nombre):
                var = var + 0.25 ** 2  # se contrata por personas enteras; el modelo lo hace de forma continua
            if o.get("conteo") and nombre != "personal":  # los turnos se cuentan, pero no son al azar
                pois = np.array(o["varianza_conteo"], float) if "varianza_conteo" in o else \
                    np.maximum(y, 1.0 / self.bloque) / self.bloque
                self.varianza_conteo[nombre] = pois
                var = var + pois
            ok = np.isfinite(y)
            if not ok.any() or np.any(var[ok] <= 0):
                raise ValueError(f"{nombre}: faltan valores o el error de medición es cero")
            self.obs[nombre] = (y, np.sqrt(np.where(ok, var, 1.0)), ok)
            self.filas += [(nombre, int(b)) for b in np.flatnonzero(ok)]
        self.n = len(self.filas)
        self.unidades = {k: datos["observables"][k].get("unidad") for k in self.obs}
        self._patron_semanal()
        self._variacion_comun()
        lo, hi, neutro = limites(self.dias)

        def nivel(*nombres):
            for q in nombres:
                if q in self.obs:
                    y, _, ok = self.obs[q]
                    return float(np.median(y[ok][:4]))
            return 1.0
        for par, v in (("V0", nivel("visitas", "compras", "ventas_registradas")),
                       ("Wb", nivel("espera")), ("S0", nivel("personal"))):
            i = INDICE[par]
            lo[i], hi[i], neutro[i] = lo[i] * v, hi[i] * v, v
        if "clientes_activos" in self.obs:  # la frecuencia queda anclada por visitas / activos
            i = INDICE["frecuencia"]
            neutro[i] = np.clip(neutro[INDICE["V0"]] / nivel("clientes_activos"), lo[i], hi[i])
        i, compra = INDICE["compras_por_visita"], nivel("compras", "ventas_registradas")
        if "visitas" in self.obs and ("compras" in self.obs or "ventas_registradas" in self.obs):
            neutro[i] = np.clip(compra / nivel("visitas"), lo[i], hi[i])
        else:  # sin ambas medidas no se separa del nivel de visitas
            lo[i], hi[i] = 1 - 1e-6, 1 + 1e-6
        if supuesto == "cada_visita_es_un_cliente" and hi[i] > 1.1:
            lo[i], hi[i], neutro[i] = 1 - 1e-6, 1 + 1e-6, 1
        i = INDICE["compras_sin_visita"]
        neutro[i] = {"compras_por_otro_canal": 0.25, "entradas_que_no_son_clientes": -0.15}.get(supuesto, 0)
        lo[i], hi[i] = neutro[i] - 1e-6, neutro[i] + 1e-6
        self.lo, self.hi, self.neutro = lo, hi, neutro
        self.log = np.array([q.log for q in PARAMETROS])
        self.simulaciones = 0

    # búsqueda en [0, 1] por parámetro
    def natural(self, U):
        lin = self.lo + U * (self.hi - self.lo)
        a, b = np.log(np.where(self.log, self.lo, 1)), np.log(np.where(self.log, self.hi, 1))
        return np.where(self.log, np.exp(a + U * (b - a)), lin)

    def unitario(self, X):
        lin = (X - self.lo) / (self.hi - self.lo)
        a, b = np.log(np.where(self.log, self.lo, 1)), np.log(np.where(self.log, self.hi, np.e))
        return np.clip(np.where(self.log, (np.log(np.where(self.log, X, 1)) - a) / (b - a), lin), 0, 1)

    def bloques(self, serie):
        return serie.reshape(len(serie), -1, self.bloque).mean(2)

    def residuos(self, U, rapido=False):
        self.simulaciones += len(U)
        X = self.natural(U)
        sal = simular(X.astype(np.float32) if rapido else X, self.entradas, self.dias)
        r = [((self.bloques(sal[k]) - np.where(ok, y, 0)) / s)[:, ok] for k, (y, s, ok) in self.obs.items()]
        return np.concatenate(r, 1) @ self.blanqueo.T

    def _patron_semanal(self):
        """Menos personal los domingos no es menos capacidad: responde a menos demanda."""
        s = self.entradas.get("personal_programado")
        if s is None or self.supuesto == "menos_turno_es_menos_capacidad" or "calendario" in self.entradas or self.dias < 28:
            return
        s = np.asarray(s, float)
        patron = s[:28].reshape(4, 7).mean(0)
        self.entradas["personal_programado"] = s / np.resize(patron / patron.mean(), self.dias)

    def _variacion_comun(self):
        """Lo que mueve a la vez visitas y compras no es error de cada fuente: son los mismos clientes. Con
        dos fuentes o más se mide cuánto comparten con los saltos entre bloques vecinos, incluido el azar
        del conteo, y se descuenta una sola vez. Con una, se compara su salto con el error declarado.
        Los bloques sueltos muy distintos de sus dos vecinos se apartan: se preguntan, no se explican."""
        grupo = [k for k in DEMANDA if k in self.obs]
        self.sd_comun, self.atipicas, self.exceso = 0.0, [], None
        self.blanqueo = np.eye(self.n)
        if not grupo or self.nb < 10:
            return
        Y = np.array([np.where(ok, y, np.nan) for y, _, ok in (self.obs[k] for k in grupo)])
        if (np.isfinite(Y).sum(1) < 10).any() or (Y[np.isfinite(Y)] <= 0).any():
            return
        L = np.log(Y / np.nanmedian(Y, 1)[:, None])
        S2 = np.array([self.obs[k][1] ** 2 for k in grupo]) / Y ** 2
        P2 = np.array([self.varianza_conteo.get(k, np.zeros(self.nb)) for k in grupo]) / Y ** 2
        if {"compras", "ventas_registradas"} <= set(grupo):  # lo que se deja de registrar también es al azar
            i, j = grupo.index("compras"), grupo.index("ventas_registradas")
            S2[j] += np.clip(Y[i] - Y[j], 0, None) / Y[i] * P2[j]
        p, d2 = np.nanmedian(P2, 1), (L[:, 2:] - 2 * L[:, 1:-1] + L[:, :-2]) / np.sqrt(6)

        def var(x):
            return (1.4826 * np.nanmedian(np.abs(x))) ** 2
        declarada = self.supuesto == "la_variacion_declarada_basta"
        if len(grupo) == 1:
            propio2, total2 = float(np.nanmedian(S2[0])), var(d2[0])
            self.exceso = float(np.sqrt(total2 / propio2))
            extra2 = 1e-12 if declarada else float(np.clip(total2 - propio2, 0.01 ** 2, 0.05 ** 2))
            comun2 = np.full(self.nb, extra2)
        else:
            pares = [(var(a + b) - var(a - b)) / 4 for a, b in itertools.combinations(d2, 2)]
            K = float(max(np.mean(pares), 0.0))
            azar = min(K, float(p.max()))
            if p.max() > 0:
                self.exceso = float(np.sqrt(max(K, p.max()) / p.max()))
            extra2 = 1e-12 if declarada else float(np.clip(K - azar, 0.01 ** 2, 0.05 ** 2))
            forma = P2[p > 0] / p[p > 0][:, None] if azar else np.ones((1, self.nb))
            comun2 = extra2 + azar * np.where(np.isfinite(forma), forma, 1.0).mean(0)
            for i, k in enumerate(grupo):
                resto = S2[i] - np.minimum(azar, p[i]) * (P2[i] / p[i] if p[i] > 0 else 0)
                # si una fuente salta más de lo declarado por su cuenta, ese ruido es suyo
                piso = max(var(d2[i]) - K - float(np.nanmedian(resto)), 0.0)
                y, s, ok = self.obs[k]
                self.obs[k] = (y, np.where(ok, np.sqrt(np.maximum(resto + min(piso, max(0.05 ** 2, p[i])), 1e-8)) * y, s), ok)
            S2 = np.array([self.obs[k][1] ** 2 for k in grupo]) / Y ** 2
        self.sd_comun = float(np.sqrt(extra2))
        err = np.sqrt(np.nanmedian(S2, 1))
        sd = float(np.sqrt(np.median(comun2) + (err ** 2).sum() / len(grupo) ** 2))
        m = np.where(np.isfinite(L).all(0), L.mean(0), np.nan)
        for b in range(1, self.nb - 1):
            if not np.isfinite(m[b - 1:b + 2]).all():
                continue
            for signo in (1, -1):
                # se aparta de ambas vecinas, y lo hace igual en todas las fuentes de demanda
                salto = min(signo * (m[b] - m[b - 1]), signo * (m[b] - m[b + 1]))
                juntas = (L[:, b] - (L[:, b - 1] + L[:, b + 1]) / 2)
                if salto > 3 * np.sqrt(2) * sd and np.ptp(juntas) < 4 * np.sqrt(2) * max(np.median(err), 0.02):
                    self.atipicas.append((float(salto), b))
        self.atipicas = sorted(b for _, b in sorted(self.atipicas, reverse=True)[:max(self.nb // 10, 1)])
        if self.supuesto == "las_semanas_raras_cuentan":
            self.atipicas = []
        pos = {f: i for i, f in enumerate(self.filas)}
        for b in range(self.nb):
            hay = [k for k in grupo if (k, b) in pos]
            if not hay:
                continue
            i = [pos[k, b] for k in hay]
            comun = float(np.sqrt(comun2[b])) if b not in self.atipicas else 0.5
            v = np.array([self.obs[k][0][b] / self.obs[k][1][b] for k in hay]) * comun
            if ("espera", b) in pos:  # un bloque de más gente también alarga la espera, sin saber cuánto
                y, s, _ = self.obs["espera"]
                i.append(pos["espera", b])
                propia = np.hypot(1.0, 1.2 * comun * y[b] / s[b])
                v = np.append(v, 2.5 * comun * y[b] / s[b] / propia)
                self.blanqueo[i[-1], i[-1]] = 1 / propia
            escala = np.diag(self.blanqueo[i, i])
            self.blanqueo[np.ix_(i, i)] = np.linalg.inv(np.linalg.cholesky(np.eye(len(i)) + np.outer(v, v))) @ escala
        if self.tolerar_deriva:
            inv = np.linalg.inv(self.blanqueo)
            cov = inv @ inv.T
            for k in grupo:
                t = np.array([b for q, b in self.filas if q == k])
                i = [pos[k, b] for b in t]
                a = DERIVA * np.array([self.obs[k][0][b] / self.obs[k][1][b] for b in t])
                cov[np.ix_(i, i)] += np.outer(a, a) * np.exp(-np.abs(t[:, None] - t[None]) * self.bloque / DURACION_DERIVA)
            self.blanqueo = np.linalg.inv(np.linalg.cholesky(cov))

    def supuestos_por_confirmar(self):
        """Los que este caso usa de verdad y nadie ha confirmado, con su respuesta alternativa."""
        out, confirmados = {}, set(self.confirmados)
        compras = "compras" in self.obs or "ventas_registradas" in self.obs
        if "visitas" in self.obs and compras:
            if not self.unidades["visitas"]:
                v = 1 / self.neutro[INDICE["compras_por_visita"]]
                out["cada_visita_es_un_cliente"] = (
                    f"¿Qué cuenta la puerta: personas, grupos o cruces? Hay {v:.1f} entradas por compra; "
                    "¿varias personas pueden compartir un ticket?")
            out["compras_por_otro_canal"] = "¿Hay compras que no pasan por la puerta, como pedidos a domicilio?"
            out["entradas_que_no_son_clientes"] = "¿La puerta cuenta también al personal o a proveedores?"
        if self.exceso and self.exceso > 1.3 and self.sd_comun > 0.012:
            out["la_variacion_declarada_basta"] = (
                f"La demanda varía de una semana a otra {self.exceso:.1f} veces lo que explica el error declarado. "
                "¿Es normal en este negocio?")
        if self.atipicas and self.bloque > 1:
            out["las_semanas_raras_cuentan"] = "¿Qué pasó en los días " + ", ".join(
                f"{b * self.bloque}-{(b + 1) * self.bloque - 1}" for b in self.atipicas) + "? ¿Festivo, cierre, lluvia?"
        crudo = self.crudo.get("personal_programado")
        if crudo is not None and not np.allclose(crudo, self.entradas["personal_programado"]):
            out["menos_turno_es_menos_capacidad"] = ("Hay días de la semana con menos personal. ¿Es porque viene "
                                                     "menos gente?")
        return {k: v for k, v in out.items() if k not in confirmados}


def _papeles(comp, minimas):
    """Conclusión resumida: en qué parte de las mínimas aparece cada pieza."""
    return {p: sum(p in e for e in minimas) / max(len(minimas), 1) for p in NOMBRES}, not comp


def preguntas(datos, prob, ajustes, minimas, usadas, tolerancia, semilla, gens, pob):
    """Pregunta solo lo que cambia la conclusión. Repite la inferencia con la otra respuesta de cada
    supuesto sin confirmar, sobre las combinaciones pequeñas y las que quedaron mejor."""
    por_confirmar = prob.supuestos_por_confirmar()
    if not por_confirmar:
        return [], []
    mejores = sorted((e for e in ajustes if len(ajustes[e]["r"]) == prob.n), key=lambda e: ajustes[e]["S"])[:4]
    cand = {e for k in range(3) for e in itertools.combinations(usadas, k)} | set(minimas) | set(mejores)
    niveles = [sorted(e for e in cand if len(e) == k) for k in range(5)]

    def concluir(supuesto):
        p, aj, rng = Problema(datos, tolerancia, supuesto), {}, np.random.default_rng(semilla)
        for estr in niveles:
            if estr:
                aj.update(_ajustar_nivel(p, estr, aj, rng, gens, pob))
        comp, _ = _separar(p, aj)
        mins = sorted((e for e in comp if not any(set(o) < set(e) for o in comp)), key=lambda e: (len(e), e))
        return _papeles(comp, mins), mins
    base, base_nada = _papeles(minimas, minimas)
    preguntar, anotar = [], []
    for s, texto in por_confirmar.items():
        (otro, nada), mins = concluir(s)
        cambio = {p: otro[p] - base[p] for p in NOMBRES if abs(otro[p] - base[p]) >= 0.5}
        peso = 3.0 * (nada != base_nada) + (0 if nada or base_nada else sum(abs(v) for v in cambio.values()))
        fila = {"supuesto": s, "pregunta": texto, "cuanto_cambia": round(peso, 1),
                "si_fuera_asi": [list(e) for e in mins[:4]] if mins else "ninguna combinación encajaría"}
        (preguntar if peso > 0 else anotar).append(fila)
    preguntar.sort(key=lambda f: -f["cuanto_cambia"])
    return preguntar, [f["supuesto"] for f in anotar]


def _mascaras(estructuras):
    M = np.zeros((len(estructuras), len(PARAMETROS)), bool)
    M[:, :NK] = True
    for i, e in enumerate(estructuras):
        for p in e:
            M[i, list(PARAMETROS_DE[p])] = True
    return M


def piezas_no_evaluables(prob, semilla=0):
    """Piezas que nunca mueven lo observado (falta la entrada o el observable), en ningún contexto."""
    rng = np.random.default_rng(semilla)
    U = rng.random((64, len(PARAMETROS)))
    base = prob.residuos(U)
    fuera = {}
    for p in BIBLIOTECA:
        i = INTENSIDAD_DE[p.nombre]
        V = U.copy()
        V[:, i] = prob.unitario(prob.neutro)[i]
        if np.abs(prob.residuos(V) - base).max() < 0.05:
            falta = [e for e in p.entradas if e not in prob.entradas]
            fuera[p.nombre] = ("falta la entrada " + ", ".join(falta)) if falta else \
                "ningún observable disponible responde a esta pieza"
    return fuera


def _evolucion(prob, estr, semillas_u, rng, gens, pob):
    """Evolución diferencial simultánea para todas las estructuras de un nivel."""
    M, D = _mascaras(estr), len(PARAMETROS)
    nS = len(estr)
    u0 = prob.unitario(prob.neutro)
    U = np.where(M[:, None], rng.random((nS, pob, D)), u0)
    U[:, : pob // 2, :3] = np.clip(u0[:3] + 0.15 * rng.standard_normal((nS, pob // 2, 3)), 0, 1)
    for i, ss in enumerate(semillas_u):  # soluciones de subestructuras: garantizan el anidamiento
        for j, s in enumerate(ss[: pob // 3]):
            U[i, j] = np.where(M[i], s, u0)
    f = (prob.residuos(U.reshape(-1, D), rapido=True) ** 2).sum(1).reshape(nS, pob)
    ii = np.arange(nS)[:, None]
    for g in range(gens):
        a, b, c = (rng.integers(0, pob, (nS, pob)) for _ in range(3))
        mejor = U[np.arange(nS), f.argmin(1)][:, None]
        F = rng.uniform(0.4, 0.9, (nS, pob, 1))
        # mezcla: la mitad dirigida al mejor, la otra mitad exploratoria
        origen = np.where(rng.random((nS, pob, 1)) < 0.5, U + F * (mejor - U), U[ii, a])
        V = origen + F * (U[ii, b] - U[ii, c])
        cruz = rng.random((nS, pob, D)) < 0.8
        V = np.where(cruz & M[:, None], V, U)
        V = np.where(V < 0, -V, V)
        V = np.clip(np.where(V > 1, 2 - V, V), 0, 1)
        fv = (prob.residuos(V.reshape(-1, D), rapido=True) ** 2).sum(1).reshape(nS, pob)
        gana = fv < f
        U[gana], f[gana] = V[gana], fv[gana]
    return U, f


def _pulir(prob, U, M, iters=12):
    """Levenberg-Marquardt por lotes, con las cotas proyectadas."""
    n, D = U.shape
    U = U.copy()
    r = prob.residuos(U)
    f = (r ** 2).sum(1)
    lam = np.full(n, 1e-2)
    h = 1e-4
    for _ in range(iters):
        J = np.zeros((n, r.shape[1], D))
        paso = np.where(U + h > 1, -h, h)
        lote, donde = [], []
        for d in range(D):
            k = np.flatnonzero(M[:, d])
            if len(k):
                V = U[k].copy()
                V[:, d] += paso[k, d]
                lote.append(V)
                donde.append((d, k))
        R = prob.residuos(np.concatenate(lote))
        o = 0
        for d, k in donde:
            J[k, :, d] = (R[o:o + len(k)] - r[k]) / paso[k, d][:, None]
            o += len(k)
        A = np.einsum("nij,nik->njk", J, J)
        b = np.einsum("nij,ni->nj", J, r)
        dg = np.einsum("njj->nj", A)
        for _ in range(3):
            K = A + np.eye(D) * (lam[:, None] * dg + 1e-6)[:, None, :]
            V = np.clip(U - np.where(M, np.linalg.solve(K, b[..., None])[..., 0], 0), 0, 1)
            rv = prob.residuos(V)
            fv = (rv ** 2).sum(1)
            g = fv < f
            U[g], r[g], f[g] = V[g], rv[g], fv[g]
            lam = np.where(g, lam / 5, lam * 5)
            if g.all():
                break
    return U, f, r, J


def _ajustar_nivel(prob, estr, previas, rng, gens, pob):
    # primero las subestructuras más grandes, que son las de mejor ajuste
    u_prev = [[previas[s]["u"] for s in reversed(previas) if set(s) <= set(e)] for e in estr]
    U, f = _evolucion(prob, estr, u_prev, rng, gens, pob)
    nS, D, M = len(estr), len(PARAMETROS), _mascaras(estr)
    orden = np.argsort(f, 1)
    cand = np.stack([orden[:, 0], orden[:, pob // 6], orden[:, pob // 2]], 1)
    Uc = U[np.arange(nS)[:, None], cand].reshape(-1, D)
    Up, fp, rp, Jp = _pulir(prob, Uc, np.repeat(M, 3, 0))
    fp3 = fp.reshape(nS, 3)
    out = {}
    for i, e in enumerate(estr):
        k = i * 3 + int(fp3[i].argmin())
        muestras = np.concatenate([Up[i * 3:i * 3 + 3], U[i]])
        fm = np.concatenate([fp3[i], f[i]])
        sv = np.linalg.svd(Jp[k], compute_uv=False)
        out[e] = {"u": Up[k], "S": float(fp[k]), "r": rp[k], "J": Jp[k], "M": M[i], "rango": int((sv > 0.3).sum()),
                  "k": int(M[i].sum()), "muestras": muestras, "S_muestras": fm}
    return out


def _reproduccion(prob, a):
    """¿El desajuste cabe en el error de medición? Global, por observable y por patrón temporal."""
    r, pruebas = a["r"], []
    gl = max(prob.n - a["rango"], 1)
    pruebas.append(("todos", "tamaño del error", float(chi2.sf(a["S"], gl))))
    nombres = np.array([f[0] for f in prob.filas])
    for k in prob.obs:
        rk = r[nombres == k]
        # sin restar grados de libertad: conservador por observable
        pruebas.append((k, "tamaño del error", float(chi2.sf((rk ** 2).sum(), len(rk)))))
        if len(rk) >= 8:
            c = rk - rk.mean()
            # un desajuste mucho menor que el error declarado no dice nada, tenga la forma que tenga
            ac = (c[1:] * c[:-1]).sum() / max((c ** 2).sum(), len(c))
            pruebas.append((k, "patrón en el error", float(norm.sf(ac * np.sqrt(len(rk))))))
    p = min(pruebas, key=lambda q: q[2])
    return p, len(pruebas)


def _peor_tramo(prob, r, observable=None, ganancia=None):
    v = r ** 2 if ganancia is None else r ** 2 - ganancia ** 2
    m = np.array([observable in (None, "todos", f[0]) for f in prob.filas])
    i = int(np.argmax(np.where(m, v, -np.inf)))
    k, b = prob.filas[i]
    return {"observable": k, "dias": [b * prob.bloque, (b + 1) * prob.bloque - 1],
            "desajuste_en_errores": round(float(-r[i]), 1)}


def _separar(prob, ajustes):
    """Compatibles y descartadas. Una estructura cae si no reproduce los datos o si otra los
    reproduce mejor de lo que el azar permite a sus parámetros adicionales."""
    pasan, fuera = [], {}
    for e, a in ajustes.items():
        (obs, tipo, p), m = _reproduccion(prob, a)
        a["p_reproduccion"] = min(1.0, p * m)
        if p * m < ALFA_AJUSTE:
            fuera[e] = {"motivo": "no reproduce los datos", "prueba": tipo, "p": float(p * m),
                        "donde": _peor_tramo(prob, a["r"], obs)}
        else:
            pasan.append(e)
    comp = []
    for e in pasan:
        a, peor = ajustes[e], None
        for e2 in pasan:
            nuevos = set(e2) - set(e)
            d = a["S"] - ajustes[e2]["S"]
            if not nuevos or d <= 0:
                continue
            # La unión de ambas contiene a las dos, así que d es una cota inferior de su mejora.
            p = float(chi2.sf(d, sum(len(PARAMETROS_DE[q]) for q in nuevos))) * len(ajustes)
            if peor is None or p < peor[0]:
                peor = (p, e2, d)
        if peor and peor[0] < ALFA_COMPARACION:
            fuera[e] = {"motivo": "otra combinación reproduce mejor", "rival": list(peor[1]),
                        "p": peor[0], "mejora": round(peor[2], 1),
                        "donde": _peor_tramo(prob, a["r"], None, ajustes[peor[1]]["r"])}
        else:
            comp.append(e)
    return comp, fuera


OCULTO = {"comodin_visitas": "algo desconocido en las visitas", "comodin_espera": "algo desconocido en la espera",
          "comodin_perdida": "algo desconocido en la pérdida de clientes"}


def _nombre(e):
    return " + ".join(OCULTO.get(p, p) for p in e) if e else "solo núcleo"


def _valores(prob, a, e):
    """Mejor ajuste y rango de los juegos de parámetros explorados que también son compatibles."""
    X = prob.natural(np.concatenate([a["u"][None], _admisibles(prob, a)]))
    out = {}
    for i in list(range(NK)) + [i for p in e for i in PARAMETROS_DE[p]]:
        out[PARAMETROS[i].nombre] = {"mejor": float(X[0, i]), "min": float(X[:, i].min()),
                                     "max": float(X[:, i].max()), "unidad": PARAMETROS[i].unidad}
    if "cambio_entorno" in e:  # con retardo, el inicio se adelanta: el día en que ya se dio la mitad es más firme
        m = X[:, INDICE["ent_fecha"]] + np.log(2) * X[:, INDICE["ent_retardo"]]
        out["ent_mitad"] = {"mejor": float(m[0]), "min": float(m.min()), "max": float(m.max()), "unidad": "día"}
    return out


def _admisibles(prob, a, tope=80):
    """Juegos de parámetros que también reproducen los datos, repartidos entre los explorados. A la
    población final se añaden sorteos a lo largo de las direcciones que los datos no fijan."""
    if "admisibles" not in a:
        rng = np.random.default_rng(1)
        act = np.flatnonzero(a["M"])
        J = a["J"][:, act]
        L = np.linalg.cholesky(np.linalg.inv(J.T @ J + np.eye(len(act)) / 0.4 ** 2))
        z = rng.standard_normal((600, len(act))) * np.repeat([0.5, 1.0, 1.6], 200)[:, None]
        U = np.repeat(a["u"][None], 600, 0)
        U[:, act] = np.clip(U[:, act] + z @ L.T, 0, 1)
        U = np.concatenate([a["muestras"], U])
        S = np.concatenate([a["S_muestras"], (prob.residuos(U[-600:]) ** 2).sum(1)])
        ok = np.flatnonzero(S <= a["S"] + chi2.ppf(0.95, max(a["rango"], 1)))
        ok = ok[np.argsort(S[ok])]
        a["admisibles"] = U[ok[np.unique(np.linspace(0, len(ok) - 1, tope).astype(int))]]
    return a["admisibles"]


def _avisos(prob, a, e):
    """Señales de que puede faltar una estructura aunque el ajuste pase."""
    av = []
    for p in e:
        for i in PARAMETROS_DE[p]:
            q = PARAMETROS[i]
            if not q.fraccion and (a["u"][i] > 0.995 or (i != INTENSIDAD_DE[p] and a["u"][i] < 0.005)):
                av.append(f"{q.nombre} solo encaja en el extremo de su rango")
    return av


def _puntaje(prob, a, e):
    """Desajuste más el costo de las piezas, para comparar combinaciones de distinto tamaño (BIC)."""
    return a["S"] + sum(len(PARAMETROS_DE[p]) for p in e) * np.log(prob.n)


def _contraste_comodines(prob, ajustes, comodines, comp, minimas):
    """¿Algo desconocido explicaría lo mismo? Devuelve los modelos con comodín en pie y la sospecha."""
    en_pie = []
    for e, a in comodines.items():
        (_, _, p), m = _reproduccion(prob, a)
        if p * m < ALFA_AJUSTE:
            continue
        if any(set(c) - set(e) and a["S"] > ajustes[c]["S"] and
               chi2.sf(a["S"] - ajustes[c]["S"], sum(len(PARAMETROS_DE[q]) for q in set(c) - set(e)))
               * len(ajustes) < ALFA_COMPARACION for c in comp):
            continue
        en_pie.append(e)
    ventaja, mejor = None, None
    if en_pie and minimas:
        mejor = min(en_pie, key=lambda e: _puntaje(prob, comodines[e], e))
        ventaja = min(_puntaje(prob, ajustes[e], e) for e in minimas) - _puntaje(prob, comodines[mejor], mejor)
    elif comodines and not minimas:
        mejor = min(comodines, key=lambda e: _puntaje(prob, comodines[e], e))
    return en_pie, mejor, ventaja


def _pista(prob, comodines, e):
    """Dónde actuaría lo que falta. Orienta la búsqueda; no propone el mecanismo."""
    if e is None:
        return None
    a, c = comodines[e], e[-1]
    x = prob.natural(a["u"][None])[0]
    ef, ini, dur = (float(x[i]) for i in PARAMETROS_DE[c])
    (_, _, p), m = _reproduccion(prob, a)
    return {"actua_sobre": {"comodin_visitas": "las visitas", "comodin_perdida": "la pérdida de clientes",
                            "comodin_espera": "la espera"}[c],
            "multiplicador": round(float(np.exp(ef)), 2),
            "dias": [round(ini), round(min(ini + dur, prob.dias))], "con_piezas": list(e[:-1]),
            "basta_un_solo_tramo": bool(p * m >= ALFA_AJUSTE)}


def _alternativas(prob, ajustes, comodines, en_pie, minimas, margen=6.0):
    """Explicaciones igual de buenas en las que una pieza sería consecuencia de algo desconocido: por
    ejemplo, abandono por una espera que subió sin que sepamos por qué. Solo las que no llevan piezas de más."""
    if not minimas:
        return sorted((e for e in en_pie if not any(set(o) < set(e) for o in en_pie)),
                      key=lambda e: _puntaje(prob, comodines[e], e))[:4]
    tope = min(_puntaje(prob, ajustes[e], e) for e in minimas) + margen
    buenas = [e for e in en_pie if _puntaje(prob, comodines[e], e) <= tope
              and not any(set(c) <= set(e) for c in minimas)]
    buenas = sorted((e for e in buenas if not any(set(o) < set(e) for o in buenas)),
                    key=lambda e: _puntaje(prob, comodines[e], e))
    return buenas[:4]


def _a_diario(datos, ajustes, comodines, comp, en_pie, tolerancia, rng, gens, pob):
    """Vuelve a poner a prueba, día por día, lo que quedó en pie con semanas. La semana reúne evidencia de
    cambios lentos; el día separa lo repentino de lo gradual."""
    prob = Problema({**datos, "bloque": 1, "observables": datos["diarios"], "entradas": dict(datos.get("entradas", {}))},
                    tolerancia)
    aj, com = {}, {}
    # se conserva cada combinación en pie y las que contiene, que sirven de punto de partida
    for k in range(5):
        estr = sorted(e for e in comp if len(e) == k)
        if estr:
            aj.update(_ajustar_nivel(prob, estr, {**ajustes, **aj}, rng, gens, pob))
    for k in range(1, 4):
        estr = sorted(e for e in en_pie if len(e) == k)
        if estr:
            com.update(_ajustar_nivel(prob, estr, {**ajustes, **comodines, **aj, **com}, rng, gens, pob))
    quedan, fuera = _separar(prob, aj)
    return prob, aj, com, quedan, fuera


def _lentitud(prob, a, desde, hasta=None):
    """Lo menos que debería crecer la fila después de `desde`, a igual afluencia, según el modelo.

    La fila se compara entre ratos con la misma gente, y eso no descuenta que el día entero tenga menos: si los clientes
    se van por la espera, la fila baja y esconde que se atiende más lento. Por eso, de la lentitud y la espera total que
    predice cada juego de parámetros, solo se exige la menor."""
    s = simular(prob.natural(_admisibles(prob, a)), prob.entradas, prob.dias, detalle=True)
    m = np.zeros(prob.dias, bool)
    m[desde:None if hasta is None else hasta + 1] = True
    r = [q[:, m].mean(1) / q[:, ~m].mean(1) for q in (s["_flujos"]["lentitud"], s["espera"])]
    return float(np.minimum(*r).min())


def distinguir(prob, ajustes, estructuras, horizonte=56, errores=None):
    """Qué dato separaría a las estructuras en pie: otra medición del mismo periodo, esperar, o una
    intervención reversible. Compara las envolventes de los juegos de parámetros compatibles."""
    errores = {**{k: 0.05 for k in OBSERVABLES}, **(errores or {})}
    T = prob.dias + horizonte
    base = {}
    for k in ("precio", "personal_programado", "calendario"):
        s = np.asarray(prob.entradas.get(k, np.ones(prob.dias)), float)
        cola = s[-7:] if k == "calendario" else s[-1:]
        base[k] = np.concatenate([s, np.resize(cola, horizonte)])
    base["mantenimiento"] = list(prob.entradas.get("mantenimiento", ()))
    futuros = {"esperar sin cambiar nada": {}, "personal +20 %": {"personal_programado": 1.2},
               "personal -20 %": {"personal_programado": 0.8}, "precio -10 %": {"precio": 0.9}}
    # Se simula cada estructura una vez por futuro
    sims = {}
    for nombre, cambios in futuros.items():
        ent = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in base.items()}
        for k, m in cambios.items():
            ent[k][prob.dias:] *= m
        for e in estructuras:
            s = simular(prob.natural(_admisibles(prob, ajustes[e])), ent, T)
            sims[nombre, e] = {k: prob.bloques(s[k][:, : T - T % prob.bloque]) for k in OBSERVABLES}

    pares = list(itertools.combinations(estructuras, 2))
    opciones = []
    for nombre in futuros:
        for k in OBSERVABLES:
            candidatos = [(nombre, slice(prob.nb, None))]
            if nombre == "esperar sin cambiar nada" and k not in prob.obs:
                candidatos.append(("medir el mismo periodo", slice(0, prob.nb)))
            for etiqueta, tr in candidatos:
                sep = []
                for a, b in pares:
                    A, B = sims[nombre, a][k][:, tr], sims[nombre, b][k][:, tr]
                    # Un nivel desconocido no es una huella: si no se ha medido, cuenta la forma
                    if k not in prob.obs and etiqueta != "medir el mismo periodo":
                        A = A / sims[nombre, a][k][:, prob.nb - 1:prob.nb]
                        B = B / sims[nombre, b][k][:, prob.nb - 1:prob.nb]
                    elif k not in prob.obs:
                        A, B = A / A[:, :1], B / B[:, :1]
                    hueco = np.maximum(A.min(0) - B.max(0), B.min(0) - A.max(0))
                    escala = errores[k] * (np.abs(A).mean(0) + np.abs(B).mean(0)) / 2
                    if k not in prob.obs:  # el nivel de partida también se mide con error
                        escala = escala * np.sqrt(2)
                    sep.append(float((hueco / escala).max()))
                resueltos = [[_nombre(a), _nombre(b)] for (a, b), s in zip(pares, sep) if s > 3]
                opciones.append({"accion": etiqueta, "observable": k, "ya_se_mide": k in prob.obs,
                                 "pares_que_separa": len(resueltos), "pares": len(pares),
                                 "separacion_maxima_en_errores": round(max(sep), 1), "separa": resueltos})
    opciones = [o for o in opciones if o["pares_que_separa"]]
    costo = {"medir el mismo periodo": 0, "esperar sin cambiar nada": 1}
    opciones.sort(key=lambda o: (-o["pares_que_separa"], costo.get(o["accion"], 2), not o["ya_se_mide"],
                                 -o["separacion_maxima_en_errores"]))
    return opciones


def inferir(datos, max_piezas=3, gens=90, pob=36, semilla=0, piezas=None, con_distinguir=True, con_comodines=True,
            tolerancia=None, con_preguntas=True):
    t0 = time.time()
    prob = Problema(datos, tolerancia)
    rng = np.random.default_rng(semilla)
    biblioteca = [p for p in NOMBRES if piezas is None or p in piezas]
    no_eval = {k: v for k, v in piezas_no_evaluables(prob, semilla).items() if k in biblioteca}
    usadas = [p for p in biblioteca if p not in no_eval]
    ajustes = {}

    def nivel(k, g=gens, q=pob):
        estr = list(itertools.combinations(usadas, k))
        if estr:
            ajustes.update(_ajustar_nivel(prob, estr, ajustes, rng, g, q))
    for k in range(max_piezas + 1):
        nivel(k)
    comp, fuera = _separar(prob, ajustes)
    explorado = min(max_piezas, len(usadas))
    if not comp and explorado < len(usadas):  # antes de declarar insuficiencia se busca más
        explorado += 1
        nivel(explorado, int(gens * 1.5), pob)
        comp, fuera = _separar(prob, ajustes)

    comodines = {}
    if con_comodines:
        for k in range(min(2, len(usadas)) + 1):
            estr = [b + (c,) for b in itertools.combinations(usadas, k) for c in NOMBRES_COMODINES]
            comodines.update(_ajustar_nivel(prob, estr, {**ajustes, **comodines}, rng, gens, pob))
    def minimas_de(c, aj):
        return sorted((e for e in c if not any(set(o) < set(e) for o in c)), key=lambda e: (len(e), aj[e]["S"]))
    minimas = minimas_de(comp, ajustes)
    en_pie, mejor_com, ventaja = _contraste_comodines(prob, ajustes, comodines, comp, minimas)
    prob_semanal, datos_base, escala, por_fila = prob, datos, "semanas", []
    if datos.get("diarios") and comp:
        # parte de lo encontrado por semanas: necesita menos búsqueda
        pd, ad, cd, quedan, fd = _a_diario(datos, ajustes, comodines, comp, en_pie, tolerancia, rng, gens // 2, pob)
        if quedan:
            fuera.update({e: {**d, "escala": "días"} for e, d in fd.items()})
            prob, ajustes, comodines, comp, escala = pd, {**ajustes, **ad}, {**comodines, **cd}, quedan, "semanas y días"
            minimas = minimas_de(comp, ajustes)
            en_pie, mejor_com, ventaja = _contraste_comodines(prob, {e: ajustes[e] for e in ad}, cd, comp, minimas)
            datos_base = {**datos, "bloque": 1, "observables": datos["diarios"]}
        else:
            escala = "semanas; día por día ninguna combinación encaja del todo"
    ritmo = datos.get("atencion")
    if ritmo and comp:
        def lenta(e, aj):
            # si la fila creció, apunta hacia la espera y cuánto debía crecer depende de una curva que no conocemos.
            # Si no creció, solo cae lo que exige más de lo que se tolera a la forma de esa curva
            lo = _lentitud(prob, aj[e], ritmo["desde"], ritmo.get("hasta"))
            if ritmo["min"] <= 1 and lo > ritmo["max"] * (1 + TOLERANCIA["espera"]):
                por_fila.append({"piezas": list(e), "exige_fila": round(lo, 2), "fila_observada_max": ritmo["max"]})
                return True
        quedan = [e for e in comp if not lenta(e, ajustes)]
        if quedan:
            for q in por_fila:
                fuera[tuple(q["piezas"])] = {"motivo": "exige atender más lento, y a igual afluencia la fila no creció",
                                             "prueba": "fila", "p": 0.0, "donde": q}
            comp, minimas = quedan, minimas_de(quedan, ajustes)
            en_pie = [e for e in en_pie if not lenta(e, comodines)]
    sospecha = None
    if ventaja is not None and ventaja > MARGEN_SOSPECHA:
        sospecha = ("Un cambio sin causa conocida explica los datos con menos que las piezas de la biblioteca. "
                    "Puede faltar un mecanismo.")
    if not comp:
        veredicto = "biblioteca_insuficiente"
    elif minimas == [()]:
        veredicto = "nucleo_basta"
    elif len(minimas) == 1:
        veredicto = "una_combinacion"
    else:
        veredicto = "no_distinguible"

    procedencia = {}
    for p in biblioteca:
        if p in no_eval:
            procedencia[p] = {"estado": "no evaluable", "motivo": no_eval[p]}
        elif not comp:
            procedencia[p] = {"estado": "sin conclusión"}
        elif all(p in e for e in comp):
            sin = [e for e in ajustes if p not in e and e in fuera]
            mejor = min(sin, key=lambda e: (fuera[e].get("escala") is None, ajustes[e]["S"]))
            procedencia[p] = {"estado": "inferida", "motivo": "ningún modelo sin ella sigue en pie",
                              "mejor_modelo_sin_ella": list(mejor), "descarte": fuera[mejor],
                              "resiste_mecanismo_ausente": bool(en_pie) and all(p in e for e in en_pie)}
        elif any(p in e for e in minimas):
            procedencia[p] = {"estado": "abierta", "motivo": "explica los datos en unas combinaciones y sobra en otras"}
        else:
            procedencia[p] = {"estado": "no exigida", "motivo": "puede estar presente, pero nada empeora al quitarla"}

    preguntar, anotados = preguntas(datos_base, prob, ajustes, minimas, usadas, tolerancia, semilla,
                                    gens, pob) if con_preguntas else ([], [])
    alternativas = _alternativas(prob, ajustes, comodines, en_pie, minimas)
    rivales = minimas[:5] + alternativas[:3]
    opciones = distinguir(prob_semanal, {**ajustes, **comodines}, rivales) if con_distinguir and len(rivales) > 1 else []
    mejores = sorted((e for e in ajustes if e in fuera), key=lambda e: ajustes[e]["S"])[:3]
    return {
        "preguntas": preguntar, "supuestos_sin_efecto": anotados,
        "veredicto": veredicto, "significado": VEREDICTOS[veredicto],
        "minimas": [{"piezas": list(e), "p_reproduccion": round(ajustes[e]["p_reproduccion"], 4),
                     "desajuste": round(ajustes[e]["S"], 1), "parametros": _valores(prob, ajustes[e], e),
                     "avisos": _avisos(prob, ajustes[e], e)} for e in minimas],
        "compatibles": [list(e) for e in comp],
        "descartadas": [{"piezas": list(e), **d} for e, d in fuera.items()],
        "procedencia": procedencia,
        "por_construccion": list(SUPUESTOS_NUCLEO),
        "sospecha": sospecha,
        "pista": _pista(prob, comodines, mejor_com) if sospecha or not comp else None,
        "alternativas_con_causa_desconocida": [
            {"consecuencia": list(e[:-1]), "causa_desconocida": _pista(prob, comodines, e)} for e in alternativas],
        "fuente_recomendada": recomendar(datos.get("fuentes"), opciones, preguntar, rivales, _nombre, set(prob.obs)),
        "escala": escala, "descartadas_por_la_fila": por_fila,
        "ventaja_del_comodin": None if ventaja is None else round(float(ventaja), 1),
        "si_no_alcanza": None if comp else {
            "revisar_antes": ["el dato y el error de medición declarado", "un cambio de registro no declarado",
                              "que la búsqueda no haya encontrado el ajuste (repetir con otra semilla)"],
            "mejores_intentos": [{"piezas": list(e), "p": fuera[e]["p"], "donde": fuera[e]["donde"]}
                                 for e in mejores]},
        "que_los_distingue": opciones[:8], "opciones": opciones,
        "ronda": {"estructuras_probadas": len(ajustes), "con_comodin": len(comodines), "max_piezas": explorado, "observaciones": prob.n,
                  "simulaciones": prob.simulaciones, "segundos": round(time.time() - t0, 1),
                  "semilla": semilla, "huella_biblioteca": huella_biblioteca()},
    }
