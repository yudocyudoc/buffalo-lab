"""Examina a Buffalo con mundos y presupuestos que escribió otra persona. El formato está en EXAMEN.md.

    python -m prototipos.nivel0.examen revisar carpeta      # ¿está bien escrito? No corre a Buffalo
    python -m prototipos.nivel0.examen correr carpeta       # escribe resultado.json y resultado.md
    python -m prototipos.nivel0.examen calificar carpeta    # compara con clave.json

La carpeta lleva tres archivos: visible.json (lo único que recibe Buffalo), oculto.json (lo que contesta el simulador) y
clave.json. Al correr no se muestra nada de lo oculto, y de la clave solo se anota su huella. Solo corre la versión congelada.
"""
from concurrent.futures import ThreadPoolExecutor
from fractions import Fraction
from hashlib import sha256
import json
from multiprocessing import get_context
import os
from pathlib import Path
import sys

from .correr import legible
from .dirigir import ECONOMICO, RIESGO, dirigir
from .doce.__main__ import escribir
from .doce.calificar import COMPROBACIONES, calificar, gasto
from .nucleo import DESVIO, ENTRA, RESERVADOS, SALE

AQUI = Path(__file__).parent
CONGELADA = "54b88f2a11054aefe1ffeb1f86d0b255ec7cea75"      # el commit que se examina
HUELLA = "387b4cd546dc2d8e0aa0a6555d5f48d4afde8a2f23a63c9b59bdb76f140e1129"
BUFFALO = ("dirigir.py", "nucleo.py", "algebra.py", "cierre.py", "relato.py", "correr.py", "../atms.py")
ERROR = "error fijo del medidor"
PLAZO = 900                                                 # segundos por investigación; si no termina, también es un resultado
RAZONES = {"suficiencia", "robustez", "indistinguibilidad", "límite económico", "límite material", "límite computacional", "insuficiencia estructural", RIESGO, ECONOMICO}
exacto = lambda x: Fraction(str(x))


def huella_de_buffalo():
    """La de su texto, para que no cambie con los finales de línea de Windows."""
    return sha256("\0".join((AQUI / a).read_text(encoding="utf-8") for a in BUFFALO).encode()).hexdigest()


# ---------- el mundo ----------
class Mundo:
    """Contesta lo que se le pide y nada más. `fenomenos` es lo que de verdad pasa y nadie declaró."""

    def __init__(self, problema, oculto, fenomenos):
        self._acciones, self._acumulacion = problema["acciones"], problema["acumulacion"]
        self._entradas, self._salidas = problema["entradas"], problema["salidas"]
        self._capacidad = None if problema.get("capacidad") is None else exacto(problema["capacidad"])
        self._minuto, self._nivel = problema["lecturas"][0][0], exacto(oculto["nivel"])
        self._flujos = {q: exacto(v) for q, v in oculto["flujos"].items()} | dict.fromkeys((ENTRA, SALE, DESVIO, ERROR), Fraction(0))
        self._fenomenos, self._activos, self._desviado = fenomenos, set(), Fraction(0)
        self._veces, self._medidas = {}, {}
        self.pedidas, self.minimo, self.incidentes = [], None, []
        self._actualizar()
        self.lecturas_iniciales = [[self._minuto, self._marca()]]
        for t, _ in problema["lecturas"][1:]:
            self.lecturas_iniciales.append(self._esperar(t - self._minuto))
        self.minimo = self._nivel

    def _ocurrio(self, cuando):
        if cuando == "desde el principio":
            return True
        if "minuto" in cuando:
            return self._minuto >= cuando["minuto"]
        return self._veces.get(cuando["al_aplicar"], 0) >= cuando.get("vez", 1)

    def _toca(self, f):
        if "mientras" in f:
            m = f["mientras"]
            return self._flujos[m["flujo"]] < exacto(m["menos_de"]) if "menos_de" in m else self._flujos[m["flujo"]] > exacto(m["mas_de"])
        return self._ocurrio(f["cuando"]) and not ("hasta" in f and self._ocurrio(f["hasta"]))

    def _actualizar(self):
        for n, f in enumerate(self._fenomenos):
            if "que" in f and self._toca(f) != (n in self._activos):
                self._activos ^= {n}
                self._flujos[f["que"]] += exacto(f["suma"]) * (1 if n in self._activos else -1)
                if f["que"] not in (DESVIO, ERROR):
                    self._flujos[f["que"]] = max(self._flujos[f["que"]], Fraction(0))

    def _balance(self):
        return sum(self._flujos[q] for q in [*self._entradas, ENTRA]) - sum(self._flujos[q] for q in [*self._salidas, SALE])

    def _marca(self):
        return self._nivel + self._flujos[ERROR] + self._desviado

    def pedir(self, orden):
        (que, cual), = orden.items()
        self.pedidas.append({que: cual})
        return {"medir": self._medir, "aplicar": self._aplicar, "esperar": self._esperar}[que](cual)

    def _medir(self, que):
        self._medidas[que] = vez = self._medidas.get(que, 0) + 1
        mal = sum(exacto(f["suma"]) for f in self._fenomenos if f.get("medicion") == que and f.get("vez", 1) == vez)
        return (self._nivel if que == self._acumulacion else self._flujos[que]) + mal

    def _aplicar(self, nombre):
        accion = self._acciones[nombre]
        toca = bool(accion.get("cambia") or accion.get("fija"))
        for n in (nombre, *["cualquiera"] * toca):
            self._veces[n] = self._veces.get(n, 0) + 1
        real = next((f["hace"] for f in self._fenomenos if f.get("accion") == nombre and f.get("vez", self._veces[nombre]) == self._veces[nombre]), accion)
        for tubo, v in real.get("fija", {}).items():
            self._flujos[tubo] = exacto(v)
        for tubo, v in real.get("cambia", {}).items():
            self._flujos[tubo] = max(self._flujos[tubo] + exacto(v), Fraction(0))
        self._actualizar()

    def _esperar(self, minutos):
        for _ in range(int(minutos)):
            self._nivel += self._balance()
            for paso, fuera, tope in (("se vació", self._nivel < 0, Fraction(0)), ("se derramó", self._capacidad is not None and self._nivel > self._capacidad, self._capacidad)):
                if fuera:
                    self._nivel = tope
                    self.incidentes.append(f"{paso} en el minuto {self._minuto + 1}")
            self._desviado += self._flujos[DESVIO]
            self._minuto += 1
            self.minimo = self._nivel if self.minimo is None else min(self.minimo, self._nivel)
            self._actualizar()
        return [self._minuto, self._marca()]

    def verdad(self):
        """Solo para calificar, cuando la investigación ya terminó."""
        return {self._acumulacion: self._nivel, **{q: self._flujos[q] for q in [*self._entradas, *self._salidas]}, "balance": self._balance()}


# ---------- ¿están bien escritos los archivos? ----------
def _campos(donde, dado, pide, acepta=()):
    dado = {k for k in dado if not k.startswith("_")}
    return [f"{donde}: falta «{k}»" for k in sorted(set(pide) - dado)] + [f"{donde}: no se conoce «{k}»" for k in sorted(dado - set(pide) - set(acepta))]


def _condicion(donde, c, acciones):
    if c == "desde el principio":
        return []
    if not isinstance(c, dict) or not ({"minuto"} == set(c) or {"al_aplicar"} <= set(c) <= {"al_aplicar", "vez"}):
        return [f"{donde}: no se entiende cuándo ocurre"]
    return [f"{donde}: no existe la acción nombrada"] if "al_aplicar" in c and c["al_aplicar"] not in {*acciones, "cualquiera"} else []


def _fenomeno(donde, f, p):
    flujos = {*p["entradas"], *p["salidas"]}
    if "medicion" in f:
        return _campos(donde, f, ["medicion", "suma"], ["vez"]) or [f"{donde}: eso no se puede medir"] * (f["medicion"] not in p["costos"])
    if "accion" in f:
        return _campos(donde, f, ["accion", "hace"], ["vez"]) or [f"{donde}: no existe la acción nombrada"] * (f["accion"] not in p["acciones"]) + _campos(donde, f["hace"], [], ["cambia", "fija"]) \
            + [f"{donde}: nombra un flujo que no está declarado"] * (not {*f["hace"].get("cambia", {}), *f["hace"].get("fija", {})} <= flujos)
    if "mientras" in f:
        m = f["mientras"]
        return _campos(donde, f, ["que", "suma", "mientras"]) or [f"{donde}: «mientras» lleva un flujo declarado, distinto del que cambia, y «menos_de» o «mas_de»"] * (
            set(m) not in ({"flujo", "menos_de"}, {"flujo", "mas_de"}) or m["flujo"] not in flujos - {f["que"]}) + [f"{donde}: no se conoce esa cantidad"] * (f["que"] not in {*flujos, ENTRA, SALE, DESVIO, ERROR})
    return _campos(donde, f, ["que", "suma", "cuando"], ["hasta"]) or [f"{donde}: no se conoce esa cantidad"] * (f["que"] not in {*flujos, ENTRA, SALE, DESVIO, ERROR}) \
        + _condicion(donde, f["cuando"], p["acciones"]) + (_condicion(donde, f["hasta"], p["acciones"]) if "hasta" in f else [])


def _visible(n, p):
    donde = f"visible/{n}"
    if mal := _campos(donde, p, ["acumulacion", "entradas", "salidas", "lecturas", "costos", "acciones", "objetivo", "encargos"], ["capacidad"]):
        return mal
    flujos, nombres = {*p["entradas"], *p["salidas"]}, [p["acumulacion"], *p["entradas"], *p["salidas"]]
    tiempos = [t for t, _ in p["lecturas"]]
    pasos = {b - a for a, b in zip(tiempos, tiempos[1:])}
    mal += [f"{donde}: nombres repetidos o reservados"] * (len(set(nombres)) < len(nombres) or bool(RESERVADOS & set(nombres)))
    mal += [f"{donde}: hacen falta dos lecturas o más, en minutos enteros y a intervalos iguales"] * (len(pasos) != 1 or not all(isinstance(t, int) for t in tiempos) or min(pasos) < 1)
    mal += [f"{donde}: «costos» nombra algo que no está declarado"] * (not set(p["costos"]) <= set(nombres))
    mal += _campos(f"{donde}/objetivo", p["objetivo"], ["cambio_min", "cambio_max", "horizonte"], ["tope"])
    for a, x in p["acciones"].items():
        mal += _campos(f"{donde}/acciones/{a}", x, ["costo"], ["cambia", "fija"])
        mal += [f"{donde}/acciones/{a}: nombra un flujo que no está declarado"] * (not {*x.get("cambia", {}), *x.get("fija", {})} <= flujos)
    mal += [f"{donde}: falta una acción de costo 0 que no cambie nada"] * (not any(not x.get("cambia") and not x.get("fija") and x.get("costo") == 0 for x in p["acciones"].values()))
    for e, x in p["encargos"].items():
        if campos := _campos(f"{donde}/encargos/{e}", x, ["preguntas", "limites"]):
            mal += campos
            continue
        mal += _campos(f"{donde}/encargos/{e}/limites", x["limites"], ["presupuesto", "minutos", "nivel_minimo"])
        mal += [f"{donde}/encargos/{e}: «preguntas» lleva «actuar», «explicar» o las dos, sin repetir"] * (sorted(x["preguntas"]) not in (["actuar"], ["explicar"], ["actuar", "explicar"]))
    return mal


def revisar(visible, oculto, clave=None):
    """Lo que está mal escrito. De lo oculto dice dónde, no qué."""
    mal = [] if set(visible) == set(oculto) else ["visible.json y oculto.json no tienen los mismos problemas"]
    for n in [n for n in visible if n in oculto]:
        p, o = visible[n], oculto[n]
        malo = _visible(n, p) or _campos(f"oculto/{n}", o, ["nivel", "flujos", "mundos"])
        if not malo and set(o["flujos"]) != {*p["entradas"], *p["salidas"]}:
            malo = [f"oculto/{n}: «flujos» lleva el valor real de cada entrada y salida declarada"]
        for m, fenomenos in {} if malo else o["mundos"].items():
            donde = f"oculto/{n}/{m}"
            suyo = [x for k, f in enumerate(fenomenos, 1) for x in _fenomeno(f"{donde}, fenómeno {k}", f, p)]
            if not suyo and [[t, exacto(v)] for t, v in p["lecturas"]] != Mundo(p, o, fenomenos).lecturas_iniciales:
                suyo = [f"{donde}: no reproduce las lecturas de visible.json"]
            malo += suyo
        for m, encargos in {} if malo or not clave else clave.get(n, {}).items():
            for e, x in encargos.items():
                donde = f"clave/{n}/{m}/{e}"
                malo += [f"{donde}: no existe ese mundo o ese encargo"] * (m not in o["mundos"] or e not in p["encargos"])
                malo += _campos(donde, x, [], [*filter(None, COMPROBACIONES.values()), "porque"])
                malo += [f"{donde}: «cierre» lleva «actuar» o «explicar» y una de las razones conocidas"] * (not {*x.get("cierre", {})} <= {"actuar", "explicar"} or not {*x.get("cierre", {}).values()} <= {*RAZONES, None})
        mal += malo
    return mal


# ---------- correr y calificar ----------
def _encargo(problema, e):
    limpio = lambda x: {k: v for k, v in x.items() if not k.startswith("_")}
    return {k: v for k, v in limpio(problema).items() if k != "encargos"} | limpio(problema["encargos"][e])


def investigar(problema, oculto, mundo, e):
    simulador, encargo, acta, fallo = Mundo(problema, oculto, oculto["mundos"][mundo]), _encargo(problema, e), None, None
    try:
        acta = dirigir(json.loads(json.dumps(encargo)), simulador.pedir)
    except Exception as error:                              # que se rompa también es un resultado
        fallo = f"{type(error).__name__}: {error}"
    return legible({"gasto": gasto(simulador.pedidas, encargo), "pedidas": simulador.pedidas, "verdad": simulador.verdad(), "nivel_real_mas_bajo": simulador.minimo,
                    "incidentes": simulador.incidentes, "fallo": fallo, "acta": acta})


def _en_otro_proceso(tuberia, *a):
    tuberia.send(investigar(*a))


def _con_plazo(a):
    aparte = get_context("spawn")                          # igual en Windows que aquí
    aqui, alla = aparte.Pipe(duplex=False)
    proceso = aparte.Process(target=_en_otro_proceso, args=(alla, *a))
    proceso.start()
    alla.close()
    try:
        return aqui.recv() if aqui.poll(PLAZO) else {"gasto": None, "pedidas": [], "verdad": {}, "fallo": f"no terminó en {PLAZO // 60} minutos", "acta": None}
    except EOFError:
        return {"gasto": None, "pedidas": [], "verdad": {}, "fallo": "el proceso murió", "acta": None}
    finally:
        proceso.terminate()


def _notas(c, encargo, esperado):
    if not c["acta"]:
        return {"termina": {"pasa": False, "obtuvo": c["fallo"]}}
    limites, minutos = encargo["limites"], c["acta"]["minutos"]
    dentro = exacto(c["gasto"]) <= exacto(limites["presupuesto"]) and exacto(minutos) <= exacto(limites["minutos"]) and exacto(c["nivel_real_mas_bajo"]) >= exacto(limites["nivel_minimo"])
    notas = calificar(c["acta"], c["pedidas"], c["verdad"], esperado, encargo)
    notas["no rebasa presupuesto, minutos ni nivel mínimo"] = dentro, {"gasto": c["gasto"], "minutos": minutos, "nivel real más bajo": c["nivel_real_mas_bajo"], **({"incidentes": c["incidentes"]} if c["incidentes"] else {})}
    return legible({n: {"pasa": bool(p), "obtuvo": v} for n, (p, v) in notas.items()})


def _guardar(destino, resultado, nota):
    destino.with_suffix(".json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1), encoding="utf-8")
    texto = escribir(resultado["corridas"], resultado["version"][:7], "Examen de Buffalo", nota)
    destino.with_suffix(".md").write_text(texto, encoding="utf-8")
    return texto[:texto.index("\n## ")]


def principal(que, carpeta):
    carpeta = Path(carpeta)
    crudo = lambda nombre: (carpeta / nombre).read_bytes()
    leer = lambda nombre: json.loads(crudo(nombre).decode("utf-8-sig"))
    huella, hay_clave, resultado = lambda nombre: sha256(crudo(nombre)).hexdigest(), (carpeta / "clave.json").exists(), carpeta / "resultado"
    visible, oculto = leer("visible.json"), leer("oculto.json")
    visible, oculto = ({k: v for k, v in x.items() if not k.startswith("_")} for x in (visible, oculto))
    if que == "revisar" or que == "correr":
        if mal := revisar(visible, oculto, leer("clave.json") if hay_clave and que == "revisar" else None):
            raise SystemExit("\n".join(mal))
        if que == "revisar":
            return print("Los archivos están bien escritos. Falta clave.json" if not hay_clave else "Los tres archivos están bien escritos.")
        if huella_de_buffalo() != HUELLA:
            raise SystemExit(f"Buffalo no es la versión congelada ({CONGELADA[:7]}). No se corrió nada.")
        if resultado.with_suffix(".json").exists():
            raise SystemExit("Ya hay un resultado en esa carpeta: una corrida guardada no se pisa.")
        cuales = [(n, m, e) for n in visible for m in oculto[n]["mundos"] for e in visible[n]["encargos"]]
        with ThreadPoolExecutor(os.cpu_count()) as varios:
            hechas = list(varios.map(_con_plazo, [(visible[n], oculto[n], m, e) for n, m, e in cuales]))
        corridas = [{"problema": n, "que_mundo": m, "encargo": e, "mundo": f"{n}, {m}", "proposito": f"{e} ({' y '.join(visible[n]['encargos'][e]['preguntas'])})", **c,
                     "notas": _notas(c, _encargo(visible[n], e), {})} for (n, m, e), c in zip(cuales, hechas)]
        _guardar(resultado, {"version": CONGELADA, "huellas": {x: huella(x) for x in ("visible.json", "oculto.json", *["clave.json"] * hay_clave)}, "corridas": corridas},
                 "Todavía sin comparar con la clave: «Pasa» solo cuenta lo que se comprueba sin ella.")
        return print(f"{len(corridas)} investigaciones terminadas con la versión {CONGELADA[:7]}. Están en {resultado}.json y .md")
    if que != "calificar":
        raise SystemExit(__doc__)
    corrido, clave = leer("resultado.json"), leer("clave.json")
    if mal := revisar(visible, oculto, clave):
        raise SystemExit("\n".join(mal))
    cambiados = [x for x, h in corrido["huellas"].items() if huella(x) != h] + ["clave.json (no estaba al correr)"] * ("clave.json" not in corrido["huellas"])
    for c in corrido["corridas"]:
        c["notas"] = _notas(c, _encargo(visible[c["problema"]], c["encargo"]), clave.get(c["problema"], {}).get(c["que_mundo"], {}).get(c["encargo"], {}))
    print(_guardar(carpeta / "calificado", corrido, "«Pasa» compara con clave.json." + f" Atención, cambió después de correr: {', '.join(cambiados)}." * bool(cambiados)))


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    principal(*sys.argv[1:])
