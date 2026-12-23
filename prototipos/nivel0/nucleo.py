"""Investigar una acumulación con entradas y salidas constantes. Nivel 0: mediciones exactas y flujos constantes.

El núcleo no conoce el problema: recibe nombres, lecturas, costos y acciones. Con eso escribe ecuaciones, y cada una
lleva anotado qué hay que suponer para creerla. Todo lo demás se deduce de ahí:

- Modelo mínimo: todos los supuestos puestos.
- Inferencia: qué valores caben en las ecuaciones (`algebra`).
- Moléculas: quitar un supuesto deja libre la cantidad que ese supuesto fijaba (una salida que nadie declaró, un flujo
  que cambió solo, una acción mal cumplida, un medidor que se desvía, una medición equivocada).
- ATMS (`prototipos.atms`, el de IGC): qué supuestos sostienen cada conclusión y cuáles no pueden ir juntos.

No hay reglas escritas a mano del tipo «si pasa esto, la causa es aquella».
"""
from copy import copy
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import combinations

from ..atms import ATMS, Rule
from .algebra import determinada, rango, suma

CONSTANTES = "los flujos son constantes en cada tramo"
SIN_ERROR = "el medidor no tiene un error fijo"
ENTRA, SALE, DESVIO = "otra entrada", "otra salida", "desvío del medidor"
PRIMERO = {ENTRA: "no hay otra entrada (tramo 1)", SALE: "no hay otra salida (tramo 1)",
           DESVIO: "el medidor no se desvía (tramo 1)"}
RESERVADOS = {ENTRA, SALE, DESVIO, "balance", "entrada total", "salida total", "lectura"}


def exacto(valor):
    """72.9 es 729/10, no el decimal binario más cercano: sin esto, una recta exacta parecería torcida."""
    valor = Fraction(str(valor) if isinstance(valor, float) else valor)
    return valor.numerator if valor.denominator == 1 else valor


@dataclass
class Accion:
    costo: Fraction
    cambia: dict = field(default_factory=dict)      # {flujo: cuánto se le suma}
    fija: dict = field(default_factory=dict)        # {flujo: en cuánto queda}


@dataclass
class Sistema:
    acumulacion: str
    entradas: list
    salidas: list
    costos: dict                                    # {lo que se puede medir por separado: cuánto cuesta}
    acciones: dict

    @property
    def flujos(self):
        return [*self.entradas, *self.salidas]


@dataclass
class Objetivo:
    """Cuánto puede cambiar la acumulación en el horizonte, y hasta dónde puede llegar."""
    cambio_min: Fraction | None
    cambio_max: Fraction | None
    horizonte: Fraction
    tope: Fraction | None = None


@dataclass
class Decision:
    acciones: list                                  # las más baratas que cumplen en todas las explicaciones en pie
    costo: Fraction | None
    medir: list                                     # mediciones que podrían llevar a algo más barato aun pagándolas


def _reducir(cumple, supuestos):
    """De unos supuestos que bastan para `cumple`, un subconjunto del que ya no sobra ninguno."""
    for s in sorted(supuestos):
        if cumple(supuestos - {s}):
            supuestos = supuestos - {s}
    return supuestos


def _minimos(cumple, supuestos):
    """Todos los conjuntos mínimos de supuestos que bastan para `cumple` (que no deja de cumplirse al añadir más).

    Es el árbol de Reiter: se halla uno, y para hallar otro distinto se prohíbe por turnos cada uno de sus elementos.
    """
    hallados, vistos, pendientes = set(), set(), [frozenset()]
    while pendientes:
        prohibidos = pendientes.pop()
        if prohibidos in vistos:
            continue
        vistos.add(prohibidos)
        uno = next((h for h in hallados if not h & prohibidos), None)
        if uno is None:
            if not cumple(supuestos - prohibidos):
                continue
            uno = _reducir(cumple, supuestos - prohibidos)
            hallados.add(uno)
        pendientes += [prohibidos | {s} for s in uno]
    return hallados


class Investigacion:
    def __init__(self, sistema, lecturas):
        nombres = [sistema.acumulacion, *sistema.flujos]
        if len(set(nombres)) < len(nombres) or RESERVADOS & set(nombres):
            raise ValueError(f"Nombres repetidos o reservados: {nombres}")
        self.sistema, self.conclusiones = sistema, {}
        self.tramos = [(exacto(lecturas[0][0]), None)]    # (cuándo empieza, acción aplicada)
        self.lecturas, self.medidas, self.hipotetico = [], [], False
        for t, valor in lecturas:
            self.leer(t, valor)

    # ---------- lo que se va sabiendo ----------
    def leer(self, t, valor):
        if self.lecturas and t <= self.lecturas[-1][1]:
            raise ValueError("Las lecturas van en orden")
        self.lecturas.append((len(self.tramos) - 1, exacto(t), exacto(valor)))
        self._escribir()

    def medir(self, que, valor):
        """Medición independiente, ahora. La de la acumulación es con otro instrumento."""
        self.medidas.append((que, len(self.tramos) - 1, self.ahora, exacto(valor)))
        self._escribir()

    def aplicar(self, accion):
        self.tramos = [*self.tramos, (self.ahora, self.sistema.acciones[accion])]
        self._escribir()

    # ---------- las ecuaciones, cada una con lo que supone ----------
    def _fin(self, k):
        if k + 1 < len(self.tramos):
            return self.tramos[k + 1][0]
        return max([self.tramos[k][0], *(t for j, t, _ in self.lecturas if j == k)])

    @property
    def ahora(self):
        return self._fin(len(self.tramos) - 1)

    def _neto(self, k, medidor=False):
        entran = [(1, {f"{f}·{k}": 1}) for f in [*self.sistema.entradas, ENTRA]]
        salen = [(-1, {f"{f}·{k}": 1}) for f in [*self.sistema.salidas, SALE]]
        return suma(*entran, *salen, (int(medidor), {f"{DESVIO}·{k}": 1}))

    def _nivel(self, t, k, medidor=False):
        """La acumulación en el instante t del tramo k. En los extremos de un tramo basta el promedio de sus flujos; en
        medio, o más allá de lo leído, hace falta que sean constantes."""
        partes = [(1, {"nivel": 1}), (int(medidor), {"error fijo": 1}), (t - self.tramos[k][0], self._neto(k, medidor))]
        partes += [(self._fin(j) - self.tramos[j][0], self._neto(j, medidor)) for j in range(k)]
        return suma(*partes), frozenset() if t in (self.tramos[k][0], self._fin(k)) else frozenset({CONSTANTES})

    def _escribir(self):
        self.ecuaciones, self.libera = [], {}               # libera: supuesto -> la cantidad que deja suelta al quitarlo
        igual = lambda expresion, valor, supone=(): self.ecuaciones.append((suma((1, expresion), (-1, {"": valor})), frozenset(supone)))

        def suponer(texto, nombre, cantidad, expresion):
            self.libera[texto] = (nombre, cantidad)
            igual(expresion, 0, {texto})

        for k, t, valor in self.lecturas:
            expresion, supone = self._nivel(t, k, medidor=True)
            igual(expresion, valor, supone)
        suponer(SIN_ERROR, "error fijo del medidor", {"error fijo": 1}, {"error fijo": 1})
        for q in (ENTRA, SALE, DESVIO):
            suponer(PRIMERO[q], q, {f"{q}·0": 1}, {f"{q}·0": 1})
        for k, (_, accion) in enumerate(self.tramos[1:], 1):
            for q in [*self.sistema.flujos, ENTRA, SALE, DESVIO]:
                nuevo, previo, cambio = {f"{q}·{k}": 1}, {f"{q}·{k - 1}": 1}, exacto(accion.cambia.get(q, 0))
                if q in accion.fija:
                    previo, cambio = {}, exacto(accion.fija[q])
                como = "quedó como se pidió" if q in accion.fija or cambio else "sigue igual"
                suponer(f"«{q}» {como} (tramo {k + 1})", q, nuevo, suma((1, nuevo), (-1, previo), (-cambio, {"": 1})))
        for n, (que, k, t, valor) in enumerate(self.medidas, 1):
            expresion, supone = self._medible(que, k, t)
            texto = f"la medición {n} («{que}») es exacta"
            self.libera[texto] = (f"valor real en la medición {n} («{que}»)", expresion)
            igual(expresion, valor, supone | {texto})
        self.supuestos = frozenset({CONSTANTES, *self.libera})
        # Ni flujos ni nivel pueden ser negativos. De una acción que solo se está considerando no se deduce nada.
        reales = range(len(self.tramos) - self.hipotetico)
        self.no_negativas = [{f"{f}·{k}": 1} for k in reales for f in [*self.sistema.flujos, ENTRA, SALE]]
        self.no_negativas += [self._nivel(t, k)[0] for k in reales for t in {self.tramos[k][0], self._fin(k)}]
        self._memoria = {}

    def _medible(self, que, k, t):
        """Medir un flujo da su valor de ese momento; para usarlo en todo el tramo hay que suponerlo constante."""
        if que == self.sistema.acumulacion:
            return self._nivel(t, k)
        return {f"{que}·{k}": 1}, frozenset({CONSTANTES})

    def _cantidad(self, nombre, t=None):
        k, s = len(self.tramos) - 1, self.sistema
        if nombre in ("lectura", s.acumulacion):
            return self._nivel(self.ahora if t is None else exacto(t), k, medidor=nombre == "lectura")
        if nombre == "balance":
            return self._neto(k), frozenset()
        lados = {"entrada total": [*s.entradas, ENTRA], "salida total": [*s.salidas, SALE]}
        return {f"{f}·{k}": 1 for f in lados.get(nombre, [nombre])}, frozenset()

    # ---------- inferencia ----------
    def _rango(self, expresion, contexto):
        """Entre qué valores está, si se cumple lo que dice `contexto`. None si ese contexto es contradictorio."""
        clave = (frozenset(expresion.items()), frozenset(contexto))
        if clave not in self._memoria:
            validas = [e for e, supone in self.ecuaciones if supone <= contexto]
            self._memoria[clave] = rango(expresion, validas, self.no_negativas)
        return self._memoria[clave]

    def _rango_en(self, cantidad, explicacion):
        expresion, supone = cantidad
        contexto = self.supuestos - explicacion
        return self._rango(expresion, contexto) if supone <= contexto else (None, None)

    def vale(self, nombre, t=None, accion=None):
        """Entre qué valores está una cantidad, juntando todas las explicaciones en pie."""
        yo = self._suponiendo(accion)
        rangos = [yo._rango_en(yo._cantidad(nombre, t), e) for e in yo.explicaciones()]
        bajos, altos = zip(*rangos)
        return None if None in bajos else min(bajos), None if None in altos else max(altos)

    def cabe(self, valores):
        extra = [suma((1, self._cantidad(q)[0]), (-exacto(v), {"": 1})) for q, v in valores.items()]
        return any(rango({}, extra + [e for e, s in self.ecuaciones if s <= self.supuestos - quitar], self.no_negativas)
                   is not None for quitar in self.explicaciones())

    def proyectar(self, t, accion=None):
        """Nivel real en t. None si no se puede afirmar, o si antes se vaciaría y estos flujos dejarían de valer."""
        bajo, alto = self.vale(self.sistema.acumulacion, t, accion)
        return None if bajo is None or bajo < 0 else (bajo, alto)

    def se_vacia(self):
        (nivel, alto), (balance, techo) = self.vale(self.sistema.acumulacion), self.vale("balance")
        if CONSTANTES in frozenset().union(*self.explicaciones()) or nivel != alto or balance != techo or not balance or balance > 0:
            return None
        return self.ahora - Fraction(nivel) / balance

    # ---------- contradicciones y moléculas ----------
    def _imposible(self, contexto):
        return self._rango({}, contexto) is None

    def contradicciones(self):
        """Todos los conjuntos mínimos de supuestos que no pueden ser ciertos a la vez con lo observado."""
        if "contradicciones" not in self._memoria:
            self._memoria["contradicciones"] = _minimos(self._imposible, self.supuestos)
        return self._memoria["contradicciones"]

    def explicaciones(self):
        """Qué supuestos habría que retirar para que todo cuadre: las formas más cortas. Si no hay contradicción, ninguno.

        Retirar «los flujos son constantes» no deja en su lugar ninguna pieza de este nivel: solo se usa si no hay otra.
        """
        if self.hipotetico:
            return self.en_pie
        if "explicaciones" not in self._memoria:
            self._memoria["explicaciones"] = self._mas_cortas({CONSTANTES}) or self._mas_cortas(frozenset())
        return self._memoria["explicaciones"]

    def _mas_cortas(self, intocables):
        """Se retira, por turnos, un supuesto de cada contradicción que quede, hasta que no quede ninguna."""
        nivel, conflictos = {frozenset()}, set()
        while nivel:
            cuadran = [r for r in nivel if not self._imposible(self.supuestos - r)]
            if cuadran:
                return sorted(cuadran, key=sorted)
            siguiente = set()
            for retirados in nivel:
                uno = next((c for c in conflictos if not c & retirados), None)
                if uno is None:
                    uno = _reducir(self._imposible, self.supuestos - retirados)
                    conflictos.add(uno)
                siguiente |= {retirados | {s} for s in uno - intocables}
            nivel = siguiente
        return []

    def sin_pieza(self):
        return [e for e in self.explicaciones() if CONSTANTES in e]

    def piezas(self, explicacion=None):
        """Lo que hay que agregar al modelo mínimo, con su tamaño. Sin una explicación única no se agrega nada."""
        if explicacion is None:
            explicacion = self.explicaciones()[0] if len(self.explicaciones()) == 1 else ()
        return {self.libera[s][0]: self._rango(self.libera[s][1], self.supuestos - explicacion)
                for s in sorted(explicacion) if s in self.libera}

    # ---------- qué medir y qué hacer ----------
    def _cumple(self, condiciones, explicacion):
        """True, False, o None si con lo que se sabe todavía no se puede decir."""
        respuestas = []
        for cantidad, minimo, maximo in condiciones:
            bajo, alto = self._rango_en(cantidad, explicacion)
            sobra = (minimo is not None and alto is not None and alto < minimo) or (maximo is not None and bajo is not None and bajo > maximo)
            entra = (minimo is None or (bajo is not None and bajo >= minimo)) and (maximo is None or (alto is not None and alto <= maximo))
            respuestas.append(False if sobra else True if entra else None)
        return False if False in respuestas else None if None in respuestas else True

    def _planes(self, cantidades, respuesta, causa=False):
        """Los conjuntos de mediciones más baratos que contestan, salga lo que salga. None si ninguno alcanza.

        Bastan si (1) en cada explicación en pie dejan fijadas las cantidades que falten, y (2) distinguen cada par de
        explicaciones que daría respuestas distintas (o todos los pares, si lo que se pregunta es la causa).
        """
        explicaciones, k = self.explicaciones(), len(self.tramos) - 1 - self.hipotetico
        medibles = {q: self._medible(q, k, self.ahora) for q in self.sistema.costos}
        respuestas = [respuesta(e) for e in explicaciones]

        def basta(plan):
            for e, r in zip(explicaciones, respuestas):
                contexto = self.supuestos - e
                filas = [x for x, supone in self.ecuaciones if supone <= contexto]
                filas += [medibles[q][0] for q in plan if medibles[q][1] <= contexto]
                if r is None and not all(supone <= contexto and determinada(x, filas) for x, supone in cantidades):
                    return False
            for (e1, r1), (e2, r2) in combinations(zip(explicaciones, respuestas), 2):
                if not causa and r1 is not None and r1 == r2:
                    continue
                if not any(_separados(self._rango_en(medibles[q], e1), self._rango_en(medibles[q], e2)) for q in plan):
                    return False
            return True

        costo = lambda plan: (sum(self.sistema.costos[q] for q in plan), len(plan))
        planes = [frozenset(p) for n in range(len(medibles) + 1) for p in combinations(medibles, n)]
        planes = [p for p in planes if basta(p)]
        return [p for p in planes if costo(p) == min(map(costo, planes))] or None

    def que_medir(self, cantidades=(), causa=False):
        """Lo más barato que basta para conocer esas cantidades, o para saber cuál explicación es la cierta."""
        filas = [self._cantidad(q) for q in cantidades]

        def respuesta(explicacion):
            rangos = [self._rango_en(f, explicacion) for f in filas]
            return tuple(rangos) if all(None not in r and r[0] == r[1] for r in rangos) else None
        return self._planes(filas, respuesta, causa)

    def siguiente(self, cantidades=(), causa=False):
        """De lo que hace falta medir, lo más barato: con suerte, evita lo demás."""
        planes = self.que_medir(cantidades, causa)
        return min(planes[0], key=self.sistema.costos.get, default=None) if planes else None

    def _suponiendo(self, accion):
        """La misma investigación si ahora se aplicara la acción."""
        if accion is None:
            return self
        otra = copy(self)
        otra.hipotetico, otra.en_pie = True, self.explicaciones()
        otra.aplicar(accion)
        return otra

    def decidir(self, objetivo):
        """La acción más barata que cumple sea cual sea la explicación cierta. No exige conocer la causa."""
        seguras, dudosas = {}, []
        for nombre, accion in self.sistema.acciones.items():
            yo = self._suponiendo(nombre)
            balance = yo._cantidad("balance")[0], frozenset({CONSTANTES})
            condiciones = [((suma((exacto(objetivo.horizonte), balance[0])), balance[1]), objetivo.cambio_min, objetivo.cambio_max),
                           (yo._cantidad(self.sistema.acumulacion, self.ahora + exacto(objetivo.horizonte)), 0, objetivo.tope)]
            condiciones += [(yo._cantidad(f), 0, None) for f in self.sistema.flujos]    # no se puede quitar más de lo que hay
            respuestas = [yo._cumple(condiciones, e) for e in yo.explicaciones()]
            if all(respuestas):
                seguras[nombre] = accion.costo
            elif any(r is not False for r in respuestas):
                planes = yo._planes([c for c, _, _ in condiciones], lambda e: yo._cumple(condiciones, e))
                dudosas += [(accion.costo + sum(self.sistema.costos[q] for q in p), p) for p in planes or ()]
        costo = min(seguras.values(), default=None)
        dudosas = [(c, p) for c, p in dudosas if costo is None or c < costo]
        medir = {p for c, p in dudosas if c == min(dudosas, key=lambda d: d[0])[0]}
        return Decision([n for n, c in seguras.items() if c == costo], costo, sorted(medir, key=sorted))

    # ---------- ATMS: en qué se apoya cada conclusión ----------
    def concluir(self, nombre, cantidad, valor, t=None):
        """Anota una conclusión con todos los conjuntos mínimos de supuestos que hoy la sostienen."""
        (expresion, supone), valor = self._cantidad(cantidad, t), exacto(valor)

        def se_sigue(contexto):
            r = self._rango(expresion, contexto)
            return r is None or (supone <= contexto and r == (valor, valor))
        apoyos = _minimos(se_sigue, self.supuestos)
        if all(self._imposible(a) for a in apoyos):
            raise ValueError(f"No se sigue de lo observado: {nombre}")
        self.conclusiones[nombre] = expresion, supone, valor, apoyos
        self._memoria.pop("motor", None)

    def motor(self):
        if "motor" not in self._memoria:
            self._memoria["motor"] = self._armar_motor()
        return self._memoria["motor"]

    def _armar_motor(self):
        reglas = [Rule(f"{nombre} #{n}", ("lo observado", *sorted(apoyo)), nombre)
                  for nombre, (*_, apoyos) in self.conclusiones.items() for n, apoyo in enumerate(sorted(apoyos, key=sorted))]
        return ATMS(set(self.supuestos), {"lo observado"}, reglas, set(self.contradicciones()))

    def apoyos(self, nombre):
        return self.motor().labels.get(nombre, set())

    def sostiene(self, nombre, contexto):
        return self.motor().supported_in(nombre, contexto)

    def recalcular(self, nombre, contexto):
        """Lo mismo sin ATMS, para comprobarlo: ¿se sigue hoy de las ecuaciones?"""
        expresion, supone, valor, _ = self.conclusiones[nombre]
        return supone <= contexto and self._rango(expresion, contexto) == (valor, valor)

    def estado(self, nombre):
        """(«se sostiene», «depende» o «retirada», en qué explicaciones se sostiene cuando depende)."""
        en_pie = self.explicaciones()
        donde = [e for e in en_pie if self.sostiene(nombre, self.supuestos - e)]
        return ("se sostiene", []) if donde == en_pie else ("depende" if donde else "retirada", donde)


def _separados(uno, otro):
    (a, b), (c, d) = uno, otro
    return (b is not None and c is not None and b < c) or (d is not None and a is not None and d < a)
