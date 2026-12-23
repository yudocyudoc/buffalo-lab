"""Quién dirige la investigación. Da una orden por turno (medir, aplicar, esperar y leer, o cerrar) y se detiene sola.

    acta = dirigir(encargo, pedir)          # pedir({"medir": "agua"}) entrega esa medición, y nada más

El encargo dice al empezar qué se pregunta («actuar», «explicar» o las dos, por prioridad), con qué presupuesto y qué riesgos
se admiten. El núcleo ya sabe qué medición separaría las explicaciones y qué acción cumple en todas; aquí solo se decide
cuándo usarlo. Las reglas son las mismas para cualquier recipiente:

1. Tras intervenir se leen dos marcas: una dice si pasó lo esperado; la segunda, si el cambio es constante.
2. Se atiende la primera pregunta que tenga una orden útil y admitida. Si ninguna la tiene, se cierra.
3. «Actuar» pide lo más barato que lleve a una acción segura: la que cumple en todas las explicaciones que siguen en pie. No
   pregunta la causa si la acción sirve con cualquiera, y al cerrar dice con cuántas fallas más dejaría de estar asegurada.
4. «Explicar» mide lo que separa explicaciones; interviene una vez, porque sin intervenir no se ve cómo responde; y experimenta
   solo cuando ninguna medición las separa.
5. Antes de intervenir se mide lo que después ya no se podría recuperar, si hay que explicar.
6. Antes de intervenir se calcula qué se puede perder. Si es la solución que hoy existe, se advierte; y si actuar tenía
   prioridad, no se hace. Presupuesto, minutos y nivel mínimo no se rebasan nunca.
"""
from copy import copy

from .cierre import cierre
from .correr import abrir, legible, numero
from .nucleo import CONSTANTES
from .relato import contar

LECTURAS = 2                                            # cuántas marcas se leen tras intervenir (regla 1)
SORPRESA = 1                                            # de cuánto por minuto se imagina una falla para ver si después se podría explicar
ECONOMICO, RIESGO = "límite económico", "riesgo no admitido"


def dirigir(encargo, pedir):
    d = Direccion(encargo)
    while "cerrar" not in (turno := d.turno())["orden"]:
        d.anotar(turno, pedir(turno["orden"]))
    d.anotar(turno, None)
    return legible(d.acta())


class Direccion:
    def __init__(self, encargo):
        self.i, self.objetivo = abrir(encargo)
        self.preguntas, self.limites = encargo["preguntas"], {k: numero(v) for k, v in encargo["limites"].items()}
        self.turnos, self.gasto, self.inicio = [], 0, self.i.ahora
        tiempos = [t for _, t, _ in self.i.lecturas]
        self.paso = tiempos[1] - tiempos[0] if len(tiempos) > 1 else 1

    # ---------- qué orden toca ----------
    def turno(self):
        if sum(k == len(self.i.tramos) - 1 for k, _, _ in self.i.lecturas) < LECTURAS:
            return self._esperar()
        self.sin_hacer = {p: [] for p in self.preguntas}
        for p in () if self.i.sin_pieza() else self.preguntas:
            for orden in {"actuar": self._para_actuar, "explicar": self._para_explicar}[p]():
                if "aplicar" in orden and (antes := self._se_perderia(orden["aplicar"])) and not self._impide({"medir": antes}, p, None):
                    return self._medir(antes, "explicar", orden["aplicar"])
                efectos = self._consecuencias(orden["aplicar"]) if "aplicar" in orden else None
                if por := self._impide(orden, p, efectos):
                    self.sin_hacer[p].append({"orden": orden, "costo": self._costo(orden), **por, **({"consecuencias": efectos} if efectos else {})})
                    continue
                return self._medir(orden["medir"], p) if "medir" in orden else self._aplicar(orden["aplicar"], p, efectos)
        return self._cerrar()

    def _para_actuar(self):
        d = self.i.decidir(self.objetivo)
        for plan in d.medir[:1]:
            yield {"medir": min(plan, key=self.i.sistema.costos.get)}
        for accion in d.acciones[:1]:
            if self.i.sistema.acciones[accion].toca:
                yield {"aplicar": accion}

    def _para_explicar(self):
        if que := self.i.siguiente(self.i.sistema.flujos, causa=True):
            yield {"medir": que}
        if len(self.i.tramos) == 1:
            yield from self._para_actuar()
        for accion in sorted(self.i.que_probar(), key=lambda a: self.i.sistema.acciones[a].costo):
            yield {"aplicar": accion}

    def _costo(self, orden):
        (que, cual), = orden.items()
        dinero = {"medir": self.i.sistema.costos, "aplicar": {n: a.costo for n, a in self.i.sistema.acciones.items()}}.get(que, {}).get(cual, 0)
        return {"dinero": dinero, "minutos": {"aplicar": LECTURAS * self.paso, "esperar": cual}.get(que, 0)}

    def _impide(self, orden, pregunta, efectos):
        """Por qué no se admite una orden, o None."""
        costo, quedan = self._costo(orden), self.limites["presupuesto"] - self.gasto
        if costo["dinero"] > quedan:
            return {"razon": ECONOMICO, "por": f"cuesta ${costo['dinero']} y quedan ${quedan}"}
        if costo["minutos"] > (quedan := self.limites["minutos"] - (self.i.ahora - self.inicio)):
            return {"razon": ECONOMICO, "por": f"pide {costo['minutos']} minutos y quedan {quedan}"}
        if efectos and (efectos["nivel"][0] is None or efectos["nivel"][0] < self.limites["nivel_minimo"]):
            return {"razon": RIESGO, "por": f"el nivel podría quedar en {_rango(efectos['nivel'][:1] * 2)}, y no se admite menos de {self.limites['nivel_minimo']}"}
        if efectos and efectos["se_pierde"] and "actuar" in self.preguntas[:self.preguntas.index(pregunta)]:
            return {"razon": RIESGO, "por": f"actuar tiene prioridad. {efectos['se_pierde']}"}
        return None

    # ---------- qué pasaría después de intervenir ----------
    def _tiempos(self):
        return [self.i.ahora + n * self.paso for n in range(1, LECTURAS + 1)]

    def _marcas(self, accion):
        """{lo que marcaría el medidor: las explicaciones que lo esperan}."""
        yo, salidas = self.i._suponiendo(accion), {}
        for e in self.i.explicaciones():
            salidas.setdefault(tuple(yo._rango_en(yo._cantidad("lectura", t), e) for t in self._tiempos()), []).append(e)
        return salidas

    def _despues(self, accion, marcas):
        """La investigación si se aplicara la acción y el medidor marcara eso."""
        otra = copy(self.i)
        otra.lecturas, otra.medidas, otra.conclusiones = [*self.i.lecturas], [*self.i.medidas], {}
        otra.aplicar(accion)
        for t, v in zip(self._tiempos(), marcas):
            otra.leer(t, v)
        return otra

    def _se_perderia(self, accion):
        """Lo que conviene medir antes de intervenir, porque después ninguna medición bastaría para saber qué cambió."""
        if "explicar" not in self.preguntas or not (que := self.i.siguiente(self.i.sistema.flujos, causa=True)):
            return None
        salidas = [[a for a, _ in m] for m in self._marcas(accion) if all(a == b and a is not None for a, b in m)]
        if len(self.i.explicaciones()) == 1:            # todavía no hay nada que explicar: se imagina que algo falla
            salidas = [[v + signo * SORPRESA * n * self.paso for n, v in enumerate(m, 1)] for m in salidas for signo in (-1, 1)]
        return que if any(self._despues(accion, m).que_medir(causa=True) is None for m in salidas) else None

    def _solucion(self, i):
        """(acción segura más barata, costo), «por medir» si depende de una medición, o None si ninguna acción sola cumple."""
        d = i.decidir(self.objetivo)
        return (d.acciones[0], d.costo) if d.acciones else "por medir" if d.medir else None

    def _consecuencias(self, accion):
        yo, hoy = self.i._suponiendo(accion), self._solucion(self.i)
        tiempos, acumulacion = self._tiempos(), self.i.sistema.acumulacion
        niveles = [self.i.vale(acumulacion), *(self.i.vale(acumulacion, t, accion) for t in tiempos)]
        despues = [{"si": f"marca {_rango(m[-1])} en el minuto {tiempos[-1]}",
                    "solucion": self._solucion(self._despues(accion, [a for a, _ in m])) if all(a == b and a is not None for a, b in m) else "no se sabe"}
                   for m in self._marcas(accion)]
        cumplido = isinstance(hoy, tuple) and not self.i.sistema.acciones[hoy[0]].toca
        peores = [d for d in despues if isinstance(hoy, tuple) and (d["solucion"] is None or (cumplido and d["solucion"] != hoy))]
        pierde = None
        if peores:
            que = "El objetivo, que hoy se cumple, dejaría de cumplirse" if cumplido else f"Hoy basta «{hoy[0]}» (${hoy[1]}), y se puede perder"
            pierde = f"{que}: " + "; ".join(f"si {d['si']}, {_decir(d['solucion'])}" for d in peores)
        return {"balance": yo.vale("balance"), "nivel": (min((a for a, _ in niveles if a is not None), default=None) if None not in [a for a, _ in niveles] else None,
                                                         None if None in [b for _, b in niveles] else max(b for _, b in niveles)),
                "solucion_hoy": _decir(hoy), "solucion_despues": [{**d, "solucion": _decir(d["solucion"])} for d in despues], "se_pierde": pierde}

    # ---------- las órdenes, con su justificación ----------
    def _medir(self, que, pregunta, antes_de=None):
        i, d = self.i, self.i.decidir(self.objetivo)
        grupos = {}
        for e, r in i.esperado(que).items():
            grupos.setdefault(r, []).append(e)
        if antes_de:
            texto = f"¿Cuánto vale «{que}» antes de «{antes_de}»? Si algo falla después, sin este dato ninguna medición bastaría para saber qué cambió"
        elif pregunta == "actuar":
            texto = f"¿Cuánto vale «{que}»? De eso depende qué acción cumple, o si hay una más barata"
        else:
            texto = f"¿Cuánto vale «{que}»? " + ("Separa explicaciones que hoy cuadran igual" if len(i.explicaciones()) > 1 else "Todavía no se sabe cuánto pasa por cada flujo")
        fijan = lambda es: "la acción sería " + _o(sorted({f"«{a}»" for e in es for a in d.segun[e]}) or ["ninguna"]) if pregunta == "actuar" else _historias(i, es)
        cambiaria = [{"si": f"da {_rango(r)}", "entonces": fijan(es) if len(i.explicaciones()) > 1 else "queda fijado cuánto pasa por cada flujo, y con qué comparar después"}
                     for r, es in grupos.items()]
        return self._orden({"medir": que}, texto, cambiaria, "Ninguna sobre el sistema: medir no lo mueve ni toma tiempo. Se gasta el dinero")

    def _aplicar(self, accion, pregunta, efectos):
        i, marcas = self.i, self._marcas(accion)
        experimento = pregunta == "explicar" and len(i.tramos) > 1
        if experimento:
            texto = f"¿Cuál de las explicaciones que ninguna medición separa es la cierta? Con «{accion}» marcarían distinto"
            cambiaria = []
            for m, es in marcas.items():            # lo que quedaría de verdad: al intervenir pueden aparecer historias nuevas
                luego = self._despues(accion, [a for a, _ in m]) if all(a == b and a is not None for a, b in m) else None
                cambiaria.append({"si": f"marca {_rango(m[-1])} en el minuto {self._tiempos()[-1]}",
                                  "entonces": _historias(luego, luego.explicaciones()) if luego else _historias(i, es)})
        else:
            texto = f"¿Se logra el objetivo con «{accion}»? Es la acción más barata que cumple con {'todas las explicaciones' if len(i.explicaciones()) > 1 else 'lo que se sabe'}"
            texto += ", y sin intervenir no se vería cómo responde el sistema" * (pregunta == "explicar")
            espera = _o(sorted({_rango(m[-1]) for m in marcas}))
            cambiaria = [{"si": f"marca {espera} en el minuto {self._tiempos()[-1]}", "entonces": "se logra el objetivo y no hace falta otra acción"},
                         {"si": "marca otra cosa", "entonces": "pasó algo no previsto: habría que saber si la acción todavía sirve" + ", y qué cambió" * ("explicar" in self.preguntas)}]
        return self._orden({"aplicar": accion}, texto, cambiaria, efectos, efectos["se_pierde"])

    def _esperar(self):
        i, t = self.i, self.i.ahora + self.paso
        marca, primera = i.vale("lectura", t), i.ahora == i.tramos[-1][0]
        texto = "¿Pasó lo esperado con la última acción?" if primera else "¿Sigue cambiando al mismo ritmo?"
        cambiaria = [{"si": f"marca {_rango(marca)}", "entonces": "sigue en pie lo que se creía"},
                     {"si": "marca otra cosa", "entonces": "algo cambió, y hay que ver si altera la respuesta" if primera else "el flujo no es constante, y las piezas de este nivel no alcanzan"}]
        return self._orden({"esperar": self.paso}, texto, cambiaria, {"nivel": i.vale(i.sistema.acumulacion, t)})

    def _cerrar(self):
        i, cierres = self.i, cierre(self.i, self.objetivo)
        self.cierre = dict.fromkeys(("actuar", "explicar"))
        for p in self.preguntas:
            impedidas = self.sin_hacer[p]
            razones = [r for r in cierres[p]["razones"] if not impedidas or r not in ("suficiencia", "robustez")]
            self.cierre[p] = {**cierres[p], "razones": list(dict.fromkeys([*razones, *(s["razon"] for s in impedidas)])), "sin_hacer": impedidas}
        if self.cierre["actuar"] and not i.sin_pieza():
            self.cierre["actuar"]["la_tumbaria"] = self._la_tumbaria()
        nivel, balance = i.vale(i.sistema.acumulacion), i.vale("balance")
        cambiaria = [{"si": f"se pudiera {_orden(s['orden'])} (${s['costo']['dinero']})", "entonces": f"podría cambiar la respuesta de «{p}», pero {s['por']}"}
                     for p in self.preguntas for s in self.sin_hacer[p]]
        return self._orden({"cerrar": {p: c["razones"] for p, c in self.cierre.items() if c}}, "¿Queda algo que pueda cambiar la respuesta y esté permitido?",
                           cambiaria or [{"si": "se midiera o se probara algo más", "entonces": "ningún resultado cambiaría la respuesta a lo que se preguntó"}],
                           {"nivel": nivel, "balance": balance, "solucion_hoy": _decir(self._solucion(i)) if not i.sin_pieza() else "no se sabe"})

    def _la_tumbaria(self):
        """Con cuántas fallas más dejaría de estar asegurada la acción con que se cierra, y cuáles. Solo se busca con una."""
        d = self.i.decidir(self.objetivo)
        if not d.acciones:
            return None
        cuales = [s for s in self.i.de_que_depende(d.acciones[0], self.objetivo) if s != CONSTANTES]
        cuales += [contar(self.i, o) for o, cumple in d.si_hay_otra_falla.items() if not cumple]
        return {"accion": d.acciones[0], "fallas_mas": 1 if cuales else "más de 1, sin examinar", "depende_de": cuales, "ademas": CONSTANTES}

    def _orden(self, orden, pregunta, cambiaria, consecuencias, advertencia=None):
        return {"turno": len(self.turnos) + 1, "minuto": self.i.ahora, "orden": orden, "pregunta": pregunta, "cambiaria": cambiaria,
                "costo": self._costo(orden) if "cerrar" not in orden else {"dinero": 0, "minutos": 0}, "consecuencias": consecuencias, "advertencia": advertencia}

    # ---------- lo que contestan ----------
    def anotar(self, turno, respuesta):
        (que, cual), = turno["orden"].items()
        self.gasto += turno["costo"]["dinero"]
        if que == "medir":
            self.i.medir(cual, numero(respuesta))
        elif que == "aplicar":
            self.i.aplicar(cual)
        elif que == "esperar":
            self.i.leer(*map(numero, respuesta))
        self.turnos.append({**turno, "respuesta": respuesta, "gasto": self.gasto})

    def acta(self):
        i = self.i
        return {"preguntas": self.preguntas, "limites": self.limites, "turnos": self.turnos, "gasto": self.gasto, "minutos": i.ahora - self.inicio, "cierre": self.cierre,
                "valores": {q: i.vale(q) for q in [i.sistema.acumulacion, *i.sistema.flujos, "balance"]}, "piezas": i.piezas(),
                "explicaciones": i.explicaciones(), "en_palabras": [contar(i, e) for e in i.explicaciones()]}


# ---------- en palabras ----------
def _rango(r):
    bajo, alto = r
    if bajo is None and alto is None:
        return "cualquier valor"
    return str(bajo) if bajo == alto else f"{bajo} o más" if alto is None else f"{alto} o menos" if bajo is None else f"entre {bajo} y {alto}"


def _o(textos):
    return " o ".join(textos)


def _orden(orden):
    (que, cual), = orden.items()
    return f"{que} «{cual}»"


def _historias(i, explicaciones, hasta=6):
    textos = [contar(i, e) for e in explicaciones]
    if len(textos) > hasta:
        return f"quedan {len(textos)}: " + "; o bien, ".join(textos[:3]) + f"; y {len(textos) - 3} más"
    return f"queda{'n' * (len(textos) > 1)}: " + "; o bien, ".join(textos)


def _decir(solucion):
    if solucion is None:
        return "ninguna acción sola lograría el objetivo"
    return "habría que medir algo antes de elegir" if isinstance(solucion, str) else f"basta «{solucion[0]}» (${solucion[1]})"
