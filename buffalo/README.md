# Buffalo v0: un solo programa

Une las piezas que estaban en tres ramas. Las originales siguen en `scripts/` y `prototipos/`, sin cambios; aquí se llaman desde un orquestador con una sola memoria. No usa ningún modelo de lenguaje.

## Correrlo (PowerShell)

```powershell
git clone --branch buffalo-v0 https://github.com/yudocyudoc/buffalo-lab
git clone https://github.com/yudocyudoc/sdsc
cd buffalo-lab
pip install numpy pandas scipy
python -m buffalo --sdsc ..\sdsc --caso caso-01 --salida salida\julia
start salida\julia\resultado.html
```

Con lo que contestó el dueño: `--dueno buffalo\ejemplos\dueno_inventado.json`. Esos números son inventados, solo para ver la pieza de contratación trabajando. Si se interrumpe, el mismo comando sigue donde iba.

## Qué hay

| Archivo | Qué hace |
| --- | --- |
| `orquestador.py` | Ve qué registros existen, manda una pieza a la vez, rechaza respuestas incompletas y deja todo escrito |
| `memoria.py` | Un renglón por hecho; la orden queda escrita antes de mandarse |
| `respuesta.py` | Lo que toda pieza está obligada a decir |
| `compuerta.py` | El único lugar de donde sale una recomendación |
| `cruces.py` | Cuatro datos que el motor pedía y ya estaban en las tablas |
| `piezas/registros.py` | Qué compras hubo y cuándo cambiaron |
| `piezas/explicar.py` | Por qué pudo ser; usa `prototipos/inferencia` |
| `piezas/caja_y_barra.py` | Cuánto se espera en cada estación |
| `piezas/contratar.py` | Si conviene contratar; usa `prototipos/contratacion` |
| `informe.py` | La página del dueño |

## Comprobarlo

Los criterios están en `criterios/`, escritos antes de cada examen.

```powershell
python -m unittest tests.test_buffalo_v0
python -m buffalo.comprobar.caja_y_barra ..\sdsc 12 1000
python -m buffalo.comprobar.programa ..\sdsc salida\pruebas
```

`comprobar.programa` mata un proceso a la mitad con `pkill`; en Windows hay que correrlo en WSL.

## Lo que todavía no hace

- No prueba nada en el negocio: solo dice qué se puede decir y qué falta.
- Fuera de SDSC no se ha probado con ningún negocio.
- No sabe cuánto se esperaría si alguien cambia de puesto: lo calcula, pero ese cálculo falló sus exámenes y no opina.
- No dice que Buffalo gane más que una regla sencilla. En los 40 negocios ya conocidos, la compuerta evita pérdidas y aun así la regla gana.
