"""Lo que se le entrega al dueño, a partir del diario de la investigación. Solo reescribe; no calcula nada nuevo."""

HACER = {"nada": "dejar el personal como está", "mover_a_caja": "pasar a una persona de la barra a la caja en el pico",
         "mover_a_barra": "pasar a una persona de la caja a la barra en el pico", "horario_caja": "mover el turno flojo al pico, en caja",
         "horario_barra": "mover el turno flojo al pico, en barra", "contratar_caja": "contratar a otra persona para caja",
         "contratar_barra": "contratar a otra persona para barra"}
MIDE = {"tickets_pico": "tickets en el pico", "se_van": "grupos que dejan la fila", "formados": "grupos formados", "pendientes": "pedidos pendientes"}
VE = {"formados": "grupos formados", "pendientes": "pedidos pendientes", "se_van": "grupos que dejan la fila, por pico",
      "miran": "grupos que miran y no entran, por pico", "cobro": "minutos por cobro", "preparacion": "minutos por pedido"}
FUENTE = {"contar_fila": "Contar la fila, tres picos", "contar_salidas": "Contar a los que se van, tres picos", "cronometrar": "Cronometrar un día"}


def _fuente(f):
    return FUENTE.get(f) or f"Probar dos semanas: {HACER[f[7:]]}"


def _de(diario, paso):
    return [d for d in diario if d["paso"] == paso]


def _a(par):
    return f"{par[0]:g} a {par[1]:g}"


def _pesos(par):
    return f"{par[0]:+,.0f} a {par[1]:+,.0f}"


def _respuesta(d, prueba):
    if d["conclusion"] == "sin_modelo":
        return ("**No tengo un modelo que permita decidir.** Ninguno reproduce a la vez los registros y lo que se midió. No cuadra: " + "; ".join(d["no_cuadra"]) +
                ". Esto no es una recomendación de dejar todo igual: hay que revisar esas mediciones o ampliar los modelos." + (
                    f" El cambio que ya aplicaste dio {d['dio_por_dia']:+,} pesos por día: déjalo puesto mientras tanto." if d.get("dejar_puesto") else ""))
    a, riesgo = d["accion"], ""
    if not d["alcanza_para_decidir"]:
        riesgo = f" Es provisional: si la explicación equivocada fuera la cierta, dejarías de ganar hasta {d['podria_perder']:,} pesos en {d['plazo_dias']} días."
    antes = "" if not prueba else " Antes conviene probarlo dos semanas." if prueba == a else f" Antes conviene una prueba de dos semanas: {HACER[prueba]}."
    if d["conclusion"] == "falta_evidencia":
        return (f"**Todavía no se sabe.** De momento no cambies nada: cualquier cambio arriesga más. Aun así, quedarse igual podría costar hasta {d['podria_perder']:,} pesos en {d['plazo_dias']} días." +
                (antes or " Ninguna medición disponible vale lo que cuesta."))
    if d["conclusion"] == "conviene_mantener":
        return "**Conviene mantener la operación como está.** En el pico casi no se pierde a nadie."
    if d["conclusion"] == "nada_compensa":
        return "**Ningún cambio compensa.** Puede que pierdas ventas en el pico, pero lo que recuperaría cada opción no paga lo que cuesta."
    if a.startswith("contratar"):
        return f"**{'Conviene' if d['alcanza_para_decidir'] else 'Lo que más compensa es'} {HACER[a]}.**" + riesgo + antes
    return f"**No hace falta contratar para esto.** Lo que más compensa es {HACER[a]}, sin subir la nómina." + riesgo + antes


def _opciones(d):
    out = ["| Opción | Pesos por día frente a no hacer nada | Cambio en la espera completa |", "| --- | --- | --- |"]
    for a, q in d["tabla"].items():
        if a != "nada":
            entre = min(v[0] for v in q["pesos_por_dia"].values()), max(v[2] for v in q["pesos_por_dia"].values())
            out.append(f"| {HACER[a].capitalize()} | {_pesos(entre)} | {q['cambio_en_espera_min']:+g} min{' (rebasa tu límite)' if q['vetada'] else ''} |")
    return out


def _seguir(s):
    if not s["opciones"]:
        return ["Ya no queda ninguna medición por hacer.", ""]
    L = ["| Medición | Cuesta | Tarda | Vale, ya descontado lo que cuesta y lo que demora |", "| --- | --- | --- | --- |"]
    for o in s["opciones"]:
        L.append(f"| {_fuente(o['fuente'])} | {o['costo']:,} pesos | {o['dias']} días | {o['vale']:+,} pesos |")
    return L + ["", f"Contado sobre los {s['quedan_dias']} días que quedan del plazo, frente a actuar ya y corregir con los tickets de las primeras semanas. "
                "Es el menor de dos ahorros: en la explicación más desfavorable y en el promedio de todas. No cuenta lo que un dato enseñaría si "
                "todos los modelos estuvieran equivocados.", ""]


def _aplicado(diario, L):
    c = _de(diario, "comparacion")[-1]
    como = "la prueba" if c["era_prueba"] else "los primeros días con el cambio"
    L += [f"## Qué pasó en {como}: {HACER[c['accion']]}, {c['dias']} días", "", "| Diferencia con el cambio | Observado | " +
          " | ".join(f"Proyectado: {k}" for k in c["proyectado"]) + " |", "| --- | --- |" + " --- |" * len(c["proyectado"])]
    for k, v in c["observado"].items():
        L.append(f"| {MIDE[k].capitalize()} | {round(v, 1) + 0.0:+.1f} | " + " | ".join(_a(q[k]) for q in c["proyectado"].values()) + " |")
    L += ["", "Se juzga todo junto: una explicación cae si el resultado encaja en menos versiones suyas de las que encajarían siendo cierta.", ""]
    for k, q in c["por_rival"].items():
        L.append(f"- {k}: encaja en {q['versiones_que_encajan']:.0%} de sus versiones; el mínimo era {q['deberian_ser_al_menos']:.0%}. **{q['queda'].capitalize()}.**")
    if c["sorprende_a_todas"]:
        L += ["", "Ninguna explicación esperaba esto, así que no sirve para elegir entre ellas. Se conservan solo las versiones que sí lo reproducen: el tamaño del efecto estaba mal estimado."]
    for q in _de(diario, "supuesto_retirado"):
        L += ["", "Se retira un supuesto: " + " ".join(q["cual"]) + f" Motivo: {q['motivo']}."]
    L.append("")


def escribe(diario, plan, por_aplicar):
    """Informe de una vuelta: respuesta, lo que pasó si se aplicó algo, lo que se sabe, por qué parar o seguir y lo que se espera."""
    c, L = _de(diario, "cuenta_rapida")[0], ["# ¿Conviene contratar para las horas pico?", "", f"> {_de(diario, 'pregunta')[0]['texto']}", ""]
    ultimo = [d for d in diario if d["paso"] in ("modelos_en_pie", "revision")][-1]
    d, prueba = ultimo["decision"], plan["como"]["accion"] if por_aplicar and plan["como"]["alternar"] else None
    L += [_respuesta(d, prueba), ""]
    if _de(diario, "comparacion"):
        _aplicado(diario, L)
    L += ["## La cuenta", "", f"- En el pico hay {c['tickets_en_pico']:g} tickets por día.",
          f"- Para pagar otro turno habría que recuperar de {_a(c['ventas_por_recuperar'])} tickets diarios, entre {c['como_parte_del_pico'][0]:.0%} y {c['como_parte_del_pico'][1]:.0%} del pico."]
    if c["cierra"]:
        L.append(f"- {c['cierra']} Por eso contratar ya no se compara.")
    e = c.get("entran_y_no_compran_de_mas")
    if e:
        L.append(f"- Comparando entradas con tickets, en el pico «faltan» {e['grupos_por_dia']:g} grupos por día. No es una medida de ventas perdidas: {e['cuidado']}.")
    L += ["", "## Lo que se midió", ""]
    for q in _de(diario, "pregunta_al_dueno"):
        L.append(f"- {q['pregunta']} «{q['respuesta'].capitalize()}», dicho por el dueño.")
    for q in _de(diario, "dato_recibido"):
        L.append("- " + "; ".join(f"{VE[k]}: {v:g}" for k, v in q["visto"].items()) + ".")
    L += [f"- {_fuente(q['fuente'])}: el negocio no puede darlo." for q in _de(diario, "dato_no_disponible")]
    L += [f"- {HACER[q['accion']].capitalize()}{', a prueba' if q['era_prueba'] else ''}: el dueño no lo aceptó." for q in _de(diario, "cambio_no_aceptado")]
    if ultimo["rivales"]:
        L += ["", "## Explicaciones que siguen en pie", "", "Son hipótesis. Cada una dice qué la haría caer.", ""]
        L += [f"- {q['dice']} Se perderían de {_a(q['se_pierden_por_dia'])} ventas por día. **Cae si** {q['cae_si']}." for q in ultimo["rivales"].values()]
        if "equipo" in ultimo["rivales"]:
            L += ["", "Si lo que frena es el equipo o el espacio, habría que comparar otro equipo o pedidos más simples. Aquí no se evaluó."]
        L += ["", "## Lo inmediato", "", *_opciones(d), "", "Con los clientes de hoy. Los rangos salen de los modelos en pie; no son probabilidades.", ""]
    s = _de(diario, "seguir_o_parar")
    if s and ultimo["paso"] == "modelos_en_pie" and ultimo["rivales"]:
        L += ["## Por qué " + ("probar antes" if prueba else "no seguir midiendo"), "", *_seguir(s[-1])]
    r = plan.get("clientes_que_regresan")
    if r and r["por_accion"]:
        L += ["## Aparte: clientes que regresan", "", f"Es {r['es']}. No entra en la recomendación. Cae si {r['cae_si']}.", "",
              "| Opción | Hoy, pesos por día | A seis meses, si la espera pesara mucho |", "| --- | --- | --- |"]
        L += [f"| {HACER[a].capitalize()} | {_pesos(q['pesos_por_dia_hoy'])} | {_pesos(q['pesos_por_dia_a_seis_meses_extremo_alto'])} |" for a, q in r["por_accion"].items()]
        L += ["", f"Si esa hipótesis fuera cierta en su extremo, convendría {HACER[r['convendria']]}." if r["cambiaria_la_decision"] else "Aun en ese extremo, la decisión sería la misma.", ""]
    if por_aplicar:
        q = plan["como"]
        L += [f"## Qué se espera, fijado antes de {'probar' if prueba else 'aplicarlo'}", "",
              f"{HACER[q['accion']].capitalize()}, {q['dias']} días{', un día sí y otro no' if q['alternar'] else ' seguidos, comparados con los registros de antes'}." +
              (f" La cuenta supone que terminar esa contratación, si no resulta, cuesta {q.get('costo_deshacer', 0):,.0f} pesos." if q["accion"].startswith("contratar") and not prueba else ""), "",
              "| Diferencia con el cambio | " + " | ".join(plan["se_espera"]) + " |", "| --- |" + " --- |" * len(plan["se_espera"])]
        medidas = next(iter(plan["se_espera"].values()))["bandas"]
        L += [f"| {MIDE[k].capitalize()} | " + " | ".join(_a(v["bandas"][k]) for v in plan["se_espera"].values()) + " |" for k in medidas] + [""]
    supuestos = plan.get("supuestos")
    if supuestos:
        L += ["Depende de esto: " + " ".join(supuestos), ""]
    if plan.get("revisar_en"):
        L += [f"Revisar el efecto inmediato {plan['revisar_en']['efecto_inmediato']}, y los clientes que vuelven {plan['revisar_en']['clientes_que_vuelven']}.", ""]
    else:
        L += ["Falta por ver si vuelven más clientes. Hay que mirarlo a los 3 y a los 6 meses, con una línea base tomada antes.", ""]
    return "\n".join(L)
