"""
Python model 'maq.py'
Translated using PySD
"""

from pathlib import Path
import numpy as np

from pysd.py_backend.statefuls import Integ
from pysd import Component

__pysd_version__ = "3.15.0"

__data = {"scope": None, "time": lambda: 0}

_root = Path(__file__).parent


component = Component()

#######################################################################
#                          CONTROL VARIABLES                          #
#######################################################################

_control_vars = {
    "initial_time": lambda: 0,
    "final_time": lambda: 60,
    "time_step": lambda: 1,
    "saveper": lambda: time_step(),
}


def _init_outer_references(data):
    for key in data:
        __data[key] = data[key]


@component.add(name="Time")
def time():
    """
    Current time of the model.
    """
    return __data["time"]()


@component.add(
    name="FINAL TIME", units="minuto", comp_type="Constant", comp_subtype="Normal"
)
def final_time():
    return __data["time"].final_time()


@component.add(
    name="INITIAL TIME", units="minuto", comp_type="Constant", comp_subtype="Normal"
)
def initial_time():
    return __data["time"].initial_time()


@component.add(
    name="SAVEPER",
    units="minuto",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"time_step": 1},
)
def saveper():
    return __data["time"].saveper()


@component.add(
    name="TIME STEP", units="minuto", comp_type="Constant", comp_subtype="Normal"
)
def time_step():
    return __data["time"].time_step()


#######################################################################
#                           MODEL VARIABLES                           #
#######################################################################


@component.add(
    name="Aceptados",
    units="pedidos/minuto",
    comp_type="Constant",
    comp_subtype="Normal",
)
def aceptados():
    """
    Pedidos aceptados en el minuto. Cada corrida le asigna la serie de una jornada.
    """
    return 0


@component.add(
    name="Capacidad maquina",
    units="pedidos/minuto",
    comp_type="Constant",
    comp_subtype="Normal",
)
def capacidad_maquina():
    """
    Capacidad que restringe el servicio según la hipótesis MAQ.
    """
    return 0


@component.add(
    name="Holgura personal",
    units="pedidos/minuto",
    comp_type="Constant",
    comp_subtype="Normal",
)
def holgura_personal():
    """
    Excedente de la capacidad de personal sobre la limitante; estrictamente positivo según MAQ.
    """
    return 0


@component.add(
    name="Capacidad personal",
    units="pedidos/minuto",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"capacidad_maquina": 1, "holgura_personal": 1},
)
def capacidad_personal():
    """
    Capacidad no limitante.
    """
    return capacidad_maquina() + holgura_personal()


@component.add(
    name="Incremento maquina",
    units="pedidos/minuto",
    comp_type="Constant",
    comp_subtype="Normal",
)
def incremento_maquina():
    """
    Cambio de capacidad de máquina de la intervención (menú de E0).
    """
    return 0


@component.add(
    name="Incremento personal",
    units="pedidos/minuto",
    comp_type="Constant",
    comp_subtype="Normal",
)
def incremento_personal():
    """
    Cambio de capacidad de personal de la intervención (menú de E0).
    """
    return 0


@component.add(
    name="Capacidad ref",
    units="pedidos/minuto",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"capacidad_maquina": 1, "capacidad_personal": 1},
)
def capacidad_ref():
    """
    El servicio requiere ambos recursos.
    """
    return float(np.minimum(capacidad_maquina(), capacidad_personal()))


@component.add(
    name="Capacidad int",
    units="pedidos/minuto",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacidad_maquina": 1,
        "incremento_maquina": 1,
        "capacidad_personal": 1,
        "incremento_personal": 1,
    },
)
def capacidad_int():
    return float(
        np.minimum(
            capacidad_maquina() + incremento_maquina(),
            capacidad_personal() + incremento_personal(),
        )
    )


@component.add(
    name="Entregados ref",
    units="pedidos/minuto",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacidad_ref": 1,
        "pendientes_ref": 1,
        "aceptados": 1,
        "time_step": 1,
    },
)
def entregados_ref():
    """
    Orden de E0: aceptación, servicio y conteo; lo aceptado en el minuto puede servirse en ese minuto.
    """
    return float(
        np.minimum(capacidad_ref(), pendientes_ref() / time_step() + aceptados())
    )


@component.add(
    name="Pendientes ref",
    units="pedidos",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_pendientes_ref": 1},
    other_deps={
        "_integ_pendientes_ref": {
            "initial": {},
            "step": {"aceptados": 1, "entregados_ref": 1},
        }
    },
)
def pendientes_ref():
    """
    Sin pendientes al inicio de la jornada; sin abandono.
    """
    return _integ_pendientes_ref()


_integ_pendientes_ref = Integ(
    lambda: aceptados() - entregados_ref(), lambda: 0, "_integ_pendientes_ref"
)


@component.add(
    name="Pendientes cierre ref",
    units="pedidos",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "pendientes_ref": 1,
        "aceptados": 1,
        "entregados_ref": 1,
        "time_step": 1,
    },
)
def pendientes_cierre_ref():
    """
    Conteo al cierre del minuto.
    """
    return pendientes_ref() + (aceptados() - entregados_ref()) * time_step()


@component.add(
    name="Entregados acumulados ref",
    units="pedidos",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_entregados_acumulados_ref": 1},
    other_deps={
        "_integ_entregados_acumulados_ref": {
            "initial": {},
            "step": {"entregados_ref": 1},
        }
    },
)
def entregados_acumulados_ref():
    return _integ_entregados_acumulados_ref()


_integ_entregados_acumulados_ref = Integ(
    lambda: entregados_ref(), lambda: 0, "_integ_entregados_acumulados_ref"
)


@component.add(
    name="Maximo pendientes ref",
    units="pedidos",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_maximo_pendientes_ref": 1},
    other_deps={
        "_integ_maximo_pendientes_ref": {
            "initial": {},
            "step": {
                "pendientes_cierre_ref": 1,
                "maximo_pendientes_ref": 1,
                "time_step": 1,
            },
        }
    },
)
def maximo_pendientes_ref():
    """
    Máximo de los conteos al cierre.
    """
    return _integ_maximo_pendientes_ref()


_integ_maximo_pendientes_ref = Integ(
    lambda: float(np.maximum(0, pendientes_cierre_ref() - maximo_pendientes_ref()))
    / time_step(),
    lambda: 0,
    "_integ_maximo_pendientes_ref",
)


@component.add(
    name="Entregados int",
    units="pedidos/minuto",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "capacidad_int": 1,
        "pendientes_int": 1,
        "aceptados": 1,
        "time_step": 1,
    },
)
def entregados_int():
    """
    Orden de E0: aceptación, servicio y conteo; lo aceptado en el minuto puede servirse en ese minuto.
    """
    return float(
        np.minimum(capacidad_int(), pendientes_int() / time_step() + aceptados())
    )


@component.add(
    name="Pendientes int",
    units="pedidos",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_pendientes_int": 1},
    other_deps={
        "_integ_pendientes_int": {
            "initial": {},
            "step": {"aceptados": 1, "entregados_int": 1},
        }
    },
)
def pendientes_int():
    """
    Sin pendientes al inicio de la jornada; sin abandono.
    """
    return _integ_pendientes_int()


_integ_pendientes_int = Integ(
    lambda: aceptados() - entregados_int(), lambda: 0, "_integ_pendientes_int"
)


@component.add(
    name="Pendientes cierre int",
    units="pedidos",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={
        "pendientes_int": 1,
        "entregados_int": 1,
        "aceptados": 1,
        "time_step": 1,
    },
)
def pendientes_cierre_int():
    """
    Conteo al cierre del minuto.
    """
    return pendientes_int() + (aceptados() - entregados_int()) * time_step()


@component.add(
    name="Entregados acumulados int",
    units="pedidos",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_entregados_acumulados_int": 1},
    other_deps={
        "_integ_entregados_acumulados_int": {
            "initial": {},
            "step": {"entregados_int": 1},
        }
    },
)
def entregados_acumulados_int():
    return _integ_entregados_acumulados_int()


_integ_entregados_acumulados_int = Integ(
    lambda: entregados_int(), lambda: 0, "_integ_entregados_acumulados_int"
)


@component.add(
    name="Maximo pendientes int",
    units="pedidos",
    comp_type="Stateful",
    comp_subtype="Integ",
    depends_on={"_integ_maximo_pendientes_int": 1},
    other_deps={
        "_integ_maximo_pendientes_int": {
            "initial": {},
            "step": {
                "pendientes_cierre_int": 1,
                "maximo_pendientes_int": 1,
                "time_step": 1,
            },
        }
    },
)
def maximo_pendientes_int():
    """
    Máximo de los conteos al cierre.
    """
    return _integ_maximo_pendientes_int()


_integ_maximo_pendientes_int = Integ(
    lambda: float(np.maximum(0, pendientes_cierre_int() - maximo_pendientes_int()))
    / time_step(),
    lambda: 0,
    "_integ_maximo_pendientes_int",
)


@component.add(
    name="Delta entregados total",
    units="pedidos",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"entregados_acumulados_int": 1, "entregados_acumulados_ref": 1},
)
def delta_entregados_total():
    """
    Intervención menos referencia.
    """
    return entregados_acumulados_int() - entregados_acumulados_ref()


@component.add(
    name="Delta pendientes final",
    units="pedidos",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"pendientes_int": 1, "pendientes_ref": 1},
)
def delta_pendientes_final():
    """
    Intervención menos referencia.
    """
    return pendientes_int() - pendientes_ref()


@component.add(
    name="Delta pendientes maximo",
    units="pedidos",
    comp_type="Auxiliary",
    comp_subtype="Normal",
    depends_on={"maximo_pendientes_int": 1, "maximo_pendientes_ref": 1},
)
def delta_pendientes_maximo():
    """
    Intervención menos referencia.
    """
    return maximo_pendientes_int() - maximo_pendientes_ref()
