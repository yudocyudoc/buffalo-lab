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
    if f.startswith("contar_"):
        return f"Contar el pico, {f[7:]} días"
    if f.startswith("etapa:"):
        partes = f.split(":")
        acc = partes[1]
        nc = int(partes[2]) if len(partes) > 2 else 0
        extra = f" y contar {nc} días" if nc else ""
        return f"Etapa reversible (12 días): {hacer.get(acc, acc)}{extra}"
    if f.startswith("probar:"):
        acc = f[7:]
        return f"Probar dos semanas: {hacer.get(acc, acc)}"
    return FUENTE.get(f, f)


def _mayuscula(x):
    return x[:1].upper() + x[1:]


def _de(diario, paso):
    return [d for d in diario if d["paso"] == paso]


def _a(par):
    return f"{par[0] + 0.0:g} a {par[1] + 0.0:g}"


def _pesos(par):
    return f"{par[0]:+,.0f} a {par[1]:+,.0f}"


def _respuesta(d, prueba, hacer):
    if d["conclusion"] == "sin_modelo":
        return ("**No tengo un modelo que permita decidir.** Ninguno reproduce a la vez los registros y lo que se midió. No cuadra: " + "; ".join(d["no_cuadra"]) +
                ". Esto no es una recomendación de dejar todo igual: hay que revisar esas mediciones o ampliar los modelos." + (
                    f" El cambio que ya aplicaste dio {d['dio_por_dia']:+,} pesos por día: déjalo puesto mientras tanto." if d.get("dejar_puesto") else ""))
    a, riesgo, e = d["accion"], "", d.get("etapas")
    if d.get("sostiene_hasta_revisar"):
        return (f"**No quites todavía el cambio ({hacer[a]}). Espera a la revisión acordada, el día {e['dia']} de trabajo.** Llevas {e['lleva']}. Si hubiera que cerrar hoy, los modelos se "
                f"inclinarían por {'quitarlo' if d['hoy_dirian'] == 'nada' else hacer[d['hoy_dirian']]}, pero unas semanas sin ventas de más no descartan a los clientes que tardan en volver, y quitarlo ya podría costar más de lo que cuesta esperar. "
                f"Ese día se queda solo si {_corte(e)}. **No está cerrado: depende de {_y(DE_QUE.get(q['de'], q['de']) for q in d['depende_de'])}.**")
    if not d["alcanza_para_decidir"]:
        riesgo = f" Es provisional: si la explicación equivocada fuera la cierta, dejarías de ganar hasta {d['podria_perder']:,} pesos en {d['plazo_dias']} días."
    antes = "" if not prueba else " Antes conviene probarlo dos semanas." if prueba == a else f" Antes conviene una prueba de dos semanas: {hacer[prueba]}."
    if d["conclusion"] == "falta_evidencia" and a not in (None, "nada"):
        deja = (f" El cambio que ya aplicaste dio {d['dio_por_dia']:+,} pesos por día: puedes dejarlo puesto de forma provisional mientras se revisa."
                if d.get("dejar_puesto") and "dio_por_dia" in d else
                f" Puedes mantener de forma provisional {hacer[a]} mientras se revisa." if d.get("dejar_puesto") else "")
        return f"**Todavía no alcanza para recomendar en firme {hacer[a]}.**" + riesgo + deja + antes
    if d["conclusion"] == "falta_evidencia" and d.get("depende_de"):
        q = next((q for q in d["depende_de"] if q.get("convendria") not in (None, "nada")), None)
        return (f"**No lo doy por cerrado: depende de {_y(DE_QUE.get(q['de'], q['de']) for q in d['depende_de'])}.** Con lo que se sabe hoy, " +
                (f"cambiar algo arriesga más que quedarse igual, pero si eso pesa lo suficiente convendría {hacer[q['convendria']]}." if q else "no hay un cambio que convenga recomendar.") + antes)
    if d["conclusion"] == "falta_evidencia":
        return (f"**Todavía no se sabe.** De momento no cambies nada: cualquier cambio arriesga más. Aun así, quedarse igual podría costar hasta {d['podria_perder']:,} pesos en {d['plazo_dias']} días." +
                (antes or " Ninguna medición disponible vale lo que cuesta."))
    if d["conclusion"] == "conviene_mantener":
        return "**Conviene mantener la operación como está.** En el pico casi no se pierde a nadie."
    if d["conclusion"] == "nada_compensa":
        return "**Ningún cambio compensa.** Puede que pierdas ventas en el pico, pero lo que recuperaría cada opción no paga lo que cuesta."
    if a.startswith("contratar"):
        sigue = "" if not e else f" Por etapas: se revisa a los {e['dia']} días de trabajo y se quita si no resulta." if not e["lleva"] else f" Ya llevas {e['lleva']} días de trabajo con él; se vuelve a revisar en {e['faltan']} y se quita si no resulta."
        return f"**{'Conviene' if d['alcanza_para_decidir'] else 'Lo que más compensa es'} {hacer[a]}.**" + sigue + riesgo + antes
    return f"**No hace falta contratar para esto.** Lo que más compensa es {hacer[a]}, sin subir la nómina." + riesgo + antes


def _corte(e):
    return "los tickets de las últimas cuatro semanas suben " + (f"al menos {e['tickets_de_mas_por_dia']:g} por día" if e["tickets_de_mas_por_dia"] else "algo frente a los de antes")


def _que_la_movio(d, hacer):
    """Las piezas y los avisos que cambian la respuesta o impiden cerrarla, antes que ningún detalle."""
    q = [x for x in d.get("depende_de", []) if x["resultado"] in ("cambia", "impide cerrar")]
    if not q:
        return ["Ninguna pieza de la biblioteca cambia la respuesta, encendida en todo su rango.", ""] if d.get("piezas") else []
    L, piezas = ["**Qué movió la decisión**", ""], {p["pieza"]: p for p in d.get("piezas", [])}
    for x in q:
        apagada = x["de"] in piezas and x.get("desde") and not x["desde"]["valor"]
        nombre = PIEZA[x["de"]] if x["de"] in piezas else _mayuscula(DE_QUE[x["de"]])
        if x["resultado"] == "impide cerrar":
            p = piezas.get(x["de"], {})
            hasta = p.get("podria_perder_hasta")
            riesgo = f"abre un riesgo de hasta {hasta:,} pesos" if hasta is not None else "abre un riesgo mayor al tolerado"
            alt = f" (con la pieza al máximo se inclina por {hacer[x['convendria']]})" if x.get("convendria") else ""
            L.append(f"- {nombre}: {'sin esa pieza' if apagada else 'si pesa bastante'}, {riesgo} y no permite cerrar en firme{alt}.")
        else:
            L.append(f"- {nombre}: {'sin esa pieza' if apagada else 'si pesa bastante' if x['de'] in piezas else 'según cuántos sean'}, convendría {hacer[x['convendria']]}.")
    return L + [""]


DE_QUE = {"espera_aleja": "cuánto aleja la espera a tus clientes", "recomendacion": "cuánto te recomiendan tus clientes", "encargado_ajusta": "que el encargado no recorte gente al bajar la fila",
          "fatiga": "que el equipo aguante más clientes", "quienes_miran": "cuántos miran la fila y siguen de largo", "cambio_entorno": "que la demanda deje de moverse por su cuenta"}
PIEZA = {"espera_aleja": "La espera aleja a los clientes", "recomendacion": "Los clientes se recomiendan", "abandono_en_fila": "Se van de la fila", "encargado_ajusta": "El encargado ajusta al personal",
         "fatiga": "El equipo se cansa", "cambio_entorno": "Cambia el entorno", "precio_con_retardo": "Reaccionan al precio", "desgaste_equipo": "El equipo se desgasta", "falla_registro": "La caja deja de registrar"}


def _y(x):
    x = list(x)
    return x[0] if len(x) == 1 else ", ".join(x[:-1]) + " y de " + x[-1]


def _clientes(d, hacer):
    """Los que vuelven o dejan de volver: cuánto harían falta, qué lo distinguiría y cómo aplicarlo sin apostar todo."""
    f, v, e, L = d.get("haria_falta"), d.get("lo_distinguiria"), d.get("etapas"), []
    fila = next((q for q in d.get("piezas", []) if q["pieza"] == "espera_aleja"), {})
    if not f:
        return ["En todo el rango que admite la biblioteca, contar a los clientes que vuelven no cambia la decisión.", ""] if fila.get("resultado") == "no cambia" else []
    a = hacer[f["accion"]]
    L += [f"Si la espera baja, los clientes duran más y vuelven más. Eso tarda semanas en notarse y aquí **sí cuenta en la decisión**. Se examina {a}.", "",
          f"- Se paga con {f['tickets_de_mas_por_dia_para_pagarla']:g} tickets más por día, en promedio durante {f['en_promedio_durante_dias']} días de trabajo. Con los clientes de hoy daría de {_a(f['con_los_clientes_de_hoy'])}."]
    if f["tendrian_que_venir_de_los_que_vuelven"]:
        L.append(f"- En el modelo típico, {f['tendrian_que_venir_de_los_que_vuelven']:g} tickets por día tendrían que venir de clientes que vuelven más.")
    L += ["", "| Si la verdad fuera que… | Tickets de más por día al final del plazo |", "| --- | --- |"]
    L += [f"| {_mayuscula(k)} | {'ningún modelo en pie' if q is None else f'{q[1]:+g} (de {q[0]:+g} a {q[2]:+g})'} |" for k, q in f["al_final_del_plazo"].items()]
    if fila.get("resultado") == "cambia" and fila["desde"].get("visitas_de_mas_al_final"):
        L += ["", f"La decisión cambia si al final del plazo tus clientes te visitan {fila['desde']['visitas_de_mas_al_final']:.0%} más, unos {fila['desde']['tickets_de_mas_al_final']:g} tickets más por día en total."]
    L += ["", "**Qué distinguiría un negocio donde la espera afecta el regreso de otro donde no:** " + (
        f"los tickets de todo el día con el cambio puesto. Se separarían hacia el día {v['dia']} de trabajo. Si nadie vuelve, averiguarlo así cuesta unos {max(v['costaria_si_nadie_vuelve'], 0):,} pesos." if v and v["se_distingue"] else
        f"ni {v['en_dias']} días de tickets con el cambio puesto lo separarían con claridad." if v and "dia" in v else "en casi ningún modelo el regreso alcanza a pagarlo, así que averiguarlo no cambiaría nada.") +
        " Dos semanas no bastan: una prueba corta sin ventas de más no demuestra que no vayan a volver.",
          "", "También ayudaría, sin contratar: recordar una época en que la espera cambió mucho y ver las ventas de los dos meses siguientes; o reconocer a quien repite (tarjeta de sellos, teléfono) y comparar cuánto tarda en volver según lo que esperó. Eso hoy no se registra."]
    if e and f["accion"] == d["accion"] and e["lleva"]:
        L += ["", f"**Lo que sigue.** Llevas {e['lleva']} días de trabajo con el cambio. En {e['faltan']} más, dejarlo si {_corte(e)}. Si no, quitarlo: sería por prudencia, no porque esté probado que nadie vaya a volver."]
    elif e and f["accion"] == d["accion"]:
        L += ["", f"**Por etapas.** En la primera semana, contar otra vez el pico: la espera tiene que bajar. Si no baja, no hay nada que esperar de los clientes y se quita. A los {e['dia']} días de trabajo, dejarlo si {_corte(e)}."]
    return L + [""]


def _piezas(d, hacer):
    """Qué se usó de la biblioteca, qué se dejó fuera y por qué."""
    if not d.get("piezas"):
        return []
    marca = {"no cambia": "No", "cambia": "**Sí**", "impide cerrar": "**Impide cerrar**", "no se pudo evaluar": "**No se pudo evaluar**"}

    def cambia(q):
        if q["resultado"] == "impide cerrar":
            hasta = q.get("podria_perder_hasta")
            return f"**Impide cerrar.** Riesgo de hasta {hasta:,} pesos" if hasta is not None else "**Impide cerrar**"
        if q["resultado"] != "cambia":
            return marca[q["resultado"]]
        return f"**Sí.** {'Sin ella' if not q['desde']['valor'] else 'Si pesa bastante'} convendría {hacer[q['convendria']]}"
    L = ["Antes de cerrar, cada pieza se enciende en su rango y se vuelve a decidir. Ninguna se deja fuera sin decirlo.", "", "| Pieza | Cómo entró | ¿Cambia la decisión? | Por qué |", "| --- | --- | --- | --- |"]
    L += [f"| {PIEZA.get(q['pieza'], q['pieza'])} | {_mayuscula(q['trato'] or 'nadie la ha revisado')} | {cambia(q) if q['trato'] != 'la opción no la mueve' else 'No se prueba'} | {_mayuscula(q['por_que'])} |" for q in d["piezas"]]
    otros = [q for q in d["depende_de"] if q["de"] not in {p["pieza"] for p in d["piezas"] if p["resultado"] != "no cambia"}]
    return L + [f"| {_mayuscula(DE_QUE[q['de']])} | Aviso de los datos | {marca[q['resultado']]}{'. Según cuántos sean, convendría ' + hacer[q['convendria']] if q.get('convendria') else ''} | {_mayuscula(q['por_que'])} |" for q in otros] + [""]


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
        L.append(f"Repartidos en tramos, y con lo que cada modelo supone sobre los clientes que vuelven, la decisión es la misma: {hacer[q['decision']]}.")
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
    out = ["| Opción | Pesos por día con los clientes de hoy | Pesos por día al final del plazo, con los que vuelven | Cambio en la espera del pico |", "| --- | --- | --- | --- |"]
    for a, q in d["tabla"].items():
        if a != "nada":
            entre = lambda x: _pesos((min(v[0] for v in x.values()), max(v[2] for v in x.values())))
            out.append(f"| {_mayuscula(hacer[a])} | {entre(q['pesos_por_dia'])} | {entre(q['pesos_por_dia_al_final_del_plazo'])} | {q['cambio_en_espera_min']:+g} min{' (rebasa tu límite)' if q['vetada'] else ''} |")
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
    ultimo = [d for d in diario if d["paso"] in ("modelos_en_pie", "revision", "cierre")][-1]
    d, prueba = ultimo["decision"], plan["como"]["accion"] if por_aplicar and plan["como"]["alternar"] else None
    L += [_respuesta(d, prueba, hacer), "", *_que_la_movio(d, hacer)]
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
        L += ["", "## Qué daría cada opción", "", *_opciones(d, hacer), "", "Frente a no hacer nada. Los rangos salen de los modelos en pie; no son probabilidades.", "", *_mientras_aprende(d, hacer)]
        clientes = _clientes(d, hacer)
        L += ["## Los clientes que vuelven", "", *clientes] if clientes else []
        L += ["## Piezas revisadas antes de cerrar", "", *_piezas(d, hacer)] if d.get("piezas") else []
    s = _de(diario, "seguir_o_parar")
    if s and ultimo["paso"] != "revision" and not any(x["paso"] == "comparacion" for x in diario[diario.index(s[-1]):]) and ultimo["rivales"]:
        L += ["## Por qué " + ("probar antes" if prueba else "no seguir midiendo"), "", *_seguir(s[-1], hacer)]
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
