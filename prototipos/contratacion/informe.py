"""Lo que se le entrega al dueño, a partir del diario de la investigación. Solo reescribe; no calcula nada nuevo."""

HACER = {"nada": "dejar el personal como está", "mover_a_caja": "pasar a una persona de la barra a la caja en el pico",
         "mover_a_barra": "pasar a una persona de la caja a la barra en el pico", "horario_caja": "mover el turno flojo al pico, en caja",
         "horario_barra": "mover el turno flojo al pico, en barra", "contratar_caja": "contratar a otra persona para caja",
         "contratar_barra": "contratar a otra persona para barra"}
MIDE = {"tickets_pico": "tickets en el pico", "se_van": "grupos que dejan la fila", "formados": "grupos formados", "pendientes": "pedidos pendientes"}
VE = {"formados": "grupos formados", "pendientes": "pedidos pendientes", "se_van": "grupos que dejan la fila, por pico",
      "miran": "grupos que miran y no entran, por pico", "cobro": "minutos por cobro", "preparacion": "minutos por pedido"}


def _respuesta(d, probado=False):
    a, seguro = d["accion"], d["alcanza_para_decidir"]
    if a == "nada":
        return "**No conviene contratar por ahora.** " + ("Tampoco compensa cambiar puestos ni turnos." if seguro else
                                                        "Es provisional: queda una explicación en la que sí compensaría.")
    if not a.startswith("contratar"):
        return f"**No hace falta contratar para esto.** Lo que más compensa es {HACER[a]}, sin subir la nómina."
    if probado:
        return f"**{'Sí conviene' if seguro else 'Probablemente conviene'} {HACER[a]}.**"
    return (f"**Todo apunta a {HACER[a]}**, pero antes de comprometer el sueldo hay que probarlo dos semanas." if seguro else
            f"**Todavía no se sabe.** Antes de {HACER[a]}, hay que probarlo dos semanas.")


def _y_ademas(rivales):
    if "equipo" in rivales:
        return ["Si lo que frena es el equipo o el espacio, lo que habría que comparar es otro equipo o pedidos más simples. Aquí no se evaluó.", ""]
    return []


def _de(diario, paso):
    return [d for d in diario if d["paso"] == paso]


def _a(par, u=""):
    return f"{par[0]:g} a {par[1]:g}{u}"


def _tabla(d):
    out = ["| Opción | Pesos por día frente a no hacer nada | Cambio en la espera completa |", "| --- | --- | --- |"]
    for a, q in d["tabla"].items():
        if a == "nada":
            continue
        lo, hi = min(v[0] for v in q["pesos_por_dia"].values()), max(v[2] for v in q["pesos_por_dia"].values())
        out.append(f"| {HACER[a].capitalize()} | {lo:+,.0f} a {hi:+,.0f} | {q['cambio_en_espera_min']:+g} min{' (rebasa tu límite)' if q['vetada'] else ''} |")
    return out


def antes_de_probar(diario, plan):
    c, L = _de(diario, "cuenta_rapida")[0], []
    L += ["# ¿Conviene contratar para las horas pico?", "", f"> {_de(diario, 'pregunta')[0]['texto']}", ""]
    if not plan:
        return "\n".join(L + [c["cierra"], ""])
    p = _de(diario, "modelos_en_pie")
    d = p[-1]["decision"]
    if not p[-1]["rivales"]:
        return "\n".join(L + ["**No lo sé.** Ningún modelo reproduce a la vez los registros y lo que se midió. Antes de decidir hay que revisar "
                               "las mediciones o ampliar los modelos; mientras tanto, no cambiaría nada.", ""])
    L += [_respuesta(d), "",
          "## La cuenta", "",
          f"- En el pico hay {c['tickets_en_pico']:g} tickets por día.",
          f"- Para pagar otro turno habría que recuperar de {_a(c['ventas_por_recuperar'])} tickets diarios, "
          f"entre {c['como_parte_del_pico'][0]:.0%} y {c['como_parte_del_pico'][1]:.0%} del pico."]
    e = c.get("entran_y_no_compran_de_mas")
    if e:
        L.append(f"- Comparando entradas con tickets, en el pico «faltan» {e['grupos_por_dia']:g} grupos por día. No es una medida de ventas perdidas: {e['cuidado']}.")
    L += ["", "## Lo que se midió", ""]
    for q in _de(diario, "pregunta_al_dueno"):
        L.append(f"- {q['pregunta']} «{q['respuesta'].capitalize()}», dicho por el dueño.")
    for q in _de(diario, "dato_recibido"):
        L.append("- " + "; ".join(f"{VE[k]}: {v:g}" for k, v in q["visto"].items()) + ".")
    L += ["", "## Explicaciones que siguen en pie", "", "Son hipótesis. Cada una dice qué la haría caer.", ""]
    for q in p[-1]["rivales"].values():
        L.append(f"- {q['dice']} Se perderían de {_a(q['se_pierden_por_dia'])} ventas por día. **Cae si** {q['cae_si']}.")
    L += ["", *_y_ademas(p[-1]["rivales"]), "## Opciones", "", *_tabla(d), "", "No incluye clientes que vuelvan más. Los rangos salen de los modelos en pie; no son probabilidades.", ""]
    if "se_espera" in plan:
        z = plan["plazos"]
        L += ["## Qué se espera, fijado antes de probar", "", f"Prueba: {plan['prueba']}.", "",
              "| Diferencia entre días con y sin | " + " | ".join(plan["se_espera"]) + " |", "| --- |" + " --- |" * len(plan["se_espera"])]
        for k, n in MIDE.items():
            L.append(f"| {n.capitalize()} | " + " | ".join(_a(v[k]) for v in plan["se_espera"].values()) + " |")
        m, r = plan["lo_minimo_que_veria_la_prueba"], z["mediano_plazo"]
        alto = r["extremo_alto"]["tickets_de_mas_por_dia"]
        L += ["", f"Mirando solo los tickets, dos semanas no distinguirían un efecto menor de {m['tickets_por_dia']:g} por día.", "",
              "| Plazo | Tickets de más por día |", "| --- | --- |", f"| Primeras semanas | {_a(z['inmediato']['entre'])} |",
              f"| Ya con práctica | {_a(z['corto_plazo']['entre'])} |",
              f"| A seis meses, si además vuelven más clientes (hipótesis) | hasta {alto['semana 26']:g} |", ""]
    if plan["supuestos"]:
        L += ["Depende de esto: " + " ".join(plan["supuestos"]), ""]
    L += [f"Revisar el efecto inmediato {plan['revisar_en']['efecto_inmediato']}, y los clientes que vuelven {plan['revisar_en']['clientes_que_vuelven']}.", ""]
    return "\n".join(L)


def despues_de_probar(diario, plan):
    c, r = _de(diario, "comparacion")[0], _de(diario, "revision")[0]
    L = ["# Qué pasó en la prueba", "", _respuesta(r["decision"], True), "",
         "| Diferencia entre días con y sin | Observado | " + " | ".join(f"Proyectado: {k}" for k in plan["se_espera"]) + " |",
         "| --- | --- |" + " --- |" * len(plan["se_espera"])]
    for k, n in MIDE.items():
        L.append(f"| {n.capitalize()} | {c['observado'][k]:+.1f} | " + " | ".join(
            _a(v[k]) + (" (fuera)" if k in c["por_rival"][q]["fuera_de_lo_proyectado"] else "") for q, v in plan["se_espera"].items()) + " |")
    L.append("")
    if c["no_sostienen_la_proyeccion"]:
        L += ["No se sostiene lo que proyectaba: " + ", ".join(c["no_sostienen_la_proyeccion"]) + ".", ""]
    for q in _de(diario, "supuesto_retirado"):
        L += ["Se retira un supuesto: " + " ".join(q["cual"]) + f" Motivo: {q['motivo']}.", ""]
    if r["rivales"]:
        L += ["Siguen en pie:", ""] + [f"- {q['dice']}" + (" Solo en versiones en las que el cambio ayudaría menos de lo proyectado." if k in c["no_sostienen_la_proyeccion"] else "")
                                         for k, q in r["rivales"].items()] + ["", *_y_ademas(r["rivales"]), *_tabla(r["decision"]), ""]
    L += [f"Falta por ver si vuelven más clientes. Esta prueba no lo puede mostrar: hay que mirarlo {plan['revisar_en']['clientes_que_vuelven']}.", ""]
    return "\n".join(L)
