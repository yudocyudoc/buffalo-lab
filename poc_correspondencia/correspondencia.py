"""Comprobación de ligaduras explícitas; no prueba el lema ni decide E6."""
from linter_cientifico.soporte import universal


def _identificador(x):
    return (type(x) is int and x >= 0) or (type(x) is str and bool(x))


def comprobar(obligaciones, datos):
    """Cada obligación declara id -> (operador, referencia izq, referencia der)."""
    mapa, valores, invalidos = {}, {}, []
    for clave, (op, izquierda, derecha) in obligaciones.items():
        if op not in ("igual", "pertenece"):
            raise ValueError(f"Operador no admitido: {op}")
        mapa[clave] = [(clave, "izquierda"), (clave, "derecha")]
        a, b = datos.get(izquierda), datos.get(derecha)
        bien_a = _identificador(a)
        bien_b = (_identificador(b) if op == "igual" else
                  isinstance(b, (tuple, list)) and all(_identificador(v) for v in b))
        for lado, ref, valor, bien in [("izquierda", izquierda, a, bien_a), ("derecha", derecha, b, bien_b)]:
            if bien:
                valores[clave, lado] = valor
            elif valor is not None:
                invalidos.append({"instancia": clave, "operando": ref, "valor": valor})
    def relacion(clave, v):
        a, b = v
        eq = lambda x, y: type(x) is type(y) and x == y
        return eq(a, b) if obligaciones[clave][0] == "igual" else any(eq(a, z) for z in b)
    r = universal(mapa, valores, relacion)
    for fila in r["faltantes"] + r["refutaciones"]:
        spec = obligaciones[fila["instancia"]]
        fila["operador"] = spec[0]
        fila["operandos"] = [spec[1 if lado == "izquierda" else 2] for _, lado in fila["operandos"]]
    r["operandos_invalidos"] = invalidos
    return r


def desde_t1(afirmacion, condicion, *, via_comprometida, prefijo="c0"):
    """Adaptador R11a. La vía procede del compromiso, no del veredicto."""
    if via_comprometida not in ("E3", "E4"):
        raise ValueError("Vía no cubierta")
    izq, der = f"{prefijo}.predicado.jornada", f"{prefijo}.afirmacion.mascara"
    obligaciones = {prefijo: ("igual" if via_comprometida == "E3" else "pertenece", izq, der)}
    datos = {}
    p = (condicion or {}).get("predicado", {})
    if isinstance(p, dict):
        datos[izq] = p.get("jornada")
    obs = (afirmacion or {}).get("observables")
    celdas = []
    if isinstance(obs, list) and obs:
        for o in obs:
            m = o.get("mascara") if isinstance(o, dict) else None
            if not isinstance(m, list) or not m:
                break
            if any(not isinstance(x, dict) or not _identificador(x.get("jornada")) or x.get("brazo") not in ("referencia", "intervencion") for x in m):
                break
            celdas.extend((x["brazo"], type(x["jornada"]), x["jornada"]) for x in m)
        else:
            dias = {(t, j) for _, t, j in celdas}
            if via_comprometida == "E3" and len(dias) == 1:
                datos[der] = next(iter(dias))[1]
            elif via_comprometida == "E4":
                datos[der] = sorted([j for t,j in dias if all((b,t,j) in celdas for b in ("referencia","intervencion"))], key=lambda j:(str(type(j)),str(j)))
    return obligaciones, datos
