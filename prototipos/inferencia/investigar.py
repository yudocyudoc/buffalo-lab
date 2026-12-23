"""Investiga un caso de principio a fin sin ayuda: pregunta, pide fuentes, contrasta y decide cuándo cerrar.

Uso: python -m prototipos.inferencia.investigar carpeta_del_caso --inicio 2027-01-04 --salida informe.json

La carpeta trae `ventas.csv` (fecha, tickets, importe), `respuestas.json` con lo que contestó el encargado y una
subcarpeta `fuentes/` con un CSV por fuente (comandas.csv, desglose_cobros.csv...). El motor solo abre una fuente
cuando decide pedirla y solo ve la respuesta a una pregunta cuando la hace. Lo que no está se anota como no
disponible y la investigación sigue. No interviene ningún modelo de lenguaje.
"""
import argparse
import json
from datetime import date, timedelta
from itertools import combinations
from pathlib import Path

import numpy as np

from . import cuestionario as cu, diario as di, senal as sn
from .cuenta import (CLIMA, SIN_CLIMA, _limpia, cambio_de_comportamiento, contrastar_permanente, cuenta_rapida, observa,
                     punto_de_partida, semanas)
from .fluctuacion import HISTORIAS
from .fuentes import recomendar
from .inferencia import huella_biblioteca, inferir
from .turno import CATALOGO, ticket_medio

FAMILIA = {"cambio_entorno": "demanda", "comodin_visitas": "demanda", "comodin_perdida": "demanda", "recomendacion": "recomendación",
           "precio_con_retardo": "precio", "falla_registro": "registro", "espera_aleja": "espera", "encargado_ajusta": "espera",
           "abandono_en_fila": "espera", "fatiga": "espera", "desgaste_equipo": "espera", "comodin_espera": "espera"}
DICE = {"demanda": "entra o compra menos gente", "registro": "parte de las ventas no queda registrada en caja",
        "espera": "se atiende más lento o con más espera, y se pierden compras o clientes", "precio": "los clientes reaccionan al precio",
        "recomendación": "unos clientes atraen a otros"}
# la fuente que muestra directamente lo que afirma cada familia
FUENTE_DIRECTA = {"registro": "comandas", "demanda": "sensor_entrada", "espera": "sensor_entrada"}
# Las explicaciones que hacen que entre menos gente. Con las entradas no se separan entre sí: ver `distinguibles.py`
BAJAN_LAS_ENTRADAS = {
    "cambio_entorno": "llegan o entran menos personas, por algo externo o interno",
    "comodin_visitas": "llegan o entran menos personas, por algo externo o interno",
    "espera_aleja": "clientes que dejan de volver por la espera",
    "comodin_perdida": "clientes que dejan de volver por una razón desconocida",
    "precio_con_retardo": "clientes que reaccionan al precio"}
# Para qué sirve un dato que se pide
RESUELVE, REDUCE = "resuelve la duda actual", "reduce la duda actual, sin resolverla"
FUTURA, LINEA_BASE = "sirve para una investigación futura", "establece una línea base para reconocer el próximo cambio"
FUENTE_DEL_RECUERDO = {"gente_que_llega": "sensor_entrada", "gente_que_entra": "sensor_entrada", "espera": "sensor_entrada",
                       "registro_en_caja": "comandas", "ventas": "comandas", "pago_con_tarjeta": "desglose_cobros",
                       "pago_en_efectivo": "desglose_cobros"}
PARTE_QUE_SEPARA = 0.25  # juicio de partida
SUPUESTOS_EN_CLARO = {
    "la_variacion_declarada_basta": "¿Es normal que sus ventas suban y bajen tanto de una semana a otra?",
    "compras_por_otro_canal": "¿Hay compras que no pasan por la puerta, como pedidos a domicilio?",
    "entradas_que_no_son_clientes": "¿El sensor de la puerta cuenta también al personal o a proveedores?",
    "cada_visita_es_un_cliente": "¿Varias personas que entran juntas suelen pagar en un solo ticket?"}


def _familia(e):
    return frozenset(FAMILIA[p] for p in e)


def _abierto(c):
    """Es un cambio, o podría serlo y solo falta historia para decirlo: sus causas siguen en estudio."""
    return c["certeza"] != "sin evidencia suficiente" or "semanas_que_harian_falta" in c


class Caso:
    def __init__(self, nombre, inicio, ventas, presupuesto=6, catalogo=None, opciones=None):
        self.nombre, self.inicio = nombre, inicio
        self.series = dict(ventas)
        self.dias = len(ventas["tickets"]) // 7 * 7
        self.presupuesto, self.catalogo = presupuesto, catalogo or CATALOGO
        self.pedidas, self.no_disponibles, self.respuestas, self.supuestos = [], [], {}, {}
        self.precisadas, self.bitacora, self.preguntas_hechas = set(), [], 0
        self.opciones, self._r, self._c = opciones or {}, None, None
        self.dinero = None  # lo que dijo el dueño: {"margen": 0.6, "costo": 2000}; None si no se le ha preguntado

    def fecha(self, d):
        return (date.fromisoformat(self.inicio) + timedelta(days=int(d))).isoformat()

    # --- estado del conocimiento
    def fuera(self):
        fest = self.series.get("festivo")
        atip = di.dias_atipicos([self.series[k] for k in ("tickets", "comandas", "entradas") if k in self.series])
        return sorted(set(atip) | {t for t, v in enumerate(fest or []) if v})

    def cuenta(self):
        """Lo primero de cada turno: qué cambió, cuándo y cuánto, antes de simular nada."""
        clave = tuple(sorted(set(self.series) - {"sin_registrar"}))
        if self._c is None or self._c[0] != clave:
            self._c = clave, cuenta_rapida(self.series, self.fuera())
        return self._c[1]

    def inferencia(self, con_preguntas=False):
        """Calcular qué supuestos importan cuesta varias inferencias más: solo se hace si hace falta."""
        clave = tuple(sorted(set(self.series) - {"sin_registrar"})), tuple(sorted(self.supuestos.items()))
        if con_preguntas and self._r and self._r[0] == clave and not self._r[3]:
            self._r = None
        if self._r is None or self._r[0] != clave:
            fuera = self.fuera()
            obs = di.a_observables(self.series, fuera)
            q = self.cuenta().get("fila")
            f, h = (q["desde"], q["hasta"]) if q else (None, None)
            datos = {"dias": self.dias, "bloque": 7, "observables": di.por_semanas(obs), "diarios": obs, "entradas": {},
                     "supuestos_confirmados": [k for k, v in self.supuestos.items() if v == "sí"],
                     "atencion": di.atencion(self.series, f, hasta=h) if q else None}
            self._r = clave, inferir(datos, con_preguntas=con_preguntas, **self.opciones), datos, con_preguntas
        return self._r[1]

    def en_pie(self):
        r = self.inferencia()
        com = {"las visitas": "comodin_visitas", "la pérdida de clientes": "comodin_perdida", "la espera": "comodin_espera"}
        return [tuple(m["piezas"]) for m in r["minimas"]] + [
            tuple(a["consecuencia"]) + (com[a["causa_desconocida"]["actua_sobre"]],) for a in r["alternativas_con_causa_desconocida"]]

    def hipotesis(self):
        hip, notas, premisas = cu.procesar(self.respuestas, self.inicio)
        fuera = self.fuera()
        if "comandas" in self.series:
            self.series["sin_registrar"] = [None if a is None or b is None else max(a - b, 0.0) for a, b in
                                            zip(self.series["comandas"], self.series["tickets"])]
        return [(h, di.contrastar(h, self.series, fuera) if h["dias"] else self._permanente(h)) for h in hip], notas, premisas

    def _permanente(self, h):
        """Contra los datos, y contra la fecha que pide cada explicación que sigue en pie."""
        c = {"id": h["id"], **contrastar_permanente(h, self.cuenta()), "fuentes": [FUENTE_DEL_RECUERDO[h["sobre"]]]}
        par = {"gente_que_llega": ("ent_fecha", "ent_mitad"), "gente_que_entra": ("ent_fecha", "ent_mitad"),
               "registro_en_caja": ("reg_inicio", "reg_inicio")}.get(h["sobre"])
        if par:
            m = [q for q in self.inferencia()["minimas"] if par[0] in q["parametros"]]
            si = [q["piezas"] for q in m if q["parametros"][par[0]]["min"] - h["margen"] - 7 <= h["inicio"]
                  <= q["parametros"][par[1]]["max"] + h["margen"] + 7]
            c["explicaciones_con_esa_fecha"] = si
        return c

    def puede(self, fuente):
        return (fuente in self.catalogo and fuente not in self.pedidas and fuente not in self.no_disponibles
                and self.catalogo[fuente]["costo"] <= self.presupuesto)

    # --- decisión
    def paso(self):
        """Una sola acción: preguntar, pedir una fuente o cerrar."""
        self.cuenta()
        r, vivas = self.inferencia(), self.en_pie()
        senal = r["veredicto"] != "nucleo_basta"
        hip, notas, premisas = self.hipotesis()
        familias = {_familia(e) for e in vivas}
        # 1. lo gratis primero: un punto que nadie ha contestado y que los datos no descartan
        tramos = cu.tramos_abiertos(vivas, senal, self.series, self.respuestas)
        if tramos and "tramos" not in self.pedidas:
            return {"accion": "preguntar", "pregunta": cu.pregunta_de_tramos(
                tramos, self.fecha(0), self.fecha(self.dias - 1),
                "los datos admiten un cambio en cualquiera de estos puntos" if senal else
                "no se ve un cambio que dure, pero un problema corto no se nota en las ventas")}
        # 2. una hipótesis con fecha que nadie ha contrastado: la fuente más barata que muestre su efecto directo
        for h, c in hip:
            if c["estado"] == "sin contrastar":
                f = min((f for f in c["fuentes"] if self.puede(f)), key=lambda f: self.catalogo[f]["costo"], default=None)
                if f:
                    return self._pedir(f, f"contrastar lo que recuerda el encargado sobre «{cu.TRAMOS[h['tramo']]['pregunta']}» hacia el "
                                       f"{self.fecha(h['inicio'])} con un registro que no depende de su memoria")
        # 3. explicaciones que dicen cosas distintas: la fuente que mejor las separa por su costo
        if len(familias) > 1 or r["veredicto"] == "biblioteca_insuficiente":
            f = self._mejor_fuente(r, vivas)
            if f:
                return f
            # antes de decir que no se distinguen, medir el punto del recorrido que falta: el simulador no garantiza
            # que las separe, pero cerrar sin mirarlo sería afirmar algo que no se comprobó
            f = self._sin_medir() if senal else None
            if f:
                return self._pedir(f, "las explicaciones siguen abiertas y esto mide un punto del recorrido que nadie ha medido")
        # 3b. si ninguna fuente las separa, un supuesto del modelo que cambiaría la conclusión
        dudas = [q for q in self.inferencia(True)["preguntas"] if q["supuesto"] not in self.supuestos] if len(familias) > 1 else []
        if dudas:
            q = dudas[0]
            return {"accion": "preguntar", "pregunta": {
                "id": "supuesto:" + q["supuesto"], "tipo": "supuesto", "opciones": list(cu.OPCIONES),
                "pregunta": SUPUESTOS_EN_CLARO.get(q["supuesto"], q["pregunta"]),
                "motivo": "con la otra respuesta cambiaría la conclusión"}}
        comunes = frozenset.intersection(*familias) if familias else frozenset()
        # 3c. que todas las explicaciones digan lo mismo no es verlo: falta la fuente que lo muestra directamente
        for f in sorted(comunes):
            if self.puede(FUENTE_DIRECTA.get(f)):
                return self._pedir(FUENTE_DIRECTA[f], f"todas las explicaciones en pie dicen que {DICE[f]}, y nadie lo ha visto directamente")
        # 4. queda un cambio pequeño de demanda, del tamaño que puede causar el clima
        if senal and self.puede("contexto") and self._cambio_menor(r):
            return self._pedir("contexto", "queda un cambio pequeño en la demanda, del tamaño que puede causar la lluvia")
        # 5. consecuencia esperada de lo concluido
        if "registro" in comunes and self.puede("cortes_caja"):
            return self._pedir("cortes_caja", "si lo que no se registra se cobró en efectivo, debería sobrar dinero desde la misma "
                               "fecha; si no sobra, no se cobró o el dinero fue a otro lado")
        # 6. una última pregunta, ya con fecha, sobre lo que ninguna fuente puede separar
        if comunes == {"demanda"} and len(familias) == 1 and "origen" not in self.precisadas and not any(
                h["tramo"] in ("llegar", "entrar") for h, _ in hip):
            d = self._desde(r, "demanda") or (0, 0, 0)
            return {"accion": "preguntar", "pregunta": {
                "id": "precisar:origen", "tipo": "precisar", "tramos": ["llegar", "entrar"], "opciones": list(cu.OPCIONES),
                "pregunta": f"Hacia el {self.fecha(d[0])} empezó a entrar menos gente. ¿Cambió por esas fechas la gente que pasa por la "
                            "calle, o algo que haga que entren menos de los que pasan?",
                "motivo": "las fuentes con historial no separan estas dos posibilidades"}}
        # 7. una señal que quizá convenga investigar antes de poder afirmar nada: falta saber cuánto dinero hay en juego
        if self.dinero is None and (self.senal(self._cambios(self.cuenta(), vivas)) or {}).get("falta"):
            return {"accion": "preguntar", "pregunta": {
                "id": "dinero", "tipo": "dinero", "datos": {
                    "margen": "De cada peso que vende, ¿cuánto le queda después de pagar los insumos? (de 0 a 1)",
                    "costo": "¿Cuánto le costaría averiguar qué pasa, contando su tiempo? (pesos)"},
                "pregunta": "Para saber si conviene investigar ya: ¿cuánto le queda de lo que vende y cuánto cuesta averiguarlo?",
                "motivo": "las últimas semanas están por debajo de lo suyo y todavía no se puede decir si es un cambio"}}
        return {"accion": "cerrar", "informe": self.informe(r, vivas, hip, notas, premisas)}

    def senal(self, cambios):
        """¿Conviene investigar ya? Solo si la baja sigue y nadie ha podido afirmar todavía que sea un cambio."""
        s = "comandas" if "comandas" in self.series else "tickets"  # lo que no se registró también se vendió
        if any(c["serie"] in ("tickets", "comandas", "entradas", "conversion") and c["certeza"] == "firme" and c["cambio"] < 0
               and c["hasta"] is None for c in cambios):
            return None
        fuera = self.fuera()
        q = semanas(*_limpia(self.series, s, fuera, di.efecto_del_clima(self.series, fuera)))
        b = q and sn.baja_en_curso(q[0][q[2]])
        if not b or b["probabilidad"] <= sn.ANTES_DE_MIRAR:  # los datos no la hacen más probable que antes de mirarlos
            return None
        venta, dinero = None, self.dinero or {}
        if "importe" in self.series:
            antes = self.dias - 7 * b["semanas_bajando"]
            t, i, v = (di._num(self.series[k])[:antes] for k in ("tickets", "importe", s))
            venta = 7 * np.nanmean(v) * np.nansum(i) / max(np.nansum(t), 1)
        c = sn.conviene(b, venta, dinero.get("margen"), dinero.get("costo"))
        texto = (f"Las últimas {b['semanas_bajando']} semanas están cerca de {-b['baja']:.0%} por debajo de lo suyo. No está demostrado que "
                 "sea un cambio: puede ser una racha que pase sola. ")
        if "podria_perderse" in c:
            texto += (f"Si la baja sigue, esperar {sn.ESPERA} semanas costaría cerca de ${c['podria_perderse']:,}. "
                      f"Conviene investigar ya si averiguarlo cuesta menos de ${c['conviene_si_cuesta_menos_de']:,}")
            texto += "." if c["conviene"] is None else f": cuesta ${dinero['costo']:,}, así que " + ("sí conviene." if c["conviene"] else "no conviene todavía.")
        else:
            texto += "Para saber si conviene investigar ya falta saber: " + ", ".join(c["falta"]) + "."
        return {"que": "señal que quizá convenga investigar" if c["conviene"] is None else
                "señal que conviene investigar" if c["conviene"] else "señal que todavía no conviene investigar", "texto": texto, **c}

    def _pedir(self, f, motivo, para=REDUCE):
        if self.catalogo[f].get("periodo") == "futuro":
            para = LINEA_BASE
        return {"accion": "pedir", "fuente": f, "costo": self.catalogo[f]["costo"], "motivo": motivo, "para": para}

    def _mejor_fuente(self, r, vivas):
        from .inferencia import _nombre
        fam = {_nombre(e): _familia(e) for e in vivas}

        def nombre(e):
            return " y ".join(sorted(_familia(e))) or "ningún cambio"
        # varias formas de decir lo mismo no suman valor: se cuentan familias. Basta con que una parte de sus
        # combinaciones se separe para que valga la pena mirar: la fuente también quita formas dentro de la familia
        rep = {_familia(e): e for e in reversed(vivas)}
        ops = []
        for o in r["opciones"]:
            hechos, separa = {frozenset(p) for p in o["separa"]}, []
            for A, B in combinations(rep, 2):
                todos = [frozenset((x, y)) for x in fam for y in fam if fam[x] == A and fam[y] == B]
                if sum(p in hechos for p in todos) >= PARTE_QUE_SEPARA * len(todos):
                    separa.append([nombre(rep[A]), nombre(rep[B])])
            ops.append({**o, "separa": separa})
        # el sensor también cuenta la fila, que dice si se atiende más lento
        catalogo = {f: {**c, "mide": [*c["mide"], "espera"]} if f == "sensor_entrada" else c
                    for f, c in self.catalogo.items() if self.puede(f)}
        orden = recomendar(catalogo, ops, [], list(rep.values()), nombre,
                           set(medidos(self.series)))
        util = [o for o in orden["orden"] if o["costo"] > 0 and any("separa" in m or "ninguna explicación" in m for m in o["motivos"])]
        if not util:
            return None
        return self._pedir(util[0]["fuente"], util[0]["motivos"][0], RESUELVE if util[0]["separa_todo"] else REDUCE)

    def _sin_medir(self):
        falta = {"visitas", "compras"} - set(medidos(self.series))
        return min((f for f, c in self.catalogo.items() if self.puede(f) and c["periodo"] == "pasado" and falta & set(c.get("mide", ()))),
                   key=lambda f: self.catalogo[f]["costo"], default=None)

    def _cambio_menor(self, r):
        ef = [abs(m["parametros"]["ent_efecto"]["mejor"]) for m in r["minimas"] if "cambio_entorno" in m["piezas"]]
        ef += [abs(q["cambio"]) for k, q in self.cuenta().items() if k in ("entradas", "comandas") and q["hay"]]
        return bool(ef) and min(ef) < CLIMA

    def _desde(self, r, familia):
        par = {"demanda": "ent_fecha", "registro": "reg_inicio"}.get(familia)
        q = [m["parametros"][par] for m in r["minimas"] if par in m["parametros"]]
        if not q and familia == "demanda":
            q = [{"mejor": a["causa_desconocida"]["dias"][0], "min": a["causa_desconocida"]["dias"][0],
                  "max": a["causa_desconocida"]["dias"][0]} for a in r["alternativas_con_causa_desconocida"]]
        mitad = [m["parametros"]["ent_mitad"]["max"] for m in r["minimas"] if "ent_mitad" in m["parametros"]] if familia == "demanda" else []
        return (q[0]["mejor"], min(v["min"] for v in q), max([v["max"] for v in q] + mitad)) if q else None

    # --- cierre
    def informe(self, r, vivas, hip, notas, premisas):
        familias = {_familia(e) for e in vivas}
        comunes = frozenset.intersection(*familias) if familias else frozenset()
        concl, no_sabe, condicion, raros, recuerdos = [], [], [], [], []
        cuenta = self.cuenta()
        cambios = self._cambios(cuenta, vivas)
        baja = any(c["serie"] == "entradas" and c["cambio"] < 0 and _abierto(c) for c in cambios)
        for f in sorted(comunes):
            visto, falta = observa(f, cuenta, "lluvia" in self.series)
            # una sospecha dice que puede faltar un mecanismo; no toca lo que se midió compra por compra
            if visto and r["sospecha"] and f != "registro":
                visto, falta = False, "un cambio de causa desconocida explica los datos con menos: puede faltar un mecanismo"
            if f == "demanda" and visto:
                visto, falta = False, "las fuentes con historial no separan las causas de que entre menos gente"
            c = {"que": DICE[f], "familia": f, "certeza": "firme" if visto else "posible", **({} if visto else {"por_que_no_es_firme": falta})}
            d = self._desde(r, f)
            if d:
                c["desde"] = {"mejor": self.fecha(d[0]), "entre": [self.fecha(d[1]), self.fecha(d[2])]}
            par = {"demanda": "ent_efecto", "registro": "reg_perdida"}.get(f)
            q = [m["parametros"][par] for m in r["minimas"] if par in m["parametros"]]
            if q:
                c["tamano"] = {k: round(v, 3) for k, v in (("mejor", q[0]["mejor"]), ("min", min(v["min"] for v in q)),
                                                           ("max", max(v["max"] for v in q)))}
            if f == "demanda":
                if "entradas" in self.series:
                    c["donde_empieza"] = "en las entradas al establecimiento"
                    at = self._r[2]["atencion"]
                    if at and cuenta.get("fila", {}).get("descarta_que_creciera"):
                        c["sobre_la_espera"] = ("a igual afluencia la fila no creció. Eso no descarta la espera: con menos gente en el día la "
                                                "fila también baja, y puede esconder que se atiende más lento")
                no_sabe.append("si pasa menos gente, si entran menos de los que pasan (por algo externo o interno) u otra razón: todas "
                               "las fuentes con historial quedan después del punto donde esas causas se juntan")
            if f == "registro" and d:
                c.update(self._dinero(round(d[0])))
                if "diferencia_caja" not in self.series:
                    no_sabe.append("si lo que no se registró se cobró")
                no_sabe.append("si falla el sistema o si alguien no registra")
            concl.append(c)
        for h, c in hip:
            if not h["dias"]:
                q = {k: c[k] for k in ("estado", "motivo", "explicaciones_con_esa_fecha") if k in c}
                recuerdos.append({"sobre": cu.TRAMOS[h["tramo"]]["pregunta"], "desde": self.fecha(h["inicio"]), **q,
                                  **({"los_datos_dicen": self.fecha(c["desde"])} if "desde" in c else {})})
            elif c["estado"] == "respaldada":
                e = c["efecto_en_ventas"]
                concl.append({"que": f"problema temporal en {cu.TRAMOS[h['tramo']]['pregunta']}", "familia": "incidente", "certeza": "firme", "sobre": h["sobre"],
                              "desde": self.fecha(c["desde"]), "hasta": self.fecha(c["hasta"]), "evidencia": c["motivo"],
                              "ventas": e and {**e, "dias_medidos": [self.fecha(t) for t in e["dias_medidos"]],
                                               "sin_medir": [self.fecha(t) for t in e["sin_medir"]]}})
                no_sabe.append(f"la causa del problema del {self.fecha(c['desde'])}: solo se conoce su efecto")
            else:
                no_sabe.append(f"lo que recuerda el encargado del {self.fecha(h['inicio'])}: {c['estado']} ({c['motivo']})")
        vistos = {(h["sobre"], t) for h, c in hip if h["dias"] and c["estado"] == "respaldada" for t in range(c["desde"], c["hasta"] + 1)}
        for i in di.incidentes(self.series, self.fuera()):
            if not any(t in range(i["desde"], i["hasta"] + 1) for _, t in vistos):
                raros.append({"que": f"{i['serie']} se sale de lo normal unos días y vuelve ({i['cambio']:+.0%}); nadie lo explicó",
                              "desde": self.fecha(i["desde"]), "hasta": self.fecha(i["hasta"])})
        distintas = sorted({" y ".join(sorted(f - comunes)) for f in familias if f - comunes})
        if len(familias) > 1:
            no_sabe.append("qué explica el resto; siguen en pie: " + "; ".join(distintas) + (". También puede no haber nada más"
                           if comunes in familias else "") + ". Ninguna fuente que quede disponible y quepa en el presupuesto las separa")
        # solo condicionan la conclusión las dudas que la cambiarían y nadie resolvió
        if len(familias) > 1:
            condicion += [SUPUESTOS_EN_CLARO.get(q["supuesto"], q["pregunta"]) for q in self.inferencia(True)["preguntas"]
                          if self.supuestos.get(q["supuesto"]) in cu.SIN_INFORMACION]
        condicion += [f"revisar el supuesto que cuestionó el encargado en «{p['tramo']}»: {p['texto']}" for p in premisas]
        clima = di.efecto_del_clima(self.series, self.fuera())
        lectura = self._desacuerdo(cuenta, r["veredicto"], comunes)
        firmes = [c for c in concl if c["certeza"] == "firme"]
        if r["veredicto"] == "biblioteca_insuficiente":
            estado = "no concluye la causa: ninguna explicación de la biblioteca reproduce los datos"
        elif firmes:
            estado = "concluye" if len(familias) <= 1 and len(firmes) == len(concl) else "concluye en parte"
        elif any(c["certeza"] == "firme" for c in cambios):
            estado = "hay un cambio, sin causa conocida"
        elif any("semanas_que_harian_falta" in c for c in cambios):
            estado = "hay una variación, y falta historia para saber si se sale de su fluctuación habitual"
        elif concl:
            estado = "solo una explicación posible"
        elif cambios:
            estado = "hay una variación, sin evidencia suficiente de un cambio"
        elif r["veredicto"] == "nucleo_basta":
            estado = "sin señal"
        else:
            estado = "cierra sin distinguir"
        senal = self.senal(cambios)
        if firmes:
            nivel = "causa respaldada", "evaluar qué hacer"
        elif any(c["certeza"] == "firme" for c in cambios):
            nivel = "cambio respaldado", ("investigar la causa; si todas las explicaciones en pie llevan a la misma decisión, ya se puede "
                                          "evaluar qué hacer")
        elif senal:
            nivel = "señal", "decidir si conviene investigarla ya, por lo que podría perderse mientras se espera"
        else:
            nivel = "sin señal que atender", "seguir registrando"
        medio = ticket_medio(self.series["tickets"], self.series["importe"]) if "importe" in self.series else None
        return {"caso": self.nombre, "estado": estado, "hasta_donde_llega": {"nivel": nivel[0], "sigue": nivel[1]}, "conviene_investigar": senal,
                "cuenta_rapida": self._cuenta_con_fechas(cuenta), "cuenta_y_motor_no_coinciden": lectura,
                "observado": self._observado(cuenta), "cambios_de_comportamiento": cambios, "conclusiones": concl,
                "causas_posibles_de_que_entre_menos_gente": self._causas(vivas) if baja else [],
                "lo_que_mas_se_acerca": self._cercanas(r),
                "que_medir": self._por_medir(cambios, vivas, *({c["familia"] for c in concl if c["certeza"] == q} for q in ("firme", "posible"))),
                "lo_que_recuerda_el_encargado": recuerdos, "no_se_puede_saber": no_sabe,
                "condicionada_a": condicion, "anotado_sin_interpretar": notas, "dias_raros_sin_explicar": raros, "explicaciones_en_pie": [list(e) for e in vivas],
                "veredicto_del_motor": r["veredicto"], "sospecha": bool(r["sospecha"]), "ticket_medio": medio,
                "descartadas_por_la_fila": len(r["descartadas_por_la_fila"]), "atencion": self._r[2]["atencion"],
                "lluvia": clima and {"por_10_mm": round(clima["por_10_mm"], 3), "z": round(clima["z"], 1)}}

    def _cercanas(self, r):
        """Si nada reproduce los datos, en qué coinciden los intentos que menos fallan. Orienta la búsqueda; no es una causa."""
        if not r["si_no_alcanza"]:
            return None
        fam = frozenset.intersection(*(_familia(q["piezas"]) for q in r["si_no_alcanza"]["mejores_intentos"]))
        return {"familias": sorted(fam), "que": [DICE[f] for f in sorted(fam)],
                "aviso": "ninguna explicación reproduce los datos; en esto coinciden las que menos fallan"} if fam else None

    def _causas(self, vivas):
        causas = list(dict.fromkeys(BAJAN_LAS_ENTRADAS[p] for e in vivas for p in e if p in BAJAN_LAS_ENTRADAS))
        return causas + ([] if "precio" in self.series else ["clientes que reaccionan al precio (sin evaluar: no se conocen los precios)"])

    def _observado(self, cuenta):
        """Primer nivel: lo que dicen los registros, en el periodo donde más se aparta. No dice si es un cambio ni por qué."""
        descuento = "sin contar el efecto del día de la semana" + (" ni el de la lluvia" if "lluvia" in self.series else "")
        out = []
        for s, q in cuenta.items():
            if q["hay"]:
                cuando = f"Desde el {self.fecha(q['desde'])}" if q["hasta"] is None else \
                    f"Del {self.fecha(q['desde'])} al {self.fecha(q['hasta'])}"
                out.append(f"{cuando}, {q['que']}: {q['cambio']:+.0%} frente al resto del periodo"
                           + (f", {descuento}" if s in ("tickets", "comandas", "entradas") else ""))
        return out

    def _cambios(self, cuenta, vivas=None):
        """Segundo nivel: ¿lo observado es otro comportamiento o una racha habitual? Sin `vivas` no se consultó al motor."""
        out = []
        for s, q in cuenta.items():
            if not q["hay"]:
                continue
            si, falta, f = cambio_de_comportamiento(s, q, "lluvia" in self.series)
            historia = {"semanas_de_historia": f["semanas"], "semanas_que_harian_falta": f["semanas_necesarias"]} if f else {}
            veredicto = "firme" if si else "sin evidencia suficiente"
            if si and s == "entradas" and q["cambio"] < 0 and vivas is not None and not (
                    vivas and all(set(e) & set(BAJAN_LAS_ENTRADAS) for e in vivas)):
                veredicto, falta = "posible", "hay explicaciones en pie que no lo necesitan"
            out.append({"serie": s, "que": q["que"], "cambio": q["cambio"], "entre": q["entre"], "certeza": veredicto,
                        **({"por_que_no_es_firme": falta} if falta else {}), **historia,
                        "desde": self.fecha(q["desde"]), "hasta": None if q["hasta"] is None else self.fecha(q["hasta"])})
        return out

    def _por_medir(self, cambios, vivas=(), firmes=frozenset(), posibles=frozenset(), causas=True):
        """Qué registrar y para qué serviría. Medir hoy no reconstruye el pasado: solo un historial previo habla de él."""
        out = []

        def falta(dato, historial, hoy, motivo):
            out.append({"dato": dato, "si_ya_existe_el_historial": historial, "si_se_empieza_hoy": hoy, "motivo": motivo})
        entradas = causas and next((c for c in cambios if c["serie"] == "entradas" and c["cambio"] < 0), None)
        if any(c.get("por_que_no_es_firme") == SIN_CLIMA for c in cambios):
            falta("la lluvia de cada día", RESUELVE, FUTURA, "dice si la variación es la que causa el clima; suele haber registros públicos")
        for c in cambios:
            if "semanas_que_harian_falta" in c:
                hi = c["semanas_que_harian_falta"][1]
                falta(f"{c['que']} de las {(hi or HISTORIAS[-1]) - c['semanas_de_historia']} semanas anteriores", REDUCE, LINEA_BASE,
                      "solo para saber si cambió respecto a su fluctuación habitual; lo demás se investiga sin eso. Suele bastar para distinguir este cambio de una racha, "
                      "salvo que el negocio vaya por rachas largas")
        if entradas and _abierto(entradas):
            falta("la gente que pasa por la calle", REDUCE, LINEA_BASE,
                  "separa que pasen menos de que entren menos de los que pasan, pero solo si se contó antes y después de la baja")
            if any(set(e) & {"espera_aleja", "comodin_perdida"} for e in vivas):
                falta("los clientes que regresan", REDUCE, LINEA_BASE,
                      "separa a los que dejan de volver de los que nunca llegan, pero solo si ya se llevaba la cuenta antes de la baja")
            if "precio" not in self.series:
                falta("las fechas y montos de los cambios de precio", REDUCE, FUTURA,
                      "si no hubo ninguno se descarta esa causa; si hubo uno por esas fechas no basta para separarla. Un precio que "
                      "sube y vuelve, registrado antes, durante y después, sí ayudaría")
        if "registro" in firmes | posibles:
            if "diferencia_caja" not in self.series:
                falta("los cortes de caja", REDUCE, LINEA_BASE, "si sobra efectivo desde esa fecha, lo que no se registró se cobró")
            falta("quién cobra y en qué caja, venta por venta", REDUCE, FUTURA, "separa una falla del sistema de alguien que no registra")
        if "espera" in posibles or any(FAMILIA[p] == "espera" for e in vivas for p in e):
            falta("el tiempo entre pedir y recibir", REDUCE, LINEA_BASE,
                  "dice si se atiende más lento con la misma gente, pero solo comparado con el de antes")
        return out

    def _desacuerdo(self, c, veredicto, comunes):
        """La cuenta y el motor se leen juntos: donde no dicen lo mismo, se avisa y no se elige."""
        punto = punto_de_partida(c)
        if veredicto != "nucleo_basta" and not any(q["hay"] for q in c.values()):
            tope = max((q["se_habria_visto"] for q in c.values() if "se_habria_visto" in q), default=0)
            return f"la cuenta no ve ningún cambio, y habría visto uno de {tope:.0%}: lo que el motor intenta explicar es menor o no existe"
        if veredicto == "nucleo_basta" and punto:
            return f"la cuenta ve un cambio que empieza en «{punto}», y el motor no necesita ninguno para reproducir los datos"
        esperado = {"registrar": "registro", "entre entrar y comprar": "espera"}.get(punto)
        if esperado and esperado not in comunes:
            return f"la cuenta ve que el cambio empieza en «{punto}», y el motor no llega a esa explicación"
        return None

    def _cuenta_con_fechas(self, c):
        """Lo que se ve sin simular, para leerlo junto a lo que dice el motor."""
        cambios, quietas = [], []
        for q in c.values():
            if q["hay"]:
                cambios.append({"que": q["que"], "cambio": q["cambio"], "entre": q["entre"], "desde": self.fecha(q["desde"]),
                                "hasta": None if q["hasta"] is None else self.fecha(q["hasta"])})
            else:
                quietas.append({"que": q["que"], **({"se_habria_visto": q["se_habria_visto"]} if "se_habria_visto" in q else {"entre": q["entre"]})})
        return {"cambios": cambios, "sin_cambio_claro": quietas, "donde_empieza": punto_de_partida(c),
                "descontada_la_lluvia": "lluvia" in self.series}

    def _dinero(self, d):
        t, c = self.series["tickets"], self.series.get("comandas")
        if c is None:
            return {}
        faltan = sum(a - b for a, b in zip(c[d:], t[d:]) if a is not None and b is not None)
        out = {"folios_sin_registrar": round(faltan)}
        if "importe" in self.series and sum(t[d:]):
            out["importe_estimado"] = round(faltan * sum(self.series["importe"][d:]) / sum(t[d:]))
        if "diferencia_caja" in self.series:
            q = di.cambio_en(self.series["diferencia_caja"], d)
            sobra = q and q["z"] > 4 and q["despues"] > 0
            out["efectivo"] = {"sobra_desde_esa_fecha": bool(sobra), "total": round(q["total_despues"]), "por_dia": round(q["despues"]),
                               "dias_con_sobrante": f"{q['dias_por_encima']} de {q['dias']}"}
            out["se_cobro"] = "sí, al menos la parte en efectivo" if sobra else "no hay rastro de ese dinero en la caja"
        return out

    # --- respuestas del mundo
    def recibir_respuesta(self, pregunta, respuesta):
        self.preguntas_hechas += 1
        self.bitacora.append({"accion": "preguntar", **pregunta, "respuesta": respuesta})
        if pregunta["tipo"] == "tramos":
            self.pedidas.append("tramos")
            self.respuestas.update({t: respuesta.get(t, {"respuesta": "no lo sé"}) for t in pregunta["puntos"]})
        elif pregunta["tipo"] == "dinero":
            self.dinero = {k: v for k, v in (respuesta or {}).items() if k in pregunta["datos"] and v is not None}
        elif pregunta["tipo"] == "supuesto":
            self.supuestos[pregunta["id"].split(":")[1]] = respuesta or "no lo sé"
        else:
            self.precisadas.add(pregunta["id"].split(":")[1])
            self.respuestas.update({t: v for t, v in (respuesta or {}).items() if v["respuesta"] not in cu.SIN_INFORMACION})

    def recibir_fuente(self, pedido, series):
        self.bitacora.append({**pedido, "llego": series is not None})
        if series is None:
            self.no_disponibles.append(pedido["fuente"])
            return
        self.pedidas.append(pedido["fuente"])
        self.presupuesto -= pedido["costo"]
        self.series.update(series)


# Qué fuente hace falta para describir cada serie; los tickets siempre están
FUENTE_DE_SERIE = {"comandas": "comandas", "registrado": "comandas", "entradas": "sensor_entrada", "conversion": "sensor_entrada",
                   "tarjeta": "desglose_cobros", "efectivo": "desglose_cobros"}


def describir(caso, entregar, sobre="tickets"):
    """Una pregunta de cuánto y cuándo la cierra la cuenta. Por qué ocurrió queda abierto, y eso lo investiga el motor."""
    if sobre != "tickets" and sobre not in FUENTE_DE_SERIE:
        raise ValueError(f"No sé describir «{sobre}»; puedo: tickets, {', '.join(FUENTE_DE_SERIE)}")
    ini, f = caso.presupuesto, FUENTE_DE_SERIE.get(sobre)
    if f and caso.puede(f):
        caso.recibir_fuente(caso._pedir(f, "sin ella no se puede describir lo que se pregunta", RESUELVE), entregar(f))
    todas = caso.cuenta()
    c = {k: q for k, q in todas.items() if k == sobre}
    cambios = caso._cambios(c)
    out = {"caso": caso.nombre, "pregunta": "describir", "sobre": sobre, "observado": caso._observado(c), "cambios_de_comportamiento": cambios,
           "estado": "descrito" if c else "no se puede describir: falta la fuente", "cuenta_rapida": caso._cuenta_con_fechas(c),
           "que_medir": caso._por_medir(cambios, causas=False),
           "queda_abierto": "por qué ocurrió" if any(q["hay"] for q in c.values()) else None}
    if sobre == "registrado" and c and c[sobre]["hay"] and c[sobre]["cambio"] < 0:
        out["lo_que_falta_en_caja"] = caso._dinero(c[sobre]["desde"])
    return {**out, "puntos_gastados": ini - caso.presupuesto, "bitacora": caso.bitacora}


def medidos(series):
    return [o for o, s in (("visitas", "entradas"), ("compras", "comandas"), ("ventas_registradas", "tickets")) if s in series]


def investigar(caso, responder, entregar, tope=15):
    """responder(pregunta) y entregar(fuente) son la única conexión con el negocio."""
    ini = caso.presupuesto
    for _ in range(tope):
        p = caso.paso()
        if p["accion"] == "cerrar":
            inf = p["informe"]
            inf.update(puntos_gastados=ini - caso.presupuesto, preguntas=caso.preguntas_hechas, bitacora=caso.bitacora,
                       fuentes=[f for f in caso.pedidas if f in caso.catalogo], pedidas_sin_respuesta=caso.no_disponibles,
                       huella_biblioteca=huella_biblioteca())
            return inf
        if p["accion"] == "preguntar":
            caso.recibir_respuesta(p["pregunta"], responder(p["pregunta"]))
        else:
            caso.recibir_fuente(p, entregar(p["fuente"]))
    raise RuntimeError("la investigación no cerró")


def desde_carpeta(carpeta, inicio):
    carpeta = Path(carpeta)
    from csv import DictReader
    with open(carpeta / "ventas.csv", encoding="utf-8-sig", newline="") as f:
        dias = len(list(DictReader(f)))
    _, ventas = di.leer(carpeta / "ventas.csv", dias, inicio)
    ruta = carpeta / "respuestas.json"
    dichas = json.loads(ruta.read_text(encoding="utf-8")) if ruta.exists() else {}

    def responder(p):
        if p["tipo"] == "tramos":
            return dichas.get("tramos", {})
        if p["tipo"] == "dinero":
            return dichas.get("dinero")
        return dichas.get(p["tipo"], {}).get(p["id"].split(":")[1])

    def entregar(f):
        q = carpeta / "fuentes" / f"{f}.csv"
        return di.leer(q, dias, inicio)[1] if q.exists() else None
    return Caso(carpeta.name, inicio, ventas), responder, entregar


def main():
    a = argparse.ArgumentParser(prog="prototipos.inferencia.investigar")
    a.add_argument("carpeta")
    a.add_argument("--inicio", required=True)
    a.add_argument("--salida")
    a.add_argument("--pregunta", choices=("explicar", "describir"), default="explicar",
                   help="describir: cuánto y cuándo, lo cierra la cuenta; explicar: por qué, entra el motor aunque la cuenta ya vea un hecho")
    a.add_argument("--sobre", default="tickets", help="con describir: tickets, " + ", ".join(FUENTE_DE_SERIE))
    o = a.parse_args()
    caso, responder, entregar = desde_carpeta(o.carpeta, o.inicio)
    r = describir(caso, entregar, o.sobre) if o.pregunta == "describir" else investigar(caso, responder, entregar)
    texto = json.dumps(r, ensure_ascii=False, indent=1)
    if o.salida:
        Path(o.salida).write_text(texto, encoding="utf-8")
    print(texto)


if __name__ == "__main__":
    main()
