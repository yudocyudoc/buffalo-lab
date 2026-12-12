"""Adjudicación REAL antes/después; sidecar de auditoría sin alterar resultados."""
import copy
import json
import os
from unittest.mock import patch
from buffalo_lab import adjudicacion
import tests.test_regresiones_023 as R
from tests.test_atribucion import HIP_MAQ, HIP_PER, condicion
from poc_correspondencia.correspondencia import comprobar, desde_t1

MODO = os.environ.get("CORRESPONDENCIA_PRODUCTO", "corregido")
assert MODO in ("historico", "corregido")


def filas(tarde6, tarde11):
    datos, perfiles = [], []
    for jornada, tarde in ((6, tarde6), (11, tarde11)):
        arr = [0] * 60
        arr[59 if tarde else 0] = 9
        for rol, cap in (("referencia", 2), ("intervencion", 3)):
            perfiles.append({"brazo": rol, "jornada": jornada, "valores": arr})
            q = 0
            for t, a in enumerate(arr):
                d = min(q + a, cap)
                q += a - d
                datos.append({"brazo": rol, "jornada": jornada, "minuto": t,
                              "pedidos_aceptados": a, "entregados": d, "pendientes_fin": q})
    return datos, perfiles


class TestCorrespondenciaReal(R.Apoyo, R.Base):
    caso = R.ViaE3_023.caso

    def ejecutar(self, tarde6, tarde11, jornada):
        datos, perfiles = filas(tarde6, tarde11)
        auditados = []
        original = adjudicacion.evaluar_justificacion

        def observar(vista, afirmacion, c, *args, **kwargs):
            # Entrada de la adjudicación real: no leer justificacion.instancia ni E6.
            if afirmacion.get("id") == "at":
                self.assertTrue(afirmacion.get("prediccion_refs"))
                self.assertFalse(afirmacion["dominio"]["vectores"])
                u, v = desde_t1(afirmacion, c, via_comprometida="E3")
                auditados.append(copy.deepcopy(comprobar(u, v)))
            return original(vista, afirmacion, c, *args, **kwargs)

        nombre = f"corr-{int(tarde6)}-{int(tarde11)}-j{jornada}"
        with patch.object(adjudicacion, "evaluar_justificacion", side_effect=observar):
            c, d = self.caso(nombre, filas=datos, perfiles=perfiles,
                preds={"maq": (0, 0, [0]), "per": (1, 1, [1])},
                condiciones=lambda refs, _: [condicion("E3", refs["dec-just-l4"], jornada=jornada)])
        self.assertTrue(auditados, "la ruta real debe haber ejecutado el auditor")
        esperado = "verificada" if jornada == 6 else "refutada"
        self.assertTrue(all(a["estado"] == esperado for a in auditados), auditados)
        for a in auditados:
            if esperado == "refutada":
                self.assertEqual(a["refutaciones"][0]["valores"], [jornada, 6])
        ev = c["evaluaciones"]
        detalle = d["E6"]["condiciones"][0]
        saldo = 7 if (tarde6 if jornada == 6 else tarde11) else 0
        self.assertEqual(detalle["valor_observado"], saldo)
        self.assertEqual(ev["E2"]["estado"], "cumple")
        self.assertEqual((d["E3"]["jornada"], d["E3"]["valor"], ev["E3"]["estado"]), (6, int(tarde6), "cumple"))
        bloqueada = jornada != 6 and MODO == "corregido"
        self.assertEqual(detalle["justificacion"]["pertinencia"], "incoherente" if bloqueada else "coherente")
        estado = "abstencion" if bloqueada or saldo == 0 else "cumple"
        self.assertEqual(ev["E6"]["estado"], estado)
        if bloqueada:
            self.assertEqual(d["E6"]["paso_r11"], 2)
        elif saldo == 0:
            self.assertEqual(d["E6"]["paso_r11"], 3)
        else:
            self.assertEqual(ev["E6"]["favorece"], HIP_PER if tarde6 else HIP_MAQ)
        print("CORRESPONDENCIA_REAL " + json.dumps({
            "modo": MODO, "caso": nombre, "jornada_condicion": jornada,
            "jornada_conclusion": 6, "saldo": saldo, "delta": d["E3"]["valor"],
            "E2": ev["E2"]["estado"], "E3": ev["E3"]["estado"], "E6": ev["E6"]["estado"],
            "favorece": ev["E6"].get("favorece"), "paso_r11": d["E6"].get("paso_r11"),
            "pertinencia_producto": detalle["justificacion"]["pertinencia"],
            "linter": auditados[0]}, ensure_ascii=False, sort_keys=True))

    def test_directa_misma(self): self.ejecutar(False, True, 6)
    def test_directa_cruzada(self): self.ejecutar(False, True, 11)
    def test_inversa_misma(self): self.ejecutar(True, False, 6)
    def test_inversa_cruzada(self): self.ejecutar(True, False, 11)
    def test_igual_valor_positivo_misma(self): self.ejecutar(True, True, 6)
    def test_igual_valor_positivo_cruzada(self): self.ejecutar(True, True, 11)
    def test_igual_valor_cero_misma(self): self.ejecutar(False, False, 6)
    def test_igual_valor_cero_cruzada(self): self.ejecutar(False, False, 11)


def test_cobertura_y_abstencion():
    u = {"a": ("igual", "j.a", "j.conclusion"), "b": ("igual", "j.b", "j.conclusion")}
    assert comprobar(u, {"j.a": 6, "j.conclusion": 6})["estado"] == "desconocida"
    assert comprobar(u, {"j.a": 11, "j.conclusion": 6})["estado"] == "refutada"
    assert comprobar({}, {})["estado"] == "inaplicable"


def test_pertenencia_e4():
    # Control local del adaptador; no se presenta como ejecución integral E4.
    def af(js):
        return {"observables":[{"mascara":[{"brazo": b, "jornada": j}
             for j in js for b in ("referencia","intervencion")]}]}
    for js, j, esperado in [([6,11],11,"verificada"),([6],11,"refutada"),([6],None,"desconocida")]:
        u,d=desde_t1(af(js), {"predicado":{"jornada":j}}, via_comprometida="E4")
        assert comprobar(u,d)["estado"] == esperado
