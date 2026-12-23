"""Generador de problemas de nivel 0 y su respuesta correcta, sin usar el programa que se examina.

No importa nada de `prototipos`. El mundo avanza minuto a minuto sumando y restando; las respuestas salen de fórmulas
cerradas que se comprueban a mano (están escritas junto a cada una). El programa examinado resuelve por otro camino:
sistemas de ecuaciones con supuestos.
"""
from dataclasses import dataclass
from fractions import Fraction as F
from random import Random


@dataclass
class Problema:
    entradas: list
    salidas: list
    flujos: dict                # la verdad del primer tramo; el programa no la recibe
    inicio: F
    lecturas: list
    costos: dict
    acciones: dict              # nombre: (costo, {flujo: cambio}, {flujo: valor fijo})
    horizonte: int
    suceso: tuple = ("nada", None, F(0))    # lo que ocurre al actuar: (clase, flujo, tamaño)
    nombre: str = "nivel"


def balance(flujos, entradas):
    return sum((v if f in entradas else -v) for f, v in flujos.items())


def con_accion(flujos, accion):
    _, cambia, fija = accion
    return {f: fija.get(f, v + cambia.get(f, 0)) for f, v in flujos.items()}


def generar(semilla):
    azar = Random(semilla)
    octavos = lambda a, b: F(azar.randint(8 * a, 8 * b), 8)
    entradas = [f"e{i}" for i in range(azar.randint(1, 2))]
    salidas = [f"s{i}" for i in range(azar.randint(1, 2))]
    flujos = {f: octavos(1, 9) for f in entradas + salidas}
    inicio, paso, n = octavos(400, 600), azar.randint(1, 3), azar.randint(3, 6)
    b = balance(flujos, entradas)
    lecturas = [(i * paso, inicio + b * i * paso) for i in range(n)]
    costos = dict(zip(["nivel"] + entradas + salidas, map(F, azar.sample(range(1, 20), 1 + len(flujos)))))
    precios = azar.sample(range(1, 40), 5)
    acciones = {"nada": (F(0), {}, {})}
    for i, precio in enumerate(precios):
        f = azar.choice(list(flujos))
        # Una de las cinco deja el balance justo en cero cuando ese flujo lo permite.
        justo = -b if f in entradas else b
        cambio = justo if i == 0 else octavos(-4, 4)
        acciones[f"a{i}"] = (F(precio), {}, {f: F(0)}) if i == 4 else (F(precio), {f: cambio}, {})
    return Problema(entradas, salidas, flujos, inicio, lecturas, costos, acciones, azar.randint(4, 12))


def minimo_posible(p, flujo):
    """Con el balance b conocido y flujos no negativos: si es el único de su lado, vale al menos lo que b obliga; si
    comparte su lado con otro, puede ser cero. Por arriba no hay tope."""
    b = balance(p.flujos, p.entradas)
    lado, obliga = (p.entradas, b) if flujo in p.entradas else (p.salidas, -b)
    return max(F(0), obliga) if len(lado) == 1 else F(0)


def medicion_mas_barata(p):
    """Una ecuación (el balance) y n flujos: hay que medir n - 1, así que se ahorra el más caro."""
    precios = {f: p.costos[f] for f in p.flujos}
    caro = max(precios, key=precios.get)
    return frozenset(precios) - {caro}


def mejor_accion(p, cambio_min, cambio_max):
    """Con todo conocido: se calcula el balance de cada acción y se toma la más barata de las que cumplen."""
    cumplen = {}
    for nombre, accion in p.acciones.items():
        nuevos = con_accion(p.flujos, accion)
        if min(nuevos.values()) < 0:
            continue
        cambio = balance(nuevos, p.entradas) * p.horizonte
        nivel = p.lecturas[-1][1] + cambio
        if (cambio_min is None or cambio >= cambio_min) and (cambio_max is None or cambio <= cambio_max) and nivel >= 0:
            cumplen[nombre] = accion[0]
    if not cumplen:
        return None, frozenset()
    menor = min(cumplen.values())
    return menor, frozenset(n for n, c in cumplen.items() if c == menor)


def provocar(p, nombre_accion, semilla):
    """Al aplicar la acción ocurre, a la vez, una sola cosa que nadie declaró. Devuelve el problema con ese suceso."""
    azar = Random(semilla)
    clase = azar.choice(["nada", "flujo", "otra_salida", "otra_entrada", "medidor"])
    esperados = con_accion(p.flujos, p.acciones[nombre_accion])
    flujo, tamano = None, F(azar.randint(1, 16), 8)
    if clase == "flujo":
        flujo = azar.choice(list(esperados))
        if azar.random() < 0.5 and esperados[flujo] - tamano >= 0:
            tamano = -tamano
    elif clase == "medidor" and azar.random() < 0.5:
        tamano = -tamano
    p.suceso = (clase, flujo, F(0) if clase == "nada" else tamano)
    return p


def mundo(p, nombre_accion, minutos):
    """Avanza de minuto en minuto. Devuelve lo que marca el medidor y lo que daría cada medición independiente."""
    clase, flujo, tamano = p.suceso
    reales = con_accion(p.flujos, p.acciones[nombre_accion])
    if clase == "flujo":
        reales[flujo] += tamano
    t0, nivel = p.lecturas[-1]
    desvio, marcas = F(0), []
    for minuto in range(1, minutos + 1):
        for f in p.entradas:
            nivel += reales[f]
        for f in p.salidas:
            nivel -= reales[f]
        nivel += tamano if clase == "otra_entrada" else -tamano if clase == "otra_salida" else 0
        desvio += tamano if clase == "medidor" else 0
        marcas.append((t0 + minuto, nivel + desvio))
    return marcas, {**reales, p.nombre: nivel}


def explicaciones_posibles(p, nombre_accion):
    """Qué cambio único produce la diferencia d entre la pendiente vista y la esperada:
    una entrada sube d (si no queda negativa), una salida baja d (ídem), una entrada nueva si d > 0, una salida nueva
    si d < 0, o el medidor que se desvía d por minuto."""
    clase, flujo, tamano = p.suceso
    signo = {"nada": 0, "medidor": 1, "otra_entrada": 1, "otra_salida": -1,
             "flujo": 1 if flujo in p.entradas else -1}[clase]
    d = signo * tamano
    if d == 0:
        return {}
    esperados = con_accion(p.flujos, p.acciones[nombre_accion])
    posibles = {f: v + (d if f in p.entradas else -d) for f, v in esperados.items()}
    posibles = {("flujo", f): v for f, v in posibles.items() if v >= 0}
    posibles[("otra_entrada", None) if d > 0 else ("otra_salida", None)] = abs(d)
    posibles[("medidor", None)] = d
    return posibles


def atribucion(p, nombre_accion):
    """(efecto directo, efecto total, cambio observado) del balance, cada uno de menor a mayor.

    La acción pidió mover el balance m; además cambió d por algo que nadie declaró. Se observa m + d. Si d ocurrió en el
    mismo flujo que se tocó, no se sabe si fue parte de la acción; si ocurrió en otro lado, el directo es m y el total, m
    o m + d según si la acción lo provocó. El desvío del medidor no mueve el agua: d = 0. Una acción que no mueve nada no
    tiene efecto."""
    clase, flujo, tamano = p.suceso
    m = balance(con_accion(p.flujos, p.acciones[nombre_accion]), p.entradas) - balance(p.flujos, p.entradas)
    d = {"nada": 0, "medidor": 0, "otra_entrada": tamano, "otra_salida": -tamano,
         "flujo": tamano if flujo in p.entradas else -tamano}[clase]
    tocados = {f for f, c in p.acciones[nombre_accion][1].items() if c}
    juntos = (min(m, m + d), max(m, m + d)) if tocados else (0, 0)
    return juntos if flujo in tocados else (m, m), juntos, (m + d, m + d)


def costo_de_aclarar(p, nombre_accion):
    """Cada sospechoso medible se confirma o se descarta con su propia medición, de la más barata a la más cara, y se
    para al dar con el culpable. La entrada o salida no declarada no se mide: se llega a ella descartando todo lo demás."""
    clase, flujo, _ = p.suceso
    posibles = explicaciones_posibles(p, nombre_accion)
    medible = {p.nombre if c == "medidor" else f: p.costos[p.nombre if c == "medidor" else f]
               for c, f in posibles if c in ("flujo", "medidor")}
    culpable = p.nombre if clase == "medidor" else flujo
    gasto = F(0)
    for que in sorted(medible, key=medible.get):
        gasto += medible[que]
        if que == culpable:
            break
    return gasto


@dataclass
class Historia:
    acciones: dict              # nombre: (costo, {flujo: cambio})
    lecturas: list              # por tramo: antes, con la intervención, deshecha
    medidas: list               # por tramo, lo que daría medir cada cosa al final
    efecto_total: tuple         # de la primera intervención, de menor a mayor
    mejores: frozenset          # las más baratas que dejan el nivel quieto sea quien sea el culpable
    mejores_segun: set          # las más baratas en cada origen posible


def historia(semilla):
    """Salen m más de lo que entra. Se baja la salida en m, a la vez algo mueve el balance d, y luego se deshace.

    Se simula una sola historia, pero siempre hay otra que marca lo mismo minuto a minuto: si lo que apareció sigue ahí,
    pudo ser ajeno o un daño que no se revierte; si se fue, pudo provocarlo la intervención o terminar solo. Por eso el
    efecto total está entre m y m + d. Hoy el balance es B = -m + d si sigue, o -m si se fue. Volver a bajar la salida da
    B + m si fue ajeno; B + m + d si lo provocó y volvía atrás; y no se sabe si dejó un daño. Subir la entrada x da B + x.
    Subir más la salida da B - m si fue ajeno, que nunca es cero cuando m > 0 y B no es m; si no, no se sabe.
    """
    azar = Random(semilla)
    medios = lambda a, b: F(azar.randint(2 * a, 2 * b), 2)
    a, m, s = medios(5, 9), medios(1, 4), medios(1, 4)
    donde, sigue = azar.choice(["otra salida", "otra entrada", "a sube", "a baja"]), azar.random() < 0.5
    d = s if donde in ("otra entrada", "a sube") else -s
    en_a = d if donde.startswith("a ") else 0
    nivel, t, lecturas, medidas = medios(400, 600), 0, [], []
    for salida, oculto in ((a + m, 0), (a, d), (a + m, d if sigue else 0)):
        marcas = [(t, nivel)] if t == 0 else []
        for _ in range(3):
            nivel, t = nivel + 2 * (a + oculto - salida), t + 2
            marcas.append((t, nivel))
        lecturas.append(marcas)
        medidas.append({"agua": nivel, "a": a + (en_a if oculto else 0), "b": salida})
    hoy, x = -m + (d if sigue else 0), medios(1, 6)
    precios = azar.sample(range(1, 30), 4)
    acciones = {"mantener": (0, {}), "actuar": (precios[0], {"b": -m}), "deshacer": (precios[1], {"b": m}),
                "a justo": (precios[2], {"a": -hoy}), "a otro": (precios[3], {"a": x})}
    comunes = {"mantener": hoy, "a justo": 0, "a otro": hoy + x}
    ajeno = {**comunes, "actuar": hoy + m, "deshacer": hoy - m}
    provocado = dict(comunes) if sigue else {**comunes, "actuar": hoy + m + d}

    def baratas(*mundos):
        sirven = [n for n in acciones if all(w.get(n) == 0 for w in mundos)]
        return frozenset(n for n in sirven if acciones[n][0] == min(acciones[q][0] for q in sirven))
    return Historia(acciones, lecturas, medidas, (min(m, m + d), max(m, m + d)), baratas(ajeno, provocado),
                    {baratas(ajeno), baratas(provocado)})


def fallas_que_cuadran(ecuaciones, supuestos, cuantas, no_negativas):
    """Fuerza bruta: retira cada combinación de `cuantas` ecuaciones supuestas y mira si lo demás tiene solución.

    Cada ecuación es ({incógnita: coeficiente}, valor). Devuelve {fallas: valores}; exige que la solución sea única."""
    from itertools import combinations
    cuadran = {}
    for fuera in combinations(supuestos, cuantas):
        filas = [(dict(x), F(v)) for x, v in [*ecuaciones, *(e for s, e in supuestos.items() if s not in fuera)]]
        resueltas, libres = [], []
        for q in sorted({q for x, _ in filas for q in x}):
            pivote = next((f for f in filas if f[0].get(q)), None)
            if pivote is None:
                libres.append(q)
                continue
            filas.remove(pivote)
            x, v = {r: c / F(pivote[0][q]) for r, c in pivote[0].items()}, pivote[1] / pivote[0][q]
            quitar = lambda f: ({r: f[0].get(r, 0) - f[0].get(q, 0) * x.get(r, 0) for r in {*f[0], *x}}, f[1] - f[0].get(q, 0) * v)
            filas, resueltas = [quitar(f) for f in filas], [(p, *quitar((y, w))) for p, y, w in resueltas] + [(q, x, v)]
        valores = {q: v for q, _, v in resueltas}
        if any(v for _, v in filas):
            continue
        if libres:
            raise ValueError(f"Sin {fuera} quedan libres {libres}")
        if all(valores[q] >= 0 for q in no_negativas):
            cuadran[frozenset(fuera)] = valores
    return cuadran
