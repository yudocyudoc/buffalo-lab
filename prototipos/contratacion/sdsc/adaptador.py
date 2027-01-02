"""Un negocio de SDSC visto con el contrato de Buffalo: registros, preguntar, observar, probar y límites.

Solo traduce unidades, fechas y opciones. No supone nada que el servidor no diga: lo que falta se anota en `avisos`.

- El día se modela completo: 52 cuartos de hora, de 7 a 20, de lunes a sábado. Los domingos no se comparan con los demás días.
- Hay dos rutas. El ticket presencial pasa por la puerta, la fila, la caja y la barra. El pedido por app (`pago == "app"`) entra directo a la barra.
- En la barra la unidad es el ticket medio de las dos rutas, no el artículo, porque así cuenta el servidor los pendientes.
- Contratar cuesta el salario por hora por las horas de la opción. `costo_turno` solo fija la tolerancia.
- Solo existen las opciones publicadas, en horas enteras. No se genera ninguna otra.
"""
from datetime import date, timedelta

import numpy as np

from .sesion import PerfilIncorrecto, Rechazada

ABRE, CIERRA, POR_HORA = 7, 20, 4
B = (CIERRA - ABRE) * POR_HORA
DIAS_DE_REGISTRO = 48        # ocho semanas de lunes a sábado: lo bastante reciente para parecerse a lo que viene
MINIMO_PARA_COMPARAR = 6     # días normales que hacen falta para dejar fuera los especiales
MINIMO_DE_UN_DIA = 0.5       # un día con menos de la mitad de lo normal en ese día de la semana tuvo una falla de registro
PARTE_QUE_SE_DESCUENTA = 0.7 # de lo que cambian los tickets fuera del pico: el resto suele ser azar; elegido con negocios propios
CAMBIO_DE_DEMANDA = 0.02     # lo que aun así puede moverse el pico por causas ajenas, como parte de sus tickets
APP = "app"                  # valor de `pago` de los pedidos remotos
FOTOS_POR_HORA = 12
FOTO = 5                     # minutos que cubre cada conteo de abandonos
PUNTOS_MEDIR, PUNTOS_CONTAR, PUNTOS_SENSOR = 5, 3, 2


def dia(x):
    return date.fromisoformat(str(x)[:10])


def dia_especial(d):
    """Nombre del día si es de descanso obligatorio en México o de Semana Santa, que no se parecen a un día cualquiera. None si no."""
    a, b, c = d.year % 19, d.year // 100, d.year % 100               # domingo de Pascua, calendario gregoriano
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = h + k - 7 * ((a + 11 * h + 22 * k) // 451) + 114
    if 0 < (date(d.year, m // 31, m % 31 + 1) - d).days <= 6:
        return "Semana Santa"
    lunes = d.weekday() == 0 and (d.month, (d.day - 1) // 7 + 1) in ((2, 1), (3, 3), (11, 3))
    return "descanso obligatorio" if lunes or (d.month, d.day) in ((1, 1), (5, 1), (9, 16), (12, 25)) else None


def minuto(x):
    """Hora registrada a minutos desde medianoche. Acepta 8, "08", "08:35", "08:35:10" y fecha con hora."""
    if isinstance(x, (int, float)):
        return float(x) * 60
    p = str(x).replace("T", " ").split(" ")[-1].split(":")
    return int(p[0]) * 60 + (int(p[1]) if len(p) > 1 else 0)


def bloque(x):
    return int((minuto(x) - ABRE * 60) // (60 // POR_HORA))


def _tramo(desde, hasta):
    return slice((desde - ABRE) * POR_HORA, (hasta - ABRE) * POR_HORA)


class NegocioSDSC:
    def __init__(self, sesion, con_sensor=True):
        self.s, self.avisos, self.con_sensor = sesion, [], con_sensor
        self.prediccion = "Proyección guardada antes de avanzar."          # quien investiga la cambia por la suya
        e = self._exige(sesion.estado())
        self.corte = dia(e["hasta"])
        self._negocio(e["personal"])

    # --- estado ---
    def _exige(self, e):
        p = e.get("personal") or {}
        if p.get("version") != 2 or p.get("perfil") != "contratacion_v2":
            raise PerfilIncorrecto(f"Se esperaba personal v2 con perfil contratacion_v2 y llegó version={p.get('version')!r}, perfil={p.get('perfil')!r}.")
        self.estado = e
        return e

    def _avisa(self, texto):
        if texto not in self.avisos:
            self.avisos.append(texto)

    def _negocio(self, p):
        n, turnos = p["negocio"], {t["codigo"]: t for t in p["turnos"]}
        faltan = [k for k in ("inicio_pico", "fin_pico", "costo_turno", "margen_ticket") if n.get(k) is None]
        self.faltan = faltan
        personal = {k: np.zeros(B) for k in ("caja", "barra")}
        for t in p["turnos"]:
            if not t["domingo"]:
                personal[t["puesto"]][_tramo(t["inicio"], t["fin"])] += 1
        for k, v in personal.items():
            if (v < 1).any():
                self._avisa(f"Hay horas sin nadie programado en {k}. Se supone que alguien del otro puesto lo cubre.")
                personal[k] = np.maximum(v, 1)
        if faltan:
            self.negocio = {"personal": personal}
            return
        ini, fin = int(n["inicio_pico"]), int(n["fin_pico"])
        pico = np.zeros(B, bool)
        pico[_tramo(ini, fin)] = True
        self.horas_pico = ini, fin
        if n.get("espera_extra_aceptable") is None:
            self._avisa("El dueño no dijo cuánta espera extra acepta: no se descarta ninguna opción por eso.")
        if n.get("costo_observar_dia") is None:
            self._avisa("El dueño no dijo cuánto cuesta un día de observación: se cuenta como cero.")
        if n.get("dias_en_juego") is None:
            self._avisa("El dueño no dijo sobre cuántos días decide: se usan 78 de trabajo.")
        self.negocio = {
            "pregunta": n.get("pregunta") or "¿Me conviene contratar a otra persona en las horas pico?", "bloque_minutos": 60 // POR_HORA,
            "pico": pico.tolist(), "personal": {k: v.tolist() for k, v in personal.items()}, "horas_minimas_turno": n.get("horas_minimas_turno") or 4,
            "costo_turno": float(n["costo_turno"]), "costo_observar_dia": float(n.get("costo_observar_dia") or 0),
            "margen_ticket": [float(v) for v in n["margen_ticket"]],
            "espera_extra_aceptable": float("inf") if n.get("espera_extra_aceptable") is None else float(n["espera_extra_aceptable"]),
            "dias_en_juego": int(n.get("dias_en_juego") or 78),
            "opciones": self._opciones(p["opciones"], turnos, personal, self._por_hora(p)),
            # una sola persona cuenta y cronometra el mismo día; contar_3 permite triaje sin gastar cronómetro
            "fuentes": {
                "contar_3": {"da": ["contar_fila", "contar_salidas"], "dias": 3, "observadores": 1, "puntos": PUNTOS_CONTAR},
                "medir_3": {"da": ["contar_fila", "contar_salidas", "cronometrar"], "dias": 3, "observadores": 1, "puntos": PUNTOS_MEDIR},
                "medir_6": {"da": ["contar_fila", "contar_salidas", "cronometrar"], "dias": 6, "observadores": 1, "puntos": PUNTOS_MEDIR},
            },
            "contar_al_seguir": True, "pendientes_sin_empezar": True, "no_mide_desistir": True,
            "cambio_de_demanda": CAMBIO_DE_DEMANDA,
            "cobertura_salidas": FOTOS_POR_HORA * FOTO / 60,          # se corrige con las que lleguen
            "error_cronometro": {"cobro": 0.05, "preparacion": 0.25},
            "rangos": {"cobro": (0.2, 6.0), "preparacion": (0.2, 12.0)},
            "no_se_mide": ["los grupos que miran la fila y siguen de largo: el servidor los da como desconocidos"],
        }

    def _por_hora(self, p):
        """Pesos por hora de una persona más."""
        if p.get("salario_hora_mxn"):
            return float(p["salario_hora_mxn"])
        horas = p["negocio"].get("horas_minimas_turno") or 4
        self._avisa(f"El servidor no publicó el salario por hora: se supone que `costo_turno` paga {horas} horas.")
        return float(p["negocio"]["costo_turno"]) / horas

    def _opciones(self, publicadas, turnos, personal, por_hora):
        """Cada opción publicada, con la plantilla que deja y su costo diario. El objeto original se guarda sin tocar."""
        self.publicadas, out = {}, {}
        for q in publicadas:
            a, puesto, ini, fin = q["accion"], q["puesto"], int(q["inicio"]), int(q["fin"])
            per, costo, horas = {k: v.copy() for k, v in personal.items()}, 0.0, f"{ini:02d}-{fin:02d}"
            if a == "contratar":
                nombre, hace = f"contratar_{puesto}_{horas}", f"contratar a otra persona para {puesto}, de {ini} a {fin}"
                per[puesto + "_nuevo"] = np.zeros(B)
                per[puesto + "_nuevo"][_tramo(ini, fin)] = 1
                costo = por_hora * (fin - ini)
            elif a in ("mover_turno", "reasignar"):
                t = turnos[q["codigo"]]
                quita = (t["inicio"], t["fin"]) if a == "mover_turno" else (ini, fin)
                per[t["puesto"]][_tramo(*quita)] -= 1
                per[puesto][_tramo(ini, fin)] += 1
                if min(v.min() for v in per.values()) < 1:
                    self._avisa(f"Una opción publicada deja horas con el puesto descubierto según los turnos: {q}. Se modela con una persona.")
                    per = {k: np.maximum(v, 1) for k, v in per.items()}
                nombre = f"{'horario' if a == 'mover_turno' else 'reasignar'}_{q['codigo']}_{puesto}_{horas}"
                hace = f"mover el turno {q['codigo']} a las {ini}-{fin}, en {puesto}" if a == "mover_turno" else f"pasar a {q['codigo']} a {puesto} de {ini} a {fin}"
            else:
                self._avisa(f"Opción fuera del alcance de este ensayo, no se considera: {q}.")
                continue
            self.publicadas[nombre] = q
            out[nombre] = {"personal": {k: v.tolist() for k, v in per.items()}, "costo": costo, "hace": hace}
        return out

    def limites(self):
        """Lo que queda: días de lunes a sábado, avances y qué se puede pagar con los puntos."""
        e, d = self.estado, dia(self.estado["hasta"])
        dias = sum((d + timedelta(i + 1)).weekday() < 6 for i in range(int(e["dias_restantes"])))
        puntos = e["saldo"]
        fuentes = [k for k, q in self.negocio["fuentes"].items() if puntos >= q.get("puntos", PUNTOS_MEDIR) + PUNTOS_CONTAR]
        fuentes += ["contar", "probar"] if puntos >= PUNTOS_CONTAR else []
        return {"dias": dias, "avances": int(e["cupo"]), "fuentes": fuentes, "puntos": puntos}

    # --- lo que ya existe ---
    def registros(self):
        """Lunes a sábado comparables y recientes, por cuarto de hora. Pedidos por ticket: aquí la barra se cuenta en tickets."""
        self._exige(self.s.medir("pos"))
        filas = self.s.datos("pos")
        folios, articulos, minutos, por_app = {}, {}, set(), set()
        completas = [f for f in filas if f["ticket_id"] is not None and f["fecha"] and f["hora"] is not None]
        if len(completas) < len(filas):
            self._avisa(f"{len(filas) - len(completas)} líneas del registro no traen folio, fecha u hora y no se cuentan.")
        for f in completas:
            k = f["ticket_id"]
            folios.setdefault(k, (dia(f["fecha"]), f["hora"]))
            articulos[k] = articulos.get(k, 0) + (f["cantidad"] or 1)
            minutos.add(minuto(f["hora"]) % 60)
            if f.get("pago") == APP:
                por_app.add(k)
        por_hora = minutos == {0.0}
        if por_hora:
            self._avisa("El registro solo trae la hora: los tickets de cada hora se reparten por igual entre sus cuartos.")
        T, R, fuera = {}, {}, 0                  # tickets que pasan por la caja y pedidos por app
        for k, (d, h) in folios.items():
            if d.weekday() == 6:
                continue
            T.setdefault(d, np.zeros(B)), R.setdefault(d, np.zeros(B))
            j, v = bloque(h), (R if k in por_app else T)[d]
            if not 0 <= j < B:
                fuera += 1
            elif por_hora:
                v[j:j + POR_HORA] += 1 / POR_HORA
            else:
                v[j] += 1
        if fuera:
            self._avisa(f"{fuera} tickets de lunes a sábado quedaron fuera del horario de 7 a 20 y no se modelan.")
        usados = self._comparables(T)
        r = {"tickets": np.array([T[d] for d in usados]), "entradas": None, "dia_semana": np.array([d.weekday() for d in usados])}
        fuera_del_pico = r["tickets"][:, ~np.array(self.negocio["pico"])].sum(1)
        self.fuera_del_pico = {int(k): float(fuera_del_pico[r["dia_semana"] == k].mean()) for k in np.unique(r["dia_semana"])}
        en_uso = set(usados)
        presencial, app = (np.array([articulos[k] for k, (d, _) in folios.items() if d in en_uso and (k in por_app) == es], float) for es in (False, True))
        q = np.r_[presencial, app]
        self.por_ticket = float(q.mean())
        # la barra opera en artículos individuales; `pendientes` del servidor viene en tickets sin empezar
        self.negocio["pedidos_grupo"] = float(presencial.mean())
        self.negocio["lote"] = float((presencial ** 2).mean() / presencial.mean())
        self.negocio["escala_pendientes"] = self.por_ticket
        self.remotos_pico = 0.0
        if len(app):
            remotos, pico = np.mean([R[d] for d in usados], 0), np.array(self.negocio["pico"])
            self.remotos_pico = float(remotos[pico].sum())
            self.negocio["remotos"] = (remotos * float(app.mean())).tolist()
            self.negocio["remotos_pico"] = round(self.remotos_pico, 1)
            self._avisa(f"{len(app) / len(q):.0%} de los tickets son pedidos por app. Pasan por la barra y no por la caja, la fila ni el sensor. Se supone que `hora` es cuando entran a la barra, "
                        "y que ninguno se pierde ni se gana por lo que se cambie.")
        self._ruido(r)
        if self.con_sensor and self.estado["saldo"] >= PUNTOS_SENSOR + PUNTOS_MEDIR + PUNTOS_CONTAR:
            self._exige(self.s.medir("sensor"))
            r["entradas"] = self._entradas(self.s.datos("sensor"), usados)
        return r

    def _comparables(self, T):
        """Los últimos días sin falla evidente. Si el pico cambió a la mitad, solo las semanas recientes."""
        dias, normal = sorted(T), {}
        for w in range(6):
            v = [T[d].sum() for d in dias if d.weekday() == w]
            normal[w] = np.median(v) if v else 0
        buenos = [d for d in dias if T[d].sum() >= MINIMO_DE_UN_DIA * normal[d.weekday()]]
        if len(buenos) < len(dias):
            self._avisa(f"{len(dias) - len(buenos)} de {len(dias)} días tienen menos de la mitad de los tickets normales: se toman como fallas de registro y se dejan fuera.")
        especiales = [d for d in buenos if dia_especial(d)]
        if especiales:
            self._avisa(f"{len(especiales)} días de los registros son de Semana Santa o descanso obligatorio y no se usan como referencia.")
            buenos = [d for d in buenos if not dia_especial(d)]
        buenos = buenos[-DIAS_DE_REGISTRO:]
        ini, fin = self.horas_pico
        x = np.array([T[d][_tramo(ini, fin)].sum() / max(np.mean([T[q][_tramo(ini, fin)].sum() for q in buenos if q.weekday() == d.weekday()]), 1) for d in buenos])
        a, b = x[:len(x) // 2], x[len(x) // 2:]
        if len(x) >= 24 and abs(b.mean() - a.mean()) > 2.6 * np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)):
            self._avisa(f"El pico cambió {b.mean() / a.mean() - 1:+.0%} entre la primera y la segunda mitad de los registros usados: se toma solo la segunda.")
            buenos = buenos[len(x) // 2:]
        return buenos

    def _ruido(self, r):
        """Cuánto varían los tickets del pico entre días iguales de la semana, en veces la raíz de su media."""
        y, w = r["tickets"][:, np.array(self.negocio["pico"])].sum(1), r["dia_semana"]
        resto = y - np.array([y[w == k].mean() for k in w])
        libres = max(len(y) - len(np.unique(w)), 1)
        self.negocio["ruido_tickets"] = float(max(1.0, np.sqrt((resto ** 2).sum() / libres / max(y.mean(), 1))))

    def _entradas(self, filas, dias):
        cuenta = next((k for k in ("entradas", "personas", "cantidad") if filas and k in filas[0]), None)
        E = {d: np.zeros(B) for d in dias}
        for f in filas:
            d, j = dia(f["fecha"]), bloque(f["hora"])
            if cuenta and d in E and 0 <= j < B and f[cuenta] is not None:
                E[d][j] += f[cuenta]
        E = np.array([E[d] for d in dias])
        if not E.any():
            self._avisa("El sensor no trae entradas utilizables para esos días.")
            return None
        return E

    def preguntar(self, clave):
        if not hasattr(self, "_dichos"):
            self._exige(self.s.medir("entrevista"))
            self._dichos = {f["pregunta"]: f["respuesta"] for f in self.s.datos("entrevista")}
        dice = str(self._dichos.get(clave) or "no sé").strip().lower()
        return "sí" if dice in ("sí", "si") else "no" if dice == "no" else "no sé"

    # --- lo que se observa y lo que se cambia ---
    def _proximos(self, n):
        """Los n siguientes días de lunes a sábado y cuántos días naturales hay que avanzar."""
        out, d = [], dia(self.estado["hasta"])
        while len(out) < n:
            d += timedelta(1)
            if d.weekday() < 6:
                out.append(d)
        return out, (d - dia(self.estado["hasta"])).days

    def _programa(self, tabla, fechas, natural):
        ini, fin = self.horas_pico
        self._exige(self.s.medir(tabla, {"dias": natural, "desde": ini, "hasta": fin, "fechas": [d.isoformat() for d in fechas]}))

    def _conteos(self, fechas):
        """Por día: promedio de las fotos del pico y suma de abandonos vistos. Un día sin fotos no aparece."""
        ini, fin = self.horas_pico
        out, van = {}, {d: [] for d in fechas}
        for f in self.s.datos("pico"):
            d = dia(f["fecha"])
            if d in van and ini * 60 <= minuto(f["hora"]) < fin * 60:
                van[d].append(f)
        media = lambda x: float(np.mean(x)) if x else None
        for d, v in van.items():
            if v:
                se_van = [f["se_van"] for f in v if f["se_van"] is not None]
                out[d] = {"formados": media([f["formados"] for f in v if f["formados"] is not None]),
                          "pendientes": media([f["pendientes"] for f in v if f["pendientes"] is not None]),
                          "se_van": sum(se_van) if se_van else None, "miran": None, "fotos": len(se_van)}
        fotos = [q["fotos"] for q in out.values() if q["fotos"]]
        if fotos:
            self.negocio["cobertura_salidas"] = float(np.mean(fotos)) * FOTO / ((fin - ini) * 60)
        return out

    def _tiempos(self, fechas):
        """Minutos por cobro (ticket) y por preparación (artículo). Los lotes de varios artículos se expresan en minutos por artículo."""
        x = [f for f in self.s.datos("cronometro") if dia(f["fecha"]) in set(fechas) and f["minutos"]]
        cobro = [f["minutos"] for f in x if f["actividad"] == "cobro"]
        lotes = [(f["minutos"], f["unidades"]) for f in x if f["actividad"] == "preparacion" and f["unidades"]]
        out = {}
        if len(cobro) >= 5:
            out["cobro"] = cobro
        if len(lotes) >= 5:
            por_articulo = sum(m for m, _ in lotes) / sum(u for _, u in lotes)
            medio = np.mean([m / u for m, u in lotes])
            out["preparacion"] = [m / u * por_articulo / medio for m, u in lotes]
        return out

    def observar(self, fuente, dias=3):
        """`contar` / `contar_3`: solo el pico. Lo demás: el pico y el cronómetro los mismos días, con la misma persona."""
        fechas, natural = self._proximos(dias)
        self._programa("pico", fechas, natural)
        solo_contar = fuente.startswith("contar")
        if not solo_contar:
            self._programa("cronometro", fechas, natural)
        self._exige(self.s.avanzar({"accion": "observar", "dias": natural, "prediccion": "Operación de siempre: se mide el pico sin cambiar nada."}))
        c = self._conteos(fechas)
        fila = [q for q in c.values() if q["formados"] is not None and q["pendientes"] is not None]
        return {"contar_fila": fila if len(fila) > 1 else None, "contar_salidas": [q for q in c.values() if q["se_van"] is not None] or None,
                "cronometrar": self._tiempos(fechas) or None if not solo_contar else None}

    def _nomina(self, accion, vino):
        """Lo que de verdad costó la hora del refuerzo, para lo que queda por decidir."""
        pagos = [p["mxn"] for p in self.estado["personal"].get("nomina_extra") or [] if dia(p["fecha"]) in vino]
        if not accion.startswith("contratar") or not pagos:
            return
        q, antes = self.publicadas[accion], self.negocio["opciones"][accion]["costo"]
        por_hora = float(np.mean(pagos)) / (int(q["fin"]) - int(q["inicio"]))
        for a, o in self.publicadas.items():
            if a.startswith("contratar"):
                self.negocio["opciones"][a]["costo"] = por_hora * (int(o["fin"]) - int(o["inicio"]))
        ahora = self.negocio["opciones"][accion]["costo"]
        if abs(ahora - antes) > 0.01 * antes:
            self._avisa(f"El refuerzo costó {ahora:,.0f} pesos por turno trabajado y se habían previsto {antes:,.0f}. Desde ahí se usa lo observado.")

    def _asistio(self, accion, fechas):
        """Días en que el refuerzo trabajó, según la nómina que publica el servidor. Lo demás no depende de asistencia extra."""
        if not accion.startswith("contratar"):
            return set(fechas)
        vino = {dia(p["fecha"]) for p in self.estado["personal"].get("nomina_extra") or [] if p["mxn"]} & set(fechas)
        if vino:
            return vino
        # una ausencia deja un hueco entre pagos; ni un solo pago en toda la prueba es un registro que falta
        falta = f"la asistencia y el pago del refuerzo en los {len(fechas)} días de {accion}: la nómina no trae ninguno. No se toma como inasistencia"
        self.negocio["sin_dato"] = [*self.negocio.get("sin_dato", []), falta]
        self._avisa(f"Falta {falta}. Se supone que trabajó los días programados y se conserva el costo previsto.")
        return set(fechas)

    def _resto_del_dia(self, fuera):
        """Sin días de comparación, un cambio de toda la demanda parecería efecto de lo aplicado. Se nota en las horas que no son pico.

        Devuelve por cuánto dividir los tickets del pico. No protege de algo que solo ocurra en el pico.
        """
        hoy, antes = sum(fuera.values()), sum(self.fuera_del_pico.get(d.weekday(), np.nan) for d in fuera)
        if not hoy or not antes > 0:
            self._avisa("No hay tickets fuera del pico para saber si cambió la demanda mientras se aplicaba el cambio.")
            return 1.0
        self._avisa(f"Mientras se aplicaba el cambio, los tickets fuera del pico variaron {hoy / antes - 1:+.1%}. Se descuenta el {PARTE_QUE_SE_DESCUENTA:.0%} de esa variación.")
        return 1 + PARTE_QUE_SE_DESCUENTA * (hoy / antes - 1)

    def probar(self, accion, personal, dias, alternar=True, contar=True):
        fechas, natural = self._proximos(dias)
        con = {d for i, d in enumerate(fechas) if (i + i // 6) % 2} if alternar else set(fechas)      # la segunda semana, los días contrarios
        cuenta = fechas if contar is True else fechas[:int(contar)]
        if cuenta:
            self._programa("pico", cuenta, natural)
        plan = {k: v for k, v in self.publicadas[accion].items() if k != "accion"}
        plan["fechas"] = [d.isoformat() for d in sorted(con)]
        try:
            self._exige(self.s.avanzar({"accion": self.publicadas[accion]["accion"], "dias": natural, "prediccion": self.prediccion, "plan": plan}))
        except Rechazada as e:
            self._avisa(f"El servidor no aceptó {accion}: {e}")
            return None
        vino, conteos = self._asistio(accion, con), self._conteos(cuenta) if cuenta else {}
        if len(vino) < len(con):
            self._avisa(f"El refuerzo faltó {len(con) - len(vino)} de {len(con)} días programados; esos días no se cuentan como días con el cambio.")
        pico, T = np.array(self.negocio["pico"]), {d: (set(), set(), set()) for d in fechas}      # caja en el pico, caja fuera del pico, app en el pico
        for f in self.s.datos("pos"):
            if f["ticket_id"] is None or not f["fecha"] or f["hora"] is None:
                continue
            d, j = dia(f["fecha"]), bloque(f["hora"])
            if d in T and 0 <= j < B and (f.get("pago") != APP or pico[j]):
                T[d][2 if f.get("pago") == APP else int(not pico[j])].add(f["ticket_id"])
        raros = [d for d in fechas if dia_especial(d)]
        if raros and sum(d in vino for d in fechas if d not in raros) >= MINIMO_PARA_COMPARAR:
            self._avisa(f"{len(raros)} de {len(fechas)} días de {accion} son de Semana Santa o descanso obligatorio. No se comparan con días normales: lo que baje ahí no es efecto del cambio.")
            fechas, T = [d for d in fechas if d not in raros], {d: v for d, v in T.items() if d not in raros}
        elif raros:
            self._avisa(f"{len(raros)} de {len(fechas)} días de {accion} son de Semana Santa o descanso obligatorio y no quedan suficientes días normales: la comparación puede confundirlos con el efecto del cambio.")
        factor = 1.0 if alternar else self._resto_del_dia({d: len(v[1]) for d, v in T.items()})
        self._nomina(accion, vino)
        if self.remotos_pico:
            self._avisa(f"Durante esos días hubo {np.mean([len(v[2]) for v in T.values()]):.1f} pedidos por app en el pico, frente a {self.remotos_pico:.1f} de antes. No se atribuyen al cambio.")
        out = []
        for d in fechas:
            if d in con - vino and not alternar:
                continue
            q = conteos.get(d, {})
            out.append({"con": d in vino, "dia_semana": d.weekday(), "tickets_pico": len(T[d][0]) / factor, "remotos_pico": len(T[d][2]), "formados": q.get("formados"),
                        "pendientes": q.get("pendientes"), "se_van": q.get("se_van")})
        return out if any(q["con"] for q in out) else None
