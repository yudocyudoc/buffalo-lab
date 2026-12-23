"""El recipiente de verdad, para el ejemplo. No usa el núcleo, y el núcleo no lo lee: solo recibe lo que se le mide."""
from fractions import Fraction


class Mundo:
    def __init__(self, acumulacion, entradas, salidas, nivel, flujos, al_actuar=0, provocado=False):
        """`al_actuar`: lo que ocurre sin que nadie lo sepa en la primera intervención, como cambio de litros por minuto.
        `provocado`: lo causó ella y termina al deshacerla; si no, iba a ocurrir de todos modos y sigue."""
        self.acumulacion, self.entradas, self.salidas = acumulacion, entradas, salidas
        self.nivel, self.flujos, self.al_actuar = Fraction(nivel), dict(flujos), al_actuar
        self.t, self.oculto, self.provocado, self.primera = 0, 0, provocado, None

    def pasar(self, minutos):
        """Avanza de minuto en minuto y devuelve la lectura."""
        for _ in range(minutos):
            self.nivel += sum(self.flujos[f] for f in self.entradas) - sum(self.flujos[f] for f in self.salidas) + self.oculto
            self.t += 1
        return self.t, self.nivel

    def intervenir(self, accion):
        for f in self.flujos:
            self.flujos[f] = accion.fija.get(f, self.flujos[f] + accion.cambia.get(f, 0))
        if self.primera is None:
            self.primera, self.oculto = accion, self.al_actuar
        elif self.provocado and accion.deshace(self.primera):
            self.oculto = 0

    def medir(self, que):
        return self.nivel if que == self.acumulacion else self.flujos[que]
