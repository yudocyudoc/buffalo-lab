# Dictamen del delta r4

Base documental `9c2cfd56a78642113f6aadba2ed59b692c27e0b3` (SPEC-008 0.2.3). Se comprobó por GitHub que el incremento A1–A5 solo cambia cinco documentos. Referencia de la matriz: https://github.com/yudocyudoc/buffalo-lab/blob/9c2cfd56a78642113f6aadba2ed59b692c27e0b3/docs/propuestas/T0_T1_CAMBIOS_0.2.3.md

**Resultado:** delta S1–S6 implementado y ejecutado, con una discrepancia normativa bloqueante para congelar K28d. Las pruebas del nuevo oráculo pasan, pero no equivale a aprobar todas las expectativas de la matriz. No se ha ejecutado el producto.

| Regla | Evidencia ejecutada |
|---|---|
| S1 | K29a/b-1/b-2/c: Δ=2 conservada; falta del cierre auxiliar bloquea E6, no E3. 64 subconjuntos de celdas. Un recibo contradictorio disponible sigue refutando E2 aunque otro agregado falte. |
| S2 | K30a preferencia predictiva PER sin constancia; K30b abstención con ajustes E4 y preferencia E3 conservados. |
| S3 | K31a/b abstención; distingue puntos explorados de exclusión exhaustiva. Control rival no resuelta y acuerdo parcial. |
| S4 | K26a desconocida; K26b asumida; K26c/d/e refutada. La retirada de la comprobación explícita no cambia la refutación. K26f usa C1 histórico y conserva P5 bajo PER. Refutar una premisa de PER no excluye su ajuste en E4. |
| S5 | K25a/b/c rechazan pertinencia/acreditación inválida; control positivo conserva carácter necesaria y comprobación matemática no realizada. Predicado invertido verdadero sobre C1; omisión de premisa y cambio de ámbito se detectan. |
| S6 | K28b testigo indeterminado, E5 parcial, E6 preferencia condicionada; K28c residuo Δ=-1 excluye, aunque las entregas estén dentro de tolerancia. Δ directa con dato excluye si hay residuo; directa igual deja proyección estricta indeterminada. Δ exigida sin dato queda pendiente. |

## 1. K28d: R08 y R10.2 prevalecen sobre la expectativa de la tabla

La afirmación con métrica Δ compromete las filas primitivas necesarias en ambos brazos. R08 obliga a evaluar Δ para todas las rivales y dice que una Δ exigida sin dato impide compatibilidad. K28d elimina un entregado de intervención: el total y Δ quedan sin valor. En el caso ejecutado, W declara Δ directamente; no hay certificado para W y su vector queda `indeterminado`. PER tampoco puede acreditar compatibilidad completa, aunque todas sus filas observadas concuerden. MAQ conserva su residuo de flujo. **Ninguna rival es compatible.**

R10 ordena primero, antes de considerar testigos no excluidos: si ninguna rival es compatible, E5 es `no_evaluado`. En consecuencia, la salida de la adjudicación completa es E5 `no_evaluado`, E4 `parcial`, E6 `parcial`; no E5 `parcial` como dice K28d. Un ensayo aislado de `witnesses` con una rival compatible suministrada y el W pendiente sí produce E5 `parcial`, pero no corresponde a un compromiso completo admisible con la misma Δ ausente.

**Propuesta:** corregir únicamente la expectativa global de K28d a E5 `no_evaluado` (ninguna rival compatible), conservar estado y motivo del testigo indeterminado/Δ pendiente. El control de componente puede conservar E5 parcial como caso separado. No alterar R08/R10 para hacer pasar la tabla. No se requiere otra auditoría general ni un cambio de arquitectura.

## 2. K25c: control discriminante

La matriz final usa Base Δ2; allí el cierre de referencia es 3, por lo que la condición alterada `=0` también es falsa. Esa variante sola no discrimina un motor que comprueba el dato pero ignora la pertinencia. Se añadió `K25c_G05_predicado_verdadero`: con el C1 histórico de G05 (cierre 0, Δ=0, una sola envolvente contiene el valor), la condición invertida sí es verdadera. El mismo lema registrado autoriza `>0`, no `=0`. Resultado E3 cumple (MAQ), E6 se abstiene por falta de pertinencia. El control negativo `S5_ignorar_operador_umbral` resulta detectado.

## 3. Fronteras y conservación histórica

- K26a reescrito y K26a′ son coherentes: `a_verificar` requiere vocabulario contrastable; la ausencia de una entrada no prueba desigualdad. El r3 antiguo en `check_phys` compara `a != perfil[t]` incluso cuando `a is None`. El r4 nuevo distingue dato ausente (E2 parcial sin contraejemplo) de dato distinto (fallo); esta es una corrección de representación de E2 para no bloquear K26b por una falsa contradicción, no un cambio del principio físico de R06. En el replay histórico, E2 original se preserva y se informa aparte cualquier diferencia de la comprobación independiente. No se deduce de ello un defecto de la implementación del producto, que no se consultó para este trabajo.
- K21c antiguo declara `solo_delta=true` pero `delta_en_E4=false` en la entrada r3. R01a 0.2.3 permite declarar Δ directa en una afirmación con métrica. El adaptador señala la frontera y ensaya una versión con Δ global explícita en memoria, sin pretender que el compromiso original se admita intacto. Claude debe verificar esta adaptación de fixture, sin reescribir r3. G10b en r3 es exclusivamente E3, no debe inventarse un testigo E4.
- Las 76 entradas del corpus r3 no se han reejecutado localmente: GitHub permitió consultar los archivos por el conector, pero el entorno de ejecución local no pudo resolver el host para descargar el checkout. Se entrega `replay_r3.py`, que verifica huellas fijadas de r3 y contrasta su corpus en el checkout real. Este script está comprobado sintácticamente, pero la ejecución integral queda pendiente. No declarar que se han conservado todos los resultados históricos hasta ejecutarlo y examinar sus diferencias.
- K26a′, K22/K23/K24/K27/K28a/K32/K33 siguen bajo pruebas de producto/admisión. No mezclar rechazo de representación con evidencia científica.

## 4. Límites de la referencia

No hay evaluación de la verdad del enunciado matemático, ni simulación de PySD, ni exploración de dominios continuos, ni admisión del esquema real. La física de los fixtures es la ley de servicio codicioso y el ámbito finito de T1. Los identificadores de premisas son los del vocabulario declarado; otras se conservan como supuestos explícitos. El adaptador de r3 no puede reconstruir evidencia faltante a partir de sus booleanos. No se consultó el código del producto en esta construcción; los cálculos se derivaron del contrato, las entradas del r3 y los datos sintéticos. Las funciones no cambiadas del oráculo r3 quedan históricamente congeladas, y la comparación principal se centra en estados científicos y valores alcanzados, no en exigir idéntica serialización de detalles.

**Siguiente acción:** ratificar K28d con R10.2, ejecutar el replay histórico en el checkout, resolver o documentar diferencias materiales, integrar el delta como subdirectorio sin modificar r3 y proceder con la implementación consolidada de Claude. El producto debe comprobar las regresiones mediante sus propios casos y no utilizar el oráculo como motor. No fusionar PR 21 ni iniciar T2 por este dictamen.
