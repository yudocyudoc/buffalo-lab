# Continuidad del linter científico de Buffalo-Lab

## Encargo y punto de partida

Rama independiente `auditoria/linter-cientifico`, creada desde `main`. El trabajo pertenece a la auditoría científica. Su alcance es producir contraejemplos reproducibles y hacer explícitas preguntas de contrato que admiten respuestas incompatibles. El investigador decide la integración. El cierre de T1 sigue su curso por separado.

- Base experimental negativa: [producto cd3041a](https://github.com/yudocyudoc/buffalo-lab/commit/cd3041a79466cd113cfa60f25263ba340b40dc4c). El paquete de la auditoría previa contiene las predicciones previas y los registros de 17 adjudicaciones. El registro de identidad documenta que permutar dos rivales con el mismo modelo invirtió la preferencia estructural.
- Base documental: [SPEC-008 0.2.3 y matriz S1–S6, 8f6b064](https://github.com/yudocyudoc/buffalo-lab/commit/8f6b064). La revisión diferencial encontró que invertir el predicado de G05 conserva las etiquetas de pertinencia, que una premisa asumida puede omitir su comprobación, que K29b depende de un cierre auxiliar y que el alcance de una Δ declarada directamente requiere una definición.
- Decisión de independencia: derivar las expectativas de una propiedad con precondiciones explícitas. Consultar el producto histórico únicamente para adaptar entradas y leer resultados. El oráculo r3 y el futuro r4 quedan fuera de las dependencias del linter.

## Primera entrega planificada

1. Documentar un catálogo versionado con ejemplos, límites, gravedad y método para añadir o cuestionar reglas.
2. Revisar el contrato mediante proyecciones estructuradas de cláusulas con fuente y supuestos. Distinguir una ambigüedad documentada de una violación observada.
3. Priorizar dos propiedades experimentales con fundamentos independientes: conservación de agregados exactamente observables y persistencia de una refutación universal pese a perder observaciones ajenas al contraejemplo.
4. Validar sobre el componente histórico real, especificando revisión, interfaz, casos históricos, variaciones nuevas y controles que deberían pasar. Dejar comandos de reproducción y alcance.

## Cómo retomar

Consultar `git log --oneline -- linter_cientifico` en esta rama. El registro de avance más reciente estará al final de este documento. Mantener los cambios dentro de `linter_cientifico/`. No hay trabajo de producto, cambios de oráculo ni publicación de PR en este encargo.

## Primer contraste completado

- Base Git de la rama: `c95babee0fd55aadfe7726c8cb113af93011cc53`. Primer punto de continuidad: `12bd468`.
- `contrato.py` comprueba la huella del Markdown y busca colisiones en una transcripción revisada de R11a. En el blob `412dd1dbbdcb96eb4827766d3b911dd23b520b41` encontró cuatro sustituciones entre doce predicados que conservan la clave de pertinencia de G05 y admiten un saldo cero. Es una deducción sobre la regla transcrita. No se ejecutó el producto sobre estas sustituciones.
- `experimental.py` compara la aritmética de magnitudes directamente observables y la lógica de una igualdad universal con dos componentes del checkout histórico. Se usó el entorno Python de la auditoría, sin ejecutar PySD ni abrir un registro. En `cd3041a` con árbol limpio detectó los dos motivos históricos y diferencias en 46 de las 64 variaciones generadas. Los 22 controles concordaron. Las 18 variantes generadas que concuerdan con REF-01 tienen su discrepancia antes del dato faltante. Son dos familias de defectos, no 48 defectos independientes.
- Próximo punto de trabajo: pruebas del propio linter, catálogo y protocolo reproducible. El adaptador experimental supone las interfaces `agregados` y `evaluar_e7`; un cambio de interfaz exige revisar el adaptador.

## Entrega inicial verificada

El commit `ac1d741` conserva los dos adaptadores iniciales. La siguiente entrega añade el [catálogo](REGLAS.md), la [guía de reproducción](README.md), `test_linter.py` y `permutacion.py`. El catálogo contiene cuatro reglas instrumentadas y siete propuestas. El historial de la rama es la referencia para los hashes de los commits posteriores.

| Comprobación | Evidencia obtenida | Interpretación |
|---|---|---|
| Contrato, JUS-01 | 12 predicados, cuatro colisiones con un contraejemplo de saldo cero: `>= 0`, `= 0`, `!= 1`, `!= 2`. | Una sola familia de defectos en la proyección humana de R11a. Solo `= 0` fue el ejemplo de la revisión diferencial. |
| Componentes, OBS-01 | 5 controles concordantes, 1 proyección del motivo histórico y 28 variantes nuevas con discrepancia. | El producto suprime grupos enteros al retirar un dato aunque siga habiendo operandos suficientes para otras magnitudes. |
| Componentes, REF-01 | 17 controles concordantes, 1 proyección del motivo histórico con discrepancia; de 36 variantes nuevas, 18 concuerdan y 18 difieren. | La posición del dato ausente respecto del par desigual explica el resultado en estos casos. |
| Registros, ID-01 | Verificadas las huellas del registro y su generador archivados. La decisión E6 estructural favorece PER en orden MAQ/PER y MAQ en orden PER/MAQ. | Detección retrospectiva de un caso conocido. Se compararon los dos registros admitidos sin volver a ejecutar las adjudicaciones. |
| Controles del linter | 10 pruebas unitarias satisfactorias. Una verifica la regla trivalente por completación exhaustiva de 81 pares de series binarias parciales. Otra cambia el dominio para asegurar que ID-01 rehúsa comparar insumos distintos. | Son pruebas del instrumento. Las entradas artificiales de tres rivales no son nuevas ejecuciones de Buffalo-Lab. |

Los tres comandos emitieron código 1 ante sus respectivos contraejemplos. También se verificó código 2 al suministrar una SPEC sin proyección, un checkout sin el componente requerido y un directorio sin los registros históricos. Las 88 comprobaciones de componentes no recorren el registro ni E6. No se ha evaluado una implementación corregida ni se ha leído el oráculo r4. No se ha instalado un workflow de CI.

## Tareas abiertas en orden de prioridad

1. **ID-01 a través de la admisión.** Preparar una pareja nueva con cambio biyectivo de identificadores y permutación de tres rivales. Comprobar que un rechazo representacional simétrico es admisible y que dos adjudicaciones admitidas conservan las asociaciones y E6. Usar datos y referencias verificables en cada ejecución.
2. **ALC-01 con controles en ambos sentidos.** Partir de una proyección estricta de testigo. Conservar fuera de máscara el primer residuo; en la segunda variante, activar una Δ autorizada con tolerancia más estricta. Si la semántica de la Δ directa sigue abierta, consignar las dos lecturas del contrato.
3. **PRE-01 y EVI-01.** Fijar identidad de la proposición, del documento y de la medición antes de automatizar. Añadir un control en que hay dos observaciones genuinamente independientes con el mismo valor.
4. **Validación prospectiva.** Cuando exista una revisión corregida susceptible de contraste independiente, fijar su SHA, repetir los mismos generadores y registrar lo que cambie. La evolución del linter y los resultados de auditoría se versionan en esta rama; la CI y el cierre de T1 tienen ciclos independientes.

## ID-01 · Expectativas fijadas antes del nuevo contraste

El incremento usa tres rivales A, B y C en copias temporales del registro. Los últimos tres minutos tienen entradas (8, 1, 0), precedidas de 57 ceros. Con servicio codicioso y saldo inicial cero, la capacidad de referencia 3 produce entregas (3, 3, 3) y cierres (5, 3, 0). La intervención observada de capacidad 4 produce (4, 4, 1) y (4, 1, 0). El total empata, la trayectoria distingue capacidades y la comparación usa E4.

- En la familia con modelos exclusivos, las capacidades intervenidas de A, B y C son respectivamente 4, 5 y 3. Solo A ajusta. E6 debe favorecer A con alcance de preferencia condicionada frente a estas rivales; no se declararon testigos.
- En la familia con un modelo compartido, A y B citan exactamente la misma realización (3 → 4), C conserva la capacidad 3. Si T0 admite el compromiso, A y B siguen siendo compatibles y E6 debe abstenerse. También es admisible el rechazo de representación de modelo compartido previsto por R01b, aplicado bajo todos los nombres y órdenes.
- Por familia se contrastarán por separado la permutación, el renombrado biyectivo de hipótesis y modelos y la composición de ambos. Se comprobarán las observaciones, los vínculos y el dominio efectivos, además de la equivarianza de la salida. Un rechazo genérico o una ejecución incompleta no cuentan como validación de R01b.

## Segundo incremento completado · 11 de diciembre de 2026

El [informe del incremento](INCREMENTO_2.md) distingue recuperación, expectativas previas, resultados de registro, componentes, lectura de las fichas y deducción matemática. `b70a2cc` preserva la salida recuperada de `cd3041a`. `8947a76` fija los contrastes de soporte y el transporte de las premisas de ID-01. `a41fc2a` incorpora los comparadores y el registro de identidad de la referencia. El directorio [evidencia](evidencia/) contiene los tres JSON de esta entrega.

En `a9b71bd` concordaron las ocho variantes de ID-01 y los 88 controles anteriores. De siete nuevas adjudicaciones de soporte y G05, tres presentaron disconformidades; dos de los cuatro contrastes de pertenencia en E7 acreditaron una premisa observacional abierta. En las dos fichas registradas falta el vínculo explícito con el inicio común. Se ejecutaron 25 pruebas del linter. La [guía](README.md) contiene los comandos y los alcances de la reproducción.

La prioridad 1 de la lista anterior está terminada. De la prioridad 3 se cubrieron la declaración y la evidencia de premisas para las tres comprobaciones del corte. Siguen abiertas las propiedades de alcance de testigos y duplicación de evidencia. El siguiente contraste del candidato corregido será prospectivo y requerirá fijar su SHA por separado. Esta rama no añade compuertas al producto.
