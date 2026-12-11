# Linter científico de Buffalo-Lab

Herramientas de auditoría para comprobar si una regla de adjudicación distingue situaciones científicamente distintas y si una transformación de los datos preserva las conclusiones que siguen justificadas. Las expectativas se derivan de propiedades declaradas. Los tres comandos identifican si el hallazgo procede de una cláusula, de ejecutar un componente o de comparar registros archivados.

[Catálogo de propiedades](REGLAS.md) · [Continuidad y resultados por versión](CONTINUIDAD.md)

### Segundo incremento

El [informe del segundo incremento](INCREMENTO_2.md) contiene las expectativas fijadas, la comparación de revisiones y el alcance de los hallazgos. Los siguientes comandos parten de la raíz de la rama, con el intérprete que tenga las dependencias del producto y PySD. El checkout de referencia es `a9b71bdbdd2ac48749dd1d3b0b79ddf8837a2f31` y su almacén Git debe contener la revisión histórica `0ae4aa6593d517dc510c41b7ba0438c7562e4238` que se extrae en directorios temporales.

```console
python -B -m unittest discover -s linter_cientifico -p "test_*.py" -v
python -B linter_cientifico/identidad_registro.py --producto ../buffalo-referencia-a9b71bd
python -B linter_cientifico/soporte_registro.py --producto ../buffalo-referencia-a9b71bd
```

Ambos comandos escriben JSON en la salida estándar y el avance en la salida de error. El código 0 indica concordancia de los casos, 1 indica un contraejemplo y 2 una comprobación sin completar. `identidad_registro.py` materializa dos familias y comprueba admisión y adjudicación. `soporte_registro.py` compara las respuestas del registro y de E7 con las obligaciones fijadas por el auditor, y contrasta el alcance estructurado de dos justificaciones del protocolo. Los informes guardados en [evidencia](evidencia/) permiten consultar los resultados sin reconstruir los entornos.

## Uso

Desde la raíz de la rama del linter, con Python 3.10 o posterior y Git. Las pruebas del linter y las comprobaciones documental y de archivo usan la biblioteca estándar. El contraste con el producto usa además las dependencias instaladas para la revisión que se audita.

```console
python -B -m unittest discover -s linter_cientifico -p test_linter.py -v
python -B linter_cientifico/contrato.py --spec ../buffalo-spec/docs/specs/SPEC-008-adjudicacion-con-alcance.md
python -B linter_cientifico/experimental.py --producto ../buffalo-negativo
python -B linter_cientifico/permutacion.py --auditoria ../auditoria-buffalo-T0-T1-cd3041a
```

Las rutas son parámetros. Para reproducir los controles de esta entrega, usar un checkout de la SPEC en `8f6b064b4caecf3ddf06f30f03737c9571d13a7a` y un checkout del producto en `cd3041a79466cd113cfa60f25263ba340b40dc4c`. Se pueden preparar en directorios nuevos desde un clon de Buffalo-Lab:

```console
git fetch origin cd3041a79466cd113cfa60f25263ba340b40dc4c
git worktree add --detach ../buffalo-negativo cd3041a79466cd113cfa60f25263ba340b40dc4c
git fetch origin 8f6b064b4caecf3ddf06f30f03737c9571d13a7a
git worktree add --detach ../buffalo-spec 8f6b064b4caecf3ddf06f30f03737c9571d13a7a
```

Para el producto histórico se utilizó su entorno de auditoría con las dependencias fijadas en `.github/requirements-ci.txt` de ese checkout. El último comando requiere el paquete externo descomprimido del dictamen anterior. Su adaptador lee y verifica los bytes originales de `registro-identidad.json` y `contrastar.py`; el generador archivado solo se usa para verificar procedencia. La rama del linter conserva las huellas de esos archivos.

## Interpretación de las salidas

| Código de los tres comandos de auditoría | Lectura |
|---|---|
| 0 | Los casos efectivamente contrastados satisfacen la relación exigida. |
| 1 | Hay al menos un contraejemplo en el dominio examinado. Es la salida esperada de cada control histórico de esta entrega. |
| 2 | La comprobación quedó sin completar. Puede faltar un archivo, una dependencia o una proyección revisada de la SPEC. |

- **Contrato.** Una persona transcribe qué campos compara R11a. El programa comprueba la huella del Markdown y explora sustituciones del predicado de G05. Una edición de la SPEC requiere revisar la transcripción. Las cuatro colisiones de esta versión provienen del mismo defecto de pertinencia.
- **Experimental.** El adaptador ejecuta `agregados` y `evaluar_e7` en el checkout indicado. Añadir `--json` emite entradas, respuestas esperadas y efectivas, revisión y cambios locales. Se usa un escenario T1 de 60 minutos para el control histórico y horizontes de tres y cuatro minutos para las funciones de componente. Estos últimos no se presentan como corridas del ejecutor T1.
- **Registros históricos.** La pareja de adjudicaciones se obtuvo en la auditoría anterior. El adaptador comprueba que los compromisos solo difieren en el orden después de vincular las copias documentadas de la fuente y los identificadores locales de la afirmación. Compara cuatro campos de E6. El núcleo también acepta parejas normalizadas con otras etiquetas y órdenes si el llamador acredita la equivalencia de los insumos.

El conjunto de coincidencias y discrepancias es una muestra construida para intentar refutar propiedades. Sus frecuencias no estiman la tasa de errores del producto. Un control positivo local confirma que el detector acepta un caso admisible dentro de su alcance. La generalización a otras familias de modelos requiere sus propias premisas y controles.
