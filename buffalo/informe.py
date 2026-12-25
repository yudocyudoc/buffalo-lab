"""La página que ve el dueño. Solo repite lo que está en `resultado.json`; no calcula ni agrega nada."""
import html
import re

from .fuentes import DEL_DUENO

MESES = "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre".split()
ESTADO = {"recomendada": ("Conviene", "si"), "no_conviene": ("No conviene", "no"), "falta_un_dato": ("Todavía no se puede decir", "falta"),
          "las_piezas_no_coinciden": ("Los cálculos no coinciden", "falta"), "sin_evaluar": ("Nadie lo ha calculado", "falta")}
TITULO = {"registros": "Qué pasó con las ventas", "explicar": "Por qué pudo pasar", "caja_y_barra": "Cuánto espera la gente", "contratar": "Si conviene contratar"}
TABLA = {"pos": "ventas en caja", "comandas": "comandas", "sensor": "sensor de la puerta", "inventario": "inventario", "turnos": "turnos", "precios": "precios", "resenas": "reseñas", "contexto": "clima y festivos"}
CSS = """*{box-sizing:border-box}body{font:17px/1.55 system-ui,sans-serif;color:#1d2420;background:#f6f5f1;margin:0}main{max-width:760px;margin:auto;padding:32px 20px 64px}
h1{font-size:28px;line-height:1.2;margin:0 0 4px}h2{font-size:20px;margin:36px 0 10px}p{margin:0 0 10px}.sub{color:#5d665f}
ul{list-style:none;margin:0;padding:0}li{background:#fff;border:1px solid #dedcd3;border-radius:8px;padding:14px 16px;margin-bottom:10px}
.e{display:inline-block;font-weight:650;font-size:14px;border-radius:4px;padding:2px 8px;margin-bottom:4px}.si{background:#d9efdd;color:#14502a}.no{background:#f7dcd6;color:#7c2414}.falta{background:#f6e8c3;color:#604405}
table{border-collapse:collapse;width:100%;font-size:14px}td,th{text-align:left;padding:6px 8px;border-bottom:1px solid #dedcd3;vertical-align:top}.t{overflow-x:auto}details{margin-top:36px}summary{cursor:pointer;font-weight:600}
@media(prefers-color-scheme:dark){body{background:#171b18;color:#e8ebe7}li{background:#212723;border-color:#38403a}.sub{color:#a3ada5}td,th{border-color:#38403a}}"""


CORTO = {"margen_ticket": "lo que deja cada ticket", "costo_turno": "lo que cuesta una persona más al día", "hora_pico": "a qué hora es el pico"}


def _t(x):
    """Texto seguro, con las fechas y los nombres como se dicen."""
    x = re.sub(r"(\d{4})-(\d{2})-(\d{2})", lambda m: f"{int(m[3])} de {MESES[int(m[2]) - 1]}", str(x))
    x = re.sub(r"cambiaron ([+-])([\d.]+)%", lambda m: f"{'subieron' if m[1] == '+' else 'bajaron'} {m[2]}%", x)
    for k, v in CORTO.items():
        x = x.replace(k, v)
    return html.escape(re.sub(r"(\d)%", r"\1 %", x))


def _para(x):
    """«Para» solo va antes de un infinitivo; el motor a veces manda la frase ya hecha."""
    return f"Para {x}" if re.match(r"\w+(ar|er|ir|arlo|erlo|irlo)\b", x) else x[0].upper() + x[1:]


def pagina(r):
    q = r["respuestas"]
    a, z = min(v["desde"] for v in r["inventario"].values()), max(v["hasta"] for v in r["inventario"].values())
    out = [f"<h1>Qué pasa en {html.escape(r['caso'])}</h1><p class=sub>Con los registros del {_t(a)} al {_t(z)}.</p><h2>Qué hacer</h2><ul>"]
    for x in r["acciones"]:
        nombre, clase = ESTADO[x["estado"]]
        out.append(f"<li><span class='e {clase}'>{nombre}</span><br><b>{_t(x['accion'][0].upper() + x['accion'][1:])}</b><br>{_t(_motivo(x, q))}</li>")
    out.append("</ul>")
    for k, v in q.items():
        out.append(f"<h2>{TITULO[k]}</h2><p>{_t(v['resumen'][0].upper() + v['resumen'][1:])}</p>")
        if k == "explicar" and v["pudo"] and v["datos"]["causas_posibles"]:
            out.append("<p>Pudo ser que:</p><ul>" + "".join(f"<li>{_t(c)}</li>" for c in v["datos"]["causas_posibles"]) + "</ul>")
        if k == "explicar" and v["pudo"] and v["datos"]["cruces"]:
            out.append("<p>Lo que ya dicen los registros:</p><ul>" + "".join(f"<li>{_t(c['dice'])}</li>" for c in v["datos"]["cruces"].values()) + "</ul>")
        if v["no_descuenta"]:
            out.append(f"<p class=sub>Aquí no se tomó en cuenta: {_t(', '.join(v['no_descuenta']))}.</p>")
    for quien, titulo in (("dueño", "Lo que necesito preguntarle"), ("medir", "Lo que haría falta medir"), ("probar", "Lo que solo se sabe probando"), ("negocio", "Registros que no existen")):
        f = [x for x in r["falta"] if x["quien"] == quien]
        if f:
            out.append(f"<h2>{titulo}</h2><ul>" + "".join(f"<li><b>{_t(DEL_DUENO.get(x['dato'], x['dato'])[:1].upper() + DEL_DUENO.get(x['dato'], x['dato'])[1:])}</b><br>{_t(_para(x['para']))}{'. Sin esto no se decide' if x['critico'] else ''}.</li>" for x in f) + "</ul>")
    out.append("<details><summary>De dónde sale cada cosa</summary><div class=t><table><tr><th>Registro</th>" + "".join(f"<th>{TITULO[k]}</th>" for k in q) + "</tr>")
    for t in r["inventario"]:
        out.append(f"<tr><td>{TABLA.get(t, html.escape(t))}</td>" + "".join(f"<td>{_t(v['fuentes'][t])}</td>" for v in q.values()) + "</tr>")
    out.append("<tr><td>Periodo</td>" + "".join(f"<td>{_t(' a '.join(v['periodo']))}</td>" for v in q.values()) + "</tr>")
    out.append("<tr><td>Repeticiones y semilla</td>" + "".join(f"<td>{_t(v['azar'].get('repeticiones', '—'))}; {_t(v['azar'].get('semilla', '—'))}</td>" for v in q.values()) + "</tr>")
    out.append("<tr><td>Código</td>" + "".join(f"<td>{_t(v['version'].get('commit'))}{' con cambios sin guardar' if v['version'].get('sin_guardar') else ''}</td>" for v in q.values()) + "</tr>")
    out.append(f"</table></div><p class=sub>Resultado {r['huella']}.</p></details>")
    return f"<!DOCTYPE html><html lang=es><meta charset=utf-8><meta name=viewport content='width=device-width,initial-scale=1'><title>Qué pasa en {html.escape(r['caso'])}</title><style>{CSS}</style><main>{''.join(out)}</main></html>\n"


def _motivo(x, q):
    if x["estado"] in ("falta_un_dato", "sin_evaluar") and x["falta"]:
        return "Falta saber " + "; ".join(dict.fromkeys(DEL_DUENO.get(f["dato"], f["dato"]) for f in x["falta"])) + "."
    if x["estado"] == "no_conviene":
        return " ".join(q[p]["resumen"] for p in x["quien_la_evaluo"][:1])
    return x["motivo"][0].upper() + x["motivo"][1:] + "."
