"""Ejecuta ID-01 por T0, PySD, E4 y E6 en registros temporales de Buffalo-Lab."""

import argparse
import contextlib
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import types

import identidad as regla
from experimental import git


AFIRMACION = "af-id01"
FUENTE = "fuente-id01"
EXPERIMENTO = "exp-id01"


def filas_observadas():
    filas = []
    for brazo, retiros, cierres in (("referencia", [3, 3, 3], [5, 3, 0]),
                                   ("intervencion", [4, 4, 1], [4, 1, 0])):
        datos = zip([0] * 57 + [8, 1, 0], [0] * 57 + retiros, [0] * 57 + cierres, strict=True)
        for minuto, (entradas, entregas, saldo) in enumerate(datos):
            filas.append(dict(brazo=brazo, jornada=6, minuto=minuto, pedidos_aceptados=entradas,
                              entregados=entregas, pendientes_fin=saldo))
    return filas


def declarar(eid, tipo, contenido):
    return {"id": eid, "tipo": tipo, "motivo": "Control sintético de identidad ID-01",
            "atributos": {"procedencia": {"tipo": "declarado"}, "incertidumbre": {"forma": "no_aplica"},
                          "soporte": {"estado": "ASSUMED" if tipo == "hipotesis" else "NO_APLICA"}},
            "contenido": contenido}


def artefacto(reg, ref):
    meta = reg.elemento(ref)["contenido"]["artefacto"]
    contenido = (Path(reg.directorio) / meta["localizador"]).read_bytes()
    if hashlib.sha256(contenido).hexdigest() != meta["sha256"]:
        raise ValueError(f"Huella inconsistente en {ref}")
    return contenido, meta["sha256"]


def preparar(apoyo, reg, hip, modelos, compartido, orden, csv):
    from tests.test_adjudicacion import PERSONA
    from tests.test_atribucion import atribucion, condicion
    from tests.test_diagnostico import MAQ, PER, maq, per

    hipotesis = [declarar(ref.split("@")[0], "hipotesis",
                          {"enunciado": f"El recurso {h} limita el servicio.", "disposicion": "activa"})
                 for h, ref in hip.items()]
    apoyo.proponer(reg, PERSONA, hipotesis)
    vectores = []
    for m, ref in modelos.items():
        plantilla = reg.elemento(MAQ if m == "mC" else PER)
        modelo = {k: copy.deepcopy(plantilla[k]) for k in ("tipo", "motivo", "atributos", "contenido")}
        modelo["id"] = ref.split("@")[0]
        modelo["contenido"]["hipotesis_refs"] = [hip[h] for h in "ABC" if regla.modelo_de(h, compartido) == m]
        apoyo.proponer(reg, PERSONA, [modelo])
        vector = maq(3) if m == "mC" else per(3, h=2 if m == "mB" else 1)
        vectores.append(dict(vector, modelo_ref=ref))
    experimento = declarar(EXPERIMENTO, "experimento", {
        "ambito": "virtual", "intervencion": "PER", "hipotesis_refs": list(hip.values()),
        "criterios": {k: {"nivel": "medio"} for k in ("capacidad_discriminante", "costo", "riesgo_personas",
                                                       "reversibilidad", "tiempo", "consecuencias_error")}})
    apoyo.proponer(reg, PERSONA, [experimento])
    if hasattr(apoyo, "registrar_justificacion"):
        from tests.test_adjudicacion import alcance_justificacion, premisa
        from tests.test_atribucion import P5, premisas_lema
        premisas = premisas_lema("E4")
        for p in premisas:
            if p["premisa"] == P5:
                p["ambito"] = {"hipotesis": [hip["A"], hip["B"]]}
        premisas.append(premisa("Igual saldo inicial de ambos brazos en la jornada 6"))
        alcance = alcance_justificacion("E4", "pendientes_maximo", premisas=premisas)
        just = apoyo.registrar_justificacion(reg, "dec-just-id01", alcance,
                "Con inicios y entradas iguales, servicio codicioso y capacidades constantes, "
                "un cierre positivo en referencia distingue las trayectorias con aumento efectivo "
                "de capacidad de la trayectoria sin aumento, en la jornada completa exacta.")
        condicion_e4 = condicion("E4", just, premisas=premisas)
    else:
        just = apoyo.justificaciones(reg)["dec-just-o2"]
        condicion_e4 = condicion("E4", just)
    fuente = apoyo.fuente_fixture(reg, FUENTE, csv)
    af = atribucion(AFIRMACION, fuente, vectores, [condicion_e4], experimento=EXPERIMENTO + "@1")
    rivales = [{"hipotesis_ref": hip[h], "modelo_refs": [modelos[regla.modelo_de(h, compartido)]]} for h in orden]
    return apoyo.compromiso(fuente, csv, afirmaciones=[af], rivales=rivales), just


def manifiesto(reg, compromiso, hip, modelos, just, inversa, csv):
    fuente = compromiso["fuentes"][0]["fuente_ref"]
    contenido, checksum = artefacto(reg, fuente)
    if contenido != csv:
        raise ValueError("La fuente registrada difiere de los datos fijados")
    elementos = {}
    hashes_modelos = {}
    for ref in [*hip.values(), *modelos.values(), EXPERIMENTO + "@1", fuente, just]:
        el = reg.elemento(ref)
        elementos[ref] = {k: el[k] for k in ("tipo", "atributos", "contenido")}
    for m, ref in modelos.items():
        _, hashes_modelos[m] = artefacto(reg, ref)
    normal = regla.canonico(compromiso, inversa)
    normal["familia"]["rivales"].sort(key=lambda r: r["hipotesis_ref"])
    return {"fuente_sha256": checksum, "modelos_sha256": hashes_modelos,
            "insumos_sha256": regla.huella([normal, regla.canonico(elementos, inversa)])}


def ejecutar_caso(apoyo, compartido, orden, indice, csv):
    from buffalo_lab import compuerta_modelos

    reg = apoyo.copia()
    compuerta_modelos.instalar(reg, apoyo.certificado)
    hip, modelos = regla.referencias(compartido, regla.ETIQUETAS[indice])
    inversa = {v: k for k, v in (hip | modelos).items()}
    comp, just = preparar(apoyo, reg, hip, modelos, compartido, orden, csv)
    registro = {"orden": orden, "etiquetas": indice, "hipotesis": hip, "modelos": modelos,
                "orden_en_compromiso": [r["hipotesis_ref"] for r in comp["familia"]["rivales"]],
                **manifiesto(reg, comp, hip, modelos, just, inversa, csv)}
    r = apoyo.registrar_compromiso(reg, comp, eid="dec-id01", derivado=[*hip.values(), FUENTE + "@1"], ok=False)
    if r["resultado"] == "rechazado_en_entrada":
        if not regla.rechazo_representacion(r["diagnosticos"]):
            raise ValueError(f"Rechazo sin causa representacional reconocida: {r['diagnosticos']}")
        return dict(registro, admision="rechazo_representacion", diagnosticos=r["diagnosticos"])
    if r["resultado"] != "registrado":
        raise ValueError(f"Admisión sin completar: {r}")
    cref = r["elementos"][0]["ref"]
    leido, suma = artefacto(reg, cref)
    if json.loads(leido) != comp:
        raise ValueError("El compromiso persistido difiere del solicitado")
    pref, plan = apoyo.registrar_plan(reg, cref, comp, comp["afirmaciones"][0])
    fallos = apoyo.correr(reg, pref, plan)
    if fallos:
        raise RuntimeError(f"Corridas incompletas: {fallos}")
    _, detalle, recibo = apoyo.adjudicar(reg, cref, AFIRMACION)
    ref_adj = recibo["elementos"][0]["ref"]
    _, plan_sha = artefacto(reg, pref)
    contenido, detalle_sha = artefacto(reg, ref_adj)
    if json.loads(contenido) != detalle:
        raise ValueError("El detalle difiere del artefacto de adjudicación")
    e6 = detalle["E6"]
    ganador = e6.get("favorece")
    return dict(registro, admision="admitido", compromiso_ref=cref, compromiso_sha256=suma,
                plan_ref=pref, plan_sha256=plan_sha, adjudicacion_ref=ref_adj, detalle_sha256=detalle_sha,
                corridas=detalle["E4"]["corridas"], e4=regla.proyectar_e4(detalle["E4"]["modelos"], inversa),
                e6=[e6["estado"], inversa[ganador] if ganador else None, e6.get("naturaleza"), e6.get("alcance")])


def cargar_producto(raiz):
    # Los ayudantes de HX abren su propio proceso Git. El permiso solo alcanza este checkout y este proceso.
    indice = int(os.environ.get("GIT_CONFIG_COUNT", 0))
    os.environ.update({"GIT_CONFIG_COUNT": str(indice + 1), f"GIT_CONFIG_KEY_{indice}": "safe.directory",
                       f"GIT_CONFIG_VALUE_{indice}": raiz.as_posix()})
    git(raiz, "cat-file", "-e", "0ae4aa6593d517dc510c41b7ba0438c7562e4238^{commit}")
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(raiz))
    tests = types.ModuleType("tests")
    tests.__path__ = [str(raiz / "tests")]
    sys.modules["tests"] = tests
    if os.name == "nt":
        # La caché optativa de los fixtures requiere fcntl. Todas las copias de este ensayo son en frío.
        sys.modules["tests.instantaneas"] = types.ModuleType("tests.instantaneas")
    from buffalo_lab import adjudicacion
    if Path(adjudicacion.__file__).resolve() != raiz / "buffalo_lab" / "adjudicacion.py":
        raise ValueError("El producto cargado no corresponde al checkout")


def ejecutar(raiz):
    revision = git(raiz, "rev-parse", "HEAD")
    cargar_producto(raiz)
    import pysd
    from tests.test_adjudicacion import csv_de
    from tests.test_atribucion import Apoyo
    from tests.test_diagnostico import BaseDiag

    class RegistroTemporal(Apoyo, BaseDiag):
        pass

    apoyo = RegistroTemporal()
    informe = {"regla": "ID-01", "nivel": "registro", "producto": revision,
               "cambios_locales_producto": git(raiz, "status", "--porcelain").splitlines(),
               "pysd": pysd.__version__, "columnas_e4": ["hipotesis", "modelo", "estado",
                                                         "vectores_compatibles", "exclusion_exhaustiva"],
               "columnas_e6": ["estado", "favorece", "naturaleza", "alcance"], "familias": {}}
    csv = csv_de(filas_observadas())
    apoyo.setUpClass()
    try:
        for compartido, nombre in ((False, "exclusivos"), (True, "compartido")):
            casos = []
            for indice in range(len(regla.ETIQUETAS)):
                for orden in regla.ORDENES:
                    print(f"ID-01 {nombre}, orden {orden}, etiquetas {indice}", file=sys.stderr, flush=True)
                    casos.append(ejecutar_caso(apoyo, compartido, orden, indice, csv))
            informe["familias"][nombre] = {"casos": casos, "fallos": regla.contrastar(casos, compartido)}
        apoyo.tearDown()  # El fixture comprueba la huella de la extracción de referencia.
    finally:
        apoyo.tearDownClass()
    return informe


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producto", required=True, type=Path)
    args = parser.parse_args()
    try:
        with contextlib.redirect_stdout(sys.stderr):
            informe = ejecutar(args.producto.resolve())
    except Exception as error:
        parser.exit(2, f"ID-01 sin completar ({type(error).__name__}): {error}\n")
    print(json.dumps(informe, ensure_ascii=False, indent=2))
    return int(any(f["fallos"] for f in informe["familias"].values()))


if __name__ == "__main__":
    sys.exit(main())
