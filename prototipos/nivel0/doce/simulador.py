"""El recipiente de verdad. Contesta una orden cada vez y solo entrega lo que se le pide.

No importa el núcleo ni a quien dirige, y nadie más conoce el nombre del mundo. Las órdenes son tres:

    {"medir": "entrada"}            lo que vale ahora, medido con otro instrumento
    {"aplicar": "bajar desagüe 2"}  se hace; no devuelve nada, porque nada se ve hasta leer
    {"esperar": 2}                  pasan dos minutos y devuelve [minuto, lo que marca el medidor]

Antes de intervenir los cuatro mundos son el mismo. En las doce investigaciones entran 3, salen 5 y el agua baja de 100 a 80.
"""
from fractions import Fraction

MUNDOS = {
    "nada falla": "la intervención hace lo que se pidió",
    "medidor defectuoso": "desde la primera intervención el medidor marca 1 menos cada minuto; el agua no cambia por eso",
    "fuga inducida": "mientras la salida esté por debajo de lo normal se va 1 por otro lado; al devolverlo se cierra, al repetir vuelve",
    "fuga independiente": "desde la primera intervención se va 1 por otro lado, pase lo que pase con la salida"}


class Simulador:
    def __init__(self, mundo, encargo, entra=3, sale=5):
        if mundo not in MUNDOS:
            raise ValueError(f"Mundo desconocido: {mundo}")
        self._mundo, self._acciones = mundo, encargo["acciones"]
        self._agua, (self._entrada,), (self._salida,) = encargo["acumulacion"], encargo["entradas"], encargo["salidas"]
        self._minuto, self._nivel = encargo["lecturas"][-1][0], Fraction(encargo["lecturas"][-1][1])
        self._flujos, self._normal = {self._entrada: Fraction(entra), self._salida: Fraction(sale)}, sale
        self._desvio, self._intervino = Fraction(0), False
        self.pedidas = []                                   # lo que se pidió, para calificar después

    def _fuga(self):
        return {"fuga inducida": int(self._flujos[self._salida] < self._normal), "fuga independiente": int(self._intervino)}.get(self._mundo, 0)

    def _balance(self):
        return self._flujos[self._entrada] - self._flujos[self._salida] - self._fuga()

    def pedir(self, orden):
        (que, cual), = orden.items()
        self.pedidas.append({que: cual})
        return {"medir": self._medir, "aplicar": self._aplicar, "esperar": self._esperar}[que](cual)

    def _medir(self, que):
        return self._nivel if que == self._agua else self._flujos[que]

    def _aplicar(self, nombre):
        accion = self._acciones[nombre]
        for tubo, valor in self._flujos.items():
            nuevo = Fraction(accion.get("fija", {}).get(tubo, valor + accion.get("cambia", {}).get(tubo, 0)))
            if nuevo < 0:
                raise ValueError(f"No se puede «{nombre}»: «{tubo}» quedaría en {nuevo}")
            self._flujos[tubo] = nuevo
        self._intervino |= bool(accion.get("cambia") or accion.get("fija"))

    def _esperar(self, minutos):
        for _ in range(minutos):
            self._nivel += self._balance()
            self._desvio -= self._mundo == "medidor defectuoso" and self._intervino
            self._minuto += 1
            if self._nivel < 0:
                raise ValueError("El recipiente se vació")
        return [self._minuto, self._nivel + self._desvio]

    def verdad(self):
        """Solo para calificar, cuando la investigación ya terminó."""
        return {self._agua: self._nivel, **self._flujos, "balance": self._balance()}
