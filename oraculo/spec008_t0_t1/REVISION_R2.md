# Revisión r2 · candidato oráculo PR 1

Fecha: 9 de diciembre de 2026. Referencia normativa inalterada: SPEC-008 v0.2.1 en `0d6a5f69c9de54ff517842c8ebd41c1696b6ed08`. Se corrige el paquete, no el repositorio ni la especificación. Base: ZIP anterior y dictamen `DICTAMEN_PR1_oraculo.md` de Claude. El dictamen íntegro se conserva en el paquete. El autor del oráculo y de esta corrección es GPT; Claude hizo el recálculo independiente de la primera versión. Esta revisión no equivale a su aprobación de r2.

## Correcciones

| Hallazgo | Cambio realizado | Evidencia ejecutable |
|---|---|---|
| D1 | K06 permutado es sintético sin huella externa; K06_hash_original y K12 son derivados sintéticos que fallan la huella externa histórica. No se genera una certificación por el custodio. R16 conserva E2–E5 sin `uso_autorizado`; E1/E6 se evalúan según R04a. | `test_K06`, `test_K12`; mutación D1 detectada. |
| D2 | El indicador `sin_supervivientes_en_busqueda_incompleta` requiere ausencia de vector compatible, búsqueda incompleta del dominio por pendiente/fallida/muestra y al menos una realización ejecutada con certificado, sin ejecutadas indeterminadas. No se usa para cobertura incompleta de filas. | `test_D2_busqueda_incompleta`: G07, A01, K03, A07 y A13_indeterminado false; K10 y A13_pendiente true. Mutación D2 detectada. |
| D3 | Se conserva y documenta la precedencia de rechazo de familia certificada sobre condiciones de separación y E3 no evaluado, después de las compuertas de integridad y E2. | A12_ausente, A12_falsa, K15; A03/A04/G04b; `test_D3_precedencias`. |
| D4 | E2 compara las llegadas efectivamente recibidas de ambos brazos si el compromiso declara igualdad, además de cotejar el perfil propio. Origen: pruebas de canal, soporte, ficción directa/heredada, simulación heredada. Temporalidad: controles E3 y E4 con registros anteriores. Premisas: refutación declarada con predicado verdadero. | A08–A11 y variantes. Cuatro reglas, cinco mutaciones dirigidas (dos de entradas). |
| Menores | `jornada_delta` se declara en fixture, sin 6 por defecto en el evaluador. `E4.estado` lleva `estado_es_auxiliar:true`, no es estado normativo por modelo. Se conserva E7 de G10 como convención de diagnóstico de perfil, no transporte. | Batería completa; no se alteran los valores numéricos de referencia. |

## Decisiones de contrato que aún requieren ratificación del investigador

- **P1/D2:** el vacío requiere exclusión certificada de cada realización de un dominio exhaustivo. En una búsqueda incompleta con vectores ejecutados indeterminados no se dice «sin supervivientes»; en particular, ausencia de observaciones no es fracaso de una búsqueda. La exigencia adicional de certificados de todos los vectores ejecutados para el indicador D2 es una convención conservadora propuesta, no una lectura única de R09. Si se elige otra, modificar explícitamente el contrato y los controles A13.
- **P2:** R04a debe referirse a las evaluaciones de rivales de las que depende E6; un testigo pendiente reduce el alcance de la identificación y no invalida por sí mismo la separación entre rivales.
- **P3/D1:** K06 debe decir «E2–E5 idénticos en sus cálculos a G02; E1 y E6 según R04a», no invariancia de autenticación o uso. Una permutación no es certificación externa.
- **P4/D3:** integridad interna fallida → no calcular; huella externa fallida o E2 no cumple → E6 abstención, conservando cálculos permitidos; dominio vacío certificado → E6 no_cumple, sin favorecer rival, incluso si condición informativa falta/no se cumple o E3 no se evaluó. La condición informativa es para separar rivales, no para demostrar que ninguna satisface lo observado. Esta precedencia debe explicitarse en R04a/R09/R11; el rechazo certificado no es atribución causal. E6 es no_cumple en K15. Ningún resultado histórico se elimina.
- **P5:** en K03, ausencia total de un observable exigido implica no_evaluado. En A07 prevalece el certificado que excluye PER; MAQ, sin certificado y con un observable totalmente ausente, conserva no_evaluado (regla específica R08), con cobertura explícita. Ratificar esta prioridad frente a parcial de R04; no hay dominio vacío.
- **P6/P7:** se mantienen la lectura de K20 y la preferencia solo predictiva de G10b descritas en INFORME.md.

## Resultados y límites

- 66 entradas, 46 métodos de prueba superados, 24 960 combinaciones finitas de leyes de saturación. Los 36 grupos G/K y sus 44 entradas normativas se mantienen; 22 entradas adversariales, de las cuales 15 se añadieron en r2.
- Ocho mutaciones dirigidas se detectan por fallo de aserción, no por error de ejecución. Se incluyen las cinco clases que sobrevivieron en el dictamen, dos controles distintos de igualdad de entradas, y las regresiones D1/D2. No se afirma que se hayan reproducido las 18 mutaciones exactas de Claude: su código de mutación no se recibió. `mutaciones_dictamen.py` registra las sustituciones exactas y `resultados/mutaciones_dictamen.json` los fallos.
- Mutante E4: comparado byte a byte con `buffalo-lab-fase-3/datos/E4_hipotetico.csv` en el ZIP de Astra, cuyo SHA-256 coincide con FUENTES.json. No se ejecutó código de Astra ni se incluyó información privada del custodio.
- Las huellas de las entregas históricas son referencias de los bytes liberados y los metadatos de prueba reproducen su rol; no certifican por sí mismos el origen de los datos. A09 prueba propagación del origen, no autenticidad real. A11 prueba propagación de una premisa refutada declarada, no el verificador de demostraciones. Los casos sintéticos generados por el propio motor y la prueba transversal no constituyen una validación independiente de ese motor; el recálculo de Claude proporciona evidencia independiente para las anclas numéricas.
- No se implementaron HX01–HX03, esquema, canal de admisión, registro nativo de corridas, control real de presupuesto ni mutaciones del producto. No se modificó GitHub. No abrir PR 2–8 hasta decisión explícita y aceptación de PR 1.

## Reproducción

`python -B verificar.py`, `python -B pruebas.py`, `python -B mutaciones_dictamen.py`. Regenerar fixtures y comparar en copia temporal si se desea. El script de mutaciones solo modifica copias temporales.

## Custodia

SHA-256 del ZIP anterior (conservado intacto): `6509769352245dd47b535470e7a2c79b192c3d86b067298f292fa829f16edb57`. SHA-256 del dictamen de Claude: `727865caa7f280ff884a864efbfaee9aad8564c4ed390e7008d62ce108f2618c`.
