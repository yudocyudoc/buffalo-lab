"""El recipiente de verdad, para el ejemplo. No usa el núcleo, y el núcleo no lo lee: solo recibe lo que se le mide."""
from fractions import Fraction


class Mundo:
    def __init__(self, acumulacion, entradas, salidas, nivel, flujos, al_actuar=None):
        """`al_actuar`: lo que ocurre sin que nadie lo sepa cuando se interviene, como cambio de litros por minuto."""
        self.acumulacion, self.entradas, self.salidas = acumulacion, entradas, salidas
        self.nivel, self.flujos, self.al_actuar = Fraction(nivel), dict(flujos), al_actuar or 0
        self.t, self.oculto = 0, 0

    def pasar(self, minutos):
        """Avanza de minuto en minuto y devuelve la lectura."""
        for _ in range(minutos):
            self.nivel += sum(self.flujos[f] for f in self.entradas) - sum(self.flujos[f] for f in self.salidas) + self.oculto
            self.t += 1
        return self.t, self.nivel

    def intervenir(self, accion):
        for f in self.flujos:
            self.flujos[f] = accion.fija.get(f, self.flujos[f] + accion.cambia.get(f, 0))
        self.oculto, self.al_actuar = self.oculto + self.al_actuar, 0

    def medir(self, que):
        return self.nivel if que == self.acumulacion else self.flujos[que]
