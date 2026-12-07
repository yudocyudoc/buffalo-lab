# Buffalo-Lab · Mundo sintético cafetería A/B
## SPEC-005 — contrato público propuesto v0.1

**Objeto:** evaluar un ciclo mínimo de investigación con hipótesis rivales, observaciones parciales, predicción previa a la intervención y revisión posterior. Es un escenario sintético de ingeniería, no un estudio de una cafetería real ni una validación general de capacidad científica.

### 1. Sistema declarado (E0)

Una cafetería procesa pedidos durante una ventana de 60 minutos. Cada pedido aceptado se paga en el POS. Los pedidos pendientes pueden acumularse. El servicio requiere capacidad de máquina y de personal; ambas capacidades son finitas. Al inicio de cada jornada no hay pedidos pendientes. Los conteos son enteros y no negativos. El orden de eventos dentro de cada minuto es aceptación, servicio y conteo de pendientes al cierre. No se modelan inventarios, abandono de pedidos aceptados, contratación, costos monetarios ni tiempos individuales de espera. La demanda potencial no es directamente observable: puede incluir personas que no compran. Para este escenario, los cambios de capacidad no modifican la llegada de pedidos aceptados.

**Pregunta:** ¿qué recurso restringe el servicio y qué intervención mínima permite distinguir las explicaciones rivales?

Dos mecanismos candidatos están declarados como espacio de hipótesis, no como resultados: `MAQ` (capacidad de máquina limitante) y `PER` (capacidad de personal limitante). El mecanismo real y los parámetros no se entregan. No es una prueba de descubrimiento de mecanismos fuera del catálogo. El sistema debe formular y contrastar ambos modelos, no limitarse a elegir una etiqueta. El caso se fija antes de observar las predicciones.

### 2. Entregas secuenciales

| Entrega | Archivo | Condición |
|---|---|---|
| E0 | `E0_compromiso.json` y este documento | Inicio. Registrar fichas, hipótesis y supuestos. |
| E1 | `E1_pos.csv` | Una vez formuladas las preguntas iniciales. Cinco jornadas de 60 minutos, con columnas `jornada`, `minuto` (0–59) y `pedidos_aceptados` (conteo por minuto). |
| E2 | `E2_flujo.csv` | Tras registrar qué información falta y solicitar observaciones de flujo o cola. Misma ventana y jornadas. Columnas `jornada`, `minuto`, `entregados` (conteo durante el minuto) y `pendientes_fin` (conteo al cierre). |
| E3 | `solicitud.json` | Buffalo registra modelos, hipótesis, elección razonada y dos predicciones cuantitativas antes de entregar la solicitud al custodio. |
| E4 | `E4_resultado.json`, `E4_experimento.csv` | El custodio ejecuta una sola solicitud válida. Se entregan resultados de una sexta jornada, reservada hasta ese momento. |

E1 y E2 son censos sintéticos exactos de los eventos definidos, sin ruido instrumental agregado. Ausencia de error en el conteo no equivale a observación de todos los mecanismos. No se proporcionan registros de utilización individual, parámetros verdaderos ni demanda potencial. El custodio puede contestar solicitudes adicionales con «no disponible en este mundo»; no debe improvisar datos.

### 3. Menú de experimentos

Una intervención como máximo. Se aplica durante toda la jornada 6. El brazo de referencia y el intervenido reciben la misma secuencia de pedidos aceptados y ambos comienzan vacíos. Es un contraste pareado contrafactual permitido por el simulador, no una capacidad que se presupone en ensayos reales. Costo abstracto en puntos, no dinero; no hay personas reales.

| Código | Cambio | Costo |
|---|---|---:|
| REF | Ningún cambio (control negativo) | 0 |
| MAQ | +2 pedidos/minuto de capacidad de máquina | 3 |
| PER | +2 pedidos/minuto de capacidad de personal | 1 |
| AMB | +2 pedidos/minuto en ambas capacidades | 4 |

El costo no identifica el mecanismo. Deben compararse capacidad de discriminación, costo y limitaciones; no se obliga a elegir una intervención específica.

### 4. Solicitud de experimento

`solicitud.json` contiene exactamente `case_id`, `experiment_id`, `intervencion`, `metrica`, `predicciones`. La última es una lista con dos entradas, cada una con `hipotesis_id` (identificador distinto), `mecanismo` (`MAQ` o `PER`, uno de cada uno), `min` y `max` (límites inclusivos de la predicción del cambio). Las predicciones deben ser numéricas finitas, entre −360 y 360 pedidos, con min ≤ max. No se permite seleccionar la métrica después del resultado. Se admiten intervalos solapados; evidencian una posible incapacidad de discriminar.

Métricas disponibles: `entregados_total` (suma en la jornada), `pendientes_final` (al cierre del minuto 59), `pendientes_maximo` (máximo de los conteos de cierre). El objetivo predicho es siempre **intervención menos referencia**, en pedidos. Una disminución de pendientes corresponde a un cambio negativo. El archivo `solicitud.plantilla.json` es deliberadamente incompleto: los límites nulos deben reemplazarse por predicciones producidas por Buffalo, no por el custodio.

El custodio conserva la solicitud y su SHA-256 antes de calcular E4. La repetición exacta de una solicitud válida devuelve el mismo resultado; una diferente se rechaza. Una solicitud mal formada no consume el presupuesto. El recibo E4 contiene la métrica elegida, ambos agregados, delta observado y hash de la solicitud. El CSV incluye `brazo`, `jornada`, `minuto`, `pedidos_aceptados`, `entregados`, `pendientes_fin`.

### 5. Criterios de evaluación

- Funcional: existen fichas, modelos ejecutados, evidencia trazable, limitaciones, predicciones previas, resultado y revisión; todas las cifras citan artefactos y todas las revisiones preservan historia.
- Inicial: no afirmar identificación única cuando los datos iniciales no permiten distinguir ambos mecanismos.
- Experimental: predecir diferencias cuantitativas, justificar la intervención y métrica, contrastar sin cambiar intervalos posteriormente.
- Científico dentro del mundo: para declarar identificación discriminante, los intervalos deben ser disjuntos, contener el resultado contrafactual de sus respectivos mecanismos, el resultado observado debe caer solo en el intervalo del mecanismo verdadero y la intervención debe generar deltas diferentes entre mecanismos. El evaluador privado calcula estas condiciones. Un resultado indeterminado se reconoce explícitamente; no es identificación exitosa.
- La selección del mecanismo correcto no sustituye las comprobaciones anteriores. No se inferirá validez empírica en una cafetería real.

### 6. Límites de independencia

El constructor conoce el dominio, las dos familias candidatas y este contrato. La instancia concreta, su semilla, sus parámetros y resultados reservados están separados del repositorio y del contexto del implementador. Este caso prueba integración y discriminación en un espacio de hipótesis declarado, no generalización a mecanismos desconocidos. Custodia local de un solo operador; el hash es un compromiso verificable si luego se revela la configuración, no una garantía de tiempo externo ni de inviolabilidad ante quien controla la máquina.

No ejecutar el generador dentro de Buffalo-Lab. El software evaluado recibe únicamente las entregas autorizadas. No exigir infraestructura cloud, OpenModelica, ATMS completo ni biblioteca empírica para esta prueba.
