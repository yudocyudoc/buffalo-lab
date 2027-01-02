"""Jornada: modelo mínimo de dinámica de sistemas dentro de un día, en minutos.

Dos acumulaciones, con unidades distintas:

    llegan --> [grupos en caja] --cobro--> x pedidos/grupo --> [pedidos en barra] --> entregados
       \\-> no entran   \\-> abandonan

La capacidad limita los dos flujos de salida. El flujo no es min(capacidad, lo que hay): crece con lo acumulado y se
satura, porque con llegadas al azar hay fila aunque en promedio sobre capacidad. La curva sale de invertir el número
medio en un sistema de c puestos (aproximación de Sakasegawa) y usarlo como flujo de un stock, que es la aproximación
fluida puntual de Wang, Tipper y Banerjee. `curva="minimo"` da la versión sin azar, para comparar.

Quien decide irse lo hace de dos maneras, y dejan huella distinta:
- mira desde la puerta la fila y los pedidos que nadie ha empezado, y no entra: ningún registro lo ve;
- entra, se forma y se va si la fila tarda: queda una entrada sin ticket.
"""
from dataclasses import dataclass

import numpy as np

DT = 0.5           # minutos; con 0.1 los resultados no cambian
BLOQUE = 15        # minutos por bloque de datos


@dataclass(frozen=True)
class Parametro:
    minimo: float
    maximo: float
    unidad: str
    log: bool
    que: str


# Ninguno está medido de entrada: son rangos amplios de partida, por juicio. Una observación los estrecha.
PARAMETROS = {
    "cobro": Parametro(0.4, 2.5, "min/grupo por persona en caja", True, "tiempo de cobrar a un grupo"),
    "preparacion": Parametro(0.4, 4.0, "min/pedido por persona en barra", True, "tiempo de preparar un pedido"),
    "puestos_barra": Parametro(1, 4, "personas que pueden preparar a la vez", False, "límite del equipo y del espacio"),
    "paciencia": Parametro(3, 60, "min", True, "espera que hace irse al 63 % de los grupos"),
    "miran": Parametro(0, 1, "fracción de los grupos", False, "deciden desde la puerta, sin entrar"),
    "personas_grupo": Parametro(1.0, 2.6, "personas que entran por ticket, sin espera", True, "tamaño de grupo y entradas que no compran"),
    "personas_pico": Parametro(0.85, 1.4, "razón", True, "cuánto cambia lo anterior en el pico por razones ajenas a la fila"),
    "azar": Parametro(0.4, 1.2, "múltiplo", False, "cuánta fila añade el azar; también cubre el error de la aproximación"),
    "ritmo_nuevo": Parametro(0.5, 1.0, "fracción del ritmo normal", False, "lo que rinde alguien recién llegado"),
}
FORMA = 2.0            # la probabilidad de irse crece con el cuadrado de la espera: casi nadie se va en el primer minuto
VAR_COBRO = 0.625      # (1 + cv²)/2 con llegadas al azar y cv de 0.5 en el cobro
CV2_PREPARACION = 0.25
K = 96                 # puntos de la tabla de utilización


def _tabla(puestos, variacion):
    """Utilización en función de lo acumulado, una fila por juego de parámetros. Entrada: z = x / (x + puestos)."""
    r = np.concatenate([np.linspace(0, 0.9, 60), 1 - np.geomspace(0.1, 1e-4, 80)[1:]])
    z = np.linspace(0, 1, K, endpoint=False)
    juntos = np.column_stack([puestos, variacion])
    unicos, donde = np.unique(juntos, axis=0, return_inverse=True)
    filas = np.empty((len(unicos), K + 1))
    for i, (c, v) in enumerate(unicos):
        L = c * r + v * r ** np.sqrt(2 * (c + 1)) / (1 - r)
        filas[i, :K] = np.interp(z / (1 - z) * c, L, r)
        filas[i, K] = 1
    return filas[np.ravel(donde)]


def _utiliza(tabla, x, puestos, fila):
    z = x / (x + puestos) * K
    i = np.minimum(z.astype(int), K - 1)
    a = tabla[fila, i]
    return a + (tabla[fila, i + 1] - a) * (z - i)


def simular(p, llegan, personal, lote=1.4, curva="azar", serie=False, dt=DT, remotos=None):
    """Simula N juegos de parámetros durante la misma jornada.

    p: {parámetro: (N,)}; llegan: (N, bloques) o (bloques,), grupos por minuto que llegan hasta la puerta.
    personal: {"caja", "barra", "caja_nuevo", "barra_nuevo"}: (bloques,) personas por bloque de 15 minutos.
    lote: pedidos por grupo al cuadrado, en promedio, entre pedidos por grupo (dispersión de lo que entra a barra).
    p["pedidos_grupo"] es una conversión medida, no un parámetro libre.
    remotos: (bloques,) pedidos por bloque que entran directo a la barra, sin pasar por la puerta, la fila ni la caja.
    Devuelve grupos, pedidos y minutos por bloque: (N, bloques).
    """
    p = {k: np.atleast_1d(np.asarray(v, float)) for k, v in p.items()}
    N = max(len(v) for v in p.values())
    p = {k: np.broadcast_to(v, (N,)) for k, v in p.items()}
    llegan = np.broadcast_to(np.atleast_2d(llegan), (N, np.shape(llegan)[-1]))
    B = llegan.shape[1]
    pasos = int(BLOQUE / dt)
    fila_i = np.arange(N)
    nada = np.zeros(B)
    nuevo, azar = p.get("ritmo_nuevo", np.ones(N)), p.get("azar", np.ones(N))
    G, Q = np.zeros(N), np.zeros(N)       # stocks: grupos en caja (formados y pagando) y pedidos en barra
    nombres = ("llegan", "no_entran", "abandonan", "pagan", "pedidos", "entregan", "formados", "en_caja", "pendientes",
               "en_cola", "espera_fila", "espera_barra", "uso_caja", "uso_barra", "manos_barra")
    out = {k: np.zeros((N, B)) for k in nombres}
    traza = {"grupos": [], "pedidos": []} if serie else None
    tablas = {}
    for j in range(B):
        c = personal["caja"][j] + personal.get("caja_nuevo", nada)[j] * nuevo
        b = np.minimum(personal["barra"][j] + personal.get("barra_nuevo", nada)[j] * nuevo, p["puestos_barra"])
        out["manos_barra"][:, j] = b
        clave = (personal["caja"][j], personal["barra"][j], personal.get("caja_nuevo", nada)[j], personal.get("barra_nuevo", nada)[j])
        if clave not in tablas:
            tablas[clave] = (_tabla(np.maximum(c, 1e-6), azar * VAR_COBRO),
                             _tabla(np.maximum(b, 1e-6), azar * (lote + CV2_PREPARACION) / 2))
        tc, tb = tablas[clave]
        for _ in range(pasos):
            if curva == "azar":
                uc = np.where(c > 0, _utiliza(tc, G, np.maximum(c, 1e-6), fila_i), 0)
                ub = np.where(b > 0, _utiliza(tb, Q, np.maximum(b, 1e-6), fila_i), 0)
            else:
                uc, ub = np.minimum(G / np.maximum(c, 1e-6), 1), np.minimum(Q / np.maximum(b, 1e-6), 1)
            pagan = np.minimum(c * uc / p["cobro"], G / dt)
            entregan = np.minimum(b * ub / p["preparacion"], Q / dt)
            formados, esperan = np.maximum(G - c * uc, 0), np.maximum(Q - b * ub, 0)
            espera = formados / np.maximum(pagan, 1e-9)                    # ley de Little, en minutos
            # lo que falta para que empiecen a atenderlo. Lo que ya se está preparando no cuenta: dos personas no acaban antes un pedido
            # empezado, y contarlo hacía creer que otra persona recupera clientes donde casi nadie espera
            se_ve = formados * p["cobro"] / np.maximum(c, 1e-6) + esperan * p["preparacion"] / np.maximum(b, 1e-6)
            no_entran = llegan[:, j] * p["miran"] * -np.expm1(-(se_ve / p["paciencia"]) ** FORMA)
            # quienes entran a la fila pueden abandonar si la espera en caja supera su paciencia
            abandonan = np.minimum(pagan * (espera / p["paciencia"]) ** FORMA, formados / dt)
            quedan = np.maximum(G / dt - pagan, 0)
            abandonan = np.minimum(abandonan, quedan)
            pedidos = pagan * p["pedidos_grupo"]
            for k, v in (("llegan", llegan[:, j]), ("no_entran", no_entran), ("abandonan", abandonan), ("pagan", pagan),
                         ("pedidos", pedidos), ("entregan", entregan)):
                out[k][:, j] += v * dt                                      # cantidades por bloque
            for k, v in (("formados", formados), ("en_caja", G - formados), ("pendientes", Q), ("en_cola", esperan), ("espera_fila", espera),
                         ("espera_barra", Q / np.maximum(entregan, 1e-9)), ("uso_caja", uc), ("uso_barra", ub)):
                out[k][:, j] += v / pasos                                   # promedios del bloque
            G = G + dt * (llegan[:, j] - no_entran - abandonan - pagan)
            Q = Q + dt * (pedidos + (0 if remotos is None else remotos[j] / BLOQUE) - entregan)
            if serie:
                traza["grupos"].append(G)
                traza["pedidos"].append(Q)
    out["quedan_grupos"], out["quedan_pedidos"] = G, Q
    if serie:
        out["serie"] = {k: np.array(v).T for k, v in traza.items()}
    return out


def llegadas_que_explican(p, tickets, personal, lote=1.4, vueltas=12, techo=3.0, remotos=None):
    """Llegadas que harían falta para producir los tickets de caja observados (por bloque) con cada juego de parámetros.

    Devuelve las llegadas y la simulación. Si la capacidad no alcanza para esos tickets, las llegadas topan y no encajan.
    """
    N = len(p["cobro"])
    y = np.maximum(tickets, 0.05)[None] / BLOQUE
    x = np.repeat(y, N, 0)
    for i in range(vueltas):
        s = simular(p, x, personal, lote, dt=DT if i >= vueltas - 2 else 1.0, remotos=remotos)      # las primeras vueltas, con paso grueso
        x = np.clip(x * (y * BLOQUE / np.maximum(s["pagan"], 1e-6)) ** 0.8, 0.2 * y, techo * y)
    return x, simular(p, x, personal, lote, remotos=remotos)
