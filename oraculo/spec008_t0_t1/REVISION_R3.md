# Revisión r3 · oráculo candidato al PR 1

Fecha: 9 de diciembre de 2026. Base normativa: SPEC-008 v0.2.1, commit `0d6a5f69c9de54ff517842c8ebd41c1696b6ed08`. La revisión documental v0.2.2 solicitada por Claude aún no existe como norma aprobada. No se modifica ningún repositorio ni expediente. Esta revisión conserva los dictámenes de Claude y los informes históricos r1/r2. No sustituye la aprobación del investigador.

## 1. Cambios

El segundo dictamen confirma las 18/18 mutaciones originales de Claude detectadas por r2 y señala diez nuevas clases supervivientes. R3 añade diez fixtures y diez métodos de prueba. No modifica `oraculo.py`: las reglas existentes ya producían los resultados requeridos; el defecto era de cobertura. Se añade una nota a A11: la premisa refutada se inyecta para probar propagación, no para ejemplificar una derivación válida de E2/E7.

| Hallazgo | Caso nuevo | Resultado exigido y obtenido |
|---|---|---|
| C1 / N16 | K12_empirico | Origen empírico según metadatos del protocolo, integridad interna verdadera, huella externa falsa, E1 no_cumple, diagnóstico matemático, E6 abstención por dato no autenticado. |
| N9 | A15_recibo | CSV intacto, recibo alterado; E2 no_cumple por agregado discrepante, E6 abstención. |
| N15 | A16_negatividad | Balance conservado, entrega negativa; E2 no_cumple exclusivamente por negatividad, E6 abstención. |
| N13 | A17_dos_rivales | Ambas rivales compatibles; E6 abstención sin favorecer ninguna. |
| N14 | A18_conflicto_vias | E3 favorece MAQ mediante intervalos sintéticos; E4 favorece PER; condiciones verdaderas, E6 abstención. |
| N4 | A19_testigos_mixtos | Testigo compatible y otro pendiente; E5 no_cumple, E6 preferencia condicionada, no identificación. |
| N8 | A20_prediccion_unica | Una predicción acertada no permite separación comparativa. |
| N11 | A21_tolerancia | Tolerancia 1 en entregas/pendientes; los dos vectores MAQ compatibles con la máscara, frente a su rechazo con tolerancia 0 en G06. |
| N2 | A22_todo_pendiente | No hay vacío ni indicador de búsqueda sin supervivientes por vacuidad. |
| N3 | A23_certificado_indeterminado | Un vector certificado incompatible, otro indeterminado y otro pendiente; ni vacío ni indicador de búsqueda sin supervivientes. |

**Procedencia de K12_empirico:** es una simulación de recepción por el canal importador de los bytes CRLF, con los metadatos de prueba que activan la clase `empirico` de R04a. No constituye una nueva importación histórica, ni certificación del custodio, ni evidencia de una cafetería real. El SHA interno se calcula de los bytes del fixture; la referencia externa es la del E4 original y permanece distinta. Se conserva K12 sintético para probar ambas ramas. A15 altera solo el recibo como control; A18 declara intervalos artificiales exclusivamente para ejercitar el conflicto. No se reutilizan estos fixtures como observaciones históricas.

## 2. Resultados

- 76 entradas ejecutadas; 56 métodos de prueba superados; 24 960 combinaciones matemáticas de la batería de leyes original.
- 18/18 mutaciones dirigidas propias detectadas mediante fallos de aserción: 8 de r2 más 10 reconstrucciones de las clases del segundo dictamen. No se dispone del código exacto de las 16 nuevas mutaciones de Claude: no se afirma haber ejecutado su batería literal. El registro de sustituciones y salidas se incluye en `mutaciones_dictamen.py` y `resultados/mutaciones_dictamen.json`.
- Los 66 resultados comunes con r2 son exactamente iguales (comparación de objetos JSON completos). `oraculo.py` y todos los archivos `fuentes/` son idénticos byte a byte a r2. No hay cambio normativo ni numérico disimulado.
- Los 36 grupos normativos originales G/K se mantienen; se amplía la cobertura adversarial. El informe histórico r2 no debe confundirse con los recuentos actuales.

## 3. Decisiones propuestas para ratificación y v0.2.2

Se recomienda aceptar las seis decisiones del segundo dictamen, con los límites de REVISION_R2.md: (1) vacío solo con exclusión certificada de todas las realizaciones; indicador conservador D2 requiere al menos una ejecutada, todas las ejecutadas certificadas incompatibles y búsqueda incompleta real; (2) un testigo pendiente reduce identificación, no anula por sí solo la separación entre rivales; (3) K06 invariancia de cálculos E2–E5, no de autenticación; E1/E6 según R04a; (4) integridad interna primero, huella externa o E2 luego, vacío certificado antes de las condiciones informativas y E3 no evaluado; rechazo de familia no es atribución causal; (5) ausencia total de observable exigido implica no_evaluado salvo certificado de exclusión suficiente en otro observable; (6) fallo interno de K20 y preferencia solo predictiva de G10b se mantienen. K15 conserva E6 no_cumple por vacío certificado. Un testigo compatible y otro pendiente no invalidan el contraejemplo observado.

Estas convenciones deben ratificarse por el investigador y quedar recogidas en la corrección documental mínima v0.2.2 (R04a/R08/R09/R11 y matriz K06, K12_empirico y casos de precedencia), antes de aceptar formalmente PR 1. El resto de los nuevos controles puede incorporarse como fixtures adversariales de PR 1 sin ampliar la ontología. No se requiere otra ronda de diseño.

## 4. Límites y reproducción

`python -B verificar.py`; `python -B pruebas.py`; `python -B mutaciones_dictamen.py`. Regenerar fixtures en copia mediante `python -B generar_fixtures.py`. Mutaciones en directorios temporales. La independencia del recálculo de las anclas numéricas es la reportada por Claude, no una nueva revisión independiente de r3. Persisten las limitaciones de circularidad declaradas y entradas de propagación; no se ha validado el contrato de producción, HX01–HX03, presupuesto real, integración o mutaciones del producto. No comenzar PR 2–8 hasta aprobación expresa.

## 5. Custodia

SHA-256 ZIP r2 intacto: `6d6525d3b4c12fabc6d9134f7a1a0aa3c60f4614918fda9f65d0e2cb70be0186`.
SHA-256 segundo dictamen: `7474446889373415dd44f0bb5cafd594af5d73327ad2e9d2f2306192ec40c5b1`.
