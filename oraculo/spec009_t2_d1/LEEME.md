# Referencias externas de T2/D1 (SPEC-009 0.1.1)

Ninguno de estos archivos se modifica ni lo importa el producto. Las pruebas leen sus datos JSON o los ejecutan como proceso aparte.

| Carpeta | Origen | Verificación en el entorno de Claude (11 dic 2026, Python 3.13) |
| --- | --- | --- |
| `r1/` | Oráculo independiente de gpt-web, r1 (`ORACULO_T2_D1_GPT_WEB_R1.zip`), adjuntado por el investigador. Base declarada: SPEC-009 0.1.0 `@2220e55` | `MANIFIESTO.sha256` 5/5 OK. `python verificar.py` reproduce `expectativas.json` byte a byte (SHA-256 `7e59b4e4…0721120`): 35 registros, 84 entradas de tabla, 1008 proyecciones y 6615 configuraciones de adquisición |
| `astra_fase3/` | `verificar/corte.py` y `datos/contrato_corte.json` del paquete original de Astra `buffalo-lab-propuesta-fase-3(1).zip` (SHA-256 del ZIP `9b1e7e5b…77e00`) | `MANIFIESTO.sha256` del ZIP 33/33 OK; las dos huellas coinciden con SPEC-009 §11. `corte.ensayo()` termina sin error y devuelve las mismas salidas que en `r1/contraste_astra.json` |

Límites, según Q3 y sus propios autores:

- `corte.py` fija en `signos()` el objetivo central (u=2 frente a u=0) y s_q=6. Solo contrasta los casos que cubre: familia inicial, efectos iniciales, adquisición con presupuesto 1, cierres 3 y 5, efecto con s=1, contradicción y orden. Sus controles de retiro son de T3 y no son requisitos de D1.
- `r1/oraculo.py` admite lecturas por banderas de fixture. No verifica identidad, autorización, unidades, solicitud ni premisas: esas son obligaciones de integración (su `expectativas.json`, `integration_obligations`). Es independiente del implementador (Claude) en código y en autoría; no lo es respecto de la SPEC, que GPT también redactó.
- `tests/t2/expectativas_d1.json` es una transcripción de la SPEC hecha por el implementador, no una cuarta fuente independiente.
