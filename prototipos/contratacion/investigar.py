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

from . import clientes, cuenta, decidir, informe, puerta, revision
from .modelos import CAE_SI, RIVALES, Candidatos, cuesta

CANDIDATOS = 1000
MINIMO_EN_PIE = 150
BUSQUEDAS = 5                # veces que busca alrededor de lo que mejor encaja antes de decir que nada encaja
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
    """Algo que los modelos tienen que reproducir. `distancia` da, por candidato, cuánto se aparta: encaja si es 1 o menos."""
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


def huella(proyeccion):
    return hashlib.sha256(json.dumps(proyeccion, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


class Investigacion:
    """`caso` cumple el contrato de CONTRATO.md: negocio, registros(), preguntar(), observar() y probar()."""

    def __init__(self, caso, semilla=0):
        self.caso, self.rng = caso, np.random.default_rng([31, semilla])
        self.negocio = dict(caso.negocio)
        self.diario, self.evidencias, self.supuestos, self.descartados, self.gastos = [], [], [], {}, []
        self.puesto = "nada"                               # cómo se opera ahora
        self.contado = {}                                 # lo contado en el pico con la operación de siempre
        self.usadas, self.agenda = [], []          # agenda: (cómo se operó, días), en orden
        self.acordado, self.visto = None, {}       # revisión que se fijó al aplicar un cambio, y lo que se vio con él puesto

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
        self.evidencias.append(Evidencia("los tickets de cada cuarto de hora", lambda c: c.base["ajuste"] / 0.08))
        if "entradas" in self.medias:
            medio, ancho = np.log(0.85 * 1.4) / 2, np.log(1.4 / 0.85) / 2
            self.evidencias.append(Evidencia("la gente que entra", lambda c: np.abs(np.log(c.p["personas_pico"]) - medio) / ancho))
        self.buscar()
        self.acciones = [a for a in self.c.personal if not (self.cuenta["cierra"] and a.startswith("contratar"))]

    # 4 y 5
    def _mide(self, c):
        c.distancia = np.max([e.distancia(c) for e in self.evidencias], 0)
        return c

    def buscar(self, centro=None):
        """Reúne candidatos que encajen con toda la evidencia. Si no salen, se acerca por pasos a los que menos se apartan."""
        c = self._mide(Candidatos(CANDIDATOS, self.negocio, self.medias, self.rng, centro))
        for _ in range(BUSQUEDAS):
            if c.vivos.sum() >= MINIMO_EN_PIE:
                break
            nuevo = self._mide(Candidatos(CANDIDATOS, self.negocio, self.medias, self.rng, c.centro()))
            c = c.quedan(np.argsort(c.distancia)[:CANDIDATOS]).suma(nuevo)
        self.cerca = c
        if c.vivos.any():
            c = c.quedan(np.flatnonzero(c.vivos)[:CANDIDATOS])
        self.c = c

    def aprende(self, evidencia):
        """Suma una evidencia. Devuelve para qué sirvió: qué parte de los modelos dejó fuera y qué explicaciones cayeron con ella."""
        antes, habia = self.en_pie(), max(self.c.vivos.sum(), 1)
        self.evidencias.append(evidencia)
        mejores = self.c.centro()
        self._mide(self.c)
        fuera = 1 - self.c.vivos.sum() / habia
        if self.c.vivos.sum() < MINIMO_EN_PIE:
            self.buscar(mejores)
        else:
            self.c.quedan(self.c.vivos)
        for k in antes:
            if k not in self.en_pie():
                self.descartados[k] = "no cuadra con " + evidencia.nombre
        return {"modelos_que_dejo_fuera": round(float(fuera), 2), "explicaciones_que_cayeron": [k for k in antes if k not in self.en_pie()]}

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
        return decidir.ALCANZA * self.negocio["costo_turno"] * self.quedan_dias

    @property
    def limites(self):
        """Lo que el negocio deja gastar todavía en observar y aplicar. None: sin límite."""
        return self.caso.limites() if hasattr(self.caso, "limites") else None

    @property
    def hay_modelo(self):
        return bool(self.c.vivos.any())

    def en_pie(self):
        r = self.c.rival()
        return [str(r[m][0]) for m in decidir.grupos(r, self.c.vivos)] if self.hay_modelo else []

    def estado(self):
        c, r = self.c, self.c.rival()
        pierde = c.base["llegan"] - c.base["pagan"]
        return {k: {"dice": RIVALES[k], "cae_si": CAE_SI[k],
                    "miran_y_siguen_por_dia": [round(float(q), 1) for q in np.percentile(c.base["no_entran"][c.vivos & (r == k)], [5, 95])],
                    "se_pierden_por_dia": [round(float(q), 1) for q in np.percentile(pierde[c.vivos & (r == k)], [5, 95])]} for k in self.en_pie()}

    def _espera_revision(self, peor, i=0):
        """¿Toca respetar la revisión acordada antes de quitar lo que está puesto, o de cambiarlo por la opción `i`?

        Pocas semanas sin tickets de más no descartan a los clientes que tardan meses en volver. Antes del día acordado solo se sostiene
        si quedan días y avances para llegar a esa revisión, si se confirmó que la espera bajó y si quitarlo podría costar más de lo tolerado.
        """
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
        """La regla con que se decide, sobre cualquier cuenta de pesos (modelos, acciones).

        Usa el mismo peso posterior por verosimilitud que el planificador, evaluando robustez ante pesos previos entre rivales (`RAZON_PREVIA`).
        """
        J = J.copy()
        J[:, [a != self.puesto for a in self.acciones]] -= decidir.deshacer(self.puesto, self.negocio)
        g = decidir.grupos(self.c.rival(), self.c.vivos)
        log_w = decidir.log_peso_actual(self.c, g)
        return decidir.riesgo_posterior(J, g, log_w, self.permitidas, self.tolera, self.acciones.index(self.puesto), K=decidir.RAZON_PREVIA)

    def recomienda(self):
        """Una conclusión y, si la hay, una acción. Quedarse sin modelo no es recomendar que todo siga igual.

        Aquí solo sale una conclusión provisional si es no cambiar nada. `cierra` es quien puede hacerla firme.
        """
        c, n = self.c, self.negocio
        if not self.hay_modelo:
            i = int(np.argmin(self.cerca.distancia))
            aparta = {e.nombre: float(e.distancia(self.cerca)[i]) for e in self.evidencias}
            return {"conclusion": "sin_modelo", "accion": None, "alcanza_para_decidir": False,
                    "no_cuadra": [k for k, v in aparta.items() if v > 1], "tabla": {}}
        hoy = None
        fuera = decidir.vetadas(c, self.acciones, n["espera_extra_aceptable"])
        self.permitidas = np.array([a not in fuera for a in self.acciones])
        H, r, puestas = self.quedan_dias, c.rival(), self.puestas
        g, J = decidir.grupos(r, c.vivos), decidir.vale(c, self.acciones, H, puestas)
        log_w = decidir.log_peso_actual(c, g)
        _, pi_unif, _ = decidir.pesos_rivales(g, log_w)
        i, peor = self._conviene(J)
        J_adj = J.copy()
        J_adj[:, [a != self.puesto for a in self.acciones]] -= decidir.deshacer(self.puesto, self.negocio)
        i_unif, peor_unif = decidir.riesgo_posterior(J_adj, g, log_w, self.permitidas, self.tolera, self.acciones.index(self.puesto), K=1.0)
        sostiene = self.acciones[i] != self.puesto and self._espera_revision(peor, i)
        if sostiene:                              # `hoy`: lo que dicen los modelos, mientras se espera la revisión
            hoy, i = self.acciones[i], self.acciones.index(self.puesto)
        tabla, entre = {}, lambda x, m: [round(float(q)) for q in np.percentile(x[m], [5, 50, 95])]
        for j, a in enumerate(self.acciones):
            dia = c.valor(a)
            tabla[a] = {"pesos_por_dia": {str(r[m][0]): entre(dia, m) for m in g},
                        "pesos_en_el_plazo": [round(float(q)) for q in np.percentile(J[c.vivos, j], [5, 95])],
                        "cambio_en_espera_min": round(float(np.median((c.efecto(a)["espera"] - c.base["espera"])[c.vivos])), 1),
                        "vetada": a in fuera}
            if a != "nada":
                mas = clientes.acumulado(c, a, decidir.plazo(n), cuesta(a, n))
                tabla[a]["pesos_por_dia_al_final_del_plazo"] = {str(r[m][0]): entre(mas[:, decidir.plazo(n)] - mas[:, decidir.plazo(n) - 1], m) for m in g}
            if a.startswith("contratar"):
                tabla[a]["pesos_por_dia_al_empezar"] = {str(r[m][0]): entre(c.valor(a, True), m) for m in g}
        sensibilidad_previos = {
            "razon_max": decidir.RAZON_PREVIA,
            "accion_uniforme": self.acciones[i_unif],
            "perder_uniforme": round(float(peor_unif[i])),
            "perder_robusto": round(float(peor[i])),
            "pesos_rivales": {str(r[m][0]): round(float(p), 3) for m, p in zip(g, pi_unif)},
        }
        return {"conclusion": "cambiar" if i else "sin_cambio_provisional", "accion": self.acciones[i], "alcanza_para_decidir": False,
                "podria_perder": round(float(peor[i])), "sensibilidad_previos": sensibilidad_previos, "plazo_dias": H, "tabla": tabla,
                "sostiene_hasta_revisar": sostiene, "hoy_dirian": hoy, "perderia_hoy": round(float(peor[self.acciones.index(hoy)])) if hoy else None}

    def cierra(self):
        """Revisión obligatoria. Solo aquí puede salir en firme «nada compensa» o «conviene mantener».

        Junta todo lo que Buffalo sabe que podría invertir la decisión: las piezas de la biblioteca, quienes miran y siguen de largo y un
        cambio de la demanda en los registros. Si algo la cambia o no se pudo evaluar, la conclusión lo dice.
        """
        d = self.decision
        if not self.hay_modelo:
            self.quienes_miran()
            return
        c, H, puestas, i = self.c, self.quedan_dias, self.puestas, self.acciones.index(d["hoy_dirian"] or d["accion"])
        hoy = self.acciones[i]
        d["piezas"] = revision.piezas(c, self.acciones, H, puestas, self._conviene, i, self.tolera)
        depende = [{"de": q["pieza"], "resultado": q["resultado"], "convendria": q.get("convendria"), "desde": q.get("desde"), "por_que": q["por_que"]} for q in d["piezas"] if q["resultado"] != revision.NO_CAMBIA]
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
        if d["hoy_dirian"] and not depende:       # nada de lo que falta por ver cambiaría la decisión: esperar no serviría
            d.update(accion=hoy, conclusion="sin_cambio_provisional" if hoy == "nada" else "cambiar", podria_perder=d["perderia_hoy"], sostiene_hasta_revisar=False, hoy_dirian=None)
        # lo que se examina: lo recomendado o, si es no cambiar nada, lo que convendría si alguna de esas cosas fuera cierta
        mira = d["accion"] if d["accion"] != "nada" else next((q["convendria"] for q in depende if q.get("convendria") not in (None, "nada")), None)
        if mira and mira != "nada":
            d["haria_falta"] = revision.que_haria_falta(c, mira, H, puestas)
            d["lo_distinguiria"] = revision.que_lo_distinguiria(c, mira, H, puestas)
            lleva = puestas.get(mira, 0)
            vigente = self.acordado and self.acordado["accion"] == mira and lleva < self.acordado["dia"]
            etapas = self.acordado if vigente else decidir.por_etapas(c, mira, H, puestas)[1]
            d["etapas"] = etapas and {**etapas, "lleva": lleva, "faltan": etapas["dia"] - lleva if vigente else etapas["dia"]}
        firme = d["podria_perder"] <= self.tolera
        depende_clientes = any(q["de"] in clientes.USADAS and q.get("convendria") == "nada" for q in depende)
        d["alcanza_para_decidir"] = bool(firme and not depende)
        if d["conclusion"] == "sin_cambio_provisional":
            d["conclusion"] = "falta_evidencia" if depende or not firme else "conviene_mantener" if self.en_pie() == ["sin_perdida"] else "nada_compensa"
        elif d["conclusion"] == "cambiar" and (not firme or depende_clientes):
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
            q = puerta.sensibilidad(self.c, self.acciones, self.permitidas, self.quedan_dias, self.tolera, self.puesto, min(decidir.DIAS_SEGUIMIENTO, self.quedan_dias), self.dias_de_registro, self.puestas)
        else:
            q = {"insumos_que_faltan": ["un modelo que reproduzca lo medido; no cuadra: " + "; ".join(self.decision["no_cuadra"])], "tramos": [],
                 "tickets_por_dia_para_pagar_un_turno": self.cuenta["ventas_por_recuperar"]}
        hecho = [d for d in self.diario if d["paso"] == "comparacion"]
        self.anota("quienes_miran", **q, ya_visto_en_ventas=[{"accion": d["accion"], "tickets_de_mas_por_pico": d["observado"]["tickets_pico"]} for d in hecho])

    # 6 y 7
    def _pregunta_util(self):
        """¿Cambiaría la decisión saber si cabe otra persona en la barra? Solo entonces se pregunta."""
        c, cabe = self.c, self.c.p["puestos_barra"] > max(self.negocio["personal"]["barra"])
        J, r = decidir.vale(c, self.acciones, self.quedan_dias), c.rival()
        partes = [decidir.grupos(r, c.vivos & m) for m in (cabe, ~cabe) if (c.vivos & m).any()]
        return len({decidir.mejor(J, g, self.permitidas, self.tolera)[0] for g in partes}) > 1

    def buscar_evidencia(self):
        """Sigue mientras alguna fuente valga más de lo que cuesta, contando la demora. Se detiene ante una prueba, que hay que proyectar."""
        self._busca()
        self.cierra()

    def _busca(self):
        self.prueba = None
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
                    tope = max(self.negocio["personal"]["barra"])
                    self.supuestos.append(f"El dueño dice que en la barra {'sí' if dice == 'sí' else 'no'} cabe otra persona. Nadie lo ha comprobado.")
                    sirvio = self.aprende(Evidencia("lo que dice el dueño sobre la barra",
                                                    lambda c, si=dice == "sí": np.where((c.p["puestos_barra"] > tope) == si, 0.0, 9.0)))
                    self.anota("pregunta_al_dueno", pregunta=pregunta, respuesta=dice, sirvio=sirvio)
                    continue
            f = decidir.valor_de_investigar(self.c, self.negocio, self.quedan_dias, self.acciones, self.permitidas, np.random.default_rng(int(self.rng.integers(2 ** 31))), self.usadas, self.dias_de_registro, limites=self.limites)
            sigue = decidir.que_sigue(f)
            self.anota("seguir_o_parar", opciones=f, sigue=sigue and sigue["fuente"], quedan_dias=self.quedan_dias, limites=self.limites,
                       a_futuro=["contar hoy cuántos clientes regresan solo da una línea base: no dice si antes volvían más"])
            if not sigue:
                return
            self.usadas.append(sigue["fuente"])
            if sigue["fuente"].startswith("probar:"):
                self.prueba = sigue["fuente"][7:]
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
        """Convierte lo que se midió en evidencia que los modelos tienen que reproducir."""
        L, n, neg = lambda v: np.log(np.asarray(v) + 0.5), len(x), self.negocio
        if base == "cronometrar":
            error = {"cobro": 0.05, "preparacion": 0.05, **neg.get("error_cronometro", {})}
            m = {k: (float(np.mean(v)), float(np.hypot(np.std(v) / np.sqrt(len(v)) / np.mean(v), error[k]))) for k, v in x.items() if len(v)}
            visto = {k: round(v[0], 2) for k, v in m.items()}
            f = lambda c: np.max([np.abs(np.log(c.p[k] / v)) / (decidir.Z * e) for k, (v, e) in m.items()], 0)
        elif base == "contar_fila":
            m = {k: np.array([d[k] for d in x]) for k in ("formados", "pendientes")}
            visto = {k: round(float(v.mean()), 2) for k, v in m.items()}
            self.contado.update({k: float(v.mean()) for k, v in m.items()}, dias=n)
            s = {k: np.hypot(max(v.std(ddof=1) / max(v.mean(), 0.5), decidir.ERROR_FILA) / np.sqrt(n), decidir.ERROR_MODELO) for k, v in m.items()}
            f = lambda c: np.max([np.abs(L(c.base[decidir.CAMPO[k]]) - L(v.mean())) / (decidir.Z * s[k]) for k, v in m.items()], 0)
        else:
            m = {k: sum(d[k] for d in x) for k in ("se_van", "miran") if all(d.get(k) is not None for d in x)}
            visto = {k: round(v / n, 1) for k, v in m.items()}
            cubre = {"se_van": neg.get("cobertura_salidas", 1), "miran": 1}
            if "se_van" in m:
                self.contado["se_van"] = m["se_van"] / n

            def f(c):
                # quien observa solo nota una parte; además, el azar de contar y el error del modelo
                out, (bajo, alto) = [], decidir.SE_VE_IRSE
                for k, v in m.items():
                    y = c.base["abandonan" if k == "se_van" else "no_entran"] * n * cubre[k]
                    s = np.hypot(np.sqrt(y + 1), decidir.ERROR_MODELO * y)
                    out.append(np.maximum(np.maximum(bajo * y - v, v - alto * y), 0) / (2 * s))
                return np.max(out, 0) if out else np.zeros(len(c))
        sirvio = self.aprende(Evidencia(FUENTES[base], f))
        self.anota("dato_recibido", fuente=fuente, que=base, visto=visto, sirvio=sirvio, detalle=x if base != "cronometrar" else None)

    # 8
    def proyectar(self):
        """Fija lo que se espera antes de cambiar nada: solo ejecuta una prueba autorizada o un cambio en firme."""
        d, c, n = self.decision, self.c, self.negocio
        plan = {"conclusion": d["conclusion"], "accion": d["accion"], "supuestos": self.supuestos, "depende_de": d.get("depende_de", []), "piezas": d.get("piezas", [])}
        self.plan = None
        if d["accion"] is None:
            plan["antes_de_decidir"] = "revisar las mediciones que no cuadran o ampliar los modelos"
        elif self.prueba:
            self.plan = {"accion": self.prueba, "dias": 2 * decidir.DIAS_PRUEBA, "alternar": True, "contar": True}
            self.n_con, self.n_sin = decidir.DIAS_PRUEBA, decidir.DIAS_PRUEBA
        elif d["conclusion"] == "cambiar" and d["accion"] != "nada":
            lim = self.limites
            self.n_con, self.n_sin = min(decidir.DIAS_SEGUIMIENTO, self.quedan_dias, lim["dias"] if lim else 10 ** 6), self.dias_de_registro
            if self.n_con >= MINIMO_SEGUIMIENTO and (not lim or lim["avances"]):
                self.plan = {"accion": d["accion"], "dias": self.n_con, "alternar": False, "contar": self._cuantos_contar(d["accion"])}
        if self.plan:
            plan["como"] = {**self.plan, "por_que": "probar antes vale más de lo que cuesta" if self.prueba else
                            "probar antes cuesta más de lo que evitaría perder según estos modelos; se aplica y se compara con los registros"}
            if decidir.deshacer(self.plan["accion"], n):
                plan["como"]["costo_deshacer"] = decidir.deshacer(self.plan["accion"], n)
            plan["se_espera"] = self._esperado()
        plan.update({k: d[k] for k in ("haria_falta", "lo_distinguiria", "etapas") if d.get(k)})
        plan["revisar_en"] = {"efecto_inmediato": "al terminar esos días" if self.plan else "si cambian la demanda, los precios o el personal",
                              "clientes_que_vuelven": f"a los {d['etapas']['faltan']} días de trabajo más con el cambio puesto" if d.get("etapas") and d["etapas"]["lleva"] else f"a los {d['etapas']['dia']} días de trabajo con el cambio puesto, con los tickets de los últimos {decidir.VENTANA}" if d.get("etapas") else "a los 3 y a los 6 meses, con una línea base tomada hoy"}
        if self.plan and not self.plan["alternar"]:
            self.acordado = {"accion": d["accion"], **{k: d["etapas"][k] for k in ("dia", "tickets_de_mas_por_dia")}} if d.get("etapas") else None
        self.proyeccion = _limpio(plan)
        self.anota("proyeccion_fijada", huella=huella(self.proyeccion))

    def _cuantos_contar(self, accion):
        """Días en que alguien cuenta el pico después de aplicar. 0 si nadie lo contó antes.

        Evalúa tanto el conteo breve (`DIAS_COMPROBAR`) como el completo (`DIAS_CONTAR`) y elige el que deja mayor valor neto positivo.
        Si el cambio se justifica por los clientes que volverían, se cuenta aunque sea poco: si la espera no baja, no hay por qué esperarlos.
        """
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
        contados = None if self.plan["alternar"] or not self.plan["contar"] else (self.plan["contar"], self.contado["dias"])
        return decidir.diferencia(c, self.plan["accion"], self.n_con, self.n_sin, contados, not self.plan["alternar"])

    def _apartan(self, y, medidas):
        """Desviaciones de cada candidato frente a un resultado y, en la medida que más se aparta."""
        d = self._diferencia(self.c)
        return np.max([np.abs(y[k] - d[k][0]) / d[k][1] for k in medidas], 0)

    def _esperado(self, sorteos=200):
        """Por rival: bandas para leer y, para juzgar, qué parte de sus versiones debería encajar si fuera cierto.

        Se sortean resultados desde el propio rival. En el 95 % de ellos encaja al menos `parte_minima` de sus versiones.
        Un rival cae si con el resultado real encajan menos y a otro no le pasa. El mismo criterio quita luego los candidatos.
        """
        c, r, out = self.c, self.c.rival(), {}
        dif = self._diferencia(c)
        rng = np.random.default_rng(1)
        for m in decidir.grupos(r, c.vivos):
            i = rng.choice(np.flatnonzero(m), sorteos)
            y = {k: d[i] + s[i] * rng.normal(size=sorteos) for k, (d, s) in dif.items()}
            partes = [np.mean(self._apartan({k: v[q] for k, v in y.items()}, self._medidas())[m] <= decidir.Z) for q in range(sorteos)]
            out[str(r[m][0])] = {"bandas": {k: [round(float(q), 1) for q in np.percentile(y[k], [2.5, 97.5])] for k in self._medidas()},
                                 "parte_minima": round(float(np.percentile(partes, 5)), 3)}
        return out

    # 9 a 11
    def aplicar_y_revisar(self):
        """Compara lo ocurrido con lo fijado y actualiza los modelos con el mismo criterio. False si el dueño no aceptó el cambio."""
        dias = self.caso.probar(self.plan["accion"], self.c.personal[self.plan["accion"]], self.plan["dias"], self.plan["alternar"], self.plan["contar"])
        self.negocio.update(self.caso.negocio)           # lo que cuesta de verdad quien se contrató, si el negocio lo informa
        if dias is None:
            self.anota("cambio_no_aceptado", accion=self.plan["accion"], era_prueba=bool(self.prueba))
            if not self.prueba:
                self.acciones.remove(self.plan["accion"])
            return False
        if self.prueba:
            self.gastos.append({"fuente": "probar:" + self.prueba, "pesos": len(dias) * self.negocio["costo_observar_dia"], "dias": len(dias)})
            self.agenda.append(("nada", self.n_sin))
        elif self.plan["contar"]:
            self.gastos.append({"fuente": "contar_al_seguir", "pesos": self.plan["contar"] * self.negocio["costo_observar_dia"], "dias": 0})
        self.agenda.append((self.plan["accion"], self.n_con))
        # el ruido se cuenta con los días que hubo de verdad: quien se contrata puede faltar
        con = sum(bool(d["con"]) for d in dias)
        self.n_con, self.n_sin = con, len(dias) - con if self.plan["alternar"] else self.n_sin
        siempre = float(self.medias["tickets"][np.array(self.negocio["pico"])].sum())
        for d in dias:
            # cada día se compara con los del mismo día de la semana
            if d.get("dia_semana") in self.de_ese_dia:
                d["tickets_pico"] += siempre - self.de_ese_dia[d["dia_semana"]]
        media = lambda con, k: np.mean([d[k] for d in dias if d["con"] == con and d.get(k) is not None])
        hay = lambda k: any(d["con"] and d.get(k) is not None for d in dias) if not self.plan["alternar"] else all(d.get(k) is not None for d in dias)
        medidas = [k for k in self._medidas() if hay(k) and (self.plan["alternar"] or k == "tickets_pico" or k in self.contado)]
        antes = {**self.contado, "tickets_pico": siempre}
        visto = {k: float(media(True, k) - (media(False, k) if self.plan["alternar"] else antes[k])) for k in medidas}
        self.visto = {} if self.plan["alternar"] else visto
        plan, n_con, n_sin = dict(self.plan), self.n_con, self.n_sin
        contados = None if plan["alternar"] or not plan["contar"] else (plan["contar"], self.contado["dias"])

        def _evalua_actual():
            dif_ = decidir.diferencia(self.c, plan["accion"], n_con, n_sin, contados, not plan["alternar"])
            cols_ = [dif_[k] for k in medidas]
            ll_ = decidir._log_verosimilitud(cols_, [visto[k] for k in medidas])
            r_ = self.c.rival()
            g_ = decidir.grupos(r_, self.c.vivos)
            log_post_ = decidir.log_peso_actual(self.c, g_) + ll_
            _, pi_, bf_ = decidir.pesos_rivales(g_, log_post_)
            mapa_pi = {str(r_[m][0]): float(p) for m, p in zip(g_, pi_)}
            mapa_bf = {str(r_[m][0]): float(b) for m, b in zip(g_, bf_)}
            z_ = self._apartan(visto, medidas)
            return z_, r_, log_post_, mapa_pi, mapa_bf

        z, r, log_post, mapa_pi, mapa_bf = _evalua_actual()
        nadie_encaja = not bool((z[self.c.vivos] <= decidir.Z).any())
        por_rival = {}
        for k, q in self.proyeccion["se_espera"].items():
            parte = float(np.mean(z[self.c.vivos & (r == k)] <= decidir.Z))
            pi_k = mapa_pi.get(k, 0.0)
            bf_k = mapa_bf.get(k, 0.0)
            cae_k = nadie_encaja or parte == 0.0 or pi_k < decidir.PESO_MINIMO_RIVAL
            por_rival[k] = {"versiones_que_encajan": round(parte, 3), "deberian_ser_al_menos": q["parte_minima"],
                            "peso_posterior": round(pi_k, 3), "factor_bayes": round(bf_k, 3),
                            "queda": "cae" if cae_k else "se sostiene"}
        sorpresa = nadie_encaja or all(q["queda"] == "cae" for q in por_rival.values())
        if sorpresa and not nadie_encaja:
            for q in por_rival.values():
                if q["versiones_que_encajan"] > 0:
                    q["queda"] = "se corrige"
        caen = [k for k, q in por_rival.items() if q["queda"] == "cae"]
        self.anota("comparacion", huella=huella(self.proyeccion), accion=self.plan["accion"], era_prueba=bool(self.prueba), observado=visto,
                   dias=len(dias), proyectado={k: q["bandas"] for k, q in self.proyeccion["se_espera"].items()}, por_rival=por_rival, sorprende_a_todas=sorpresa, sin_dato=list(self.negocio.get("sin_dato", [])))
        if sorpresa and self.supuestos:
            # lo primero que se suelta es lo que alguien dijo y nadie comprobó
            self.anota("supuesto_retirado", cual=self.supuestos, motivo="con él, ninguna explicación esperaba lo que pasó")
            self.evidencias = [e for e in self.evidencias if "dueño" not in e.nombre]
            self.supuestos = []
            self.buscar()
            z, r, log_post, mapa_pi, mapa_bf = _evalua_actual()
            nadie_encaja = not bool((z[self.c.vivos] <= decidir.Z).any())
            caen = [k for k in self.en_pie() if nadie_encaja or mapa_pi.get(k, 0.0) < decidir.PESO_MINIMO_RIVAL or float(np.mean(z[self.c.vivos & (r == k)] <= decidir.Z)) == 0.0]
        if nadie_encaja:
            def f(c):
                d = decidir.diferencia(c, plan["accion"], n_con, n_sin, contados, not plan["alternar"])
                return np.max([np.abs(visto[k] - d[k][0]) / d[k][1] for k in medidas], 0) / decidir.Z
            self.aprende(Evidencia("lo que pasó al aplicarlo", f))
        else:
            antes = self.en_pie()
            for k in caen:
                self.c.distancia[r == k] = 9.0
                log_post[r == k] = -np.inf
            self.c.log_peso = np.where(self.c.vivos, log_post, -np.inf)
            for k in antes:
                if k not in self.en_pie():
                    self.descartados[k] = "no cuadra con lo que pasó al aplicarlo"
        if not self.prueba:
            self.puesto = self.plan["accion"]
        self.decision = self.recomienda()
        if not self.prueba:
            self.cierra()
        if not self.hay_modelo and not self.plan["alternar"]:
            # sin modelo que lo explique, lo observado basta para no deshacer un cambio que está dando dinero
            da = visto["tickets_pico"] * float(np.mean(self.negocio["margen_ticket"])) - cuesta(self.plan["accion"], self.negocio)
            self.decision["dejar_puesto"] = self.plan["accion"] if da > 0 else None
            self.decision["dio_por_dia"] = round(da)
        self.anota("revision", rivales=self.estado() if self.hay_modelo else {}, descartados=self.descartados, decision=self.decision)
        return True

    def avanzar(self):
        """Aplica lo fijado y, si hace falta, fija lo siguiente.

        Tras una prueba, o si el dueño no aceptó, vuelve a decidir si sigue investigando. Tras aplicar un cambio, si lo ocurrido
        lleva a otro distinto, ese también se proyecta y se sigue: nada queda puesto sin compararlo con lo que pasó.
        """
        era_prueba = self.prueba
        hecho = self.aplicar_y_revisar()
        self.plan = self.prueba = None
        if era_prueba or not hecho:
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
