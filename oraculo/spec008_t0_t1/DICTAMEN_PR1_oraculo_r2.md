# Dictamen sobre el oráculo PR 1, revisión r2

Fecha: 9 de diciembre de 2026. Revisor: Claude (Opus 5.5). Paquete: `BuffaloLab_PR1_oraculo_SPEC008_v0_2_1_r2.zip` (autor GPT). Referencia: SPEC-008 0.2.1 en `0d6a5f69c9de54ff517842c8ebd41c1696b6ed08`. Dictamen anterior: [`DICTAMEN_PR1_oraculo.md`](DICTAMEN_PR1_oraculo.md). Solo revisión: sin commits, sin PR.

## Dictamen

**Aceptable con una corrección menor y sujeto a tus ratificaciones.** r2 resuelve D1–D4 y las 18 mutaciones de mi primer dictamen ya se detectan. Queda una sola corrección necesaria: ningún caso comprueba que un dato empírico cuya huella no coincide con la del custodio deja de ser `empirico_autenticado` (C1, abajo). Las demás observaciones no bloquean.

## 1. Verificación

| Comprobación | Resultado |
| --- | --- |
| Manifiesto | 35/35 OK |
| Dictamen r1 incluido en el paquete | Idéntico byte a byte al publicado (`727865…`) |
| Huella del ZIP r1 citada | Coincide (`650976…`) |
| Fuentes y CSV de r1 | Sin cambios; ninguna cifra de referencia se alteró |
| `verificar.py` | OK: 35 archivos, 66 entradas byte a byte |
| `pruebas.py` | 46/46 OK |
| `generar_fixtures.py` (copia) | Fixtures idénticos a los congelados |
| `mutaciones_dictamen.py` (copia) | 8/8 detectadas por fallo de aserción |
| Recalculo independiente (mi recurrencia) | Todas las anclas siguen coincidiendo |

**Diferencias de salida r1 → r2 en los 51 casos comunes.** Solo cambian los campos previstos:
- el indicador `sin_supervivientes…` pasa de `true` a `false` en A01, A07, G07 y K03;
- K06 pasa a origen `sintetico`, sin huella externa y con uso `diagnostico_matematico`;
- K06_hash_original y K12 pasan a origen `sintetico`;
- se añade `estado_es_auxiliar` en E4.

Hay además 15 casos nuevos.

## 2. D1–D4

| Hallazgo | Estado | Comprobación |
| --- | --- | --- |
| D1 K06 | Resuelto | Sintético, sin huella externa, uso diagnóstico. R16 se compara sobre E2–E5 sin `uso_autorizado`. K06_hash_original falla E1 y E6 queda en abstención |
| D2 indicador | Resuelto con convención | Exige búsqueda incompleta real (pendiente, fallida o muestra), al menos un vector ejecutado y certificados en todos los ejecutados. Es más estricto que R09, como el propio r2 declara: decisión tuya |
| D3 precedencias | Documentado y cubierto | A12_ausente, A12_falsa y K15 dan E6 `no_cumple` por vacío certificado. A03, A04 y G04b dan abstención. Decisión tuya |
| D4 reglas | Resuelto | A08 (entradas distintas entre brazos), A09 (cinco variantes de origen), A10 (temporalidad), A11 (premisa refutada) |

**Los dos puntos de D4 que dejé pendientes:**
1. *E6 prospectiva solo por la vía E3.* Confirmado. A10_E3, con predicción, compromiso y regla anteriores a la fuente, da `atribucion: prospectivo`. A10_E4, con los mismos registros, da `retrospectivo` porque usa el diagnóstico de E4. Coincide con R15a.
2. *`premisas_refutadas` sigue siendo una entrada declarada.* Confirmado. A11 prueba solo la propagación: marca una premisa refutada con E2 `cumple` y sin E7, cosa que R11.4 no permitiría derivar (la refutación debe venir de E2 o E7). Es aceptable en el oráculo, pero el implementador no debe tomar A11 como ejemplo de cuándo hay refutación. Conviene añadir una nota en el caso.

## 3. Mutaciones

- Las 18 mutaciones de mi dictamen r1, aplicadas a r2: 18/18 detectadas. Las cinco que antes sobrevivían ahora caen en `test_D3`, `test_D4_*` y `test_D4_origen`.
- Las 8 de `mutaciones_dictamen.py`: 8/8 detectadas.
- Como esas mutaciones ya las conocía el autor, escribí 16 nuevas para no premiar un ajuste a mi propia lista. Se detectan 6 y sobreviven 10:

| Mutación nueva | Qué no se prueba | Peso |
| --- | --- | --- |
| **N16: dato empírico con huella fallida → `empirico_autenticado`** | La fila 3 de R04a. Al pasar K12 y K06_hash_original a sintéticos, ningún caso combina origen `empirico` con una huella externa que falla. El hueco ya existía en r1 (K12 no comprobaba el uso) | **Corregir (C1)** |
| N9: ignorar el recibo | Recibo con agregados distintos del CSV (R06) | Recomendado |
| N15: ignorar negatividad | Valores negativos (R06) | Recomendado |
| N13: dos rivales compatibles | R11.5, sin separación | Recomendado |
| N14: vías E3 y E4 en conflicto | Rivales favorecidas distintas en cada vía | Recomendado |
| N4: orden de los pasos 3 y 4 de E5 | Un testigo compatible y otro no resuelto | Menor |
| N8: separación E3 con una sola predicción | Caso límite | Menor |
| N11: tolerancia distinta de 0 | `regla_aceptacion` con tolerancia | Menor (en censos exactos es 0) |
| N2/N3: bordes de la convención D2 | Todo pendiente; mezcla de certificados e indeterminados | Menor; depende de si ratificas D2 |

## 4. Corrección necesaria

**C1.** Añadir un caso de origen `empirico` (importado por el canal, EVIDENCED) cuyos bytes no coincidan con la huella del custodio. La lectura natural de K12 de la matriz sirve: una copia CRLF recibida por el canal. Debe afirmar E1 `no_cumple`, uso `diagnostico_matematico` y E6 `abstencion` «dato no autenticado». Es un caso y tres aserciones. Protege precisamente el fallo de tipo L6.

Recomendado, no bloqueante: casos para N9, N15, N13 y N14. Sirven además como fixtures para las mutaciones del código de producción.

## 5. Decisiones que te toca ratificar

1. **P1/D2.** El dominio vacío exige exclusión certificada de cada realización. El indicador «sin supervivientes» usa la convención conservadora de A13.
2. **P2.** La dependencia de R04a se refiere a la E4 de las rivales. Un testigo pendiente reduce el alcance de E6, pero no invalida la separación.
3. **P3/D1.** El texto de K06 pasa a ser: «E2–E5 idénticos en sus cálculos a G02; E1 y E6 según R04a».
4. **P4/D3.** El orden es: integridad interna; después huella externa o E2 (abstención); después dominio vacío certificado (E6 `no_cumple`, aunque falte la condición o E3 no se haya evaluado); después el resto de reglas. En K15, E6 da `no_cumple`.
5. **P5.** En A07, MAQ queda `no_evaluado`, porque la regla específica de R08 prevalece sobre `parcial` de R04.
6. **P6/P7.** Se mantienen como en r1.

Recomiendo aceptar las seis. Como P3 cambia el texto de K06 en la matriz y P4 y P5 explicitan precedencias en R04a, R09 y R11, la sección 6 de SPEC-008 pide corregir primero la especificación: una corrección documental 0.2.2 antes de aceptar el PR 1.

## 6. Circularidad

Sin cambios respecto de r1. No hay circularidad en las anclas numéricas. Hay circularidad estructural, declarada, en los fixtures sintéticos. La prueba transversal es parcialmente tautológica. Los casos nuevos A08–A13 son adversariales con expectativas literales, no comparaciones del oráculo consigo mismo, salvo A09, que compara E3 con K19a.
