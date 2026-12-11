"""Oráculo finito independiente para el caso de desarrollo de D. Todas las medidas son ficticias."""
from dataclasses import dataclass
from itertools import permutations


@dataclass(frozen=True, order=True)
class Ley:
    media: int
    alta: int

    def cierre(self, nivel, disponible):
        return disponible - min(disponible, (2, self.media, self.alta)[nivel])


LEYES = tuple(Ley(media, alta) for media, extremos in [(1, (0, 1)), (3, (3, 4))] for alta in extremos)


@dataclass(frozen=True)
class Lectura:
    id: str
    origen: str
    nivel: int
    disponible: int
    cierre: int
    utilizable: bool = True


def compatibles(lecturas, retiradas=frozenset()):
    filas = [r for r in lecturas if r.origen not in retiradas and r.utilizable]
    return tuple(ley for ley in LEYES if all(ley.cierre(r.nivel,r.disponible) == r.cierre for r in filas))


def efectos(leyes, nivel=2, disponible=6):
    return sorted({l.cierre(nivel, disponible)-l.cierre(0, disponible) for l in leyes})


def signos(leyes):
    return {(v>0)-(v<0) for v in efectos(leyes)}


def elegir(leyes, presupuesto=1, disponible=6):
    if not leyes or len(signos(leyes)) < 2:
        return None
    planes = []
    for u, coste in [(0,0),(1,1),(2,3)]:
        if coste > presupuesto:
            continue
        salidas = {l.cierre(u,disponible) for l in leyes}
        peor = max(len(signos([l for l in leyes if l.cierre(u,disponible)==y])) for y in salidas)
        if peor < len(signos(leyes)):
            planes.append((peor,coste,u))
    return min(planes) if planes else None


def ensayo():
    basal = Lectura("base","a",0,6,4)
    obs = Lectura("sonda","b",1,6,3)
    copia = Lectura("informe","b",1,6,3)
    independiente = Lectura("repeticion","c",1,6,3)
    opuesta = Lectura("otra","d",1,6,5)
    control = Lectura("control","e",1,6,5,False)
    assert compatibles([basal]) == LEYES
    assert efectos(LEYES) == [-2,-1,1,2]
    assert elegir(LEYES) == (1,1,1)
    assert elegir(LEYES,presupuesto=0) is None
    assert elegir(LEYES,presupuesto=1,disponible=1) is None
    assert compatibles([Lectura("fuera","g",1,6,4)]) == ()
    assert efectos(compatibles([obs])) == [-2,-1]
    assert efectos(compatibles([opuesta])) == [1,2]
    assert compatibles([obs,opuesta]) == ()
    assert compatibles([control]) == LEYES
    assert compatibles([obs,copia],{"b"}) == LEYES
    assert compatibles([obs,independiente],{"b"}) == compatibles([independiente])
    assert compatibles([basal,obs],{"b"}) == compatibles([basal])
    assert all(compatibles(p)==compatibles([basal,obs,copia]) for p in permutations([basal,obs,copia]))
    assert all(0 <= l.cierre(u,s) <= s for l in LEYES for s in range(7) for u in range(3))
    assert efectos(LEYES,1,1) == [0]
    # Una muestra sin excitar descarta únicamente las leyes que realmente contradice.
    assert compatibles([Lectura("agotamiento","f",1,1,0)]) == LEYES
    # Selección adaptativa: congelar las familias elegidas antes del retiro da una respuesta distinta.
    seleccionado = compatibles([obs])
    assert seleccionado != compatibles([])
    return dict(familia_inicial=[[l.media,l.alta] for l in LEYES], delta_inicial=efectos(LEYES),
                adquisicion=dict(peor_numero_de_signos=1,costo=1,nivel=1),
                tras_cierre_3=efectos(compatibles([obs])), tras_cierre_5=efectos(compatibles([opuesta])),
                sin_excitar=efectos(LEYES,1,1), contradiccion=len(compatibles([obs,opuesta])),
                retirada_sola=efectos(compatibles([basal,obs],{"b"})),
                retirada_con_copia=efectos(compatibles([obs,copia],{"b"})),
                retirada_con_fuente_independiente=efectos(compatibles([obs,independiente],{"b"})),
                ordenes_verificados=6, con_seleccion_congelada=len(seleccionado),
                regenerando_seleccion=len(compatibles([])))
