"""La regla sencilla contra la que se compara Buffalo. Escrita antes de ver ningún caso de SDSC; no simula nada.

Tiene los mismos datos, opciones y topes. Lo que hace, siempre igual:

1. Cuenta el pico tres días de trabajo (3 puntos). Si ni la fila ni los pedidos pendientes llegan a 0.5 en promedio, mantiene.
2. Refuerza el puesto que más acumula. Si es la barra y el dueño dice que no cabe otra persona, mantiene.
3. De las opciones publicadas que refuerzan ese puesto elige la que cubre más horas del pico. A igual cobertura: mover un turno,
   luego reasignar (solo si en el otro puesto se acumula menos de 1), luego contratar por las horas que cuesten menos.
4. La aplica dos semanas seguidas y vuelve a contar las dos (3 puntos).
5. La deja si los tickets de más en el pico pagan su costo y la espera no crece más de lo que acepta el dueño. Si no, mantiene.
   Si no lo pagan pero la espera bajó, mantiene sin darlo por cerrado: dos semanas no descartan a clientes que tardan meses en volver.

Los tickets de caja se comparan con los registros del mismo día de la semana. La espera se estima con lo acumulado entre lo que sale
(Little): la fila entre los tickets de caja y los pendientes entre todos, con los pedidos por app. El costo es el que da el adaptador
por las horas de la opción y, después de aplicar, el que muestra la nómina.
"""
import numpy as np

DIAS_CONTAR, DIAS_APLICAR, OTRO_LIBRE = 3, 12, 1.0
SE_ACUMULA = 0.5       # con 2, 1.5 y 1 se rendía antes de tiempo en negocios propios: se dejó el umbral que más le favorece
ORDEN = {"mover_turno": 0, "reasignar": 1, "contratar": 2}


def elige(caso, formados, pendientes):
    """Paso 2 y 3. Devuelve (nombre de la opción o None, por qué)."""
    if max(formados, pendientes) < SE_ACUMULA:
        return None, "casi no se acumula nadie en el pico"
    puesto, otro = ("caja", pendientes) if formados >= pendientes else ("barra", formados)
    if puesto == "barra" and caso.preguntar("cabe_otra_en_barra") == "no":
        return None, "se acumula en la barra y el dueño dice que no cabe otra persona"
    ini, fin = caso.horas_pico
    sirven = [(-(min(q["fin"], fin) - max(q["inicio"], ini)), ORDEN[q["accion"]], caso.negocio["opciones"][a]["costo"], i, a) for i, (a, q) in enumerate(caso.publicadas.items())
              if q["puesto"] == puesto and min(q["fin"], fin) > max(q["inicio"], ini) and (q["accion"] != "reasignar" or otro < OTRO_LIBRE)]
    return (min(sirven)[-1], f"se acumula más en {puesto}") if sirven else (None, f"ninguna opción publicada refuerza {puesto}")


def investigar(caso, al_proyectar=lambda p: None):
    """Corre la regla. `al_proyectar` recibe lo que se espera antes de aplicar. Devuelve (conclusión, opción o None, pasos)."""
    n, pasos = caso.negocio, []
    r = caso.registros()
    pico, dia = np.array(n["pico"]), r["dia_semana"]
    en_pico = r["tickets"][:, pico].sum(1)
    antes = {int(k): float(en_pico[dia == k].mean()) for k in np.unique(dia)}
    minutos, media = pico.sum() * n["bloque_minutos"], lambda x, k: float(np.mean([d[k] for d in x]))
    x = caso.observar("contar", DIAS_CONTAR)
    x = x and x["contar_fila"]
    if not x:
        return "falta_evidencia", None, [{"paso": "contar", "resultado": "no llegó ningún conteo"}]
    fila = {k: media(x, k) for k in ("formados", "pendientes")}
    a, por_que = elige(caso, **fila)
    pasos.append({"paso": "contar", "dias": len(x), **fila, "elige": a, "por_que": por_que})
    if a is None:
        return ("conviene_mantener" if max(fila.values()) < SE_ACUMULA else "nada_compensa"), None, pasos
    costo, margen = n["opciones"][a]["costo"], float(np.mean(n["margen_ticket"]))
    lim = caso.limites()
    if lim["dias"] < DIAS_APLICAR or lim["avances"] < 1 or "contar" not in lim["fuentes"]:
        return "falta_evidencia", None, [*pasos, {"paso": "aplicar", "resultado": "no queda presupuesto"}]
    al_proyectar({"accion": a, "dias": DIAS_APLICAR, "se_espera": f"Al menos {costo / margen:.1f} tickets más por pico y una espera que no crezca más de {n['espera_extra_aceptable']:g} minutos."})
    y = caso.probar(a, None, DIAS_APLICAR, alternar=False, contar=True)
    if not y:
        return "falta_evidencia", None, [*pasos, {"paso": "aplicar", "resultado": "no se pudo aplicar"}]
    mas = float(np.mean([d["tickets_pico"] - antes[d["dia_semana"]] for d in y if d["dia_semana"] in antes]))
    contados = [d for d in y if d["formados"] is not None and d["pendientes"] is not None]
    espera = lambda q, caja, app: (q["formados"] / max(caja, 1) + q["pendientes"] / max(caja + app, 1)) * minutos
    crece = (espera({k: media(contados, k) for k in fila}, media(y, "tickets_pico"), media(y, "remotos_pico")) -
             espera(fila, float(en_pico.mean()), caso.remotos_pico)) if contados else 0.0
    costo = n["opciones"][a]["costo"]                # ya con la nómina observada
    gana = mas * margen - costo
    pasos.append({"paso": "aplicar", "accion": a, "dias": len(y), "tickets_de_mas": mas, "pesos_por_dia": gana, "espera_extra_min": crece})
    if gana > 0 and crece <= n["espera_extra_aceptable"]:
        return "cambiar", a, pasos
    if crece < 0:
        pasos[-1]["queda_abierto"] = "la espera bajó y dos semanas no descartan a los clientes que tardan en volver"
        return "falta_evidencia", None, pasos
    return "nada_compensa", None, pasos
