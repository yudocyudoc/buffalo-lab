"""Compara la tabla rápida (`cierre.py`) con el ATMS en problemas pequeños: con una intervención, o ninguna.

    python -m prototipos.nivel0.contra_atms resultado.json carpeta-con-casos [otra carpeta ...] [--azar 200 60000]

No cambia nada del programa ni lo usa nadie más: solo lee lo que responde la tabla y lo pone junto a la referencia.

La tabla rápida mira qué pasa en las explicaciones en pie y con una falla más. La referencia no tiene ese límite: junta
*todos* los conjuntos mínimos de supuestos que sostienen cada afirmación, el logro de la acción y las contradicciones,
y se los da al ATMS de IGC. De ahí se deduce cuántas fallas harían falta para que algo dejara de sostenerse.

Lo que se compara quedó escrito antes de la primera corrida.

Deben coincidir (si no, uno de los dos está mal, `errores`):
  donde      en qué explicaciones se sostiene cada afirmación
  depende    qué supuestos, uno solo, la tumban
  midiendo   si le basta con su propia medición
  decidido   si la acción elegida está asegurada en cada explicación en pie
  testigo    si la tabla dice «no hace falta para actuar», el ATMS halla un mundo donde es falsa y la acción cumple
  en_limite  lo que la tabla da por fuera de duda no cae con una sola falla más, que es el límite que declara
  listado    las explicaciones que lista son todas las formas mínimas de cuadrar, hasta una falla más
  fallas     cuántas fallas más invalidan cada afirmación, y la acción con lo que ya ocurrió. No cuenta una falla que vale cero

Puede perderse (no es un error, es lo que cuesta el límite, `perdidas`):
  explicar   la tabla dice «aguanta una falla más» y con dos fallas más o con más sí cae
  actuar     la respuesta de «hace falta para actuar» cambia si se quita el límite
  ocultas    explicaciones que cuadran con dos fallas más o con más, que la tabla no lista
  gemelas    de esas, las que cuentan los mismos hechos con otro origen y el programa no declara en `coincidencias`
  resiste    la tabla dice «se sostiene aunque falle cualquiera» sin decir cuántas a la vez la tumban

Límite de la comparación: los dos métodos usan las mismas ecuaciones y la misma aritmética (`_rango`). Esto comprueba la
búsqueda, no si las ecuaciones describen bien el recipiente.
"""
from collections import Counter
from fractions import Fraction
from itertools import combinations
import json
from pathlib import Path
import random
import sys
import time

from ..atms import ATMS, Rule
from .cierre import NO, SI, SIN_DECIDIR, AGUANTA, _cantidades, _valores, afirmaciones, cierre, recomendacion
from .correr import abrir, legible, numero
from .nucleo import CONSTANTES, Accion, Investigacion, Objetivo, Sistema, _minimos


# ---------- la referencia ----------
def cortes(conjuntos, permitidos, tope=None):
    """Todas las formas mínimas de quitar algo de cada conjunto (de Reiter), sin límite de tamaño salvo `tope`."""
    formas = {frozenset()}
    for c in sorted(conjuntos, key=lambda c: (len(c & permitidos), sorted(c))):
        tocan = {f for f in formas if f & c}
        nuevas = {f | {s} for f in formas - tocan for s in c & permitidos}
        nuevas = {n for n in nuevas if (tope is None or len(n) <= tope) and not any(t <= n for t in tocan)}
        formas = tocan | {n for n in nuevas if not any(o < n for o in nuevas)}
    return formas


def menor_corte(conjuntos, permitidos):
    """El tamaño de la forma más chica de quitar algo de cada conjunto. None si no hay forma."""
    conjuntos = sorted((frozenset(c & permitidos) for c in conjuntos), key=len)
    if any(not c for c in conjuntos):
        return None

    def alcanza(quitados, quedan):
        falta = next((c for c in conjuntos if not c & quitados), None)
        return falta is None or quedan > 0 and any(alcanza(quitados | {s}, quedan - 1) for s in falta)
    return next(n for n in range(len(permitidos) + 1) if alcanza(frozenset(), n))


class Referencia:
    """Las etiquetas del ATMS para todo lo que afirma la tabla, y para «la acción elegida cumple»."""

    def __init__(self, i, objetivo):
        self.i, self.puestos = i, i.supuestos
        self.quitables = i.supuestos - {CONSTANTES}
        self.contradicciones = i.contradicciones()
        apoyos = {}
        for q, k in _cantidades(i):
            for valor in _valores(i, q, k):
                apoyos["cantidad", q, k, valor] = _minimos(self._sigue(q, k, valor), i.supuestos)
        for s in sorted({s for e in i.explicaciones() for s in e if s in i.origenes and not s.startswith("«")}):
            apoyos["falso", s] = {n - {s} for n in self.contradicciones if s in n}
        elegidas = i.decidir(objetivo).acciones[:1]
        armadas = [i._condiciones(n, objetivo) for n in elegidas or i.sistema.acciones]
        apoyos["accion"] = _minimos(lambda c: i._imposible(c) or all(
            yo._cumple(cond, i.supuestos - c) is bool(elegidas) for yo, cond in armadas), i.supuestos)
        nombre = {clave: repr(clave) for clave in apoyos}
        reglas = [Rule(f"{nombre[c]} #{n}", ("lo observado", *sorted(a)), nombre[c])
                  for c, juegos in apoyos.items() for n, a in enumerate(sorted(juegos, key=sorted))]
        motor = ATMS(set(i.supuestos), {"lo observado"}, reglas, set(self.contradicciones),
                     max_environments=10**6, max_combinations=10**7, max_steps=10**7)
        self.motor, self.nombre = motor, nombre
        self.etiqueta = {c: motor.labels.get(nombre[c], set()) for c in apoyos}
        self.minimas = cortes(self.contradicciones, self.quitables)     # todas las explicaciones, sin límite de fallas
        self.base = min(map(len, self.minimas), default=None)

    def _sigue(self, q, k, valor):
        expresion, supone = self.i._cantidad(q, tramo=k)

        def sigue(contexto):
            r = self.i._rango(expresion, contexto)
            return r is None or supone <= contexto and r == (valor, valor)
        return sigue

    def sostiene(self, clave, quitados):
        return self.motor.supported_in(self.nombre[clave], self.puestos - quitados)

    def criticos(self, clave, e):
        """Los supuestos que están en todos los apoyos que quedan en esa explicación."""
        dentro = [a for a in self.etiqueta[clave] if a <= self.puestos - e]
        return frozenset.intersection(*dentro) - {CONSTANTES} if dentro else frozenset()

    def fallas_para_tumbar(self, clave):
        """Cuántas fallas más que la explicación más corta hacen falta para que deje de sostenerse."""
        n = menor_corte([*self.contradicciones, *self.etiqueta[clave]], self.quitables)
        return None if n is None else n - self.base

    def fallas_con_efecto(self, clave):
        """Lo mismo, sin contar las historias con una falla que vale cero: la intervención «movió» un flujo que no se movió."""
        juntos = [*self.contradicciones, *self.etiqueta[clave]]
        for n in range(menor_corte(juntos, self.quitables) or 0, len(self.quitables) + 1):
            if any(not self.i._sobra(m.union(mas)) for m in cortes(juntos, self.quitables, tope=n)
                   for mas in combinations(sorted(self.quitables - m), n - len(m))):
                return n - self.base

    def fallas_y_la_accion_sigue(self, clave):
        """Lo mismo, pero con la acción todavía asegurada. None si nunca: entonces la afirmación hace falta para actuar."""
        juntos = [*self.contradicciones, *self.etiqueta[clave]]
        tamanos = [menor_corte(juntos, self.quitables - a) for a in self.etiqueta["accion"]]
        return min((n - self.base for n in tamanos if n is not None), default=None)


# ---------- la comparación ----------
def comparar(i, objetivo):
    antes = time.perf_counter()
    filas, fin, final = afirmaciones(i, objetivo), cierre(i, objetivo), recomendacion(i, objetivo)
    rapida = time.perf_counter() - antes
    i._memoria = {k: v for k, v in i._memoria.items() if isinstance(k, str)}       # que el ATMS no aproveche lo ya calculado
    en_pie, listadas = i.explicaciones(), [*i.explicaciones(), *i.alternativas()]
    salida = {"supuestos": len(i.supuestos), "afirmaciones": len(filas), "errores": [], "perdidas": [], "segundos": {"rapida": rapida}}
    if i.sin_pieza():
        if cortes(i.contradicciones(), i.supuestos - {CONSTANTES}):
            salida["errores"].append({"tipo": "listado", "detalle": "la tabla dice que ninguna pieza alcanza y el ATMS halla una"})
        return salida
    antes = time.perf_counter()
    r = Referencia(i, objetivo)
    salida["segundos"]["atms"] = time.perf_counter() - antes
    error = lambda tipo, detalle: salida["errores"].append({"tipo": tipo, "detalle": detalle})
    pierde = lambda tipo, **datos: salida["perdidas"].append({"tipo": tipo, **datos})

    claves = [c for c in r.etiqueta if c != "accion"]
    if len(claves) != len(filas):
        raise AssertionError("Las filas de la tabla y las de la referencia no son las mismas")
    decidido = all(r.sostiene("accion", e) for e in en_pie)
    salida["fallas_para_que_la_accion_no_este_asegurada"] = r.fallas_para_tumbar("accion") if decidido else None
    for clave, fila in zip(claves, filas):
        texto, estado, actuar, explicar = fila["afirmacion"], fila["estado"], fila["para_actuar"], fila["para_explicar"]
        donde = [e for e in en_pie if r.sostiene(clave, e)]
        dice = f"en {len(donde)} de {len(en_pie)} explicaciones" if len(donde) < len(en_pie) else None
        if (estado if estado.startswith("en ") else None) != dice:
            error("donde", f"{texto}: tabla «{estado}», ATMS «{dice}»")
        if clave[0] == "cantidad" and dice is None:
            _, q, k, _ = clave
            suyas = {f"la medición {n} («{q}») es exacta" for n, (que, j, _, _) in enumerate(i.medidas, 1) if (que, j) == (q, k)}
            midiendo = bool(suyas) and r.sostiene(clave, i.supuestos - suyas - {CONSTANTES})
            if midiendo != (estado == "medida"):
                error("midiendo", f"{texto}: tabla «{estado}», ATMS {midiendo}")
            criticos = sorted(frozenset().union(*(r.criticos(clave, e) for e in en_pie)))
            if not midiendo:
                debe = f"deducida; depende de: {'; '.join(criticos)}" if criticos else "deducida; se sostiene aunque falle cualquiera de sus supuestos"
                if estado != debe:
                    error("depende", f"{texto}: tabla «{estado}», ATMS «{debe}»")
        cae = r.fallas_para_tumbar(clave)
        if (cuenta := fila["invalida"]["fallas_mas"]) != (exacta := r.fallas_con_efecto(clave)):
            error("fallas", f"{texto}: la tabla dice {cuenta} y el ATMS {exacta}")
        if dice is None and estado.endswith("cualquiera de sus supuestos"):
            juntas = min((n for n in (menor_corte([a for a in r.etiqueta[clave] if a <= r.puestos - e], r.quitables) for e in en_pie)
                          if n is not None), default=None)
            pierde("resiste", afirmacion=texto, fallas_a_la_vez=juntas, apoyos=len(r.etiqueta[clave]))
        if explicar == AGUANTA:
            if cae is not None and cae < 2:
                error("en_limite", f"{texto}: tabla «aguanta una falla más» ({estado}); en el ATMS cae con {cae} falla(s) más")
            elif cae is not None:
                pierde("explicar", afirmacion=texto, fallas_mas=cae)
        elif cae is None:
            error("en_limite", f"{texto}: la tabla la pone en duda y en el ATMS no cae nunca")
        if (actuar == SIN_DECIDIR) != (not decidido):
            error("decidido", f"{texto}: tabla «{actuar}», ATMS decidido={decidido}")
        elif decidido:
            sigue = r.fallas_y_la_accion_sigue(clave)
            exacta = SI if sigue is None else NO
            if actuar == NO and exacta == SI:
                error("testigo", f"{texto}: la tabla dice que no hace falta y el ATMS no halla cómo prescindir de ella")
            elif actuar != NO and sigue is not None and sigue < 2:
                error("en_limite", f"{texto}: tabla para actuar «{actuar}»; en el ATMS puede ser falsa y la acción cumplir con {sigue} falla(s) más")
            elif actuar != exacta:
                pierde("actuar", afirmacion=texto, tabla=actuar, atms=exacta, fallas_mas=sigue)

    if (final is None) == decidido:
        error("decidido", f"la recomendación es {final and final['afirmacion']} y en el ATMS decidido={decidido}")
    elif final:
        cuenta = final["invalida"].get("fallas_mas_en_lo_ya_ocurrido", final["invalida"]["fallas_mas"])
        if cuenta != (exacta := r.fallas_con_efecto("accion")):
            error("fallas", f"{final['afirmacion']}: la tabla dice {cuenta} y el ATMS {exacta}")
        salida["fallas_reales_para_que_la_accion_no_este_asegurada"] = exacta
    cercanas = {m for m in r.minimas if len(m) <= r.base + 1 and not i._sobra(m)}
    if cercanas != set(listadas):
        error("listado", f"{len(cercanas)} en el ATMS y {len(listadas)} en la tabla")
    lejanas = [m for m in r.minimas if len(m) > r.base + 1 and not i._sobra(m)]
    if lejanas:
        cumple = Counter(r.sostiene("accion", m) for m in lejanas) if decidido else {}
        pierde("ocultas", por_fallas_mas={str(n): c for n, c in sorted(Counter(len(m) - r.base for m in lejanas).items())}, la_accion_no_asegurada=cumple.get(False, 0))
    gemelas = [m for m in lejanas if m not in i.coincidencias() and any(i._mismos_hechos(e, m) for e in en_pie)]
    if gemelas:
        pierde("gemelas", cuantas=len(gemelas), cierre_para_explicar=fin["explicar"]["razones"])
    return salida


# ---------- los problemas ----------
def prefijos(caso, tramos=2):
    """El mismo caso tras cada paso, mientras no pase de una intervención."""
    caso = {k: v for k, v in caso.items() if not k.startswith("_")}
    i, objetivo = abrir(caso)
    yield "inicio", i, objetivo
    for n, paso in enumerate(caso.get("pasos", ()), 1):
        if "medir" in paso:
            i.medir(paso["medir"], numero(paso["valor"]))
        elif "aplicar" in paso and len(i.tramos) < tramos:
            i.aplicar(paso["aplicar"])
            for t, v in paso["lecturas"]:
                i.leer(numero(t), numero(v))
        else:
            return
        yield f"paso {n}", i, objetivo


FALLAS = ("otra salida desde antes", "otra entrada desde antes", "medidor con error fijo", "medidor que se desvía desde antes",
          "aparece otra salida", "aparece otra entrada", "cambia la entrada", "cambia el desagüe", "el ajuste queda corto",
          "el medidor empieza a desviarse", "una medición mal")


def al_azar(semilla):
    """Un recipiente con cero, una, dos o tres fallas a la vez, y las mediciones que toque."""
    azar = random.Random(semilla)
    entrada, desague = azar.randint(3, 9), azar.randint(3, 9)
    fallas = azar.sample(FALLAS, azar.choice((0, 1, 1, 2, 2, 3)))
    tamano = {f: azar.randint(1, 2) for f in fallas}
    ajuste = {azar.choice(("entrada", "desagüe")): azar.choice((-2, -1, 1, 2))}
    acciones = {"M": Accion(0), "A": Accion(4, ajuste), "B": Accion(6, {"entrada": azar.choice((1, 2, 3))}),
                "C": Accion(3, {"desagüe": azar.choice((1, 2, 3))}), "D": Accion(5, {"desagüe": -azar.choice((1, 2, 3))})}
    f = lambda nombre: tamano.get(nombre, 0)
    antes = {"entrada": entrada, "desagüe": desague, "+": f(FALLAS[1]), "-": f(FALLAS[0]), "desvio": f(FALLAS[3])}
    despues = {"entrada": entrada + ajuste.get("entrada", 0) + f(FALLAS[6]), "desagüe": desague + ajuste.get("desagüe", 0) + f(FALLAS[7]),
               "+": antes["+"] + f(FALLAS[5]), "-": antes["-"] + f(FALLAS[4]), "desvio": antes["desvio"] - f(FALLAS[9])}
    if FALLAS[8] in fallas:
        (q, c), = ajuste.items()
        despues[q] -= Fraction(c, 2)
    neto = lambda x: x["entrada"] + x["+"] - x["desagüe"] - x["-"]
    nivel = azar.randint(80, 120)
    marca = lambda t: (nivel + min(t, 6) * neto(antes) + max(t - 6, 0) * neto(despues),
                       f(FALLAS[2]) + min(t, 6) * antes["desvio"] + max(t - 6, 0) * despues["desvio"])
    i = Investigacion(Sistema("agua", ["entrada"], ["desagüe"], {"agua": 1, "entrada": 2, "desagüe": 2}, acciones, 250),
                      [(t, sum(marca(t))) for t in (0, 2, 6)])
    pendientes = [(q, momento) for momento in (0, 1) for q in ("agua", "entrada", "desagüe") if azar.random() < .6]
    mala = azar.choice(pendientes) if FALLAS[10] in fallas and pendientes else None
    for momento, x in enumerate((antes, despues)):
        if momento:
            i.aplicar("A")
            for t in (7, 9, 10):
                i.leer(t, sum(marca(t)))
        for q, m in pendientes:
            if m == momento:
                i.medir(q, (marca((6, 10)[m])[0] if q == "agua" else x[q]) + ((q, m) == mala) * f(FALLAS[10]))
    return sorted(fallas), i, Objetivo(0, 0, 5)


def principal(argumentos):
    destino, *resto = argumentos
    azar = [int(x) for x in resto[resto.index("--azar") + 1:]] if "--azar" in resto else (0, 0)
    carpetas = resto[:resto.index("--azar")] if "--azar" in resto else resto
    problemas = {}
    for carpeta in carpetas:
        for archivo in sorted(Path(carpeta).glob("*.json")):
            for paso, i, objetivo in prefijos(json.loads(archivo.read_text(encoding="utf-8"))):
                problemas[f"{archivo.stem}, {paso}"] = comparar(i, objetivo)
    for semilla in range(azar[1], azar[1] + azar[0]):
        fallas, i, objetivo = al_azar(semilla)
        problemas[f"azar {semilla}"] = {"fallas_puestas": fallas, **comparar(i, objetivo)}
    Path(destino).write_text(json.dumps(legible(problemas), ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    principal(sys.argv[1:])
