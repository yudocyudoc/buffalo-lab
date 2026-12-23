"""Investigar una acumulación con entradas y salidas constantes. Nivel 0: mediciones exactas y flujos constantes.

El núcleo no conoce el problema: recibe nombres, lecturas, costos y acciones. Con eso escribe ecuaciones, y cada una
lleva anotado qué hay que suponer para creerla. Todo lo demás se deduce de ahí:

- Modelo mínimo: todos los supuestos puestos.
- Inferencia: qué valores caben en las ecuaciones (`algebra`).
- Moléculas: quitar un supuesto deja libre la cantidad que ese supuesto fijaba (una salida que nadie declaró, un flujo
  que cambió solo o que la intervención movió, una acción mal cumplida, un medidor que se desvía, una medición mala).
- ATMS (`prototipos.atms`, el de IGC): qué supuestos sostienen cada conclusión y cuáles no pueden ir juntos.

No hay reglas escritas a mano del tipo «si pasa esto, la causa es aquella».
"""
from copy import copy
from dataclasses import dataclass, field
from fractions import Fraction
from itertools import combinations, product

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

    @property
    def toca(self):
        return {f for f, c in self.cambia.items() if c} | set(self.fija)

    def deshace(self, otra):
        """Devuelve a donde estaba lo que la otra movió. Lo que se fijó en un valor no se sabe a dónde devolverlo."""
        return not otra.fija and all(self.cambia.get(f, 0) == -otra.cambia[f] for f in otra.toca)


@dataclass
class Sistema:
    acumulacion: str
    entradas: list
    salidas: list
    costos: dict                                    # {lo que se puede medir por separado: cuánto cuesta}
    acciones: dict
    capacidad: Fraction | None = None               # lo más que cabe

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
        self.movidos = {}                                   # (q, tramo) -> lo que la intervención de ese tramo movió en q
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
        vigentes, deshechas = [], []                        # intervenciones que siguen, y las que otra devolvió a su sitio
        for k, (_, accion) in enumerate(self.tramos[1:], 1):
            for q in [*self.sistema.flujos, ENTRA, SALE, DESVIO]:
                nuevo, previo, cambio = {f"{q}·{k}": 1}, {f"{q}·{k - 1}": 1}, exacto(accion.cambia.get(q, 0))
                if q in accion.fija:
                    suponer(self._pedido(q, k), q, nuevo, suma((1, nuevo), (-exacto(accion.fija[q]), {"": 1})))
                    continue
                movido = {}
                if q != DESVIO:
                    movido = self.movidos[q, k] = self._movido(q, k, accion, vigentes)
                    if accion.toca and q not in accion.toca:
                        suponer(*self._por_defecto(q, k, accion, vigentes, deshechas, nuevo))
                texto = self._pedido(q, k) if q in accion.toca else f"«{q}» sigue igual (tramo {k + 1})"
                suponer(texto, q, nuevo, suma((1, nuevo), (-1, previo), (-1, movido), (-cambio, {"": 1})))
            vuelven = [j for j in vigentes if accion.deshace(self.tramos[j][1])]
            deshechas += vuelven
            # La que solo deshace otra no cuenta como una más.
            vigentes = [j for j in vigentes if j not in vuelven] + [k] * (bool(accion.toca) and not vuelven)
        for n, (que, k, t, valor) in enumerate(self.medidas, 1):
            expresion, supone = self._medible(que, k, t)
            texto = f"la medición {n} («{que}») es exacta"
            self.libera[texto] = (f"valor real en la medición {n} («{que}»)", expresion)
            igual(expresion, valor, supone | {texto})
        self.supuestos = frozenset({CONSTANTES, *self.libera})
        # Ni flujos ni nivel pueden ser negativos. De una acción que solo se está considerando no se deduce nada.
        reales = range(len(self.tramos) - self.hipotetico)
        self.no_negativas = [{f"{f}·{k}": 1} for k in range(len(self.tramos)) for f in [*self.sistema.flujos, ENTRA, SALE]
                             if k in reales or f not in self.tramos[k][1].toca]
        niveles = [self._nivel(t, k)[0] for k in reales for t in {self.tramos[k][0], self._fin(k)}]
        self.no_negativas += niveles
        if self.sistema.capacidad is not None:
            self.no_negativas += [suma((exacto(self.sistema.capacidad), {"": 1}), (-1, n)) for n in niveles]
        self._memoria = {}

    def _pedido(self, q, k):
        return f"«{q}» quedó como se pidió (tramo {k + 1})"

    def _no_movio(self, q, k):
        return f"la intervención no movió «{q}» (tramo {k + 1})"

    def _por_defecto(self, q, k, accion, vigentes, deshechas, nuevo):
        """Se supone que intervenir no mueve q. Si una intervención parecida, ya deshecha, lo movió: repetirla lo mueve
        igual; con otra sobre lo mismo, no se sabe cuánto."""
        mueve = {f"{q} por intervenir·{k}": 1}
        antes = [j for j in deshechas if accion.toca & self.tramos[j][1].toca and q not in self.tramos[j][1].toca]
        if not antes or any(accion.deshace(self.tramos[j][1]) for j in vigentes):
            return self._no_movio(q, k), q, nuevo, mueve
        iguales = [j for j in antes if accion == self.tramos[j][1]]
        j = (iguales or antes)[-1]
        if iguales:
            return f"repetir la intervención mueve «{q}» lo mismo (tramo {k + 1})", q, nuevo, suma((1, mueve), (-1, {f"{q} por intervenir·{j}": 1}))
        otro_tanto = {f"{q} por intervenir·{j}·{k}": 1}
        self.ecuaciones.append((otro_tanto, frozenset({self._no_movio(q, j)})))
        return self._no_movio(q, k), q, nuevo, suma((1, mueve), (-1, otro_tanto))

    def _movido(self, q, k, accion, vigentes):
        """Cuánto cambia q en el tramo k por efecto indirecto de las intervenciones.

        Lo que una intervención movió se queda mientras ella siga, y vuelve atrás si se deshace. Si se la lleva más lejos,
        no se sabe cuánto más moverá. Un daño que no se revierte cuenta como «no sigue igual», no como esto.
        """
        partes = [(1, {f"{q} por intervenir·{k}": 1})] if accion.toca and q not in accion.toca else []
        for j in vigentes:
            antes = self.tramos[j][1]
            if q in antes.toca or not accion.toca & antes.toca:
                continue
            if accion.deshace(antes):
                partes.append((-1, {f"{q} por intervenir·{j}": 1}))
            else:
                mas = {f"{q} por intervenir·{j}·{k}": 1}
                partes.append((1, mas))
                self.ecuaciones.append((mas, frozenset({self._no_movio(q, j)})))
        return suma(*partes)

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
        return _abarca(yo._rango_en(yo._cantidad(nombre, t), e) for e in yo.explicaciones())

    def cabe(self, valores):
        extra = [suma((1, self._cantidad(q)[0]), (-exacto(v), {"": 1})) for q, v in valores.items()]
        return any(rango({}, extra + [e for e, s in self.ecuaciones if s <= self.supuestos - quitar], self.no_negativas)
                   is not None for quitar in self.explicaciones())

    def proyectar(self, t, accion=None):
        """Nivel real en t. None si no se puede afirmar, o si antes se vaciaría o se derramaría."""
        bajo, alto = self.vale(self.sistema.acumulacion, t, accion)
        cabe = self.sistema.capacidad is None or (alto is not None and alto <= self.sistema.capacidad)
        return None if bajo is None or bajo < 0 or not cabe else (bajo, alto)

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
            self._memoria["explicaciones"] = next(self._formas({CONSTANTES}), None) or next(self._formas(frozenset()))
        return self._memoria["explicaciones"]

    def alternativas(self):
        """Las que también cuadran retirando un supuesto más. Preferir las cortas es un criterio, no una prueba."""
        formas = self._formas({CONSTANTES})
        cortas = next(formas, None)
        otras = next(formas, []) if cortas else []
        return [o for o in otras if len(o) == len(cortas[0]) + 1]

    def _formas(self, intocables):
        """Se retira, por turnos, un supuesto de cada contradicción que quede. Primero salen las formas más cortas."""
        nivel, conflictos, cuadran = {frozenset()}, set(), set()
        while nivel:
            nuevas = {r for r in nivel if not self._imposible(self.supuestos - r)}
            if nuevas:
                yield sorted(nuevas, key=sorted)
            cuadran |= nuevas
            siguiente = set()
            for retirados in nivel - nuevas:
                uno = next((c for c in conflictos if not c & retirados), None)
                if uno is None:
                    uno = _reducir(self._imposible, self.supuestos - retirados)
                    conflictos.add(uno)
                siguiente |= {retirados | {s} for s in uno - intocables}
            nivel = {s for s in siguiente if not any(c <= s for c in cuadran)}

    def _que_cambio(self, explicacion):
        """La explicación sin entrar en si el cambio lo provocó la intervención."""
        return frozenset((self.libera[s][0], s[s.rindex("("):]) if "(tramo" in s else s for s in explicacion)

    def sin_pieza(self):
        return [e for e in self.explicaciones() if CONSTANTES in e]

    def piezas(self, explicacion=None):
        """Lo que hay que agregar al modelo mínimo, con su tamaño: solo aquello en que coinciden las explicaciones en pie."""
        if explicacion is None:
            todas = [self.piezas(e) for e in self.explicaciones()]
            return todas[0] if all(p == todas[0] for p in todas) else {}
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

    def _distingue(self, plan, uno, otro):
        """¿Hay alguna medición del plan, o varias juntas, que no pueda salir igual en las dos explicaciones?"""
        contextos, k = [self.supuestos - uno, self.supuestos - otro], len(self.tramos) - 1 - self.hipotetico
        filas = [x for x, supone in (self._medible(q, k, self.ahora) for q in plan) if all(supone <= c for c in contextos)]
        rangos = [[self._rango(x, c) for c in contextos] for x in filas]
        if any(_separados(*r) for r in rangos):
            return True
        if len(filas) < 2 or all(None not in r[0] and r[0][0] == r[0][1] for r in rangos):
            return False
        copia = lambda x: {v and "otro " + v: c for v, c in x.items()}      # las dos a la vez, con las mismas mediciones
        juntas = [x for x, supone in self.ecuaciones if supone <= contextos[0]]
        juntas += [copia(x) for x, supone in self.ecuaciones if supone <= contextos[1]]
        juntas += [suma((1, x), (-1, copia(x))) for x in filas]
        return rango({}, juntas, self.no_negativas + [copia(x) for x in self.no_negativas]) is None

    def _planes(self, cantidades, respuesta, por_separar=None, lo_que_se_pueda=False):
        """Los conjuntos de mediciones más baratos que contestan, salga lo que salga. None si ninguno alcanza.

        Bastan si (1) en cada explicación en pie dejan fijadas las cantidades que falten, y (2) distinguen los pares de
        explicaciones que hay que separar: si no se dice cuáles, los que darían respuestas distintas.
        Con `lo_que_se_pueda`, los que logran tanto como medirlo todo.
        """
        explicaciones, k = self.explicaciones(), len(self.tramos) - 1 - self.hipotetico
        medibles = {q: self._medible(q, k, self.ahora) for q in self.sistema.costos}
        respuestas = {e: respuesta(e) for e in explicaciones}

        def fija(plan, e):
            contexto = self.supuestos - e
            filas = [x for x, supone in self.ecuaciones if supone <= contexto]
            filas += [medibles[q][0] for q in plan if medibles[q][1] <= contexto]
            return all(supone <= contexto and determinada(x, filas) for x, supone in cantidades)

        if por_separar is None:
            por_separar = lambda a, b: respuestas[a] is None or respuestas[a] != respuestas[b]
        faltan = [e for e in explicaciones if respuestas[e] is None]
        pares = [(a, b) for a, b in combinations(explicaciones, 2) if por_separar(a, b)]
        if lo_que_se_pueda:
            faltan, pares = [e for e in faltan if fija(medibles, e)], [p for p in pares if self._distingue(medibles, *p)]
        elif not (all(fija(medibles, e) for e in faltan) and all(self._distingue(medibles, *p) for p in pares)):
            return None
        costo = lambda plan: (sum(self.sistema.costos[q] for q in plan), len(plan))
        hallados = []
        for plan in sorted((frozenset(p) for n in range(len(medibles) + 1) for p in combinations(medibles, n)), key=costo):
            if hallados and costo(plan) > costo(hallados[0]):
                break
            if all(fija(plan, e) for e in faltan) and all(self._distingue(plan, *p) for p in pares):
                hallados.append(plan)
        return hallados

    def que_medir(self, cantidades=(), causa=False, origen=False, efecto=False, lo_que_se_pueda=False):
        """Lo más barato que basta para conocer esas cantidades, qué cambió (`causa`), si lo provocó la intervención
        (`origen`) o cuánto hizo ella directamente (`efecto`)."""
        filas = [self._cantidad(q) for q in cantidades]
        if efecto:
            filas += [(x, frozenset()) for e in self.explicaciones() for x in self._efectos(e, len(self.tramos) - 1, False)]

        def respuesta(explicacion):
            rangos = [self._rango_en(f, explicacion) for f in filas]
            if any(None in r or r[0] != r[1] for r in rangos):
                return None
            return self._efecto_en(explicacion, len(self.tramos) - 1, False) if efecto else tuple(rangos)
        por_separar = None
        if causa:
            por_separar = lambda a, b: self._que_cambio(a) != self._que_cambio(b)
        elif origen:
            por_separar = lambda a, b: True
        return self._planes(filas, respuesta, por_separar, lo_que_se_pueda)

    def siguiente(self, cantidades=(), causa=False):
        """De lo que conviene medir, lo más barato: con suerte, evita lo demás. None si medir más ya no aclara nada."""
        plan = self.que_medir(cantidades, causa, lo_que_se_pueda=True)[0]
        return min(plan, key=self.sistema.costos.get, default=None)

    def esperado(self, que):
        """Para qué serviría medir algo: cuánto daría en cada explicación en pie."""
        fila = self._medible(que, len(self.tramos) - 1, self.ahora)
        return {e: self._rango_en(fila, e) for e in self.explicaciones()}

    def que_probar(self):
        """Acciones que harían marcar algo distinto a explicaciones que ninguna medición separa: {acción: pendiente en cada una}."""
        juntas = [p for p in combinations(self.explicaciones(), 2) if not self._distingue(self.sistema.costos, *p)]
        utiles = {}
        for nombre in self.sistema.acciones if juntas else ():
            yo = self._suponiendo(nombre)
            pendiente = yo._neto(len(yo.tramos) - 1, medidor=True), frozenset({CONSTANTES})
            marca = {e: yo._rango_en(pendiente, e) for e in self.explicaciones()}
            if any(_separados(marca[a], marca[b]) for a, b in juntas):
                utiles[nombre] = marca
        return utiles

    def _suponiendo(self, accion):
        """La misma investigación si ahora se aplicara la acción."""
        if accion is None:
            return self
        otra = copy(self)
        otra.hipotetico, otra.en_pie = True, self.explicaciones()
        otra.aplicar(accion)
        return otra

    def _condiciones(self, nombre, objetivo):
        """La investigación con la acción puesta, y lo que tendría que cumplirse para que logre el objetivo."""
        yo = self._suponiendo(nombre)
        cambio = suma((exacto(objetivo.horizonte), yo._cantidad("balance")[0])), frozenset({CONSTANTES})
        final = yo._cantidad(self.sistema.acumulacion, self.ahora + exacto(objetivo.horizonte))
        return yo, [(cambio, objetivo.cambio_min, objetivo.cambio_max), (final, 0, self._tope(objetivo)),
                    *((yo._cantidad(f), 0, None) for f in self.sistema.flujos)]     # no se puede quitar más de lo que hay

    def _tope(self, objetivo):
        return min((t for t in (objetivo.tope, self.sistema.capacidad) if t is not None), default=None)

    def decidir(self, objetivo):
        """La acción más barata que cumple sea cual sea la explicación cierta. No exige conocer la causa."""
        seguras, dudosas = {}, []
        for nombre, accion in self.sistema.acciones.items():
            yo, condiciones = self._condiciones(nombre, objetivo)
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

    def de_que_depende(self, nombre, objetivo):
        """Supuestos que, si uno solo fuera falso, podrían hacer fracasar la acción. Con cada uno, la medición más barata
        que hoy lo delataría, o None si no hay forma de comprobarlo antes de actuar."""
        yo, condiciones = self._condiciones(nombre, objetivo)
        decisivos = {}
        for e in yo.explicaciones():
            for s in yo.supuestos - e:
                if yo._cumple(condiciones, e) and not yo._cumple(condiciones, e | {s}):
                    delatan = [q for q in self.sistema.costos if s in self.supuestos and self._delata(q, s, e)]
                    decisivos[s] = min(delatan, key=self.sistema.costos.get, default=None)
        return decisivos

    def _delata(self, que, supuesto, explicacion):
        fila = self._medible(que, len(self.tramos) - 1, self.ahora)
        con, sin = self._rango_en(fila, explicacion), self._rango_en(fila, explicacion | {supuesto})
        return None not in con and con[0] == con[1] and sin != con and sin != (None, None)

    # ---------- qué hizo la intervención ----------
    def _efectos(self, e, k, total):
        """El cambio de balance que produjo la intervención del tramo k, como expresiones entre las que está el valor.

        Directo: lo que se movió el flujo que se tocó; si no quedó como se pidió, no se sabe si la diferencia fue suya.
        Total: además lo que movió de rebote. Lo que cambió a la vez y no volvió pudo ser suyo o no: van las dos.
        """
        accion, casos = self.tramos[k][1], [{}]
        for q in [*self.sistema.flujos, ENTRA, SALE] if accion.toca else ():     # no tocar nada no tiene efecto
            signo = 1 if q in [*self.sistema.entradas, ENTRA] else -1
            previo, real = {f"{q}·{k - 1}": 1}, suma((1, {f"{q}·{k}": 1}), (-1, {f"{q}·{k - 1}": 1}))
            if q in accion.toca:
                pedido = suma((exacto(accion.fija[q]), {"": 1}), (-1, previo)) if q in accion.fija else {"": exacto(accion.cambia[q])}
                partes = [real, pedido] if self._pedido(q, k) in e else [real]
            elif total:
                movido = self.movidos[q, k]
                partes = [movido, real] if f"«{q}» sigue igual (tramo {k + 1})" in e else [movido]
            else:
                continue
            casos = [suma((1, c), (signo, p)) for c, p in product(casos, partes)]
        return casos

    def _efecto_en(self, e, k, total):
        return _abarca(self._rango(x, self.supuestos - e) for x in self._efectos(e, k, total))

    def efecto(self, total=False, tramo=None):
        """Cuánto cambió el balance por la intervención, no cuánto cambió desde que se hizo."""
        k = len(self.tramos) - 1 if tramo is None else tramo - 1
        return _abarca(self._efecto_en(e, k, total) for e in self.explicaciones())

    def cambio_observado(self):
        k = len(self.tramos) - 1
        cambio = suma((1, self._neto(k)), (-1, self._neto(k - 1))), frozenset()
        return _abarca(self._rango_en(cambio, e) for e in self.explicaciones())

    def sin_intervenir(self):
        """El nivel que habría hoy si no se hubiera hecho la última intervención."""
        k = len(self.tramos) - 1
        nivel, dura = self._nivel(self.ahora, k)[0], self.ahora - self.tramos[k][0]
        return _abarca(self._rango(suma((1, nivel), (-dura, x)), self.supuestos - e)
                       for e in self.explicaciones() for x in self._efectos(e, k, True))

    def beneficio(self, valor):
        """Lo que dejó la última intervención, a tanto por unidad, contando solo su efecto y descontando su costo."""
        inicio, accion = self.tramos[-1]
        extremos = [None if x is None else x * (self.ahora - inicio) * exacto(valor) - accion.costo for x in self.efecto(total=True)]
        return tuple(extremos) if None in extremos else (min(extremos), max(extremos))

    def se_cumplio(self, objetivo):
        """¿Se logró el objetivo desde la última intervención? None si depende de cuál explicación sea la cierta."""
        k = len(self.tramos) - 1
        final, inicio = self._nivel(self.ahora, k), self._nivel(self.tramos[k][0], k)[0]
        condiciones = [((suma((1, final[0]), (-1, inicio)), frozenset()), objetivo.cambio_min, objetivo.cambio_max),
                       (final, 0, self._tope(objetivo))]
        respuestas = {self._cumple(condiciones, e) for e in self.explicaciones()}
        return respuestas.pop() if len(respuestas) == 1 else None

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


def _abarca(rangos):
    """El menor rango que los contiene a todos."""
    bajos, altos = zip(*rangos)
    return None if None in bajos else min(bajos), None if None in altos else max(altos)


def _separados(uno, otro):
    (a, b), (c, d) = uno, otro
    return (b is not None and c is not None and b < c) or (d is not None and a is not None and d < a)
