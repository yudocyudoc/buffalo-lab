"""Propiedad ID-01 para dos familias sintéticas, con tres rivales y dominio unitario por modelo."""

import hashlib
import json


ORDENES = ("ABC", "CBA")
ETIQUETAS = (("alfa", "bravo", "cobre"), ("zeta", "delta", "kilo"))


def referencias(compartido, etiquetas):
    hip = {h: f"hip-id01-{n}@1" for h, n in zip("ABC", etiquetas, strict=True)}
    modelos = {m: f"mod-id01-{n}@1" for m, n in zip(("mA", "mB", "mC"), etiquetas, strict=True)}
    if compartido:
        del modelos["mB"]
    if len(set([*hip.values(), *modelos.values()])) != len(hip) + len(modelos):
        raise ValueError("La transformación debe ser biyectiva")
    return hip, modelos


def modelo_de(h, compartido):
    return "mA" if h == "B" and compartido else f"m{h}"


def canonico(objeto, inversa):
    """Sustituye referencias exactas; conserva las listas ordenadas con significado científico."""
    if isinstance(objeto, dict):
        return {inversa.get(k, k): canonico(v, inversa) for k, v in objeto.items()}
    if isinstance(objeto, list):
        return [canonico(v, inversa) for v in objeto]
    if isinstance(objeto, str):
        return inversa.get(objeto, objeto)
    return objeto


def huella(objeto):
    return hashlib.sha256(json.dumps(objeto, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()


def rechazo_representacion(diagnosticos):
    errores = [d for d in diagnosticos if d.get("nivel", "error") == "error"]
    return bool(errores) and all(
        d["codigo"] == "SPEC008-COMPROMISO" and "restricción de representación" in d["mensaje"].lower()
        and any(p in d["mensaje"].lower() for p in ("cada modelo a una sola hipótesis",
                                                    "modelo compartido entre rivales"))
        for d in errores)


def proyectar_e4(filas, inversa):
    vinculos = []
    for fila in filas:
        if fila["rol"] != "rival":
            raise ValueError("El caso no declaró testigos")
        hipotesis = fila.get("hipotesis_refs")
        if hipotesis is None:
            hipotesis = [fila["hipotesis_ref"]]
        for hip in hipotesis:
            vinculos.append([inversa[hip], inversa[fila["modelo_ref"]], fila["estado"],
                             sorted(fila["vectores_compatibles"]), fila["exclusion_exhaustiva"]])
    return sorted(vinculos)


def contrastar(casos, compartido):
    """Comprueba la equivalencia de los insumos antes de juzgar la simetría y la conclusión."""
    combinaciones = {(orden, numero) for orden in ORDENES for numero in range(len(ETIQUETAS))}
    if len(casos) != len(combinaciones) or {(c["orden"], c["etiquetas"]) for c in casos} != combinaciones:
        raise ValueError("Matriz de transformaciones incompleta o repetida")
    for c in casos:
        hip, modelos = referencias(compartido, ETIQUETAS[c["etiquetas"]])
        if (c["hipotesis"], c["modelos"]) != (hip, modelos) or c["orden_en_compromiso"] != [hip[h] for h in c["orden"]]:
            raise ValueError("Las referencias y el orden del compromiso no ejecutan la transformación declarada")
    if len({c["insumos_sha256"] for c in casos}) != 1:
        raise ValueError("Los insumos científicos difieren después de invertir la biyección")
    fallos = []
    admisiones = {c["admision"] for c in casos}
    if not admisiones <= {"admitido", "rechazo_representacion"}:
        raise ValueError("Admisión sin clasificar")
    if len(admisiones) > 1:
        fallos.append("La transformación cambia la admisión")
    if not compartido and "rechazo_representacion" in admisiones:
        fallos.append("La familia con modelos exclusivos es representable")
    admitidos = [c for c in casos if c["admision"] == "admitido"]
    compatibles = {"A", "B"} if compartido else {"A"}
    esperados = sorted([h, modelo_de(h, compartido), "cumple" if h in compatibles else "no_cumple",
                        [0] if h in compatibles else [], h not in compatibles] for h in "ABC")
    for c in admitidos:
        etiqueta = f"{c['orden']}/{c['etiquetas']}"
        if c["e4"] != esperados:
            fallos.append(f"{etiqueta}: E4 no conserva las asociaciones y sus ajustes")
        decision = c["e6"]
        cumple = (decision[:2] == ["abstencion", None] if compartido else
                  decision == ["cumple", "A", "estructural_condicionada", "preferencia_condicionada"])
        if not cumple:
            fallos.append(f"{etiqueta}: E6 difiere de la conclusión autorizada")
    if admitidos and any((c["e4"], c["e6"]) != (admitidos[0]["e4"], admitidos[0]["e6"])
                         for c in admitidos[1:]):
        fallos.append("La transformación cambia E4 o E6 después de invertir los nombres")
    return fallos
