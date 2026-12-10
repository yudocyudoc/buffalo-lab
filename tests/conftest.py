"""PR 5.1 de T0/T1 · medición opcional (P5). Sin `BUFFALO_MEDICION` estos ganchos no hacen nada."""
import time

import pytest

from tests import medicion


def pytest_sessionstart(session):
    medicion.activar()


def pytest_sessionfinish(session, exitstatus):
    medicion.desactivar()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_protocol(item, nextitem):
    if medicion.MEDIDOR is None:
        yield
        return
    ambito = f"{item.module.__name__}::{item.cls.__name__}" if item.cls else item.module.__name__
    medicion.MEDIDOR.ambito = ambito
    t0 = time.perf_counter()
    yield
    medicion.MEDIDOR.pared[ambito] += time.perf_counter() - t0
