"""Servidor de mentira para probar el adaptador. Está hecho solo con el contrato público: no se parece al mundo real de SDSC.

    python -m prototipos.contratacion.sdsc.simulado 1 8765

El negocio corre por eventos discretos (`eventos.py`), con sorteos del autor de Buffalo. Sirve para ver si el adaptador respeta
el contrato y si el presupuesto alcanza para distinguir algo. No valida nada.
"""
import json
import sys
import threading
from datetime import date, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np

from .. import eventos as ev

ABRE, CIERRA, CORTE = 7, 20, date(2027, 7, 4)          # el corte es un domingo
B = (CIERRA - ABRE) * 4
SITUACIONES = ("caja", "barra", "equipo", "paciencia", "holgado", "justo")
CLAVE = "clave-de-prueba"


class Mal(Exception):
    pass


def sortear(semilla):
    """Un negocio y su verdad. La situación solo orienta el sorteo.

    Cada 24 semillas, de seis en seis: 1) solo caja y turnos de 4 horas; 2) con pedidos por app; 3) con contrataciones también
    de 6 horas; 4) con las dos cosas. Así se ve qué parte de un error viene de cada una.
    """
    rng = np.random.default_rng([61, semilla])
    u, sit = rng.uniform, SITUACIONES[semilla % len(SITUACIONES)]
    ini = int(rng.choice([8, 9, 13]))
    fin = ini + int(rng.integers(3, 5))
    base, alto = u(0.15, 0.3), u(0.7, 1.1)
    llegan = np.full(B, base)
    llegan[(ini - ABRE) * 4:(fin - ABRE) * 4] = alto
    turnos = [{"codigo": "T1", "puesto": "caja", "inicio": 7, "fin": 14, "domingo": False, "plaza": "P1"},
              {"codigo": "T2", "puesto": "caja", "inicio": 14, "fin": 20, "domingo": False, "plaza": "P2"},
              {"codigo": "T3", "puesto": "barra", "inicio": 7, "fin": 14, "domingo": False, "plaza": "P3"},
              {"codigo": "T4", "puesto": "barra", "inicio": 14, "fin": 20, "domingo": False, "plaza": "P4"},
              {"codigo": "T8", "puesto": "caja", "inicio": 8, "fin": 15, "domingo": True, "plaza": "P2"},
              {"codigo": "T9", "puesto": "barra", "inicio": 8, "fin": 15, "domingo": True, "plaza": "P4"}]
    dos = rng.random() < 0.6
    if dos:
        turnos.append({"codigo": "T5", "puesto": "barra", "inicio": ini - 1, "fin": fin + 1, "domingo": False, "plaza": "P5"})
    movible = rng.random() < 0.6
    lejos = 15 if ini < 12 else 7
    if movible:
        turnos.append({"codigo": "T6", "puesto": str(rng.choice(["caja", "barra"])), "inicio": lejos, "fin": lejos + 4, "domingo": False, "plaza": "P6"})
    manos = 2 if dos else 1
    p2, p3 = u(0.15, 0.35), u(0.03, 0.12)
    media = 1 + p2 + 2 * p3
    uso = {"caja": (u(1.0, 1.35), u(0.4, 0.7)), "barra": (u(0.4, 0.7), u(1.05, 1.4)), "equipo": (u(0.4, 0.7), u(1.05, 1.4)),
           "paciencia": (u(0.8, 0.95), u(0.5, 0.85)), "holgado": (u(0.4, 0.65), u(0.4, 0.65)), "justo": (u(0.85, 1.05), u(0.6, 1.0))}[sit]
    v = {"situacion": sit, "llegan": llegan, "pedidos": [1 - p2 - p3, p2, p3], "cobro": uso[0] / alto, "preparacion": uso[1] * manos / (alto * media),
         "puestos_barra": manos if sit == "equipo" else manos + 1, "paciencia": u(25, 50) if sit == "paciencia" else u(6, 18), "miran": u(0.2, 0.9),
         "forma_paciencia": u(1.5, 3.2), "error_al_mirar": 0.3, "cv_cobro": u(0.3, 0.7), "cv_preparacion": u(0.3, 0.6), "personas_grupo": u(1.2, 1.9),
         "se_asoman": u(0, 0.3), "sensor_pierde": u(0, 0.08), "dia_a_dia": u(0.05, 0.12), "semana": np.exp(rng.normal(0, 0.1, 6)),
         "ritmo_0": u(0.45, 0.8), "aprende_en": u(6, 15), "asiste": u(0.9, 1.0), "nota": u(0.5, 0.95), "ini": ini, "fin": fin}
    # en parte de los negocios, toda la demanda cambia unas semanas después del corte
    v["racha"] = (int(u(0, 20)), int(u(7, 30)), u(0.82, 1.18)) if rng.random() < 0.4 else (0, 0, 1.0)
    largo = 4
    opciones = [{"accion": "contratar", "puesto": p, "inicio": min(ini, 20 - largo), "fin": min(ini, 20 - largo) + largo} for p in ("caja", "barra")]
    if movible:
        q = turnos[-1]
        opciones.append({"accion": "mover_turno", "puesto": q["puesto"], "inicio": ini, "fin": ini + 4, "codigo": "T6"})
    if dos:
        opciones.append({"accion": "reasignar", "puesto": "caja", "inicio": ini, "fin": fin, "codigo": "T5"})
    cabe = v["puestos_barra"] > manos
    dice = "no sé" if rng.random() < 0.2 else ("sí" if cabe != (rng.random() < 0.08) else "no")
    turno, margen = float(round(u(260, 420))), np.round(np.array([0.55, 0.68]) * u(80, 120), 1).tolist()
    negocio = {"pregunta": "Creo que estoy perdiendo ventas en las horas pico. ¿Me conviene contratar a otra persona?", "inicio_pico": ini, "fin_pico": fin,
               "horas_minimas_turno": largo, "costo_turno": turno, "costo_observar_dia": 150.0, "margen_ticket": margen, "espera_extra_aceptable": 2.0,
               "dias_en_juego": 78}
    otro, grupo = np.random.default_rng([62, semilla]), semilla // 6 % 4
    if grupo in (1, 3):
        # más pedidos por app en el pico que fuera de él, con más artículos cada uno
        v["remotos"], v["pedidos_remotos"] = llegan * otro.uniform(0.2, 0.7), [0.45, 0.35, 0.2]
    if grupo in (2, 3):
        desde = min(max(ini - 1, ABRE), CIERRA - 6)
        largas = [{"accion": "contratar", "puesto": p, "inicio": desde, "fin": desde + 6} for p in ("caja", "barra")]
        opciones = [*largas, *opciones] if otro.random() < 0.5 else [*opciones, *largas]        # el orden no debe decidir
    return negocio, turnos, opciones, dice, v


def paga(negocio, opcion):
    """Nómina de un refuerzo en un día. `costo_turno` es la cotización de 4 horas."""
    return negocio["costo_turno"] / 4 * (opcion["fin"] - opcion["inicio"])


class Negocio:
    """El estado de una sesión: un día tras otro, con puntos, días y avances limitados."""

    publica_nomina = True

    def __init__(self, semilla, semanas=16, **ademas):
        """`ademas`: lo que el adaptador supone que no pasa, para ver cuánto importa. `falla_cobro` y `lote_maximo` como en `eventos`;
        `ausencias`, parte de los turnos habituales que nadie cubre; `cuenta_al_atendido`, si la foto de la fila incluye a quien ya está pagando."""
        self.semilla = semilla
        self.negocio, self.turnos, self.opciones, self._dice, self._v = sortear(semilla)
        self._v.update(ademas)
        self.hasta = CORTE
        self.inicio = self.hasta - timedelta(7 * semanas - 1)
        self.saldo, self.dias, self.cupo, self.abiertas, self.planes = 12, 28, 4, set(), []
        self.miran = {}
        self.filas = {k: [] for k in ("pos", "sensor", "pico", "cronometro")}
        self.practica, self.nomina, self.falla = {"caja": 0, "barra": 0}, [], self.inicio + timedelta(20)
        d = self.inicio
        while d <= self.hasta:
            self._dia(d, None)
            d += timedelta(1)

    def plantilla(self, d, plan=None, asiste=True):
        dom = d.weekday() == 6
        n = B if not dom else 28
        per = {k: np.zeros(n) for k in ("caja", "barra", "caja_nuevo", "barra_nuevo")}
        cero = 8 if dom else ABRE
        s = lambda a, b: slice((a - cero) * 4, (b - cero) * 4)
        for t in self.turnos:
            falta = self._v.get("ausencias") and np.random.default_rng([self.semilla, 13, d.toordinal(), int(t["codigo"][1:])]).random() < self._v["ausencias"]
            if t["domingo"] == dom and not falta:
                per[t["puesto"]][s(t["inicio"], t["fin"])] += 1
        if plan:
            if plan["accion"] == "contratar":
                if asiste:
                    per[plan["puesto"] + "_nuevo"][s(plan["inicio"], plan["fin"])] = 1
            else:
                t = next(t for t in self.turnos if t["codigo"] == plan["codigo"])
                quita = (t["inicio"], t["fin"]) if plan["accion"] == "mover_turno" else (plan["inicio"], plan["fin"])
                per[t["puesto"]][s(*quita)] = np.maximum(per[t["puesto"]][s(*quita)] - 1, 0)
                per[plan["puesto"]][s(plan["inicio"], plan["fin"])] += 1
        return per

    def simula(self, d, plan, rng, ritmo, asiste):
        """Un día por eventos discretos. Devuelve los grupos."""
        v, dom = self._v, d.weekday() == 6
        f = np.exp(rng.normal(-v["dia_a_dia"] ** 2 / 2, v["dia_a_dia"])) * (0.8 if dom else v["semana"][d.weekday()])
        desde, largo, cambio = v["racha"]
        f *= cambio if desde <= (d - CORTE).days - 1 < desde + largo else 1
        del_dia = lambda x: (x[4:32] if dom else x) * f
        llegan, remotos = del_dia(v["llegan"]), del_dia(v["remotos"]) if "remotos" in v else None
        return ev.dia({**v, "ritmo_nuevo": ritmo, "remotos": remotos}, llegan, self.plantilla(d, plan, asiste), rng)[0]

    def ritmo(self, puesto, practica):
        v = self._v
        return 1 - (1 - v["ritmo_0"]) * np.exp(-practica / v["aprende_en"])

    def _dia(self, d, plan):
        rng = np.random.default_rng([self.semilla, 7, d.toordinal()])
        asiste, puesto = rng.random() < self._v["asiste"], plan and plan["puesto"]
        nuevo = bool(plan) and plan["accion"] == "contratar"
        grupos = self.simula(d, plan, rng, self.ritmo(puesto, self.practica[puesto]) if nuevo else 1.0, asiste)
        if not d <= CORTE:
            pico = [g for g in grupos if (self._v["ini"] - ABRE) * 60 <= g["t"] < (self._v["fin"] - ABRE) * 60] if d.weekday() < 6 else []
            self.miran[d] = int(rng.binomial(sum(g["estado"] == "no_entra" for g in pico), self._v["nota"]))     # no se publica: solo para probar cuánto importa
        if nuevo and asiste:
            self.practica[puesto] += 1
            self.nomina.append({"fecha": d.isoformat(), "mxn": round(paga(self.negocio, plan) * float(np.clip(rng.normal(1, 0.02), 0.9, 1.1)), 2)})
        self._registra(d, grupos, rng)

    def _registra(self, d, grupos, rng):
        cero = (8 if d.weekday() == 6 else ABRE) * 60
        reloj = lambda t: f"{int(t + cero) // 60:02d}:{int(t + cero) % 60:02d}"
        v, f = self._v, d.isoformat()
        perdido = d == self.falla
        for i, g in enumerate(grupos):
            app = "remoto" in g
            if not app and (g["estado"] != "no_entra" or g["se_asoma"]):
                self.filas["sensor"].append((f, int((g["t"] + cero) // 5) * 5, rng.binomial(g["personas"], 1 - v["sensor_pierde"])))
            if "pago" in g and not (perdido and g["pago"] > 120) and g["pago"] + cero < CIERRA * 60:
                folio = f"{d.toordinal()}-{i}"
                base = {"fecha": f, "hora": reloj(g["pago"]), "ticket_id": folio, "precio_unitario": 55.0, "pago": "app" if app else "tarjeta" if rng.random() < 0.6 else "efectivo"}
                pan = int(rng.random() < 0.2 and g["pedidos"] > 1)          # todo lo que se vende se prepara en la barra
                self.filas["pos"].append({**base, "articulo": "café", "cantidad": g["pedidos"] - pan})
                if pan:
                    self.filas["pos"].append({**base, "articulo": "pan", "cantidad": pan})
        for p in self.planes:
            if d not in p["fechas"]:
                continue
            a, b = p["desde"] * 60 - cero, p["hasta"] * 60 - cero
            if p["fuente"] == "pico":
                for t in np.arange(a, b, 5):
                    deja = lambda g: g.get("pago", g.get("cobro_fallido", 1e9)) if "atendido" in g and v.get("cuenta_al_atendido") else g.get("atendido", g.get("se_fue", 1e9))
                    formados = sum("remoto" not in g and g["t"] <= t and g["estado"] != "no_entra" and t < deja(g) for g in grupos)
                    cola = sum("pago" in g and g["pago"] <= t and (sum(k for _, _, k in g.get("preparaciones", [])) < g["pedidos"] or max(x for x, _, _ in g["preparaciones"]) > t) for g in grupos)
                    van = sum(t <= g["se_fue"] < t + 5 and rng.random() < v["nota"] for g in grupos if g["estado"] == "abandona")
                    mira = lambda x: int(max(0, round(x * np.exp(rng.normal(0, 0.12)))))
                    self.filas["pico"].append({"fecha": f, "hora": reloj(t), "formados": mira(formados), "pendientes": mira(cola), "se_van": int(van), "miran": None})
            else:
                cobros = [(g["atendido"], x - g["atendido"], 1) for g in grupos if "atendido" in g for x in [g.get("pago", g.get("cobro_fallido", 1e9))] if a <= g["atendido"] and x < b]
                lotes = [(x, y - x, k) for g in grupos for x, y, k in g.get("preparaciones", []) if a <= x and y < b]
                for nombre, xs in (("cobro", cobros), ("preparacion", lotes)):
                    for k in rng.permutation(len(xs))[:15]:
                        self.filas["cronometro"].append({"fecha": f, "hora": reloj(xs[k][0]), "actividad": nombre, "minutos": round(float(xs[k][1]), 2), "unidades": xs[k][2]})

    # --- lo que responde el servidor ---
    def estado(self):
        return {"hasta": self.hasta.isoformat(), "saldo": self.saldo, "cupo": self.cupo, "puntos_totales": 12, "dias_totales": 28, "avances_totales": 4,
                "dias_restantes": self.dias, "agenda": [], "prospectivas": ["pico", "cronometro"], "autorizadas": sorted(self.abiertas),
                "tarifas": {"pos": 0, "entrevista": 0, "sensor": 2, "pico": 3, "cronometro": 2}, "unidades": {},
                "personal": {"version": 2, "perfil": "contratacion_v2", "acciones": ["observar", "contratar", "mover_turno", "reasignar"], "opciones": self.opciones,
                             "salario_hora_mxn": round(self.negocio["costo_turno"] / 4, 2), "nomina_extra": self.nomina if self.publica_nomina else [], "turnos": self.turnos, "negocio": self.negocio,
                             "aprendizaje": "por_turno_trabajado_y_puesto"}}

    def medir(self, tabla, plan):
        costo = {"pos": 0, "entrevista": 0, "sensor": 2, "pico": 3, "cronometro": 2}.get(tabla)
        if costo is None:
            raise Mal("fuente desconocida")
        if tabla in ("pico", "cronometro"):
            if not plan or not 1 <= plan.get("dias", 0) <= 28:
                raise Mal("plan inválido")
            rango = [self.hasta + timedelta(i + 1) for i in range(plan["dias"])]
            fechas = [date.fromisoformat(x) for x in plan["fechas"]] if plan.get("fechas") else rango
            if not set(fechas) <= set(rango) or any(p["fuente"] == tabla and set(p["rango"]) & set(rango) for p in self.planes):
                raise Mal("fechas fuera del plan o solapadas")
            if not (isinstance(plan["desde"], int) and isinstance(plan["hasta"], int) and plan["desde"] < plan["hasta"]):
                raise Mal("horas enteras")
        elif tabla in self.abiertas:
            return self.estado()
        if costo > self.saldo:
            raise Mal("no alcanzan los puntos")
        self.saldo -= costo
        self.abiertas.add(tabla)
        if tabla in ("pico", "cronometro"):
            self.planes.append({"fuente": tabla, "rango": rango, "fechas": fechas, "desde": plan["desde"], "hasta": plan["hasta"]})
        return self.estado()

    def datos(self, tabla):
        if tabla not in self.abiertas:
            raise Mal("fuente no autorizada")
        if tabla == "entrevista":
            return [{"pregunta": "cabe_otra_en_barra", "respuesta": self._dice, "calidad": "declarado"}]
        if tabla == "sensor":
            junta = {}
            for f, m, n in self.filas["sensor"]:
                junta[f, m] = junta.get((f, m), 0) + n
            return [{"fecha": f, "hora": f"{m // 60:02d}:{m % 60:02d}", "entradas": int(n)} for (f, m), n in sorted(junta.items())]
        return self.filas[tabla]

    def experimento(self, q):
        dias, accion = q.get("dias", 0), q.get("accion")
        if not q.get("prediccion") or not isinstance(dias, int) or not 1 <= dias <= 28:
            raise Mal("faltan días o predicción")
        if self.cupo < 1 or dias > self.dias:
            raise Mal("presupuesto agotado")
        rango, plan, fechas = [self.hasta + timedelta(i + 1) for i in range(dias)], None, set()
        if accion != "observar":
            plan = {"accion": accion, **{k: v for k, v in (q.get("plan") or {}).items() if k != "fechas"}}
            if plan not in self.opciones:
                raise Mal("la opción no está publicada")
            fechas = {date.fromisoformat(x) for x in q["plan"].get("fechas") or []}
            if not fechas or not fechas <= set(rango) or any(d.weekday() == 6 for d in fechas):
                raise Mal("fechas inválidas")
        for d in rango:
            self._dia(d, plan if d in fechas else None)
        self.hasta, self.dias, self.cupo = rango[-1], self.dias - dias, self.cupo - 1
        return self.estado()


def valores(n, dias=78, panel=4):
    """Solo para calificar: margen y espera de cada opción fija en 78 días de trabajo, con el mismo azar para todas.

    Los pedidos por app se dejan fuera de los dos: aquí ninguno se pierde, y la espera que se mide es la de quien está en el local.
    """
    margen, out = float(np.mean(n.negocio["margen_ticket"])), []
    ini, fin = ((n._v[k] - ABRE) * 60 for k in ("ini", "fin"))
    dias_lab = [d for d in (CORTE + timedelta(i + 1) for i in range(91)) if d.weekday() < 6][:dias]
    for op in [None, *n.opciones]:
        total, espera, practica = [], [], 0
        for r in range(panel):
            suma, practica = 0.0, 0
            for d in dias_lab:
                rng = np.random.default_rng([n.semilla, 11, r, d.toordinal()])
                nuevo, asiste = bool(op) and op["accion"] == "contratar", rng.random() < n._v["asiste"]
                g = [q for q in n.simula(d, op, rng, n.ritmo(op["puesto"], practica) if nuevo else 1.0, asiste) if "remoto" not in q]
                suma += margen * sum("pago" in q for q in g) - (paga(n.negocio, op) if nuevo and asiste else 0)
                practica += nuevo and asiste
                espera += [q["entregado"] - q["t"] for q in g if "entregado" in q and ini <= q["t"] < fin]
            total.append(suma)
        out.append({"opcion": op, "margen": float(np.mean(total)), "espera": float(np.mean(espera))})
    return [{**q, "gana": q["margen"] - out[0]["margen"], "espera_extra": q["espera"] - out[0]["espera"]} for q in out]


class Servidor:
    """HTTP en este equipo. `corta`: pierde la conexión en ese número de avance, después de aplicarlo, para probar la reanudación."""

    def __init__(self, semilla, puerto=0, corta=None, **ademas):
        self.negocio, yo, avances = Negocio(semilla, **ademas), self, [0]

        class Atiende(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _responde(self, codigo, x):
                b = json.dumps(x, ensure_ascii=False).encode()
                self.send_response(codigo)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(b)))
                self.end_headers()
                self.wfile.write(b)

            def _hace(self, metodo):
                largo = int(self.headers.get("Content-Length") or 0)
                cuerpo = json.loads(self.rfile.read(largo)) if largo else None
                if self.headers.get("Authorization") != "Bearer " + CLAVE:
                    return self._responde(401, {"error": "credenciales"})
                n, p = yo.negocio, self.path.strip("/").split("/")
                try:
                    if (metodo, p[0]) == ("GET", "estado"):
                        x = n.estado()
                    elif (metodo, p[0]) == ("GET", "datos"):
                        x = n.datos(p[1])
                    elif (metodo, p[0]) == ("POST", "medir"):
                        x = n.medir(p[1], cuerpo)
                    elif (metodo, p[0]) == ("POST", "experimento"):
                        x = n.experimento(cuerpo)
                        avances[0] += 1
                        if avances[0] == corta:
                            self.close_connection = True
                            return self.connection.close()
                    else:
                        return self._responde(404, {"error": "ruta"})
                except (Mal, KeyError, TypeError, ValueError) as e:
                    return self._responde(400, {"error": str(e)})
                self._responde(200, x)

            def do_GET(self):
                self._hace("GET")

            def do_POST(self):
                self._hace("POST")
        self.http = ThreadingHTTPServer(("127.0.0.1", puerto), Atiende)
        self.url = f"http://127.0.0.1:{self.http.server_port}"
        self.hilo = threading.Thread(target=self.http.serve_forever, daemon=True)

    def __enter__(self):
        self.hilo.start()
        return self

    def __exit__(self, *a):
        self.http.shutdown()
        self.http.server_close()


if __name__ == "__main__":
    with Servidor(int(sys.argv[1]), int(sys.argv[2])) as s:
        print(s.url, "| clave:", CLAVE)
        s.hilo.join()
