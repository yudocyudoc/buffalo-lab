# Buffalo-Lab · Oráculo de referencia T0/T1 (PR 1)

**Candidato r3, ampliado tras el segundo dictamen de Claude; pendiente de ratificación.** SPEC-008 v0.2.1, commit congelado `0d6a5f69c9de54ff517842c8ebd41c1696b6ed08`. Autorizado por el investigador después de que Astra agotara su cuota. Autor de este paquete: GPT, revisor previo de la SPEC; independiente del código de producción de Claude, pero no un segundo autor independiente de la especificación. No se ha modificado ningún repositorio.

## Ejecutar

Python 3.10+; únicamente biblioteca estándar. Desde este directorio:

```sh
python -B verificar.py
python -B pruebas.py
python -B oraculo.py --salida /ruta/temporal/salidas.json
```

`verificar.py` comprueba hashes y vuelve a derivar las salidas canónicas; no escribe en el paquete. `pruebas.py` contrasta las reglas con aserciones explícitas, incluyendo propiedades matemáticas enumeradas, y no lee `resultados/salidas.json` para construir sus expectativas. `oraculo.py` recibe el conjunto de fixtures congelados y calcula las salidas. `generar_fixtures.py` permite reconstruir los fixtures desde las fuentes; escribe exclusivamente en `fixtures/`. Si se quiere ejecutar, hacerlo en una copia. No necesita PySD, acceso de red ni credenciales. No importar ni copiar la implementación de Buffalo-Lab.

## Organización

- `fuentes/`: bytes de las entregas liberadas E1/E2/E4, solicitud sellada y mutación de Astra; `FUENTES.json` fija procedencia y huellas.
- `fixtures/casos.json` y CSV: 76 entradas ejecutables. Los nombres de las hipótesis son etiquetas; capacidades, máscaras, metadatos, criterios y estados de ejecución se declaran como entradas.
- `oraculo.py`: balance discreto por período, integridad/origen, adecuación por vector, cobertura, testigos, separación, temporalidad y linaje reducido. No es un simulador general ni un validador de la API de Buffalo-Lab.
- `pruebas.py`: 56 métodos de prueba: 36 grupos normativos G/K y 20 métodos adicionales.
- `resultados/salidas.json`: salidas calculadas, con filas comparadas, residuos y dominios; `resumen.csv` facilita revisión, `matriz.csv` vincula casos con requisitos y pruebas.
- `resultados/pruebas.txt`: log real de ejecución. `INFORME.md`: discrepancias, decisiones y límites. `MANIFIESTO.sha256`: todos los archivos del paquete excepto el propio manifiesto.

## Alcance de la validación

Los 36 IDs normativos no históricos (G01–G12 más G04b/G06b/G10b, K01–K21) se representan mediante 44 entradas, contando variantes; otras 32 entradas son adversariales adicionales (incluida K12_empirico). Todos los resultados son del oráculo autónomo, no del software futuro. Los tres HX dependen de la integración y quedan pendientes. El nombre `empirico` es la clasificación documental de una entrega importada por el protocolo de SPEC-008; la cafetería original es un mundo experimental controlado, no un negocio real observado. Los metadatos de los casos de prueba se reconstruyen explícitamente; no son un nuevo asiento en el registro.

Para repetir las mutaciones dirigidas del dictamen: `python -B mutaciones_dictamen.py`. Lee primero `REVISION_R3.md`. `INFORME.md` y `REVISION_R2.md` conservan el historial de r2; los resultados vigentes son los de r3.

No fusionar automáticamente: revisar las precisiones de `INFORME.md`, las aserciones y las traducciones de los fixtures al contrato de producción. No tratar un resultado favorable del oráculo como prueba de compatibilidad de un código que aún no existe.
