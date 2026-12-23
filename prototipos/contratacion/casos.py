"""Negocios sintéticos para ensayar el ciclo. Los genera el mismo autor que el modelo: no validan nada.

El negocio corre por eventos discretos, con cosas que el modelo no representa: días buenos y malos, sensor de puerta con
errores, gente que calcula mal la espera o se asoma sin comprar, y otra forma de perder la paciencia.
`NegocioSintetico` es lo único que ve la investigación y cumple el contrato de CONTRATO.md.
"""
import numpy as np

from . import eventos as ev

BLOQUE, B = 15, 32
SITUACIONES = ("caja", "barra", "equipo", "paciencia", "grupos_grandes", "justo")


def sortear_mundo(semilla):
    """Devuelve (lo que sabe el dueño, la verdad). La situación solo orienta el sorteo."""
    rng = np.random.default_rng([99, semilla])
    sit = SITUACIONES[semilla % len(SITUACIONES)]
    u = rng.uniform
    ini, dur = int(rng.integers(2, 7)), int(rng.integers(6, 11))
    base, alto = u(0.22, 0.4), u(0.75, 1.15)
    llegan = np.full(B, base)
    llegan[ini:ini + dur] = alto
    for j in (ini - 1, ini + dur):
        llegan[j] = (base + alto) / 2
    if rng.random() < 0.5:
        k = int(rng.integers(ini + dur + 3, B - 3))
        llegan[k:k + 4] = u(1.2, 1.6) * base
    pico = np.zeros(B, bool)
    pico[ini:ini + dur] = True
    p2, p3 = u(0.15, 0.35), u(0.03, 0.12)
    pedidos = [1 - p2 - p3, p2, p3]
    media = 1 + p2 + 2 * p3
    barra = np.full(B, 1 if rng.random() < 0.4 else 2)
    movible = None
    if rng.random() < 0.6:
        a = int(min(ini + dur + rng.integers(2, 5), B - 12))
        barra[a:a + 12] += 1
        movible = {"puesto": "barra", "desde": a, "hasta": a + 12}
    en_pico = float(barra[pico].min())
    uso = {"caja": (u(1.0, 1.35), u(0.45, 0.75)), "barra": (u(0.45, 0.75), u(1.05, 1.4)), "equipo": (u(0.45, 0.75), u(1.05, 1.4)),
           "paciencia": (u(0.85, 0.98), u(0.5, 0.85)), "grupos_grandes": (u(0.5, 0.75), u(0.45, 0.7)),
           "justo": (u(0.85, 1.05), u(0.6, 1.0))}[sit]
    verdad = {
        "situacion": sit, "llegan": llegan.tolist(), "pico": pico.tolist(), "pedidos": pedidos,
        "cobro": uso[0] / alto, "preparacion": uso[1] * en_pico / (alto * media),
        "puestos_barra": int(barra.max()) + (0 if sit == "equipo" else 1),
        "paciencia": u(25, 50) if sit == "paciencia" else u(6, 18), "miran": u(0.2, 0.9),
        "forma_paciencia": u(1.5, 3.2), "error_al_mirar": 0.3, "cv_cobro": u(0.3, 0.7), "cv_preparacion": u(0.3, 0.6),
        "personas_grupo": u(1.2, 1.9), "personas_pico": u(1.15, 1.3) if sit == "grupos_grandes" else u(0.95, 1.06),
        "ritmo_nuevo": u(0.6, 0.95), "se_asoman": u(0, 0.3), "sensor_pierde": u(0.0, 0.08), "sensor_repite": u(0.0, 0.03),
        "dia_a_dia": u(0.05, 0.1),
    }
    # la barra puede tener un tramo con más gente que el pico; sin sitio para otra, el límite es lo que ya hay en el pico
    if sit == "equipo":
        verdad["puestos_barra"] = int(en_pico)
    negocio = {
        "pregunta": "Creo que estoy perdiendo ventas en las horas pico. ¿Me conviene contratar a otra persona?",
        "bloque_minutos": BLOQUE, "pico": pico.tolist(),
        "personal": {"caja": [1] * B, "barra": np.minimum(barra, verdad["puestos_barra"]).tolist()},
        "turno_movible": movible if verdad["puestos_barra"] > en_pico else None,
        "horas_minimas_turno": 4, "costo_turno": round(u(260, 420)), "costo_observar_dia": 150,
        "margen_ticket": [round(m, 1) for m in np.array([0.55, 0.68]) * u(80, 120)],
        "espera_extra_aceptable": 2.0,
    }
    # el dueño casi siempre sabe si cabe otra persona en la barra, pero a veces se equivoca
    cabe = verdad["puestos_barra"] > en_pico
    negocio["_cabe"] = "no sé" if rng.random() < 0.2 else ("sí" if cabe != (rng.random() < 0.08) else "no")
    return negocio, verdad


class NegocioSintetico:
    def __init__(self, semilla, dias=36):
        dueno, self._verdad = sortear_mundo(semilla)
        self._cabe = dueno.pop("_cabe")
        self.negocio, self._semilla, self._hoy = dueno, semilla, 0
        # esto se sortea aparte para no cambiar los negocios ya generados
        rng = np.random.default_rng([98, semilla])
        self._nota, self._cuentan_salidas = rng.uniform(0.55, 0.95), rng.random() < 0.5
        self._historia = self._dias(dias, dueno["personal"])

    def _dias(self, n, personal):
        v, out = self._verdad, []
        for _ in range(n):
            rng = np.random.default_rng([self._semilla, 5, self._hoy])
            self._hoy += 1
            factor = np.exp(rng.normal(-v["dia_a_dia"] ** 2 / 2, v["dia_a_dia"]))
            grupos, muestras = ev.dia(v, np.array(v["llegan"]) * factor, personal, rng)
            out.append(self._registra(grupos, muestras, rng))
        return out

    def _registra(self, grupos, muestras, rng):
        """Lo que queda anotado de un día. Nada dice por qué se fue alguien."""
        v, pico = self._verdad, self.negocio["pico"]
        d = {"tickets": np.zeros(B), "entradas": np.zeros(B), "pedidos": [], "se_van": 0, "miran": 0, "cobros": [], "muestras": muestras,
             "espera": []}
        for g in grupos:
            j = min(int(g["t"] // BLOQUE), B - 1)
            if g["estado"] != "no_entra" or g["se_asoma"]:
                n = rng.binomial(g["personas"], 1 - v["sensor_pierde"])
                d["entradas"][j] += n + rng.binomial(n, v["sensor_repite"])
            if g["estado"] == "no_entra" and pico[j]:
                d["miran"] += rng.random() < self._nota          # quien observa no los ve a todos
            if g["estado"] == "abandona" and pico[min(int(g["se_fue"] // BLOQUE), B - 1)]:
                d["se_van"] += rng.random() < self._nota
            if "pago" in g:
                d["tickets"][min(int(g["pago"] // BLOQUE), B - 1)] += 1
                d["pedidos"].append(g["pedidos"])
                if "entregado" in g and pico[j]:
                    d["espera"].append(g["entregado"] - g["t"])
        return d

    # --- lo que la investigación puede usar ---
    def registros(self):
        h = self._historia
        return {"tickets": np.array([d["tickets"] for d in h]), "entradas": np.array([d["entradas"] for d in h]),
                "pedidos": [q for d in h for q in d["pedidos"]]}

    def preguntar(self, clave):
        return {"cabe_otra_en_barra": self._cabe}[clave]

    def observar(self, fuente, dias=3):
        """Días nuevos con la operación de siempre. None si el negocio no puede darlo."""
        pico = self.negocio["pico"]
        if fuente == "cronometrar":
            v, rng = self._verdad, np.random.default_rng([self._semilla, 8])
            f = lambda m, cv: [round(float(ev._lognormal(rng, m, cv)), 2) for _ in range(40)]
            return {"cobro": f(v["cobro"], v["cv_cobro"]), "preparacion": f(v["preparacion"], v["cv_preparacion"])}
        if fuente == "contar_salidas":
            if not self._cuentan_salidas:
                return None
            return [{"se_van": int(d["se_van"]), "miran": int(d["miran"])} for d in self._dias(dias, self.negocio["personal"])]
        return [self._fila(d, pico) for d in self._dias(dias, self.negocio["personal"])]

    @staticmethod
    def _fila(d, pico):
        m = [(f, q) for t, f, q in d["muestras"] if pico[int(t // BLOQUE)]]
        return {"formados": float(np.mean([f for f, _ in m])), "pendientes": float(np.mean([q for _, q in m]))}

    def probar(self, accion, personal, dias, alternar=True, contar=True):
        """Aplica un cambio. Con `alternar`, un día sí y otro no; con `contar`, alguien observa el pico."""
        pico, out = self.negocio["pico"], []
        for i in range(dias):
            con = bool(i % 2) or not alternar
            d = self._dias(1, personal if con else self.negocio["personal"])[0]
            fila = self._fila(d, pico) if contar else {"formados": None, "pendientes": None}
            out.append({"con": con, "tickets_pico": float(d["tickets"][np.array(pico)].sum()), **fila,
                        "se_van": int(d["se_van"]) if contar and self._cuentan_salidas else None})
        return out


def valores_verdaderos(caso, acciones, dias=150):
    """Solo para calificar: tickets por día y espera de cada acción con las mismas llegadas, sin que nadie vuelva más ni menos.

    Las contrataciones van dos veces: ya con práctica y, con «/novato», en las primeras semanas.
    """
    out = {}
    casos = [(a, per, 1.0) for a, per in acciones.items()]
    casos += [(a + "/novato", per, caso._verdad["ritmo_nuevo"]) for a, per in acciones.items() if a.startswith("contratar")]
    for a, per, ritmo in casos:
        v = {**caso._verdad, "ritmo_nuevo": ritmo}
        t, w, perdidos, llegan = 0, [], 0, 0
        for d in range(dias):
            rng = np.random.default_rng([caso._semilla, 77, d])
            factor = np.exp(rng.normal(-v["dia_a_dia"] ** 2 / 2, v["dia_a_dia"]))
            g, _ = ev.dia(v, np.array(v["llegan"]) * factor, per, rng)
            t += sum("pago" in q for q in g)
            en_pico = [q for q in g if caso.negocio["pico"][min(int(q["t"] // BLOQUE), B - 1)]]
            llegan += len(en_pico)
            perdidos += sum(q["estado"] in ("no_entra", "abandona") for q in en_pico)
            w += [q["entregado"] - q["t"] for q in en_pico if "entregado" in q]
        out[a] = {"tickets_dia": t / dias, "espera": float(np.mean(w)), "perdida": perdidos / max(llegan, 1)}
    return out
