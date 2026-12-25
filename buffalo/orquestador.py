"""Orquestador v0: siempre hace lo mismo con las mismas entradas y no usa ningún modelo de lenguaje.

1. Ve qué registros existen. 2. Los trae y guarda su huella. 3. Manda una pieza a la vez, con la orden escrita antes.
4. Rechaza la respuesta que calle algo. 5. Pasa cada acción por la compuerta. 6. Deja dicho qué preguntar, qué medir y qué no hacer.
Si se apaga, al volver a correrlo con la misma carpeta sigue donde iba.
"""
import hashlib
import importlib
import json
import time
import traceback

from . import compuerta
from .contexto import Contexto
from .fuentes import DEL_DUENO
from .memoria import Memoria
from .respuesta import QUIEN, Incompleta, Respuesta, revisa, version

ACCIONES = ("contratar para caja", "contratar para barra", "una persona de barra a caja")      # lo que siempre se le contesta al dueño, aunque sea «nadie lo evaluó»
ORDEN = ("registros", "explicar", "caja_y_barra", "contratar")
LIMITES = {"replicas_fecha": 60, "sorteos_espera": 200}


def huella(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, default=str).encode()).hexdigest()[:16]


def _toca(pieza, previas):
    """Por qué no hace falta mandar una pieza, o None si hay que mandarla."""
    if pieza == "explicar" and previas["registros"].pudo and "desde" not in previas["registros"].datos["cambio"] and not previas["registros"].datos["sin_registrar"]:
        return "no hay ningún cambio que explicar"
    return None


def investiga(fuente, carpeta, dueno=None, limites=None, di=print):
    m, dueno, limites = Memoria(carpeta), dueno or {}, {**LIMITES, **(limites or {})}
    raros = set(dueno) - set(DEL_DUENO)
    if raros:
        raise ValueError(f"no conozco estos datos del dueño: {', '.join(sorted(raros))}")
    m.anota("empieza", caso=fuente.caso, codigo=version("buffalo"), dueno=dueno, limites=limites)
    inventario = fuente.inventario()
    m.anota("inventario", tablas=inventario)
    datos, huellas = m.carpeta / "datos", {}
    for t, q in inventario.items():
        ya = m.busca("tabla", tabla=t, filas=q["filas"], hasta=q["hasta"])
        if ya and (datos / f"{t}.csv").exists() and hashlib.sha256((datos / f"{t}.csv").read_bytes()).hexdigest()[:16] == ya["huella"]:
            huellas[t] = ya["huella"]
            continue
        huellas[t] = fuente.trae(t, datos)
        m.anota("tabla", tabla=t, filas=q["filas"], hasta=q["hasta"], huella=huellas[t])
    previas = {}
    for pieza in ORDEN:
        if por := _toca(pieza, previas):
            m.anota("no_se_manda", pieza=pieza, motivo=por)
            continue
        mod = importlib.import_module(f".piezas.{pieza}", __package__)
        entrada = huella([pieza, huellas, dueno, limites, version(*mod.ARCHIVOS, "buffalo/contexto.py", "buffalo/respuesta.py")["codigo"], {k: huella(_fijo(r)) for k, r in previas.items()}])
        ya = m.busca("respuesta", pieza=pieza, entrada=entrada)
        if ya:
            previas[pieza] = Respuesta(**ya["respuesta"])
            di(f"{pieza}: ya estaba contestado")
            continue
        m.anota("orden", pieza=pieza, entrada=entrada)
        t0, ctx = time.time(), Contexto(datos, inventario, dueno, dict(previas), limites)
        try:
            r = revisa(mod.responde(ctx), inventario)
        except Incompleta as e:
            r = _fallo(pieza, mod, ctx, f"su respuesta se rechazó: {e}")
        except Exception as e:                                                        # una pieza rota no detiene a las demás
            m.anota("error", pieza=pieza, detalle=traceback.format_exc()[-3000:])
            r = _fallo(pieza, mod, ctx, f"falló: {type(e).__name__}: {e}")
        r.segundos = round(time.time() - t0, 1)
        h = m.anota("respuesta", pieza=pieza, entrada=entrada, respuesta=r.a_dict())
        previas[pieza] = Respuesta(**h["respuesta"])                                    # lo que siguió es lo que quedó escrito
        di(f"{pieza} ({r.segundos:.0f} s): {r.resumen}")
    rs = list(previas.values())
    acciones = compuerta.todas(rs, ACCIONES)
    vistos, faltan = set(), []
    for r in rs:
        for f in r.falta:
            if f["dato"] not in vistos:
                vistos.add(f["dato"])
                faltan.append({**f, "lo_pide": r.pieza})
    faltan.sort(key=lambda f: (not f["critico"], QUIEN.index(f["quien"])))            # primero lo que decide y, de eso, lo gratis
    resultado = {"caso": fuente.caso, "inventario": inventario, "huellas": huellas, "dueno": dueno, "limites": limites, "acciones": acciones,
                 "falta": faltan, "respuestas": {k: _fijo(r) for k, r in previas.items()}}
    resultado["huella"] = huella(resultado)
    (m.carpeta / "resultado.json").write_text(json.dumps(resultado, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    m.anota("termina", huella=resultado["huella"], acciones={a["accion"]: a["estado"] for a in acciones})
    return resultado


def _fijo(r):
    """La respuesta sin lo que cambia de una corrida a otra aunque el resultado sea el mismo."""
    d = r.a_dict()
    d.pop("segundos")
    return d


def _fallo(pieza, mod, ctx, motivo):
    return Respuesta(pieza, False, motivo, ctx.periodo(), {t: motivo for t in ctx.inventario}, version=version(*mod.ARCHIVOS),
                     falta=[{"dato": f"una respuesta válida de {pieza}", "quien": "negocio", "para": "decidir", "critico": True, "acciones": "todas" if pieza == "registros" else []}])
