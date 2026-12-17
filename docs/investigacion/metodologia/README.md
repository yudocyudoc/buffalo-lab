# Serie de metodología operativa

[Metodología general](../README.md) · [Métodos y técnicas](../02_METODOS_Y_TECNICAS.md) · [Diseño del piloto](../06_DISENO_PILOTO.md)

El documento 6 dice qué hace el piloto. Esta serie dice **cómo** lo hace el equipo, fase por fase: qué entra, qué sale, qué controles se aplican, cuándo termina la fase y qué se le devuelve al dueño. Cada documento lleva un ejemplo calculado sobre los datos de SDSC, con el script que lo produce. Nunca se leen las carpetas `verdad/` ni `casos/`.

| Documento | Fase | Estado |
|---|---|---|
| [M1. De la preocupación a la pregunta](M1_DE_LA_PREOCUPACION_A_LA_PREGUNTA.md) | Conversación inicial, pregunta investigable, criterio de decisión | Borrador |
| [M2. Reconstrucción de registros](M2_RECONSTRUCCION_REGISTROS.md) | Diccionario de eventos, integridad, cobertura, captura-recaptura | Revisión 2: semántica de comandas, sensibilidad, controles en el script; reproduce E01 y E02 |
| [M3. Comportamiento de referencia y fechado de cambios](M3_REFERENCIA_Y_FECHADO.md) | Calendario, clima, puntos de cambio, cohortes | Revisión 2: réplicas del procedimiento completo, retardos; reproduce E03 (fecha central y tamaño) y E04 |
| [M4. Hipótesis rivales y huellas](M4_HIPOTESIS_Y_HUELLAS.md) | Huellas registradas antes del contraste, process tracing | Revisión 2: seis estados, diferencias detectables, ficha temporal (huellas escritas después de calcular) |
| [M5. Modelado y simulación](M5_MODELADO_Y_SIMULACION.md) | Stocks y flujos, eventos discretos, calibración, compuerta de modelos | Revisión 2: modelo propio, predicción registrada y contraste con el mundo (no ciego) |
| [M6. Decisión y diseño de pruebas](M6_DECISION_Y_PRUEBAS.md) | Indistinguibilidad, decisión robusta, pruebas reversibles | Revisión 2: regla de procedencia, tamaño con días independientes |
| [M7. Seguimiento y revisión](M7_SEGUIMIENTO_Y_REVISION.md) | Señales de parada, revisión de conclusiones, cierre | Revisión 2: ejemplo de predicción que falla en parte y retractación |

**Advertencia sobre SDSC.** El repositorio publica `verdad/` y la configuración del caso junto a los datos. Sirve para desarrollar y auditar el método. No sirve para medir descubrimiento independiente: para eso hace falta un caso cuya verdad el equipo no haya visto.

**Scripts.** En `scripts/`: `reconstruccion_registros.py` (M2), `fechado_cambios.py`, `retardo_precio.py` y `socios_activos.py` (M3), `huellas.py` (M4), `modelo_colas.py` (M5, investigador) y `experimento_mundo.py` (M5, custodio: lee la configuración y la verdad del mundo), `tamano_prueba.py` (M6). Los del investigador reciben la ruta a `datos/caso-01` de SDSC y se niegan a leer otra carpeta. Requieren `pandas`, `numpy`, `statsmodels` y `scipy`. Las salidas están en [`salidas/`](salidas/).

**Revisión 2 (17 dic 2026).** Atiende la revisión de Astra sobre el PR 26. Los cambios de fondo: réplicas del procedimiento completo en el fechado; ficha temporal de cada causa y retardo del precio; estados de hipótesis con «no evaluable» y diferencias mínimas detectables; modelo propio del equipo con predicción registrada antes del experimento; regla de procedencia en las recomendaciones; tamaño de prueba con días independientes; matriz de observabilidad y tres pilotos en el documento 6.
