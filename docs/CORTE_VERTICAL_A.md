# Corte vertical A · Cafetería sintética

La experiencia mínima que debe funcionar de principio a fin. Las especificaciones de capacidades están subordinadas a este recorrido: cada una debe decir qué pasos permite completar, y lo que ningún paso necesita se pospone.

**Pregunta de investigación:** ¿por qué se acumulan pedidos durante la hora pico y qué experimento mínimo permitiría distinguir las causas?

**Mundo:** sintético, con mecanismos conocidos por quien lo diseña y ocultos para Buffalo-MX. Entrega datos solo cuando el recorrido los pide. Quién lo diseña está **sin decidir**; SPEC-005 debe resolverlo, porque la independencia entre quien diseña el mundo y quien implementa el sistema es condición para que la prueba no sea circular.

**Caso:** A o A/B sencillo: los mecanismos del mundo están en el catálogo y hay dos hipótesis rivales. Un mecanismo fuera del catálogo corresponde al caso C, no a este corte.

## Recorrido

| Paso | Qué ocurre | Qué queda en el expediente | Capacidad que lo permite | Cómo se sabe que funcionó |
| --- | --- | --- | --- | --- |
| 1. Caracterizar el sistema | La persona describe el local; el sistema la ayuda a estructurarlo | Fenómenos, ficha del sistema, ficha del problema, confirmados por la persona | SPEC-001 | Fichas y fenómenos admitidos, con autor persona |
| 2. Construir un modelo ejecutable | Se formulan al menos dos hipótesis rivales y un modelo mínimo por hipótesis, con valores ficticios marcados, y se corren | Hipótesis, supuestos, modelos con manifiesto de variables, corridas, cifras simuladas | SPEC-001, SPEC-002, SPEC-003; **vía de formulación sin especificar** | Ambos modelos corren; cada cifra cita su corrida y su variable |
| 3. Incorporar información parcial | El mundo entrega datos parciales, por ejemplo ventas POS de una semana | Fuente con observables, sistema de observación que relaciona observable y fenómeno | SPEC-001, SPEC-005 | El observable está conectado a un fenómeno y lista sus limitaciones, no se empareja con una variable por el nombre |
| 4. Identificar qué no podemos conocer | Se establece que con esos datos H1 y H2 no se distinguen, y por qué | Evaluaciones empíricas "compatible, no discriminante" con su base; limitaciones heredadas visibles | SPEC-001 (limitaciones); **análisis de discriminabilidad sin especificar** | Cada evaluación nombra la evidencia y dice que no separa a las rivales |
| 5. Proponer y registrar un experimento | Se elige un experimento por su valor de información y cada hipótesis registra su predicción antes del resultado | Experimento con criterios, predicciones, decisión | SPEC-001, SPEC-004 | Las predicciones quedan antes del resultado en la cadena de hashes |
| 6. Incorporar nueva evidencia | El mundo ejecuta el experimento y entrega los datos | Resultado, cifras observadas, evaluaciones empíricas provisionales | SPEC-001, SPEC-005 | H1 y H2 reciben evaluaciones distintas, cada una con sus limitaciones |
| 7. Revisar el modelo y explicar qué aprendimos | La persona cambia la disposición de la hipótesis contradicha; se revisa el modelo; se explica qué cambió y por qué | Versión nueva de la hipótesis y del modelo, decisión, explicación | SPEC-001; **explicación de lo aprendido sin especificar** | Las versiones anteriores siguen disponibles; cada afirmación de la explicación cita un `id@version` |

## Dos clases de éxito

**Éxito funcional del corte:** el sistema permite recorrer los siete pasos y el expediente lo refleja. Se cumple si:

1. cada paso deja en el expediente los elementos de la tabla, con su procedencia y autor;
2. el experimento y las predicciones quedan registrados antes de su resultado;
3. todo concluyente declara sus fundamentos y queda provisional mientras dependa de supuestos ficticios, pendientes o sin evidencia;
4. se puede reconstruir cada paso, su motivo y lo que se sabía en cada revisión.

**Éxito científico de la investigación:** lo que se aprendió sobre el mundo oculto es correcto. Se juzga después, comparando con los mecanismos del mundo, y solo si:

1. las dos hipótesis vivas predijeron cosas distintas para el experimento elegido;
2. el resultado las separó en el sentido que el mundo oculto confirma;
3. o, si no las separó, el sistema lo dijo en vez de forzar una respuesta.

Son independientes. El corte puede tener éxito funcional y fracasar científicamente (el sistema registró todo bien, pero eligió un experimento que no discrimina), y eso también es información. Un éxito científico sin éxito funcional no cuenta, porque no se podría reconstruir cómo se llegó a él.

**Independencia del mundo oculto.** SPEC-005 debe resolver de forma explícita la independencia entre quien diseña el mundo oculto y quien implementa el sistema evaluado; sin ella, ninguno de los dos éxitos se puede juzgar.

## Brechas antes de implementar

| Brecha | Paso | Qué falta decidir |
| --- | --- | --- |
| Diseño del mundo oculto | 3, 6 | Quién lo diseña y lo custodia (SPEC-005) |
| Vía de formulación | 2 | Compositor de moléculas de IGC, edición por la persona o ambos |
| Análisis de discriminabilidad | 4 | Cómo se compara lo que cada hipótesis predice sobre el observable disponible |
| Explicación de lo aprendido | 7 | Cómo se genera a partir del expediente sin afirmar nada que no esté registrado |

## Lo que el corte A no necesita

Despliegue, usuarios múltiples, autenticación, importación de expedientes, OpenModelica, simulación cruzada, biblioteca empírica, catálogo más allá de los mecanismos del mundo, y un ATMS completo.

Sobre el ATMS hay una diferencia con el documento de arquitectura, que juzgaba el corte por lo que "el ATMS muestra" tras el resultado. Para este corte, las limitaciones heredadas y las evaluaciones por versión de SPEC-001 deberían bastar para mostrar qué perdió soporte. Si no bastan, se especifica un ATMS mínimo; no se adelanta.

## Orden tentativo de especificaciones

1. SPEC-001, registro y admisión (aprobada; en implementación).
2. SPEC-005, mundo sintético oculto: sin él no hay nada que investigar. Requiere decidir quién lo diseña.
3. SPEC-003, corridas y cifras.
4. SPEC-002, compuertas de modelos, junto con la vía de formulación.
5. Análisis de discriminabilidad.
6. SPEC-004, predicciones, limitado a lo que el paso 5 necesita.
7. Explicación de lo aprendido.
