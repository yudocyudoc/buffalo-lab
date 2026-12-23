"""Segundo generador de casos, con fórmulas distintas a las del motor de inferencia.

Los mismos mecanismos de la biblioteca, escritos de otra manera: clientes enteros y al azar, espera de
cola con saturación, precio con umbral y retardo de segundo orden, encargado que decide cada dos semanas
en personas enteras, abandono logístico, competidor con curva logística. Sirve para saber si la inferencia
depende de que el mundo use exactamente sus ecuaciones. Los mecanismos ajenos también son otros.
"""
import numpy as np

from .piezas import NOMBRES

AJENOS = ("faltantes_recurrentes", "carta_mas_lenta", "obra_temporal", "dos_grupos_de_clientes",
          "mala_fama_repentina", "moda_pasajera")
DIAS_SEMANA = np.array([0.95, 0.95, 1.0, 1.05, 1.2, 1.1, 0.75])


def generar(rng, piezas, ajeno, dias, precio, programa):
    V0, W0, S0 = rng.uniform(90, 260), rng.uniform(2, 6), int(rng.integers(4, 9))
    f, perm, rho0 = rng.uniform(0.08, 0.35), rng.uniform(70, 220), rng.uniform(0.6, 0.78)
    C0 = V0 / f
    C, C2 = float(round(C0)), 0.0
    f2 = f
    if ajeno == "dos_grupos_de_clientes":  # frecuentes que se van juntos y ocasionales que no
        C2, C = round(C0 * 0.12), round(C0 * 0.88)
        f2 = f * 3.5
        f = (V0 - C2 * f2) / C
    q = V0 / (S0 * rho0)
    fecha, fecha_reg, fecha_x = rng.uniform(0.25, 0.65, 3) * dias
    d_ent, tau_ent = rng.uniform(0.2, 0.4), rng.uniform(3, 15)
    elas, tp = rng.uniform(1.2, 2.5), rng.uniform(5, 20)
    sens, tw = rng.uniform(1.5, 4), rng.uniform(5, 20)
    k_aba, k_fat, tau_fat, k_des = rng.uniform(0.2, 0.4), rng.uniform(1.0, 2.5), rng.uniform(8, 25), rng.uniform(0.0015, 0.004)
    perd, dur_reg = rng.uniform(0.2, 0.5), rng.uniform(20, 70)
    imit, merc = rng.uniform(0.015, 0.035), rng.uniform(1.6, 3)
    conv = rng.uniform(0.45, 1.0)
    dur_x, mag = rng.uniform(25, 50), rng.uniform(0.8, 1.2)
    # la puerta cuenta personas y la caja tickets de grupo; clima y festivos mueven semanas enteras
    tam = rng.uniform(0, 0.7)
    semana = np.exp(rng.normal(0, rng.uniform(0.0, 0.035), dias // 7 + 1))
    for b in rng.choice(np.arange(3, dias // 7 - 2), rng.integers(0, 3), replace=False):
        semana[b] *= rng.uniform(0.72, 0.85)
    fase, ciclo = rng.uniform(0, 20), rng.uniform(22, 34)
    p1 = p2 = 0.0
    wp, fat, des, extra = 1.0, 0.0, 0.0, 0
    filas = []
    fila_vista = []
    for t in range(dias):
        p1 += (precio[t] / precio[0] - 1 - p1) / (tp / 2)
        p2 += (p1 - p2) / (tp / 2)
        m = DIAS_SEMANA[t % 7] * semana[t // 7]
        if "cambio_entorno" in piezas:
            m *= 1 - d_ent / (1 + np.exp(-(t - fecha) / (tau_ent / 3)))
        if "precio_con_retardo" in piezas:
            m *= max(1 - elas * max(p2 - 0.01, 0), 0.2)
        if ajeno == "obra_temporal" and fecha_x <= t < fecha_x + dur_x:
            m *= 1 - 0.35 * mag
        if ajeno == "moda_pasajera" and t >= fecha_x:
            z = (t - fecha_x) / 14
            m *= 1 + 1.4 * mag * z * np.exp(1 - z) * 0.5
        vis = rng.poisson((C * f + C2 * f2) * m)
        S = max(S0 * programa[t] / programa[0] + extra, 1)
        ef = 1 / (1 + k_fat * fat) * (1 - min(des, 0.6))
        serv = 1.0
        if ajeno == "carta_mas_lenta":  # el tiempo por pedido sube al ampliar la carta
            serv = 1 + 0.35 * mag / (1 + np.exp(-(t - fecha_x) / 4))
        carga = vis / DIAS_SEMANA[t % 7] / (S * q)
        rho = min(carga * serv / ef, 0.96)
        w = (0.45 + 0.55 * (rho / (1 - rho)) / (rho0 / (1 - rho0))) * serv
        compra = 1.0
        if "abandono_en_fila" in piezas:
            compra = 1 - k_aba * 2 / (1 + np.exp(-(w - 2.2) / 0.5)) * 0.9
        if ajeno == "faltantes_recurrentes" and (t + fase) % ciclo < 8 and t > fecha_x * 0.5:
            compra *= 1 - 0.4 * mag
        com = rng.binomial(vis, np.clip(compra * conv, 0.03, 1))
        caja = com
        if "falla_registro" in piezas and fecha_reg <= t < fecha_reg + dur_reg:
            caja = rng.binomial(com, 1 - np.clip(perd + rng.normal(0, 0.04), 0, 1))
        filas.append((vis + rng.poisson(tam * vis), com, caja, W0 * w * np.exp(rng.normal(0, 0.08)), S, C + C2))
        wp += (w - wp) / tw
        tasa = 1 / perm
        if "espera_aleja" in piezas:
            tasa *= max(1 + sens * (wp - 1), 0.1)
        if ajeno == "mala_fama_repentina" and fecha_x <= t < fecha_x + 15:
            tasa += 0.03 * mag
        entra = C0 * (1 if C2 == 0 else C / (C + C2)) / perm
        if "recomendacion" in piezas:
            entra += imit * C * max(1 - C / (merc * C0), 0)
        C = max(C + rng.poisson(entra) - rng.binomial(int(C), min(tasa, 0.9)), 1)
        if C2 and t >= fecha_x:
            C2 -= rng.binomial(int(C2), 0.06)
        if "fatiga" in piezas:
            fat += (min(max(vis / (S * q) / rho0 - 1, 0), 0.8) - fat) / tau_fat
        if "desgaste_equipo" in piezas:
            des += k_des * vis / V0
        fila_vista.append(w)
        if "encargado_ajusta" in piezas and t % 14 == 13:
            v = np.mean(fila_vista[-14:])
            extra += 1 if v > 1.25 else (-1 if v < 0.85 and S > 2 else 0)
    return dict(zip(("visitas", "compras", "ventas_registradas", "espera", "personal", "clientes_activos"),
                    np.array(filas, float).T))


def sortear(semilla, ajeno=False, dias=182, bloque=7):
    rng = np.random.default_rng([semilla, 7])
    precio, programa = np.full(dias, 50.0), np.full(dias, 1.0)
    precio[int(rng.uniform(0.15, 0.5) * dias):] *= rng.uniform(1.08, 1.25)
    programa[int(rng.uniform(0.2, 0.6) * dias):] *= rng.choice([0.75, 0.85, 1.2])
    obs = ["ventas_registradas"] + [o for o in ("visitas", "compras", "espera", "personal", "clientes_activos")
                                    if rng.random() < 0.55]
    n = rng.integers(0, 3) if ajeno else rng.integers(0, 4)
    piezas = [NOMBRES[i] for i in sorted(rng.choice(len(NOMBRES), n, replace=False))]
    fuera = str(rng.choice(AJENOS)) if ajeno else None
    s = generar(rng, piezas, fuera, dias, precio, programa)
    rel = {"espera": 0.05, "personal": 0.02, "clientes_activos": 0.03}
    completas = {k: v.reshape(-1, bloque).mean(1) for k, v in s.items()}
    observables = {}
    for k in obs:
        y, e = completas[k], rel.get(k, 0.01)
        observables[k] = {"valores": (y * (1 + e * rng.standard_normal(len(y)))).tolist(), "error_relativo": e,
                          "conteo": k in ("visitas", "compras", "ventas_registradas")}
    datos = {"dias": dias, "bloque": bloque, "observables": observables,
             "entradas": {"precio": precio.tolist(), "personal_programado": programa.tolist()}}
    return datos, {"semilla": int(semilla), "piezas": piezas, "ajeno": fuera}, completas
