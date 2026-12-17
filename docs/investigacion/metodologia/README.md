# Serie de metodología operativa

[Metodología general](../README.md) · [Métodos y técnicas](../02_METODOS_Y_TECNICAS.md) · [Diseño del piloto](../06_DISENO_PILOTO.md)

El documento 6 dice qué hace el piloto. Esta serie dice **cómo** lo hace el equipo, fase por fase: qué entra, qué sale, qué controles se aplican, cuándo termina la fase y qué se le devuelve al dueño. Cada documento lleva un ejemplo calculado sobre los datos de SDSC, con el script que lo produce. Nunca se leen las carpetas `verdad/` ni `casos/`.

| Documento | Fase | Estado |
|---|---|---|
| [M1. De la preocupación a la pregunta](M1_DE_LA_PREOCUPACION_A_LA_PREGUNTA.md) | Conversación inicial, pregunta investigable, criterio de decisión | Borrador |
| [M2. Reconstrucción de registros](M2_RECONSTRUCCION_REGISTROS.md) | Diccionario de eventos, integridad, cobertura, captura-recaptura | Borrador con ejemplo calculado; reproduce E01 y E02 |
| [M3. Comportamiento de referencia y fechado de cambios](M3_REFERENCIA_Y_FECHADO.md) | Calendario, clima, puntos de cambio, cohortes | Borrador con ejemplo calculado; reproduce E03 en lo cualitativo y E04 |
| [M4. Hipótesis rivales y huellas](M4_HIPOTESIS_Y_HUELLAS.md) | Huellas registradas antes del contraste, process tracing | Borrador con ejemplo calculado (huellas escritas después de calcular) |
| [M5. Modelado y simulación](M5_MODELADO_Y_SIMULACION.md) | Stocks y flujos, eventos discretos, calibración, compuerta de modelos | Borrador sin ejemplo; falta el modelo del investigador |
| [M6. Decisión y diseño de pruebas](M6_DECISION_Y_PRUEBAS.md) | Indistinguibilidad, decisión robusta, pruebas reversibles | Borrador con cálculo de tamaño |
| [M7. Seguimiento y revisión](M7_SEGUIMIENTO_Y_REVISION.md) | Señales de parada, revisión de conclusiones, cierre | Borrador sin ejemplo |

**Advertencia sobre SDSC.** El repositorio publica `verdad/` y la configuración del caso junto a los datos. Sirve para desarrollar y auditar el método. No sirve para medir descubrimiento independiente: para eso hace falta un caso cuya verdad el equipo no haya visto.

**Scripts.** En `scripts/`: `reconstruccion_registros.py` (M2), `fechado_cambios.py` y `socios_activos.py` (M3), `huellas.py` (M4), `tamano_prueba.py` (M6). Reciben la ruta a `datos/caso-01` de SDSC y se niegan a leer otra carpeta. Requieren `pandas`, `statsmodels` y `scipy`.
