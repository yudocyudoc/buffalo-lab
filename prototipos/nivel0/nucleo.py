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
from itertools import combinations

from ..atms import ATMS, Rule
from .algebra import determinada, rango, suma

CONSTANTES = "los flujos son constantes en cada tramo"
SIN_ERROR = "el medidor no tiene un error fijo"
ENTRA, SALE, DESVIO = "otra entrada", "otra salida", "desvío del medidor"
PRIMERO = {ENTRA: "no hay otra entrada (tramo 1)", SALE: "no hay otra salida (tramo 1)",
           DESVIO: "el medidor no se desvía (tramo 1)"}
COINCIDENCIAS = 2       # con cuántas fallas más se deja de tener en pie una casualidad que da los mismos hechos
RESERVADOS = {ENTRA, SALE, DESVIO, "balance", "efecto total", "entrada total", "salida total", "lectura"}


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
    segun: dict                                     # {explicación: las más baratas si se supiera que esa es la cierta}
    si_hay_otra_falla: dict                         # {alternativa: ¿cumpliría también la acción elegida?}
    medir_no_compensa: bool                         # hay mediciones que darían con algo más barato, pero cuestan más de lo que ahorran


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
        self.deshace_a = {}                                 # tramo que deshace -> tramo deshecho
        self.cero = {}                                      # supuesto -> lo que, si vale cero, hace inútil retirarlo
        self.origenes = {}                                  # supuesto sobre quién cambió un flujo -> (flujo, tramo)
        self.movidos = {}                                   # (q, tramo) -> lo que la intervención de ese tramo movió en q
        self.no_movido = {}                                 # (q, tramo) -> con qué supuestos esa intervención no movió q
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
        vigentes, deshechas = [], {}                        # intervenciones que siguen, y las que otra devolvió a su sitio: {j: quién}
        for k, (_, accion) in enumerate(self.tramos[1:], 1):
            deshecha = next((j for j in reversed(vigentes) if accion.deshace(self.tramos[j][1])), None)
            for q in [*self.sistema.flujos, ENTRA, SALE, DESVIO]:
                nuevo, previo, cambio = {f"{q}·{k}": 1}, {f"{q}·{k - 1}": 1}, exacto(accion.cambia.get(q, 0))
                if q in accion.toca:                        # lo pedido, más lo que falló, más lo que otro cambio movió
                    desde = {"": exacto(accion.fija[q])} if q in accion.fija else suma((1, previo), (cambio, {"": 1}))
                    fallo, ajeno = {f"{q} que falló·{k}": 1}, self._ajeno(q, k)
                    igual(suma((1, nuevo), (-1, desde), (-1, fallo), (-1, ajeno)), 0)
                    for texto, parte in ((self._pedido(q, k), fallo), (self._no_cambio(q, k), ajeno)):
                        self.libera[texto] = (q, nuevo)
                        igual(parte, 0, {texto})
                    continue
                movido = {}
                if q != DESVIO:
                    movido = self.movidos[q, k] = self._movido(q, k, accion, vigentes, deshecha)
                    if accion.toca:
                        no_mueve, supone, mueve = self._por_defecto(q, k, accion, deshecha, deshechas)
                        self.libera[no_mueve] = (q, nuevo)
                        igual(mueve, 0, {no_mueve, *supone})
                    if deshecha and q not in self.tramos[deshecha][1].toca:
                        vuelve = {f"{q} que vuelve·{k}": 1}
                        self.cero[self._vuelve(q, k)] = queda = suma((1, vuelve), (-1, {f"{q} por intervenir·{deshecha}": 1}))
                        suponer(self._vuelve(q, k), q, nuevo, queda)
                        igual(vuelve, 0, self.no_movido[q, deshecha])
                texto = f"«{q}» sigue igual (tramo {k + 1})"
                suponer(texto, q, nuevo, suma((1, nuevo), (-1, previo), (-1, movido)))
                otro = {} if q == DESVIO or not accion.toca else {no_mueve: (q, k)}
                self.origenes.update({texto: (q, k), **otro})
                self.cero.update(dict.fromkeys({texto, *otro} & {texto, self._no_movio(q, k)}, suma((1, nuevo), (-1, previo))))
            if deshecha:                                    # la que solo deshace otra no cuenta como una más
                deshechas[deshecha] = k
                self.deshace_a[k] = deshecha
                vigentes = [j for j in vigentes if j != deshecha]
            elif accion.toca:
                vigentes = [*vigentes, k]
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

    def _no_cambio(self, q, k):
        return f"«{q}» no cambió por su cuenta (tramo {k + 1})"

    def _ajeno(self, q, k):
        return {f"{q} por su cuenta·{k}": 1}

    def _no_movio(self, q, k):
        return f"la intervención no movió «{q}» (tramo {k + 1})"

    def _vuelve(self, q, k):
        return f"«{q}» vuelve atrás al deshacer la intervención (tramo {k + 1})"

    def _por_defecto(self, q, k, accion, deshecha, deshechas):
        """Se supone que intervenir no mueve q. Si una intervención parecida, ya deshecha, lo movió: repetirla lo mueve
        igual, siempre que aquello hubiera vuelto atrás; con otra sobre lo mismo, no se sabe cuánto.
        Devuelve qué se supone, qué más hay que suponer para eso, y lo que entonces vale cero."""
        mueve = {f"{q} por intervenir·{k}": 1}
        self.no_movido[q, k] = {self._no_movio(q, k)}
        antes = [j for j in deshechas if accion.toca & self.tramos[j][1].toca and q not in self.tramos[j][1].toca]
        if not antes or deshecha:
            return self._no_movio(q, k), (), mueve
        iguales = [j for j in antes if accion == self.tramos[j][1]]
        j = (iguales or antes)[-1]
        if iguales:
            repite, volvio = f"repetir la intervención mueve «{q}» lo mismo (tramo {k + 1})", self._vuelve(q, deshechas[j])
            self.no_movido[q, k] = {repite, volvio, *self.no_movido[q, j]}
            return (repite, {volvio},
                    suma((1, mueve), (-1, {f"{q} por intervenir·{j}": 1})))
        otro_tanto = {f"{q} por intervenir·{j}·{k}": 1}
        self.ecuaciones.append((otro_tanto, frozenset(self.no_movido[q, j])))
        self.no_movido[q, k] = {self._no_movio(q, k), *self.no_movido[q, j]}
        return self._no_movio(q, k), (), suma((1, mueve), (-1, otro_tanto))

    def _movido(self, q, k, accion, vigentes, deshecha):
        """Cuánto cambia q en el tramo k por efecto indirecto de las intervenciones.

        Lo que una intervención movió se queda mientras ella siga, y al deshacerla se supone que vuelve atrás; retirar ese
        supuesto es un daño que no se revierte. Si se la lleva más lejos, no se sabe cuánto más moverá.
        """
        partes = [(1, {f"{q} por intervenir·{k}": 1})] if accion.toca and q not in accion.toca else []
        for j in vigentes:
            antes = self.tramos[j][1]
            if q in antes.toca or not accion.toca & antes.toca:
                continue
            if j == deshecha:
                partes.append((-1, {f"{q} que vuelve·{k}": 1}))
            else:
                mas = {f"{q} por intervenir·{j}·{k}": 1}
                partes.append((1, mas))
                self.ecuaciones.append((mas, frozenset(self.no_movido[q, j])))
        return suma(*partes)

    def _medible(self, que, k, t):
        """Medir un flujo da su valor de ese momento; para usarlo en todo el tramo hay que suponerlo constante."""
        if que == self.sistema.acumulacion:
            return self._nivel(t, k)
        return {f"{que}·{k}": 1}, frozenset({CONSTANTES})

    def _cantidad(self, nombre, t=None, tramo=None):
        k, s = len(self.tramos) - 1 if tramo is None else tramo, self.sistema
        if nombre in ("lectura", s.acumulacion):
            return self._nivel(self.ahora if t is None else exacto(t), k, medidor=nombre == "lectura")
        if nombre == "balance":
            return self._neto(k), frozenset()
        if nombre == "efecto total":
            return self._efectos(k, True), frozenset()
        lados = {"entrada total": [*s.entradas, ENTRA], "salida total": [*s.salidas, SALE]}
        return {f"{f}·{k}": 1 for f in lados.get(nombre, [nombre])}, frozenset()

    # ---------- inferencia ----------
    def _rango(self, expresion, contexto):
        """Entre qué valores está, si se cumple lo que dice `contexto`. None si ese contexto es contradictorio.

        Si solo se está considerando una acción, contradictorio quiere decir que no podría hacer lo que se supone de ella:
        no se sabe qué haría."""
        clave = (frozenset(expresion.items()), frozenset(contexto))
        if clave not in self._memoria:
            validas = [e for e, supone in self.ecuaciones if supone <= contexto]
            self._memoria[clave] = rango(expresion, validas, self.no_negativas) or ((None, None) if self.hipotetico else None)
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

    def cortas(self):
        """Qué supuestos habría que retirar para que todo cuadre: las formas más cortas. Si no hay contradicción, ninguno.

        Retirar «los flujos son constantes» no deja en su lugar ninguna pieza de este nivel: solo se usa si no hay otra.
        """
        if "cortas" not in self._memoria:
            self._memoria["cortas"] = next(self._formas({CONSTANTES}), None) or next(self._formas(frozenset()))
        return self._memoria["cortas"]

    def _mas_largas(self):
        """Las que cuadran con una falla más que las cortas, y si con más fallas quedan otras. Se busca hasta la primera."""
        if "más largas" not in self._memoria:
            formas = self._formas({CONSTANTES})
            cortas, siguientes = next(formas, None), None
            siguientes = next(formas, None) if cortas else None
            una_mas = bool(siguientes) and len(siguientes[0]) == len(cortas[0]) + 1
            self._memoria["más largas"] = (siguientes, None) if una_mas else ([], bool(siguientes))
            self._siguen = formas
        return self._memoria["más largas"][0]

    def quedan_mas(self):
        """¿Hay explicaciones que pidan dos fallas más, o más? No se examinan ni se listan."""
        otras = self._mas_largas()
        if self._memoria["más largas"][1] is None:
            self._memoria["más largas"] = otras, next(self._siguen, None) is not None
        return self._memoria["más largas"][1]

    def _gemelas(self):
        """Las que cuentan los mismos hechos que una corta con otro origen: {gemela: la corta}, pidan las fallas que pidan.

        No hace falta un límite: solo se retiran supuestos sobre lo que esa explicación ya dice que cambió.
        """
        if "gemelas" not in self._memoria:
            halladas = {}
            for e in self.cortas() if len(self.tramos) > 2 else ():     # con una intervención, cada origen ya cuesta lo mismo
                de_que = {self.libera[s][0] for s in e if s in self.libera}
                ajenos = {s for s in self.supuestos if s not in self.libera or self.libera[s][0] not in de_que}
                for formas in self._formas(ajenos) if e else ():
                    halladas.update({o: e for o in formas if o not in self.cortas() and o not in halladas and self._mismos_hechos(e, o)})
            self._memoria["gemelas"] = halladas
        return self._memoria["gemelas"]

    def explicaciones(self):
        """Todo lo que sigue en pie: las cortas y, con hasta un supuesto más, las que cuentan los mismos hechos con otro origen.

        Entre las que cuentan hechos distintos se prefieren las de menos fallas, y se dice (`alternativas`). Entre las que
        cuentan los mismos hechos ninguna medición podría decidir, ni ahora ni antes: solo repetir la intervención, y cada
        vez la casualidad pide una falla más. Las que ya piden dos o más se declaran aparte (`coincidencias`).
        """
        if self.hipotetico:
            return self.en_pie
        if "explicaciones" not in self._memoria:
            self.hechos = {e: e for e in self.cortas()}             # explicación -> la corta que cuenta los mismos hechos
            self.hechos.update({o: e for o, e in self._gemelas().items() if len(o) < len(e) + COINCIDENCIAS})
            self._memoria["explicaciones"] = list(self.hechos)
        return self._memoria["explicaciones"]

    def coincidencias(self):
        """{historia: cuántas fallas más pide} de las que cuentan los mismos hechos con otro origen y no se dejan en pie."""
        return {o: len(o) - len(e) for o, e in sorted(self._gemelas().items(), key=lambda p: (len(p[0]), sorted(p[0]))) if len(o) >= len(e) + COINCIDENCIAS}

    def _mismos_hechos(self, una, otra):
        """¿Pasó lo mismo en cada flujo y en cada tramo, y solo difieren en quién lo provocó?"""
        que = lambda e: {self.libera[s][0] for s in e if s in self.libera}
        fisicas = [f"{q}·{k}" for q in [*self.sistema.flujos, ENTRA, SALE, DESVIO] for k in range(len(self.tramos))]
        return que(una) == que(otra) and all(
            self._rango({v: 1}, self.supuestos - una) == self._rango({v: 1}, self.supuestos - otra)
            for v in [*fisicas, "nivel", "error fijo"])

    def _sobra(self, explicacion):
        """El supuesto que retira sin que haga falta, o nada. Un cambio que otro tapa exactamente, donde no se ve ningún cambio; o
        un daño que no volvió, cuando sí volvió."""
        return next((s for s in sorted(explicacion) if s in self.cero and self._en_cero(s, self.supuestos - explicacion)), None)

    def _en_cero(self, s, contexto):
        return self._rango(self.cero[s], contexto) == (0, 0)

    def alternativas(self):
        """Las que cuentan otros hechos y también cuadran con una falla más. No se afirman, y descartarlas es un criterio."""
        return [o for o in self._mas_largas() if o not in self.explicaciones()]

    def _formas(self, intocables, sigue=None):
        """Se retira, por turnos, un supuesto de cada contradicción que quede. Primero salen las formas más cortas.

        Con `sigue`, además, un supuesto de cada juego que baste para que eso siga siendo cierto: cómo dejaría de serlo. Ahí una
        falla que hoy vale cero no cuenta, pero con otra que la tape puede dejar de valer cero: se sigue por ese lado."""
        otra_cosa, sigue = sigue is not None, sigue or self._imposible
        nivel, conflictos, cuadran = {frozenset()}, set(), set()
        while nivel:
            nuevas = {r for r in nivel if not sigue(self.supuestos - r)}
            sobra = {r: s for r in nuevas if (s := self._sobra(r))}
            if con_sentido := [r for r in nuevas if r not in sobra]:
                yield sorted(con_sentido, key=sorted)
            if otra_cosa:
                nuevas -= sobra.keys()
            cuadran |= nuevas
            siguiente = set()
            for retirados in nivel - nuevas:
                uno = next((c for c in conflictos if not c & retirados), None)
                if retirados in sobra:
                    uno = _reducir(lambda c: self._en_cero(sobra[retirados], c), self.supuestos - retirados)
                elif uno is None:
                    uno = _reducir(sigue, self.supuestos - retirados)
                    conflictos.add(uno)
                siguiente |= {retirados | {s} for s in uno - intocables}
            nivel = {s for s in siguiente if not any(c <= s for c in cuadran)}

    def _que_cambio(self, explicacion):
        """La explicación sin entrar en si el cambio lo provocó la intervención."""
        return frozenset((self.libera[s][0], s[s.rindex("("):]) if "(tramo" in s else s for s in self.hechos[explicacion])

    def sin_pieza(self):
        return [e for e in self.explicaciones() if CONSTANTES in e]

    def piezas(self, explicacion=None):
        """Lo que hay que agregar al modelo mínimo, con su tamaño: solo aquello en que coinciden las explicaciones en pie."""
        if explicacion is None:
            todas = [self.piezas(e) for e in self.cortas()]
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
        if self.hipotetico:                                 # se mide antes de actuar: lo que se haga después no cuenta
            return self.real._distingue(plan, uno, otro)
        contextos, k = [self.supuestos - uno, self.supuestos - otro], len(self.tramos) - 1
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
            filas.append((self._efectos(len(self.tramos) - 1, False), frozenset()))

        def respuesta(explicacion):
            rangos = [self._rango_en(f, explicacion) for f in filas]
            if any(None in r or r[0] != r[1] for r in rangos):
                return None
            return tuple(rangos)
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
        otra.hipotetico, otra.en_pie, otra.real = True, self.explicaciones(), self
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
        seguras, dudosas, sirve = {}, [], {}
        for nombre, accion in self.sistema.acciones.items():
            yo, condiciones = self._condiciones(nombre, objetivo)
            respuestas = [yo._cumple(condiciones, e) for e in yo.explicaciones()]
            sirve[nombre] = {e for e, r in zip(yo.explicaciones(), respuestas) if r}
            if all(respuestas):
                seguras[nombre] = accion.costo
            elif any(r is not False for r in respuestas):
                planes = yo._planes([c for c, _, _ in condiciones], lambda e: yo._cumple(condiciones, e))
                dudosas += [(accion.costo + sum(self.sistema.costos[q] for q in p), p, accion.costo) for p in planes or ()]
        costo = min(seguras.values(), default=None)
        no_compensa = costo is not None and any(c >= costo and suelta < costo for c, _, suelta in dudosas)
        dudosas = [(c, p) for c, p, _ in dudosas if costo is None or c < costo]
        medir = {p for c, p in dudosas if c == min(dudosas, key=lambda d: d[0])[0]}
        elegidas = [n for n, c in seguras.items() if c == costo]
        return Decision(elegidas, costo, sorted(medir, key=sorted),
                        {e: self._mas_baratas([n for n in sirve if e in sirve[n]]) for e in self.explicaciones()},
                        self._aguanta(elegidas[0], objetivo) if elegidas else {}, no_compensa)

    def _mas_baratas(self, nombres):
        costo = {n: self.sistema.acciones[n].costo for n in nombres}
        return [n for n in nombres if costo[n] == min(costo.values())]

    def _aguanta(self, nombre, objetivo):
        """¿Cumpliría también la acción si hubiera una falla más, con otros hechos? True, False o None si no se puede decir."""
        yo, condiciones = self._condiciones(nombre, objetivo)
        return {o: yo._cumple(condiciones, o) for o in self.alternativas()}

    def segun_fuera(self, historias, objetivo, decision):
        """{historia: (las acciones más baratas si fuera la cierta, ¿cumpliría la elegida?)}."""
        armadas = {n: self._condiciones(n, objetivo) for n in self.sistema.acciones} if historias else {}
        cumple = {h: {n: yo._cumple(c, h) for n, (yo, c) in armadas.items()} for h in historias}
        return {h: (self._mas_baratas([n for n in r if r[n]]), r[decision.acciones[0]] if decision.acciones else None) for h, r in cumple.items()}

    def de_que_depende(self, nombre, objetivo):
        """Supuestos que, si uno solo fuera falso, podrían hacer fracasar la acción. Con cada uno, la medición más barata
        que hoy lo delataría, o None si no hay forma de comprobarlo antes de actuar."""
        yo, condiciones = self._condiciones(nombre, objetivo)
        decisivos = {}
        for e in yo.explicaciones():
            for s in sorted(yo.supuestos - e):
                if yo._cumple(condiciones, e) and not yo._cumple(condiciones, e | {s}):
                    delatan = [q for q in self.sistema.costos if s in self.supuestos and self._delata(q, s, e)]
                    decisivos[s] = min(delatan, key=self.sistema.costos.get, default=None)
        return decisivos

    def _delata(self, que, supuesto, explicacion):
        fila = self._medible(que, len(self.tramos) - 1, self.ahora)
        con, sin = self._rango_en(fila, explicacion), self._rango_en(fila, explicacion | {supuesto})
        return None not in con and con[0] == con[1] and sin != con and sin != (None, None)

    # ---------- qué hizo la intervención ----------
    def _efectos(self, k, total):
        """El cambio de balance que produjo la intervención del tramo k.

        Directo: lo que ella movió el flujo que tocó. Total: además lo que movió de rebote. Lo que cambió por su cuenta no
        cuenta en ninguno de los dos.
        """
        accion, partes = self.tramos[k][1], []
        for q in [*self.sistema.flujos, ENTRA, SALE] if accion.toca else ():     # no tocar nada no tiene efecto
            signo = 1 if q in [*self.sistema.entradas, ENTRA] else -1
            if q in accion.toca:
                partes += [(signo, {f"{q}·{k}": 1}), (-signo, {f"{q}·{k - 1}": 1}), (-signo, self._ajeno(q, k))]
            elif total:
                partes.append((signo, self.movidos[q, k]))
        return suma(*partes)

    def _efecto_en(self, e, k, total):
        return self._rango(self._efectos(k, total), self.supuestos - e)

    def nivel_sin(self, e):
        """El nivel que habría hoy, en una explicación, sin la última intervención."""
        k = len(self.tramos) - 1
        return self._rango(suma((1, self._nivel(self.ahora, k)[0]), (self.tramos[k][0] - self.ahora, self._efectos(k, True))), self.supuestos - e)

    def efecto(self, total=False, tramo=None):
        """Cuánto cambió el balance por la intervención, no cuánto cambió desde que se hizo."""
        k = len(self.tramos) - 1 if tramo is None else tramo - 1
        return _abarca(self._efecto_en(e, k, total) for e in self.explicaciones())

    def cambio_fisico(self, medidor=False):
        """Cuánto cambió de verdad el balance desde la última intervención, lo haya provocado ella o no."""
        k = len(self.tramos) - 1
        cambio = suma((1, self._neto(k, medidor)), (-1, self._neto(k - 1, medidor))), frozenset()
        return _abarca(self._rango_en(cambio, e) for e in self.explicaciones())

    def cambio_registrado(self):
        """Cuánto cambió lo que marca el medidor: si se desvía, no es lo que cambió el balance."""
        return self.cambio_fisico(medidor=True)

    def sin_intervenir(self):
        """El nivel que habría hoy si no se hubiera hecho la última intervención."""
        return _abarca(self.nivel_sin(e) for e in self.explicaciones())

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
