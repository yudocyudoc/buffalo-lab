# Cierre técnico de T2-1 (SPEC-009 0.1.1, T2/D1)

| Campo | Valor |
| --- | --- |
| Fecha | 11 de diciembre de 2026 |
| Alcance | Evaluador exacto, admisión de lecturas, diseño de una adquisición, comparadores y controles. Cubre T2-01 a T2-20, T2-23 y T2-24 |
| Rama de integración | `propuesta-t2` |
| PR | #23, fusionado con autorización del investigador (11 de diciembre de 2026, 22:43 UTC) |
| Head del PR | `09e1558f23640795ef1d0b66c5659106aeeb6dfd` |
| Commit de fusión | `e1508e2fe2d7d351fdc897e9f7d45d1c4e6ee6f1` |
| `main` | Sin cambios (`c95babe`) |

## Verificación en Actions (run 48888431242 sobre `09e1558`)

- 32/32 trabajos en verde.
- 367/367 pruebas ejecutadas, sin skips ni fallos: 339 de T0/T1 y 28 de T2, con 100 subcasos.
- 26/26 mutaciones de `tests/mutaciones/t2.json` detectadas.
- Referencias externas intactas:
  - `oraculo/spec009_t2_d1/r1`: oráculo de GPT-web. Su manifiesto pasa y `verificar.py` reproduce las expectativas byte a byte.
  - `oraculo/spec009_t2_d1/astra_fase3`: `corte.py` y `contrato_corte.json` de Astra. `ensayo()` pasa.
- r3 y r4 de T1 en verde y sin modificar.

## Revisión

Hubo tres revisiones diferenciales de GPT-Web, publicadas por el investigador en el PR #23:

1. **Sobre `c5ce817`.** El núcleo matemático fue favorable. Señaló cuatro fronteras de contrato (H1 a H4), que se corrigieron en `6038241`.
2. **Sobre `6038241`.** Quedaba un remanente: la región no estaba ligada a su física ni a sus premisas. Se corrigió en `09e1558`.
3. **Sobre `09e1558`.** Dictamen favorable al cierre técnico de T2-1 y a la fusión, solo en `propuesta-t2`. El investigador lo ratificó.

## Lo que el cierre no afirma

Lo siguiente lo dice el dictamen final y se conserva aquí:

- La aceptación de este componente no demuestra transferencia a otro sistema.
- Tampoco demuestra identificación causal general.
- Tampoco demuestra un beneficio incremental sobre la tabla manual.
- El cálculo bajo la física declarada es contrafactual: solo es una conclusión autorizada si ninguna premisa física la bloquea (`alcance.conclusion_autorizada`).
- El oráculo r1 es independiente del implementador en código y en autoría. No es independiente de la SPEC, porque GPT también la redactó.
- Las capacidades diferidas siguen sin corte asignado y no son defectos de T1: tramos, `solo_delta`, agregación múltiple, R06a, relación múltiple y derivación automática de condiciones.

## Siguiente

T2-2, que ya está autorizado:

- Persistencia con el delta aditivo del esquema 0.4.0 y de SPEC-001, con los cuatro tipos ratificados (Q2).
- Idempotencia y reapertura (T2-21, T2-22).
- Regresiones de los componentes compartidos que toque el delta.
- Informe.

No se genera otro oráculo, no se modifican los existentes, no se inicia T3 y no se fusiona nada en `main`.
