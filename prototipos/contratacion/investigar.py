"""Recorrido completo de una investigación de contratación, sin modelo de lenguaje.

    python -m prototipos.contratacion.investigar 1 carpeta            # hasta fijar la proyección
    python -m prototipos.contratacion.investigar 1 carpeta --probar   # prueba, comparación y revisión

La primera orden termina con `proyeccion.json` escrita. La segunda se niega a seguir si ese archivo cambió.
"""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from . import cuenta, decidir, informe, regreso
from .modelos import CAE_SI, PERDIDA_MINIMA, RIVALES, Candidatos, acciones, cuesta

CANDIDATOS = 1200
MINIMO_EN_PIE = 150
MAXIMO_OBSERVACIONES = 3
FUENTES = {
    "contar_fila": "contar cada 5 minutos, tres picos, los grupos formados y los pedidos pendientes",
    "contar_salidas": "contar en tres picos los grupos que dejan la fila y los que miran desde la puerta y siguen de largo",
    "cronometrar": "cronometrar 40 cobros y 40 preparaciones",
    "probar_caja": "poner dos semanas, en días alternos, a una persona de prueba en caja",
    "probar_barra": "poner dos semanas, en días alternos, a una persona de prueba en barra",
}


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
    def __init__(self, caso, semilla=0):
        self.caso, self.rng = caso, np.random.default_rng([31, semilla])
        self.negocio = dict(caso.negocio)
        self.diario, self.filtros, self.supuestos = [], [], []

    def anota(self, paso, **que):
        self.diario.append({"paso": paso, **_limpio(que)})

    # 1 a 3
    def empezar(self):
        n = self.negocio
        self.anota("pregunta", texto=n["pregunta"], decision="contratar, mover a alguien, cambiar un turno o dejarlo como está",
                   se_mide_en="pesos por día frente a no hacer nada", no_empeorar=f"la espera completa en más de {n['espera_extra_aceptable']:g} minutos")
        r = self.caso.registros()
        q = np.array(r["pedidos"])
        n["pedidos_grupo"], n["lote"] = float(q.mean()), float((q ** 2).mean() / q.mean())
        self.cuenta = cuenta.cuenta_rapida(n, r)
        self.anota("cuenta_rapida", **self.cuenta)
        self.medias = {k: r[k].mean(0) for k in ("tickets", "entradas")}
        self.acciones = list(acciones(n))
        self.poblar()

    # 4 y 5
    def poblar(self, centro=None):
        self.c = Candidatos(CANDIDATOS, self.negocio, self.medias, self.rng, centro)
        c = self.c
        c.descarta(c.ajuste < 0.08, "no reproduce los tickets de cada cuarto de hora")
        lo, hi = 0.85, 1.4
        c.descarta((c.p["personas_pico"] > lo) & (c.p["personas_pico"] < hi), "no cuadra con la gente que entra")
        for f, motivo in self.filtros:
            c.descarta(f(c), motivo)

    def aprende(self, f, motivo):
        """Aplica evidencia nueva; si quedan pocos candidatos, busca más alrededor de ellos."""
        self.filtros.append((f, motivo))
        self.c.descarta(f(self.c), motivo)
        for _ in range(3):
            if not 5 <= self.c.vivos.sum() < MINIMO_EN_PIE:
                break
            motivos = self.c.motivos
            self.poblar(self.c.centro())
            self.c.motivos = {**self.c.motivos, **motivos}

    def estado(self):
        c, r = self.c, self.c.rival()
        en_pie = {}
        for m in decidir._grupos(r, c.vivos):
            k = r[m][0]
            en_pie[k] = {"dice": RIVALES[k], "cae_si": CAE_SI[k],
                         "se_pierden_por_dia": [round(float(q), 1) for q in np.percentile((c.base["llegan"] - c.base["pagan"])[m], [5, 95])]}
        return en_pie

    def recomienda(self):
        c, n = self.c, self.negocio
        fuera = decidir.vetadas(c, self.acciones, n["espera_extra_aceptable"])
        self.permitidas = np.array([a not in fuera for a in self.acciones])
        V, r = decidir.matriz(c, self.acciones), c.rival()
        tolera = decidir.ALCANZA * n["costo_turno"]
        i, falta = decidir.mejor(V, r, c.vivos, self.permitidas, tolera)
        g = decidir._grupos(r, c.vivos)
        tabla = {}
        for j, a in enumerate(self.acciones):
            tabla[a] = {"pesos_por_dia": {r[m][0]: [round(float(q)) for q in np.percentile(V[m, j], [5, 50, 95])] for m in g},
                        "cambio_en_espera_min": round(float(np.median((c.efecto[a]["espera"] - c.base["espera"])[c.vivos])), 1),
                        "vetada": a in fuera}
        return {"accion": self.acciones[i], "alcanza_para_decidir": bool(falta <= tolera),
                "se_podria_perder_por_dia": round(falta, 1), "tabla": tabla}

    # 6 y 7
    def buscar_evidencia(self):
        usadas = []
        while True:
            d = self.recomienda()
            self.anota("modelos_en_pie", rivales=self.estado(), descartados=self.c.motivos, decision=d)
            if d["alcanza_para_decidir"] or not self.c.vivos.any():
                break
            if "cabe" not in usadas and {"barra", "equipo"} & set(self.estado()):
                # gratis, y separa dos rivales con decisiones opuestas
                usadas.append("cabe")
                dice = self.caso.preguntar("cabe_otra_en_barra")
                self.anota("pregunta_al_dueno", pregunta="Si hubiera otra persona en la barra, ¿podría preparar al mismo tiempo?", respuesta=dice)
                if dice != "no sé":
                    tope = max(self.negocio["personal"]["barra"])
                    self.supuestos.append(f"El dueño dice que en la barra {'sí' if dice == 'sí' else 'no'} cabe otra persona. Nadie lo ha comprobado.")
                    self.aprende(lambda c, si=dice == "sí": (c.p["puestos_barra"] > tope) == si, "el dueño dice lo contrario sobre la barra")
                    continue
            f = decidir.valor_de_los_datos(self.c, self.negocio, self.acciones, self.permitidas, self.rng, usadas)
            self.anota("que_dato_pedir", opciones=[{**q, "que_es": FUENTES[q["fuente"]]} for q in f],
                       a_futuro=["contar hoy cuántos clientes regresan solo da una línea base: no dice si antes volvían más"])
            f = [q for q in f if not q["fuente"].startswith("probar")]
            if not f or f[0]["vale"] <= 0 or sum(u != "cabe" for u in usadas) >= MAXIMO_OBSERVACIONES:
                break
            usadas.append(f[0]["fuente"])
            self.usar(f[0]["fuente"])
        self.decision = d

    def usar(self, fuente):
        x = self.caso.observar(fuente)
        L = lambda v: np.log(np.asarray(v) + 0.5)
        if fuente == "cronometrar":
            m = {k: (np.mean(v), np.std(v) / np.sqrt(len(v)) / np.mean(v)) for k, v in x.items()}
            visto = {k: round(float(v[0]), 2) for k, v in m.items()}
            f = lambda c: np.all([np.abs(np.log(c.p[k] / v)) < 2 * np.hypot(e, 0.05) for k, (v, e) in m.items()], 0)
        elif fuente == "contar_fila":
            m = {k: np.array([d[k] for d in x]) for k in ("formados", "pendientes")}
            visto = {k: round(float(v.mean()), 2) for k, v in m.items()}
            tol = {k: 2 * np.hypot(max(v.std(ddof=1) / max(v.mean(), 0.5), decidir.ERROR_FILA) / np.sqrt(len(v)), decidir.ERROR_MODELO) for k, v in m.items()}
            f = lambda c: np.all([np.abs(L(c.base[k]) - L(v.mean())) < tol[k] for k, v in m.items()], 0)
        else:
            m = {k: np.array([d[k] for d in x]) for k in ("se_van", "miran")}
            n = len(x)
            visto = {k: round(float(v.mean()), 1) for k, v in m.items()}

            def f(c):
                # conteos: azar de contar más el error del modelo; de los que miran solo se nota una parte
                van, mir = m["se_van"].sum(), m["miran"].sum()
                a, b = c.base["abandonan"] * n, c.base["no_entran"] * n
                h = 2.5 * decidir.ERROR_MODELO
                bajo, alto = decidir.SE_VE_IRSE
                return ((np.abs(a - van) <= 2 * np.sqrt(van + 1) + h * np.maximum(a, van))
                        & (b * alto * (1 + h) + 2 * np.sqrt(mir + 1) >= mir) & (b * bajo * (1 - h) - 2 * np.sqrt(mir + 1) <= mir))
        self.aprende(f, "no cuadra con: " + FUENTES[fuente])
        self.anota("dato_recibido", fuente=fuente, visto=visto, detalle=x if fuente != "cronometrar" else None)

    # 8
    def proyectar(self):
        """Fija lo que se espera de la prueba en cada rival, antes de hacerla."""
        a, c = self.decision["accion"], self.c
        r = c.rival()
        puesto = "barra" if a.endswith("barra") else "caja"
        prueba = a if a != "nada" else None
        plan = {"accion": a, "decision_provisional": not self.decision["alcanza_para_decidir"], "supuestos": self.supuestos}
        if prueba and c.vivos.any():
            plan["prueba"] = (FUENTES["probar_" + puesto] if a.startswith("contratar") else
                              "aplicar el cambio dos semanas, en días alternos, y contar lo mismo en los días con y sin cambio")
            e = c.efecto[a + "/primeras_semanas"] if a.startswith("contratar") else c.efecto[a]
            plan["se_espera"] = {r[m][0]: self._bandas(e, m) for m in decidir._grupos(r, c.vivos)}
            T = float(np.median(c.base["pagan"][c.vivos]))
            minimo = 2 * np.sqrt(2 * T / 6) * 1.2
            plan["lo_minimo_que_veria_la_prueba"] = {
                "tickets_por_dia": round(minimo, 1), "hacen_falta_para_pagar": self.cuenta["ventas_por_recuperar"] if cuesta(a, self.negocio) else [0, 0],
                "nota": "los tickets solos no bastan si lo primero es mayor que lo segundo; por eso también se cuentan los que se van y la fila"}
            plan["plazos"] = {
                "inmediato": self._rango(e["tickets_dia"] - c.base["tickets_dia"], "tickets de más por día, con alguien recién llegado"),
                "corto_plazo": self._rango(c.efecto[a]["tickets_dia"] - c.base["tickets_dia"], "tickets de más por día, ya con práctica (semanas)"),
                "mediano_plazo": {"hipotesis": "si la espera aleja clientes, al bajar volverían más; nadie lo ha medido",
                                  "cae_si": "seis meses después del cambio los clientes activos no superan la línea base de hoy",
                                  **regreso.proyectar(c, acciones(self.negocio)[a])}}
        elif c.vivos.any():
            plan["seguir_igual"] = self._rango(c.base["pagan"], "tickets en el pico por día")
        plan["revisar_en"] = {"efecto_inmediato": "al terminar las dos semanas", "clientes_que_vuelven": "a los 3 y a los 6 meses, con una línea base tomada hoy"}
        self.proyeccion = _limpio(plan)
        self.anota("proyeccion_fijada", huella=huella(self.proyeccion))

    def _rango(self, x, que):
        return {"entre": [round(float(q), 1) for q in np.percentile(x[self.c.vivos], [5, 95])], "que": que}

    def _bandas(self, e, m, dias=6):
        """Diferencia entre días con y sin: del 5 al 95 % de los candidatos, más el azar de seis días de cada tipo."""
        b, out = self.c.base, {}
        for k, nombre, ruido in (("pagan", "tickets_pico", 1.2 * np.sqrt(2 * b["pagan"] / dias)),
                                 ("abandonan", "se_van", np.sqrt((b["abandonan"] + e["abandonan"] + 0.3) / dias) + 0.15 * np.abs(e["abandonan"] - b["abandonan"])),
                                 ("formados", "formados", 0.25 * np.sqrt((b["formados"] ** 2 + e["formados"] ** 2 + 0.05) / dias) + 0.2 * np.abs(e["formados"] - b["formados"])),
                                 ("pendientes", "pendientes", 0.25 * np.sqrt((b["pendientes"] ** 2 + e["pendientes"] ** 2 + 0.05) / dias) + 0.2 * np.abs(e["pendientes"] - b["pendientes"]))):
            d = (e[k] - b[k])[m]
            z = np.concatenate([d + q * ruido[m] for q in (-1.6, -0.8, 0, 0.8, 1.6)])
            out[nombre] = [round(float(q), 2) for q in np.percentile(z, [2.5, 97.5])]
        return out

    # 9 a 11
    def probar_y_revisar(self, resultado):
        a = self.decision["accion"]
        dif = {k: float(np.mean([d[k] for d in resultado["con"]]) - np.mean([d[k] for d in resultado["sin"]]))
               for k in ("tickets_pico", "se_van", "formados", "pendientes")}
        compara, caen = {}, []
        for k, bandas in self.proyeccion["se_espera"].items():
            fuera = [q for q, (lo, hi) in bandas.items() if not lo <= dif[q] <= hi]
            compara[k] = {"fuera_de_lo_proyectado": fuera}
            if len(fuera) >= 2 or (fuera and fuera != ["tickets_pico"]):
                caen.append(k)
        self.anota("comparacion", huella=huella(self.proyeccion), observado=dif, por_rival=compara,
                   no_sostienen_la_proyeccion=caen)
        # la prueba también es evidencia: se filtran los candidatos con lo que pasó en los días con y sin
        clave = a + "/primeras_semanas" if a.startswith("contratar") else a
        n = len(resultado["con"])
        con, sin = ({k: np.mean([d[k] for d in resultado[q]]) for k in dif} for q in ("con", "sin"))

        def f(c):
            ok = np.ones(len(c.vivos), bool)
            for s, obs in ((c.base, sin), (c.efecto[clave], con)):
                ok &= np.abs(s["abandonan"] - obs["se_van"]) <= 2 * np.sqrt((obs["se_van"] + 0.5) / n) + 0.5 * np.maximum(s["abandonan"], obs["se_van"])
                for k in ("formados", "pendientes"):
                    ok &= np.abs(np.log(s[k] + 0.5) - np.log(obs[k] + 0.5)) <= 2 * np.hypot(decidir.ERROR_FILA / np.sqrt(n), decidir.ERROR_MODELO)
            T = c.efecto[clave]["pagan"] - c.base["pagan"]
            return ok & (np.abs(T - dif["tickets_pico"]) <= 2 * 1.2 * np.sqrt(2 * c.base["pagan"] / n))
        antes = self.supuestos
        if not self._encaja(f) and any("barra" in s for s in antes):
            # si nada encaja, lo primero que se suelta es lo que alguien dijo y nadie comprobó
            self.filtros = [q for q in self.filtros if "el dueño dice" not in q[1]]
            self.supuestos = []
            self.anota("supuesto_retirado", cual=antes, motivo="con él, ningún modelo reproduce lo que pasó en la prueba")
            self.poblar()
        self.aprende(f, "no cuadra con lo que pasó en la prueba")
        self.decision = self.recomienda() if self.c.vivos.any() else {"accion": "nada", "alcanza_para_decidir": False, "motivo": "ningún modelo reproduce la prueba"}
        self.anota("revision", rivales=self.estado() if self.c.vivos.any() else {}, descartados=self.c.motivos, decision=self.decision)

    def _encaja(self, f):
        return bool((self.c.vivos & f(self.c)).any())

    def personal_de_prueba(self):
        return acciones(self.negocio)[self.decision["accion"]]


def hasta_proyectar(caso, semilla=0):
    x = Investigacion(caso, semilla)
    x.empezar()
    if x.cuenta["cierra"]:
        x.decision = {"accion": "nada", "alcanza_para_decidir": True, "motivo": x.cuenta["cierra"]}
        x.anota("cierre", decision=x.decision)
        x.proyeccion = {}
        return x
    x.buscar_evidencia()
    x.proyectar()
    return x


def main():
    from .casos import NegocioSintetico
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("semilla", type=int)
    p.add_argument("carpeta", type=Path)
    p.add_argument("--probar", action="store_true")
    a = p.parse_args()
    a.carpeta.mkdir(parents=True, exist_ok=True)
    fijada = a.carpeta / "proyeccion.json"
    x = hasta_proyectar(NegocioSintetico(a.semilla), a.semilla)

    def guarda(nombre, dato):
        (a.carpeta / nombre).write_text(json.dumps(dato, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if not a.probar:
        guarda("proyeccion.json", {"huella": huella(x.proyeccion), **x.proyeccion})
        guarda("investigacion.json", x.diario)
        (a.carpeta / "informe.md").write_text(informe.antes_de_probar(x.diario, x.proyeccion), encoding="utf-8")
        print("Proyección fijada:", huella(x.proyeccion)[:12], "| acción:", x.decision["accion"])
        return
    escrita = json.loads(fijada.read_text(encoding="utf-8"))
    marca = escrita.pop("huella")
    if huella(escrita) != marca or marca != huella(x.proyeccion):
        raise SystemExit("La proyección guardada no es la que da la investigación: no se compara.")
    if x.decision["accion"] == "nada":
        raise SystemExit("La recomendación es no cambiar nada: no hay prueba que hacer.")
    x.probar_y_revisar(x.caso.probar(x.personal_de_prueba()))
    guarda("resultado.json", x.diario[[d["paso"] for d in x.diario].index("proyeccion_fijada"):])
    (a.carpeta / "informe_final.md").write_text(informe.despues_de_probar(x.diario, x.proyeccion), encoding="utf-8")
    print("Decisión después de la prueba:", x.decision["accion"])


if __name__ == "__main__":
    main()
