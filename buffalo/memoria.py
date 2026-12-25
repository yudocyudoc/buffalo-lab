"""Memoria única: un renglón por hecho, solo se agrega. Cada orden queda escrita antes de mandarse."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path


class Memoria:
    def __init__(self, carpeta):
        self.carpeta = Path(carpeta)
        self.carpeta.mkdir(parents=True, exist_ok=True)
        self.archivo = self.carpeta / "memoria.jsonl"
        self.hechos = []
        if self.archivo.exists():
            crudo = self.archivo.read_text(encoding="utf-8")
            for renglon in crudo.splitlines():
                try:
                    self.hechos.append(json.loads(renglon))
                except json.JSONDecodeError:
                    break                                # se apagó a mitad de un renglón: ese hecho no cuenta
            limpio = "".join(json.dumps(h, ensure_ascii=False) + "\n" for h in self.hechos)
            if limpio != crudo:
                self.archivo.write_text(limpio, encoding="utf-8")

    def anota(self, que, **dato):
        h = {"n": len(self.hechos) + 1, "cuando": datetime.now(timezone.utc).isoformat(timespec="seconds"), "que": que, **dato}
        h = json.loads(json.dumps(h, ensure_ascii=False, default=_simple))
        with open(self.archivo, "a", encoding="utf-8") as f:
            f.write(json.dumps(h, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.hechos.append(h)
        return h

    def busca(self, que, **igual):
        """El último hecho que coincide, o None."""
        return next((h for h in reversed(self.hechos) if h["que"] == que and all(h.get(k) == v for k, v in igual.items())), None)


def _simple(x):
    if hasattr(x, "tolist"):
        return x.tolist()
    if isinstance(x, (set, frozenset, tuple)):
        return sorted(x) if isinstance(x, (set, frozenset)) else list(x)
    return str(x)
