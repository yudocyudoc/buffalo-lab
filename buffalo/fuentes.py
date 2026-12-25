"""De dónde salen los registros. Trae todas las tablas que el negocio tiene, no solo las que alguien espera."""
import csv
import hashlib
import io
import json
import urllib.parse
import urllib.request

POR_PAGINA = 50000
# Lo que ningún registro trae y solo el dueño sabe. Se pregunta; no se supone.
DEL_DUENO = {
    "margen_ticket": "cuánto deja cada ticket después de insumos, en pesos (mínimo y máximo)",
    "costo_turno": "cuánto cuesta al día una persona más",
    "hora_pico": "a qué hora empieza y termina el pico",
    "espera_maxima_min": "cuántos minutos de espera le parecen demasiado",
    "espera_extra_aceptable": "cuántos minutos más de espera aceptaría",
    "costo_observar_dia": "cuánto cuesta al día que alguien cuente la fila",
    "cabe_otra_en_barra": "si en la barra pueden preparar dos personas a la vez",
    "encargado": "qué ha notado el encargado y desde cuándo",
    "cortes_caja": "los cortes de caja, para saber si faltó registrar o faltó dinero",
}


class API:
    """La API pública de SDSC: GET /casos y GET /datos/{caso}/{tabla}."""

    def __init__(self, url, caso):
        self.url, self.caso = url.rstrip("/"), caso

    def _pide(self, ruta, **q):
        with urllib.request.urlopen(f"{self.url}{ruta}" + ("?" + urllib.parse.urlencode(q) if q else ""), timeout=300) as r:
            return json.loads(r.read())

    def inventario(self):
        """{tabla: {"filas", "desde", "hasta"}} de todo lo que existe para el caso."""
        for c in self._pide("/casos"):
            if c["caso"] == self.caso:
                return {t: {k: q[k] for k in ("filas", "desde", "hasta")} for t, q in c["tablas"].items() if q["filas"]}
        raise LookupError(f"la API no tiene el caso {self.caso}")

    def trae(self, tabla, carpeta):
        """Guarda la tabla completa en CSV y devuelve su huella."""
        filas, total = [], None
        while total is None or len(filas) < total:
            r = self._pide(f"/datos/{self.caso}/{tabla}", limite=POR_PAGINA, salto=len(filas))
            total = r["total"]
            if not r["filas"] and len(filas) < total:
                raise ConnectionError(f"{tabla}: la API dejó de responder en la fila {len(filas)} de {total}")
            filas += r["filas"]
        s = io.StringIO()
        w = csv.DictWriter(s, list(filas[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(filas)
        carpeta.mkdir(parents=True, exist_ok=True)
        dato = s.getvalue().encode()
        (carpeta / f"{tabla}.csv").write_bytes(dato)
        return hashlib.sha256(dato).hexdigest()[:16]
