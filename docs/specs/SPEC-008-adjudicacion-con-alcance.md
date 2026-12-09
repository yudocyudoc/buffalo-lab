# SPEC-008 · Adjudicación con alcance (T0/T1)

| Campo | Valor |
| --- | --- |
| Estado | Borrador para revisión |
| Versión | 0.1 |
| Depende de | SPEC-001 0.3.1 (registro, limitaciones, vistas por revisión), SPEC-003 0.3 (corridas y contexto de plan), SPEC-005 0.2 → 0.3 (entregas, predicciones selladas, R13), SPEC-006 0.3 → 0.4 (planes, reproducción, envolventes), SPEC-007 0.1.1 → 0.2 (informe), esquema del expediente 0.2.0 → 0.3.0 (cambios aditivos) |
| Corte vertical | Corrige los pasos 4, 6 y 7 del corte A; prepara el corte B (modelos parciales y dinámica, T2/T3) |
| Principios de arquitectura | 4 (compatibilidad observacional no es validez), 5 (abstenerse es válido), 6 (rivales vivas hasta que la evidencia las separe) y los principios rectores del investigador del 8 de diciembre de 2026 (ver sección 1) |
| Origen | Hallazgos de la investigación `caf-411eee5c4607` (L4, L5, L6, D1, defectos 3 y 4, corrección de L3) y auditorías independientes de Astra, fases 1 a 3 |

## 1. Propósito

En el corte A, una sola marca (`compatible` / `contradicho` / `discriminante`) mezcló preguntas distintas: si la entrega es íntegra, si es físicamente coherente, si el número observado cayó en el intervalo sellado, si los modelos reproducen lo observado, si la evidencia identifica la explicación, si favorece a una rival y si la conclusión se aplica fuera de la jornada observada. Esta especificación separa esas preguntas y obliga a que cada conclusión declare **qué afirma, sobre qué observables y con qué condiciones**.

No es una corrección universal hacia «contrastar toda la trayectoria». Una predicción escalar puede acertar aunque el modelo falle como explicación estructural, y eso debe poder registrarse tal cual. Lo que esta especificación prohíbe es que una evaluación diga más de lo que su alcance comprometió, y que lo recibido y no evaluado quede invisible.

Principios rectores del proyecto que esta especificación debe respetar (decisión del investigador; no dependen de T1):

1. Buffalo-Lab construye, investiga, contrasta, proyecta y revisa modelos de sistemas.
2. No es obligatorio construir modelos completos, pero se intenta al menos un modelo mínimo cuando sea científicamente justificable.
3. El desconocimiento se representa explícitamente, sin completar artificialmente el modelo.
4. El conocimiento modelado se acumula y evoluciona entre investigaciones.
5. El LLM y los componentes deterministas participan de forma complementaria.
6. El conocimiento válido sobrevive a la revisión de los modelos que contribuyeron a obtenerlo.

T0/T1 implementa una parte pequeña de estos principios (3, 5 y 6, en el alcance del corte A). La representación de modelos parciales, la composición, los motores matemáticos, el ATMS, las justificaciones tipadas y la persistencia quedan fuera (sección 2) y deberán justificarse con sus propias pruebas.

## 2. Alcance

**Dentro:**

- un **compromiso científico** mínimo (T0) que declara afirmaciones con alcance antes de una adjudicación;
- una **adjudicación** que emite siete evaluaciones separadas por afirmación;
- cobertura esperada, recibida y evaluada por observable;
- adecuación con parámetros compartidos cuando el compromiso lo declara;
- distinción entre acierto prospectivo y diagnóstico retrospectivo;
- condiciones informativas declaradas, comprobadas sobre lo observado, y abstención;
- tratamiento explícito del dominio compatible vacío, conservando el dato;
- linaje de calibración directo e indirecto a nivel de fuente;
- soporte alcanzado distinto de la envolvente;
- regresiones con E4 original, E4 alterado, C1–C6 y controles de interfaz;
- compatibilidad de lectura con el expediente cerrado y sus vistas históricas.

**Fuera, y a qué etapa corresponde:**

| Fuera de T0/T1 | Etapa |
| --- | --- |
| Modelos parciales (regiones desconocidas, funciones parcialmente conocidas, realizaciones finitas) | T2 |
| Extensión dinámica mínima (stock en varios períodos, función compartida desconocida, dependencia del estado) | T2/T3 |
| Derivación automática de condiciones informativas y búsqueda de testigos de identificabilidad | T2 (motor finito) y T4 |
| Linaje por filas, roles de uso de datos y retractación con revisión de justificaciones | T3 |
| Composición de modelos, IR común, análisis estructural antes de simular | T4 |
| Medición de la contribución del LLM frente a comparadores | T5 (el LLM participa como proponente desde T2; ver la propuesta, sección 8) |
| Transporte a otros contextos, ruido, leyes probabilísticas | T4–T6 |
| Persistencia indexada y costo del registro (O1) | T3 |

## 3. Definiciones

- **Compromiso.** Documento estructurado registrado en el expediente que declara las afirmaciones que se adjudicarán, su alcance y sus reglas. Puede proponerlo la función LLM; lo confirma una persona (SPEC-001 R11).
- **Afirmación.** Proposición con un **tipo** (`prediccion_escalar`, `adecuacion` o `atribucion`), un conjunto de **observables comprometidos** y, si corresponde, una **condición informativa**.
- **Observable comprometido.** Par (observable de una fuente, máscara) donde la máscara fija brazos, jornadas y minutos que la afirmación promete explicar. Lo que no está en la máscara está fuera del alcance de esa afirmación.
- **Cobertura.** Para cada observable comprometido, tres conjuntos de filas: **esperadas** (la máscara), **recibidas** (presentes en la fuente) y **evaluadas** (efectivamente comparadas). Además, **recibidas fuera de alcance**: filas presentes que ninguna afirmación compromete.
- **Vector compartido.** Asignación única de valores a los parámetros de un modelo que debe satisfacer a la vez todas las filas evaluadas de una afirmación (todas las jornadas y brazos declarados). Un compromiso puede declarar explícitamente parámetros **libres por jornada**; entonces la adecuación se etiqueta así.
- **Momento.** `prospectivo` si el elemento que se contrasta (predicción o compromiso) se registró en una revisión anterior a la importación de la fuente; `retrospectivo` en otro caso. Se calcula del orden de revisiones; no se declara.
- **Soporte alcanzado.** Conjunto finito de valores que producen los escenarios de un plan. La **envolvente** es [mínimo, máximo] de ese conjunto.
- **Testigo declarado.** Modelo adicional, que no es rival, registrado para mostrar que una alternativa reproduce lo mismo y difiere en la conclusión (por ejemplo, la colimitación de L5).
- **Dominio compatible vacío.** Ninguna realización declarada (rivales y testigos, con los valores del plan) satisface las filas evaluadas de una afirmación de adecuación o atribución.

## 4. Requisitos

### 4.1 Compromiso científico mínimo (T0)

**R01. Registro del compromiso.** Antes de adjudicar se registra un compromiso: una `decision` de clase `compromiso` (esquema 0.3.0) cuyo `contenido.artefacto` es un JSON con exactamente estos campos obligatorios:

| Campo | Contenido |
| --- | --- |
| `pregunta` | Texto y referencia a la `ficha_problema` que la contiene |
| `familia` | Referencias exactas a las hipótesis rivales y a sus modelos (`id@version`); referencias opcionales a testigos declarados |
| `contexto_comun` | Entradas impuestas comunes a todas las realizaciones (por ejemplo, la serie de aceptados), estado inicial y reloj (paso, horizonte, correspondencia flujo/estado de SPEC-006 R04) |
| `afirmaciones` | Lista; cada una con `id`, `tipo`, `observables` (con máscara), `parametros` (`compartidos` o `libres_por_jornada`), `prediccion_ref` cuando es escalar y `condicion_informativa` cuando es de atribución |
| `regla_aceptacion` | Tolerancia por observable (0 por defecto en censos exactos) e intervalos cerrados |
| `fuentes` | Fuentes que se adjudicarán y, si existe, la huella declarada por un tercero (por ejemplo, el custodio) |
| `roles_datos` | Para cada fuente: si se usó para calibrar, para seleccionar candidatos o solo para contrastar |
| `aplicabilidad` | Predicados declarados (por ejemplo, «llegadas idénticas en ambos brazos», «sin pendientes al inicio») con la forma de comprobarlos, o `desconocido` |

Un campo obligatorio ausente o con referencias inexistentes se rechaza con `SPEC008-COMPROMISO`. Un campo que exija interpretación verbal para resolverse es un defecto de la especificación, no del compromiso (criterio T0).

**R02. Afirmaciones con alcance.** Cada tipo de afirmación exige un subconjunto de evaluaciones (sección 4.2). Una evaluación no exigida por ninguna afirmación se registra como `fuera_de_alcance`, nunca como `cumple`. El contraste completo de trayectorias **no** es una condición universal: una `prediccion_escalar` se adjudica con E1–E3 aunque la trayectoria esté disponible; las filas recibidas y no comprometidas aparecen como «recibidas fuera de alcance».

| Tipo | Evaluaciones exigidas | Evaluaciones posibles |
| --- | --- | --- |
| `prediccion_escalar` | E1, E2, E3 | E7 |
| `adecuacion` | E1, E2, E4 | E5, E7 |
| `atribucion` | E1, E2, E3 o E4 según sus observables, E6 | E5, E7 |

**R03. Autoría y canal.** La función LLM puede proponer el compromiso con el canal `funcion_llm`; queda pendiente hasta que una persona lo confirme. La adjudicación la registra solo `motor/adjudicacion`. Ninguna regla de adjudicación lee nombres de mecanismos (`MAQ`, `PER`) para decidir estados (ver R16).

### 4.2 Las siete evaluaciones

**R04. Vocabulario común.** Cada evaluación registra `estado`, `momento`, `cobertura`, `base_refs` y `nota`. Estados:

| Estado | Significado |
| --- | --- |
| `cumple` | La propiedad se comprobó en todas las filas exigidas |
| `no_cumple` | Se comprobó y falla; se registra al menos una fila o un testigo que lo muestra |
| `parcial` | Faltan filas exigidas (cobertura incompleta); nunca se resume como `cumple` |
| `abstencion` | La condición que hace informativa la evaluación no se cumplió, o falta declararla |
| `no_evaluado` | Exigida pero no calculada (por ejemplo, corridas ausentes); la nota dice por qué |
| `fuera_de_alcance` | Ninguna afirmación la exige |
| `fuera_de_capacidad` | T1 no puede calcularla con lo declarado (por ejemplo, identificabilidad sin testigos); no equivale a «sin contraejemplos» |

Un error de ejecución, un dato mal formado o un tiempo agotado son salidas operativas separadas (`SPEC008-OPERACION`), no estados científicos.

**R05. E1 · Integridad documental.** Por fuente: el SHA-256 de los bytes coincide con `artefacto.sha256` (SPEC-005 R03) y, si el compromiso registra una huella declarada por un tercero, también con ella. Sin huella externa, `cumple` con nota «solo integridad interna». La comparación con una huella acredita identidad de bytes respecto de una referencia confiada; no acredita que el mundo generó esos datos.

**R06. E2 · Coherencia física.** Por fuente y brazo: las reglas de SPEC-005 R15 (conservación, no negatividad, entregas no mayores que lo disponible, estado inicial declarado, agregados del recibo iguales a los del CSV, entradas idénticas entre brazos cuando el contexto común lo declara). E2 no comprueba capacidad ni ninguna ley de un modelo: una serie puede ser coherente y no reproducible por ningún modelo (L6).

**R07. E3 · Coincidencia con la predicción sellada.** Por predicción citada en una afirmación: dos resultados separados, `en_envolvente` (intervalo cerrado, como SPEC-005 R13) y `en_soporte` (el valor observado pertenece al soporte alcanzado del plan, R14). El estado es `cumple` si está en la envolvente; la nota dice si además está en el soporte. Si la predicción se registró después de la fuente, `momento = retrospectivo` y la nota lo dice: no es un acierto prospectivo.

**R08. E4 · Adecuación a los observables comprometidos.** Por hipótesis y testigo de la familia: existe un vector compartido de valores del plan de diagnóstico (R12) con el que las corridas reproducen, dentro de la tolerancia, **todas** las filas evaluadas de los observables comprometidos, en todas las jornadas y brazos de la máscara. Se registra el **conjunto completo** de vectores compatibles (resuelve L1) y, para los que fallan, al menos una fila con su residuo. Con `libres_por_jornada`, la evaluación lo dice y E6 no puede usarla para atribuir un mecanismo de parámetros constantes. Si alguna fila esperada no se recibió o no se evaluó, el estado es `parcial`, nunca `cumple`.

**R09. Dominio compatible vacío.** Si en una afirmación de `adecuacion` o `atribucion` ninguna realización de la familia es compatible en E4, la adjudicación registra `dominio_compatible_vacio: true`. Entonces:

- la fuente y sus cifras conservan su admisión y no se modifican;
- E3 conserva su resultado (el acierto escalar puede seguir siendo cierto);
- E6 vale `no_cumple` con motivo «familia declarada sin realización compatible»; ninguna rival se favorece por menor error;
- la nota enumera las filas que ninguna realización reproduce y propone revisar familia, sensor, intervención o datos.

Ninguna conclusión se deriva de un dominio vacío por verdad vacía.

**R10. E5 · Identificabilidad frente a testigos declarados.** Si el compromiso declara testigos: un testigo que cumple E4 en las mismas filas y difiere de la hipótesis favorecida en la conclusión de la afirmación da `no_cumple` («no identificado frente a `testigo@v`»); si ningún testigo lo logra, `cumple` con la nota «frente a los testigos declarados». Sin testigos declarados, `fuera_de_capacidad`. T1 no busca testigos por sí mismo.

**R11. E6 · Atribución dentro de la familia.** Solo para afirmaciones de `atribucion`. Requiere, en este orden:

1. una `condicion_informativa` declarada; si falta, `abstencion`;
2. que la condición se cumpla sobre lo observado; si no, `abstencion` (resuelve L4 y C1);
3. según los observables comprometidos: separación en E3 (la predicción de una rival en su envolvente y la de las demás fuera) o en E4 (una rival compatible y las demás no), o ambas si se comprometieron ambas;
4. `dominio_compatible_vacio` falso.

Si se cumple, `cumple` con la nota «favorable a `hip@v` condicionado a la familia declarada, a la condición `<predicado>` y a E5». Si E5 es `no_cumple`, la nota lo antepone. E6 no cambia la disposición de ninguna hipótesis (SPEC-001 R11, C15).

**R12. E7 · Aplicabilidad.** Cada predicado declarado en `aplicabilidad` con forma de comprobación sobre los datos se evalúa (`cumple`/`no_cumple`); los demás quedan `desconocido` dentro de una evaluación `parcial`. El transporte a contextos no observados es `fuera_de_capacidad` en T1. Un perfil de entradas distinto de los del plan se señala aquí (C4).

### 4.3 Cobertura, momento y diagnóstico posterior

**R13. Cobertura por observable.** La adjudicación registra, por afirmación y observable, las cuatro listas de la sección 3 de forma compacta (rangos por brazo y jornada). Una jornada o una fila de la fuente que no se evaluó aparece explícitamente. Si las recibidas no cubren las esperadas, las evaluaciones que dependen de ellas son `parcial` (resuelve el defecto 4 y C2).

**R14. Soporte y envolvente.** Toda envolvente de SPEC-006 0.4 lleva su soporte alcanzado (esquema 0.3.0, `incertidumbre.soporte`). E3 informa ambas pertenencias (R07). Un valor en la envolvente fuera del soporte es «coincidencia con la envolvente sin soporte alcanzado» (resuelve el sobrealcance de L3 y C4).

**R15. Diagnóstico posterior formal.** Las corridas que necesita E4 sobre una fuente ya recibida se registran con un **plan de diagnóstico** de SPEC-006 0.4 (escenarios de tipo `diagnostico`, cuyas entradas proceden de esa fuente) y con el ejecutor de SPEC-003. Sus resultados son `momento = retrospectivo`, no reescriben la solicitud ni las predicciones y no cambian disposiciones. Lo que en el corte A fue la desviación D1 pasa a ser un procedimiento registrado.

### 4.4 Linaje, simetría e historia

**R16. Simetría.** Intercambiar las etiquetas de las hipótesis, el orden de los brazos en la fuente o el orden de los modelos en el compromiso debe producir resultados intercambiados de forma correspondiente, sin otro cambio. Una regla que dependa de un nombre de mecanismo se rechaza en revisión (heredado de SPEC-006 R10).

**R17. Linaje de calibración.** Para cada parámetro de cada modelo evaluado, el motor recorre la procedencia (`fuente_ref` y `derivado_de`, transitivamente, sin ciclos) de su origen. Si alcanza una fuente contrastada en la misma afirmación, la evaluación lleva «dentro de la muestra», con `directo` (un salto) o `indirecto` (más de uno) y la ruta. Esto resuelve el defecto 3 y C3. La granularidad es la fuente: si se calibró con unas jornadas y se contrasta con otras de la misma fuente, T1 marca «dentro de la muestra» de forma conservadora y lo dice; el linaje por filas es de T3.

**R18. Historia y compatibilidad.** La adjudicación es aditiva:

- no modifica ni versiona elementos existentes (evaluaciones de SPEC-005 R13 o SPEC-006 R04, predicciones, decisiones, informes);
- un expediente válido con esquema 0.2.0 sigue siendo válido con 0.3.0 y se abre con la misma revisión y el mismo hash de estado;
- la vista de una revisión anterior a la adjudicación es idéntica a la de antes;
- los informes ya registrados se regeneran byte a byte con la plantilla con que se generaron (SPEC-007 0.2, R08 nueva).

## 5. Diagnósticos

| Código | Cuándo |
| --- | --- |
| `SPEC008-COMPROMISO` | Compromiso incompleto, con referencias inexistentes o con una afirmación sin observables |
| `SPEC008-ALCANCE` | Una evaluación registrada con estado distinto de `fuera_de_alcance` sin afirmación que la exija, o `cumple` con cobertura incompleta |
| `SPEC008-SIMETRIA` | Resultado no correspondiente al permutar etiquetas u orden |
| `SPEC008-CANAL` | Adjudicación registrada por un canal distinto de `motor/adjudicacion` |
| `SPEC008-HISTORIA` | Una operación de adjudicación modifica un elemento existente o altera una vista histórica |
| `SPEC008-OPERACION` | Fallo operativo (ejecución, datos mal formados, tiempo); no es un estado científico |

## 6. Criterios de aceptación (regresiones)

Los resultados esperados los calcula un **oráculo independiente** (recurrencia entera en Python estándar, sin importar `buffalo_lab`) antes de implementar, y otra persona revisa sus salidas. La implementación debe coincidir con el oráculo. Los fixtures sintéticos se marcan como tales y nunca se presentan como observaciones históricas.

| ID | Entrada | Afirmación | Resultado esperado |
| --- | --- | --- | --- |
| G01 | E4 original (bytes de la entrega) sobre copia de desarrollo en r871 | escalar Δentregados_total con `pred-hip-maq@2` y `pred-hip-per@2` | E1 cumple (huella del custodio); E2 cumple; E3 MAQ cumple, PER no_cumple, `momento = prospectivo`; E4–E6 fuera_de_alcance; filas de trayectoria «recibidas fuera de alcance» |
| G02 | E4 original | atribución con observables {Δentregados_total, ambos brazos completos}, condición `referencia.pendientes_final > 0`, testigo EMPATE | E4 MAQ cumple (vectores {c=3, h=1}, {c=3, h=2}), PER no_cumple (57 de 60 minutos del brazo intervenido); E4 `retrospectivo`; E5 no_cumple frente a EMPATE; E6 cumple con E5 antepuesto; dominio no vacío |
| G03 | E4 alterado (minutos 0 y 1 del brazo intervenido: 2/2 y 4/1) | como G01 | E1 no_cumple frente a la huella del custodio (cumple solo interna si no hay huella); E2 cumple; E3 igual que G01 |
| G04 | E4 alterado | como G02 | E4: ninguna realización cumple (MAQ falla en los minutos 0 y 1; PER en 57 de 60); `dominio_compatible_vacio: true`; E3 conserva el acierto de MAQ; E6 no_cumple por familia vacía; fuente y cifras intactas |
| G05 | C1: llegadas 6 en el minuto 0 y 0 después; capacidades 3 y 4; intervención +2 sobre el recurso limitante real | atribución solo con Δentregados_total | E3 MAQ cumple, PER no_cumple; E6 `abstencion` (la referencia termina sin pendientes) |
| G06 | C1 | atribución con ambos brazos completos | E4 MAQ no_cumple en el brazo intervenido, PER con holgura 1 cumple; E6 cumple a favor de PER condicionado. Muestra que el alcance comprometido cambia la conclusión |
| G07 | C2: fuente de dos jornadas, una a capacidad 2 y otra a 3; plan con solo la primera | adecuación con parámetros compartidos | E4 `parcial` (jornada 2 recibida, no evaluada); nunca compatible-discriminante |
| G08 | C2 con ambas jornadas | ídem | E4 no_cumple para la familia de capacidad constante; dominio vacío si no hay otra realización |
| G09 | C3: parámetro que cita un resumen derivado de la fuente contrastada | adecuación | Nota «dentro de la muestra (indirecto)» con la ruta |
| G10 | C4: soporte {50, 51, 76, 77, 84, 89}; observación +60 (perfil de 4 por minuto) | escalar | E3 `en_envolvente` sí, `en_soporte` no; E7 señala un perfil fuera del plan |
| G11 | C5: datos de E4 con testigo (3, 3) | atribución | E5 no_cumple frente al testigo; sin testigo, `fuera_de_capacidad` |
| G12 | C6: llegadas de E4 con estados iniciales 0, 1 y 5 | adecuación con estado inicial declarado 0 | Con inicial 1 o 5, E2 no_cumple en la primera fila (estado inicial distinto del declarado); los totales coinciden (180) y los pendientes finales difieren (83, 84, 88) |
| K01 | Dos jornadas que se ajustan cada una con una capacidad distinta | adecuación `compartidos` | no_cumple: ningún vector compartido |
| K02 | Ídem | adecuación `libres_por_jornada` | cumple etiquetado «parámetros por jornada»; una atribución que lo use da E6 `abstencion` |
| K03 | Observable comprometido que la fuente no trae | adecuación | E4 `no_evaluado`, motivo «no recibido» |
| K04 | Filas fuera de la máscara presentes en la fuente | escalar | Aparecen como «recibidas fuera de alcance»; no cambian ningún estado |
| K05 | G02 con MAQ y PER intercambiados en todo el expediente | ídem | Resultados intercambiados; ningún otro cambio |
| K06 | G02 con los brazos en orden inverso en el CSV | ídem | Resultados idénticos |
| K07 | Compromiso y predicción registrados después de la fuente | escalar | E3 `momento = retrospectivo`; la nota niega acierto prospectivo |
| H01 | Expediente cerrado en r878 | apertura con esquema 0.3.0 | Misma revisión (878) y mismo hash de estado; cero diagnósticos nuevos |
| H02 | Informe `fuente-informe-r877-comentado@1` | regeneración con la plantilla 0.1.1 | SHA-256 e264ea012cd24574af9fd01db046f771029432703840e49996726080f7b8a1d4 |
| H03 | Vista en r871 de una copia adjudicada después | consulta histórica | Idéntica a la vista sin adjudicación |

Además, cada requisito de la sección 4 tiene al menos una mutación del código que la batería debe detectar (como en `docs/REGISTRO_CORTE_A.md`).

## 7. Lo que esta especificación exige a otras

| Especificación | Cambio |
| --- | --- |
| Esquema 0.3.0 | `decision.clase` admite `compromiso`; nuevo tipo `adjudicacion`; `incertidumbre.soporte` opcional cuando `forma = intervalo`. Todo aditivo |
| SPEC-006 0.4 | Escenarios `diagnostico` (R15); cobertura de R04 frente a las jornadas de la fuente; linaje transitivo (R17); soporte en envolventes (R14) |
| SPEC-005 0.3 | R13 se conserva para lectura histórica; un contraste nuevo de E4 se registra como adjudicación de SPEC-008 con una afirmación escalar mínima; L4 queda resuelta por E6 |
| SPEC-007 0.2 | La sección 6 muestra las siete evaluaciones con alcance y cobertura; se corrigen los defectos 1 y 2; plantillas versionadas para regenerar informes antiguos |

El detalle, con versiones actuales y regresiones, está en `docs/propuestas/PROPUESTA_T0_T1.md`, sección 2.

## 8. Preguntas abiertas

1. **Representación de los testigos.** Propuesta: hipótesis auxiliares con `mecanismo_propuesto` fuera del contrato y rol `testigo` en el compromiso, excluidas de la regla de rivales de SPEC-006 R01. Alternativa: modelos sin hipótesis. Decidir en la revisión de esta especificación.
2. **Vocabulario de condiciones informativas.** T1 propone comparaciones sobre agregados de un brazo (`>`, `>=`, `=`, `!=` sobre `entregados_total`, `pendientes_final`, `pendientes_maximo`). Ampliarlo exige una versión nueva.
3. **¿Sustituye `adjudicacion` a `evaluacion_hipotesis` a largo plazo?** En T1 conviven: las evaluaciones existentes se leen; las nuevas conclusiones se registran como adjudicaciones. Decidir tras T3.
4. **Umbral de costo** de la adjudicación con plan de diagnóstico (O1): ver la propuesta, sección 7.
