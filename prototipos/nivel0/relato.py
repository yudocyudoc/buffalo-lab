"""Las explicaciones en palabras. Salen de los supuestos retirados y de los valores, para no traducirlas a mano."""
from .nucleo import CONSTANTES, DESVIO, ENTRA, PRIMERO, SALE, SIN_ERROR

FIJAS = {SIN_ERROR: "el medidor tiene un error fijo", CONSTANTES: "algún flujo no fue constante",
         PRIMERO[ENTRA]: "ya había «otra entrada» desde el principio", PRIMERO[SALE]: "ya había «otra salida» desde el principio",
         PRIMERO[DESVIO]: "el medidor se desvía desde el principio"}


def contar(i, explicacion, solo=None):
    """Qué habría pasado y quién lo habría provocado, si esta explicación es la cierta. Con `solo`, esa parte de ella."""
    pasos, cuando = {}, lambda s: s[s.rindex("("):]
    for s in sorted(explicacion if solo is None else solo, key=lambda s: (cuando(s) if "(tramo" in s else "", s)):
        if s in FIJAS:
            pasos[s] = [FIJAS[s]]
            continue
        q = s[s.index("«") + 1:s.index("»")]
        if s.startswith("la medición"):
            pasos[s] = [s.replace("es exacta", "está mal")]
        elif s.startswith(f"«{q}» quedó"):
            pasos[s] = [s.replace("quedó", "no quedó")]
        elif s.startswith(f"«{q}» no cambió"):
            pasos[s] = [f"«{q}» {'' if i._pedido(q, int(cuando(s)[7:-1]) - 1) in explicacion else 'quedó como se pidió, pero '}otro cambio lo movió {cuando(s)}"]
        elif s.startswith("repetir"):
            pasos[s] = [s.replace("mueve", "no movió")]
        elif s.startswith(f"«{q}» vuelve"):
            pasos.setdefault(q, []).append(f"que no volvió atrás al deshacerla {cuando(s)}")
        else:
            _, k = i.origenes[s]
            verbo = _verbo(i, explicacion, q, k)
            pasos.setdefault(q, []).append(_quien(q, verbo, "sigue igual" in s, k in i.deshace_a, bool(pasos.get(q))) + f" {cuando(s)}")
            m = next((m for m, j in i.deshace_a.items() if j == k), None)
            if "sigue igual" not in s and m and i._vuelve(q, m) not in explicacion:
                pasos[q].append(f"que volvió atrás al deshacerla (tramo {m + 1})")
    return "; ".join(_unir(p) for p in pasos.values()) or "nada fuera de lo previsto"


def _verbo(i, explicacion, q, k):
    antes, despues = (i._rango({f"{q}·{j}": 1}, i.supuestos - explicacion) for j in (k - 1, k))
    if q in (ENTRA, SALE, DESVIO):
        return "apareció" if antes == (0, 0) else "terminó" if despues == (0, 0) else "cambió"
    return "cambió"


def _quien(q, verbo, sola, deshacer, sigue):
    if q == DESVIO:
        return {"apareció": "el medidor empezó a desviarse", "terminó": "el medidor dejó de desviarse"}.get(verbo, "cambió el desvío del medidor")
    if sola:
        return f"{'' if sigue else f'«{q}» '}{verbo} por su cuenta"
    actor = "deshacer la intervención" if deshacer else "la intervención"
    if sigue:
        return f"{actor} la {'terminó' if verbo == 'terminó' else 'movió'}"
    return f"{actor} {dict(apareció='provocó', terminó='terminó').get(verbo, 'movió')} «{q}»"


def _unir(partes):
    if len(partes) == 1:
        return partes[0]
    return partes[0] + "".join(f", {p}" if p.startswith("que ") else f" y {p}" for p in partes[1:])
