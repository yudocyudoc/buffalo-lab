# Delta r4 independiente · SPEC-008 0.2.3

**Base documental:** `9c2cfd56a78642113f6aadba2ed59b692c27e0b3`, PR 21, Buffalo-Lab. Matriz S1–S6 definitiva después de A1–A5. Autor de la referencia: GPT, independiente del coder. No se modifica producto, oráculo r3, ni materiales de Astra. Paquete propuesto para copiar a `oraculo/spec008_t0_t1/r4/`, sin reemplazar ningún archivo de r3.

## Reproducción (Python 3.9+; solo stdlib)

Desde el directorio `r4/`:

```sh
python verificar.py
```

Comprueba manifiesto, regenera los cuatro archivos de datos byte a byte y ejecuta las pruebas y los controles mutantes del r4. También se pueden ejecutar por separado `python pruebas.py` y `python mutaciones.py`. No requiere PySD, red ni ejecutar el producto. `generar.py` solo escribe dentro de r4; no es necesario para verificar.

En el checkout de Buffalo-Lab, después de copiar r4 a la ubicación indicada:

```sh
python oraculo/spec008_t0_t1/r4/replay_r3.py --salida /tmp/contraste_r3_r4.json
```

Este comando comprueba las huellas de r3 y sus archivos del manifiesto, vuelve a calcular sus resultados congelados y contrasta los estados/resultados científicos históricos con r4 mediante un adaptador explícito en memoria. No modifica r3. Un cambio de estado no se aprueba automáticamente. Es un contraste adicional pendiente de ejecución sobre el checkout completo, no condición para que las pruebas nuevas sean reproducibles. La salida debe guardarse fuera de r4 para mantener el manifiesto.

## Archivos y alcance

- `oraculo_r4.py`: evaluador finito de referencia; no importa `buffalo_lab` ni r3. Los IDs de casos no gobiernan la evaluación. `evaluate(case)` recibe la representación semántica de un caso ya admitido, no un expediente real ni un JSON del esquema de producto. Las entradas y resultados concretos están en los JSON del paquete. Puede inyectarse E1/E2 histórica para aislar los cambios; los fixtures nuevos calculan E2 de manera independiente y E1 se declara sintético.
- `casos.py`: 38 casos materializados en `fixtures/casos.json`. Las observaciones de los pulsos 7, 5 y 6 se fijaron aritméticamente, separadas del simulador de los vectores. La fuente C1 reconstruida reproduce SHA-256 `59c40c4695b4c607a1e58f3be5cf909b3e25d9bc8685a95c15d62a744d933857` del r3.
- `pruebas.py`: 24 métodos, incluido contraste de las 64 máscaras de ausencia para tres pasos y dos observables; controles positivos y negativos, invariancia de orden y precedencias.
- `mutaciones.py`: nueve alteraciones deliberadas de la referencia (no del producto); nueve detectadas por fallos de aserción, sin errores de ejecución. No son una prueba de cobertura universal.
- `resultados/`: salidas completas, resumen CSV y resultados de mutaciones.
- `DICTAMEN.md`: interpretación, discrepancias normativas y condiciones de integración.
- `replay_r3.py`: adaptador histórico; no se usa para derivar expectativas de los nuevos casos. Acreditar un booleano antiguo no acredita una demostración; las justificaciones sintéticas del adaptador sirven solo para contrastar comportamiento anterior. Los fixtures antiguos no se reescriben.

## Interfaz de integración

El producto **no debe importar** el oráculo. Las pruebas de frontera pueden leer las salidas congeladas de r4 y construir por separado sus propios compromisos registrados. Comparar semántica, no igualdad del JSON interno: IDs/versiones y codificación de máscaras pueden diferir. Campos principales: `E3.por_rival`, `E4.modelos.*.vectores`, `E4.modelos.*.modo_delta`, `E5`, `E6`, `condiciones` (pertinencia, lecturas y premisas por ámbito), `resultados_por_via`. La cobertura de filas físicas se registra separadamente de Δ; la compatibilidad total de un vector exige la cobertura de las dos cuando son requeridas.

Convenciones del oráculo: `pendientes_fin` es el observable primitivo de r3; el agregado se llama `pendientes_final`. Una máscara puede listar observables por rango. `delta_directa` contiene jornadas cuya Δ declara el testigo; `observables`/`filas` restringen su proyección primitiva. `metrica` identifica el agregado de Δ; tolerancias por observable o `delta_<metrica>` (`delta` como alias de fixture). La justificación tiene un predicado registrado y premisas requeridas con su ámbito; el predicado de la condición incluye además jornada y unidad. El patrón registrado exige los cuatro campos de R11a y respeta restricciones adicionales explícitas. Las premisas declaradas en una condición son dependencias de esa vía comparativa, aunque tengan ámbito de una hipótesis; una premisa refutada impide esa inferencia pero no excluye el modelo en E4. No se implementa una ontología ni un verificador de demostraciones.

P1–P6 y K26a′ siguen siendo pruebas de admisión/producto; el oráculo no las reemplaza. El rechazo de una declaración `a_verificar` fuera del vocabulario se contrasta solo como frontera de esta representación, no como validación del esquema de producto.
