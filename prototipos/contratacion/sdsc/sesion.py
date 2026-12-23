"""Conversación con el servidor de un negocio, según el contrato público de SDSC (personal v2, perfil contratacion_v2).

Cada petición y su respuesta quedan guardadas, sin la clave. Si el programa se interrumpe, al volver a correrlo repite lo ya
guardado sin tocar el servidor y sigue desde ahí. Lo que cobra o avanza no se reenvía si se perdió la conexión: primero se
consulta el estado, y solo se repite si nada cambió.
"""
import gzip
import json
import urllib.error
import urllib.request
from pathlib import Path


class PerfilIncorrecto(Exception):
    """La sesión no es la acordada para este ensayo. No se sigue."""


class Rechazada(Exception):
    """El servidor no aceptó la petición. No cobró ni avanzó."""


class Sesion:
    def __init__(self, url, clave, carpeta=None, espera=600):
        self.url, self._clave, self.espera, self.n = url.rstrip("/"), clave, espera, 0
        self.carpeta = carpeta and Path(carpeta)
        self.guardado = {}
        if self.carpeta:
            (self.carpeta / "respuestas").mkdir(parents=True, exist_ok=True)
            self.bitacora = self.carpeta / "bitacora.jsonl"
            if self.bitacora.exists():
                for x in map(json.loads, self.bitacora.read_text(encoding="utf-8").splitlines()):
                    self.guardado.setdefault(x["n"], {}).update(x)

    def _anota(self, **que):
        if self.carpeta:
            with open(self.bitacora, "a", encoding="utf-8") as f:
                f.write(json.dumps({"n": self.n, **que}, ensure_ascii=False) + "\n")

    def _archivo(self):
        return self.carpeta / "respuestas" / f"{self.n:03d}.json.gz"

    def _pide(self, metodo, ruta, cuerpo=None):
        self.n += 1
        ya, envia = self.guardado.get(self.n), [metodo, ruta, cuerpo]
        if ya:
            if ya["envia"] != json.loads(json.dumps(envia)):
                raise RuntimeError(f"Lo guardado en la petición {self.n} no coincide con lo que ahora se pediría: {ya['envia'][:2]} y {envia[:2]}.")
            if "codigo" not in ya:
                self._anota(codigo=None, respuesta="se interrumpió antes de saber si llegó")
                raise ConnectionError(ruta)
            if ya["codigo"] == 200:
                return json.loads(gzip.decompress(self._archivo().read_bytes()))
            if ya["codigo"] == 400:
                raise Rechazada(ya["respuesta"])
            raise ConnectionError(ya["respuesta"])
        self._anota(envia=envia)
        p = urllib.request.Request(self.url + ruta, data=None if cuerpo is None else json.dumps(cuerpo, ensure_ascii=False).encode(), method=metodo,
                                   headers={"Authorization": "Bearer " + self._clave, "Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(p, timeout=self.espera) as r:
                crudo = r.read()
        except urllib.error.HTTPError as e:
            texto = e.read().decode(errors="replace")[:500]
            self._anota(codigo=e.code, respuesta=texto)
            if e.code == 400:
                raise Rechazada(texto) from None
            raise
        except (urllib.error.URLError, OSError) as e:
            self._anota(codigo=None, respuesta=str(e))
            raise ConnectionError(str(e)) from None
        if self.carpeta:
            self._archivo().write_bytes(gzip.compress(crudo, mtime=0))
        self._anota(codigo=200, bytes=len(crudo))
        return json.loads(crudo)

    def estado(self):
        return self._insiste("GET", "/estado")

    def datos(self, tabla):
        return self._insiste("GET", "/datos/" + tabla)

    def _insiste(self, metodo, ruta):
        """Leer no cambia nada: se puede repetir."""
        for intento in range(3):
            try:
                return self._pide(metodo, ruta)
            except ConnectionError:
                if intento == 2:
                    raise

    def _una_vez(self, ruta, cuerpo):
        """Lo que cobra o avanza. Si se pierde la conexión, se repite solo si el estado sigue igual."""
        antes = self.estado()
        for _ in range(2):
            try:
                return self._pide("POST", ruta, cuerpo)
            except ConnectionError:
                ahora = self.estado()
                if any(ahora[k] != antes[k] for k in ("hasta", "saldo", "cupo")):
                    return ahora
        raise ConnectionError(f"{ruta}: dos intentos sin respuesta y sin cambios en el servidor.")

    def medir(self, tabla, plan=None):
        return self._una_vez("/medir/" + tabla, plan)

    def avanzar(self, cuerpo):
        return self._una_vez("/experimento", cuerpo)
