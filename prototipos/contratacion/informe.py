"""Lo que se le entrega al dueño, a partir del diario de la investigación. Solo reescribe; no calcula nada nuevo."""
import numpy as np

HACER = {"nada": "dejar el personal como está", "mover_a_caja": "pasar a una persona de la barra a la caja en el pico",
         "mover_a_barra": "pasar a una persona de la caja a la barra en el pico", "horario_caja": "mover el turno flojo al pico, en caja",
         "horario_barra": "mover el turno flojo al pico, en barra", "contratar_caja": "contratar a otra persona para caja",
         "contratar_barra": "contratar a otra persona para barra"}
MIDE = {"tickets_pico": "tickets en el pico", "se_van": "grupos que dejan la fila", "formados": "grupos formados", "pendientes": "pedidos pendientes"}
VE = {"formados": "grupos formados", "pendientes": "pedidos pendientes", "se_van": "grupos que dejan la fila, por pico",
      "miran": "grupos que miran y no entran, por pico", "cobro": "minutos por cobro", "preparacion": "minutos por pedido"}
FUENTE = {"contar_fila": "Contar la fila, tres picos", "contar_salidas": "Contar a los que se van, tres picos", "cronometrar": "Cronometrar un día"}


def _fuente(f, hacer):
    if f.startswith("medir_"):
        return f"Contar el pico y cronometrar, {f[6:]} días"
    return FUENTE.get(f) or f"Probar dos semanas: {hacer[f[7:]]}"


def _mayuscula(x):
    return x[:1].upper() + x[1:]


def _de(diario, paso):
    return [d for d in diario if d["paso"] == paso]


def _a(par):
    return f"{par[0]:g} a {par[1]:g}"


def _pesos(par):
    return f"{par[0]:+,.0f} a {par[1]:+,.0f}"


def _respuesta(d, prueba, hacer):
    if d["conclusion"] == "sin_modelo":
        return ("**No tengo un modelo que permita decidir.** Ninguno reproduce a la vez los registros y lo que se midió. No cuadra: " + "; ".join(d["no_cuadra"]) +
                ". Esto no es una recomendación de dejar todo igual: hay que revisar esas mediciones o ampliar los modelos." + (
                    f" El cambio que ya aplicaste dio {d['dio_por_dia']:+,} pesos por día: déjalo puesto mientras tanto." if d.get("dejar_puesto") else ""))
    a, riesgo = d["accion"], ""
    if not d["alcanza_para_decidir"]:
        riesgo = f" Es provisional: si la explicación equivocada fuera la cierta, dejarías de ganar hasta {d['podria_perder']:,} pesos en {d['plazo_dias']} días."
    antes = "" if not prueba else " Antes conviene probarlo dos semanas." if prueba == a else f" Antes conviene una prueba de dos semanas: {hacer[prueba]}."
    if d["conclusion"] == "falta_evidencia":
        return (f"**Todavía no se sabe.** De momento no cambies nada: cualquier cambio arriesga más. Aun así, quedarse igual podría costar hasta {d['podria_perder']:,} pesos en {d['plazo_dias']} días." +
                (antes or " Ninguna medición disponible vale lo que cuesta."))
    if d["conclusion"] == "conviene_mantener":
        return "**Conviene mantener la operación como está.** En el pico casi no se pierde a nadie."
    if d["conclusion"] == "nada_compensa":
        return "**Ningún cambio compensa.** Puede que pierdas ventas en el pico, pero lo que recuperaría cada opción no paga lo que cuesta."
    if a.startswith("contratar"):
        return f"**{'Conviene' if d['alcanza_para_decidir'] else 'Lo que más compensa es'} {hacer[a]}.**" + riesgo + antes
    return f"**No hace falta contratar para esto.** Lo que más compensa es {hacer[a]}, sin subir la nómina." + riesgo + antes


def _podrian(rivales):
    r = [q["miran_y_siguen_por_dia"] for q in rivales.values()]
    return f" Según los modelos en pie, podrían ser de {_a([min(v[0] for v in r), max(v[1] for v in r)])} por pico; nadie lo comprobó." if r else ""


def quienes_miran(q, hacer):
    """Lo que cambiaría la decisión de quienes miran y siguen de largo, en frases y una tabla. Solo reescribe lo calculado."""
    if q.get("insumos_que_faltan"):
        falta = " No se puede calcular cuántos cambiarían la decisión. Falta: " + "; ".join(q["insumos_que_faltan"]) + "."
        paga = q.get("tickets_por_dia_para_pagar_un_turno")
        return ["Nadie los contó." + falta + (f" La condición sí se sabe: un turno más se paga con {_a(paga)} tickets más por día, vengan de donde vengan." if paga else "")]
    a, paga, van = hacer[q["accion_examinada"]], q["tickets_por_dia_para_pagarla"], q["intervalo_que_permiten_los_datos"]
    L = [f"Nadie los contó. Esto sale del modelo, no de una observación. Los datos permiten de {_a(van)} grupos por pico.", "",
         _mayuscula(a) + (f" se paga con {_a(paga)} tickets más por día." if paga[1] else " no sube la nómina: basta con que no se pierdan tickets.")]
    if q["cambia"]:
        L.append(f"La decisión de hoy es {hacer[q['decision']]}, pero depende de cuántos sean:")
        L += [f"- cerca de {np.mean(u['entre']):.2g} grupos por pico, por debajo conviene {hacer[u['por_debajo']]} y por encima {hacer[u['por_encima']]}." for u in q["umbrales"]]
    else:
        L.append(f"La decisión es la misma en todo ese intervalo: {hacer[q['decision']]}.")
    L.append("Si ninguno de ellos llegara a comprar y solo contaran los que hoy dejan la fila, la decisión " + ("sería la misma." if q["si_ninguno_comprara"] == q["decision"] else f"sería otra: {hacer[q['si_ninguno_comprara']]}."))
    for v in q.get("ya_visto_en_ventas", []):
        L.append(f"En las ventas ya se midió {v['tickets_de_mas_por_pico']:+.1f} tickets por pico con esto: {hacer[v['accion']]}. Los modelos de abajo ya lo reproducen; no se suma otra vez.")
    L += ["", f"Con esa opción ({a}), por pico:", "", "| Miran y siguen hoy | De ellos comprarían | Más los que hoy dejan la fila | Después aún cabrían | Pesos por día | Se decidiría |", "| --- | --- | --- | --- | --- | --- |"]
    for t in q["tramos"]:
        v = t["tickets_por_pico"]
        L.append(f"| {_a(t['miran_y_siguen_por_pico'])} grupos | {v['de_los_que_miran']:+g} tickets | {v['de_los_que_dejan_la_fila']:+g} tickets | {v['aun_cabrian']:g} tickets | {_pesos(t['pesos_por_dia'])} | {_mayuscula(hacer[t['decision']])} |")
    v, L = q["en_las_ventas"], L + ["", "Qué lo comprobaría:", ""]
    if "en_la_puerta" in q:
        p = q["en_la_puerta"]
        vale = "" if p["valdria"] is None else f" Saberlo valdría {p['valdria']:+,} pesos, ya descontado lo que cuesta."
        L.append(f"- Contar en la puerta {p['dias']} picos. Más de {p['por_encima_si_se_anotan_mas_de']:g} anotados por pico ponen el caso por encima del primer umbral. " +
                 (f"Menos de {p['por_debajo_si_se_anotan_menos_de']:g}, por debajo. En medio no decide" if p["por_debajo_si_se_anotan_menos_de"] else "Con tan pocos días, ver menos no prueba que esté por debajo") +
                 f", porque quien cuenta no los nota a todos.{vale} Hoy nadie ofrece ese conteo.")
    L.append(f"- Las ventas con el cambio puesto. En {v['dias']} días se distinguiría un aumento desde {v['se_distinguen_desde']:g} tickets por pico; se esperan de {_a(v['se_esperan_de_mas'])}. "
             "Ese aumento ya incluye a los que antes miraban y seguían: no se suman aparte.")
    return L


def _mientras_aprende(d, hacer):
    """Lo que cambia entre las primeras semanas de alguien nuevo y después."""
    q = d["tabla"].get(d["accion"] or "", {}).get("pesos_por_dia_al_empezar")
    if not q:
        return []
    despues = d["tabla"][d["accion"]]["pesos_por_dia"]
    entre = lambda x: _pesos([min(v[0] for v in x.values()), max(v[2] for v in x.values())])
    return [f"**Mientras aprende y después.** Al empezar, {hacer[d['accion']]} daría {entre(q)} pesos por día. Después, {entre(despues)}. Lo segundo es una proyección: "
            "supone que tras 18 días trabajados rinde como los demás, y eso no se ha medido.", ""]


def _opciones(d, hacer):
    out = ["| Opción | Pesos por día frente a no hacer nada | Cambio en la espera completa |", "| --- | --- | --- |"]
    for a, q in d["tabla"].items():
        if a != "nada":
            entre = min(v[0] for v in q["pesos_por_dia"].values()), max(v[2] for v in q["pesos_por_dia"].values())
            out.append(f"| {_mayuscula(hacer[a])} | {_pesos(entre)} | {q['cambio_en_espera_min']:+g} min{' (rebasa tu límite)' if q['vetada'] else ''} |")
    return out


def _seguir(s, hacer):
    if not s["opciones"]:
        return ["Ya no queda ninguna medición por hacer.", ""]
    L = ["| Medición | Cuesta | Tarda | Vale, ya descontado lo que cuesta y lo que demora |", "| --- | --- | --- | --- |"]
    for o in s["opciones"]:
        L.append(f"| {_fuente(o['fuente'], hacer)} | {o['costo']:,} pesos | {o['dias']} días | {o['vale']:+,} pesos |")
    return L + ["", f"Contado sobre los {s['quedan_dias']} días que quedan del plazo, frente a actuar ya y corregir con los tickets de las primeras semanas. "
                "Es el menor de dos ahorros: en la explicación más desfavorable y en el promedio de todas. No cuenta lo que un dato enseñaría si "
                "todos los modelos estuvieran equivocados.", ""]


def _aplicado(diario, L, hacer):
    c = _de(diario, "comparacion")[-1]
    como = "la prueba" if c["era_prueba"] else "los primeros días con el cambio"
    L += [f"## Qué pasó en {como}: {hacer[c['accion']]}, {c['dias']} días", "", "| Diferencia con el cambio | Observado | " +
          " | ".join(f"Proyectado: {k}" for k in c["proyectado"]) + " |", "| --- | --- |" + " --- |" * len(c["proyectado"])]
    for k, v in c["observado"].items():
        L.append(f"| {MIDE[k].capitalize()} | {round(v, 1) + 0.0:+.1f} | " + " | ".join(_a(q[k]) for q in c["proyectado"].values()) + " |")
    L += ["", "Se juzga todo junto: una explicación cae si el resultado encaja en menos versiones suyas de las que encajarían siendo cierta.", ""]
    for k, q in c["por_rival"].items():
        L.append(f"- {k}: encaja en {q['versiones_que_encajan']:.0%} de sus versiones; el mínimo era {q['deberian_ser_al_menos']:.0%}. **{q['queda'].capitalize()}.**")
    if c["sorprende_a_todas"]:
        L += ["", "Ninguna explicación esperaba esto, así que no sirve para elegir entre ellas. Se conservan solo las versiones que sí lo reproducen: el tamaño del efecto estaba mal estimado."]
    if c["accion"].startswith("contratar"):
        L += ["", "Esto mide a alguien que empieza, no cómo rendirá después."]
    for q in c.get("sin_dato", []):
        L += ["", f"**Falta un dato:** {q}. La comparación supone que trabajó los días programados."]
    for q in _de(diario, "supuesto_retirado"):
        L += ["", "Se retira un supuesto: " + " ".join(q["cual"]) + f" Motivo: {q['motivo']}."]
    L.append("")


def escribe(diario, plan, por_aplicar):
    """Informe de una vuelta: respuesta, lo que pasó si se aplicó algo, lo que se sabe, por qué parar o seguir y lo que se espera."""
    hacer = {**HACER, **_de(diario, "pregunta")[0].get("opciones", {})}
    c, L = _de(diario, "cuenta_rapida")[0], ["# ¿Conviene contratar para las horas pico?", "", f"> {_de(diario, 'pregunta')[0]['texto']}", ""]
    ultimo = [d for d in diario if d["paso"] in ("modelos_en_pie", "revision")][-1]
    d, prueba = ultimo["decision"], plan["como"]["accion"] if por_aplicar and plan["como"]["alternar"] else None
    L += [_respuesta(d, prueba, hacer), ""]
    if _de(diario, "comparacion"):
        _aplicado(diario, L, hacer)
    L += ["## La cuenta", "", f"- En el pico hay {c['tickets_en_pico']:g} tickets por día" + (f" en caja, y {c['pedidos_por_app_en_pico']:g} pedidos por app que van directo a la barra." if c.get("pedidos_por_app_en_pico") else "."),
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
    L += [f"- {_fuente(q['fuente'], hacer)}: el negocio no puede darlo." for q in _de(diario, "dato_no_disponible")]
    L += [f"- {_mayuscula(hacer[q['accion']])}{', a prueba' if q['era_prueba'] else ''}: el dueño no lo aceptó." for q in _de(diario, "cambio_no_aceptado")]
    for q in _de(diario, "pregunta")[0].get("no_se_mide", []):
        L.append(f"- **No se midió:** {q}. No es cero." + _podrian(ultimo["rivales"]))
    if ultimo["rivales"]:
        L += ["", "## Explicaciones que siguen en pie", "", "Son hipótesis. Cada una dice qué la haría caer.", ""]
        L += [f"- {q['dice']} Se perderían de {_a(q['se_pierden_por_dia'])} ventas por día. **Cae si** {q['cae_si']}." for q in ultimo["rivales"].values()]
        if "equipo" in ultimo["rivales"]:
            L += ["", "Si lo que frena es el equipo o el espacio, habría que comparar otro equipo o pedidos más simples. Aquí no se evaluó."]
        L += ["", "## Lo inmediato", "", *_opciones(d, hacer), "", "Con los clientes de hoy. Los rangos salen de los modelos en pie; no son probabilidades.", "", *_mientras_aprende(d, hacer)]
    s = _de(diario, "seguir_o_parar")
    if s and ultimo["paso"] == "modelos_en_pie" and ultimo["rivales"]:
        L += ["## Por qué " + ("probar antes" if prueba else "no seguir midiendo"), "", *_seguir(s[-1], hacer)]
    r = plan.get("clientes_que_regresan")
    if r and r["por_accion"]:
        L += ["## Aparte: clientes que regresan", "", f"Es {r['es']}. No entra en la recomendación. Cae si {r['cae_si']}.", "",
              "| Opción | Hoy, pesos por día | A seis meses, si la espera pesara mucho |", "| --- | --- | --- |"]
        L += [f"| {_mayuscula(hacer[a])} | {_pesos(q['pesos_por_dia_hoy'])} | {_pesos(q['pesos_por_dia_a_seis_meses_extremo_alto'])} |" for a, q in r["por_accion"].items()]
        L += ["", f"Si esa hipótesis fuera cierta en su extremo, convendría {hacer[r['convendria']]}." if r["cambiaria_la_decision"] else "Aun en ese extremo, la decisión sería la misma.", ""]
    for q in _de(diario, "quienes_miran")[-1:]:
        L += ["## Aparte: quienes miran la fila y siguen de largo", "", *quienes_miran(q, hacer), ""]
    if por_aplicar:
        q = plan["como"]
        L += [f"## Qué se espera, fijado antes de {'probar' if prueba else 'aplicarlo'}", "",
              f"{_mayuscula(hacer[q['accion']])}, {q['dias']} días{', un día sí y otro no' if q['alternar'] else ' seguidos, comparados con los registros de antes'}." +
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
