# Cierre científico de T0/T1 (SPEC-008 0.2.4)

| Campo | Valor |
| --- | --- |
| Fecha | 11 de diciembre de 2026 |
| Rama | `propuesta-t0-t1` |
| Fusión de cierre | `4d5c2d2da817856c784837e1a1d6bffa5d69c393`: PR #21, con segundo padre `1af5a2e` |
| Candidato funcional validado | `ce4e68420ce59b498eacecfae475f4ea260cfcf6` |
| Último commit del PR | `1af5a2e5fd20ef2dce31d8376612f6b50cd80a8c`, solo documental: trazabilidad §11.3 |
| Autorización | El investigador, el 11 de diciembre de 2026 a las 20:08 UTC, tras la revisión diferencial final favorable |
| `main` | Intacta en `c95babe`, corte A. Integrar T0/T1 en `main` es una decisión aparte |

## 1. Dictamen de cierre

La revisión diferencial final de T1 la hizo GPT, en sustitución del contraste dirigido pendiente de Astra. Su dictamen es **favorable al cierre de T0/T1**. Verificó:

1. Que el diferencial entre `ce4e684` y `1af5a2e` es exclusivamente documental.
2. Los registros de Actions: 339 pruebas y 98 mutaciones detectadas.
3. Las cuatro variantes originales de G05, con las funciones de pertinencia y E6 del candidato.
4. Seis controles dirigidos de G06 sobre la lógica de adjudicación.

No quedan impedimentos materiales identificados. El contraste final es de componente y no constituye una nueva ejecución completa con PySD.

## 2. Evidencia experimental del candidato

La evidencia es el run [48855529243](https://github.com/yudocyudoc/buffalo-lab/actions/runs/48855529243) de GitHub Actions sobre `ce4e684`, con sus 30 trabajos en verde. La tabla contiene sus resultados.

| Verificación | Resultado |
| --- | --- |
| Batería | 339 de 339 pruebas, sin skips ni fallos. Incluye 30 de aceptación T1 y 55 con PySD (análisis y mundo) |
| Validador del expediente | OK |
| Oráculo r3 | `verificar.py` OK. `replay_r3.py` reproduce los 76 casos, sin diferencias de estado ni de E2 |
| Oráculo r4 | `oraculo_r4.py` y `verificar.py` OK: 24 pruebas y 9 mutaciones detectadas |
| Mutaciones (`tests/mutaciones/pr6.json`) | 98 de 98 detectadas |

El árbol de la fusión `4d5c2d2` es idéntico al de `1af5a2e`, porque la base no había cambiado desde `017b4c6`.

## 3. Lo que entrega T0/T1

Todos los PR de esta tabla están fusionados en `propuesta-t0-t1`.

| PR | Contenido | Fusión |
| --- | --- | --- |
| #11 (PR 1) | Oráculo independiente r3 y SPEC-008 0.2.2 | `f22204b` |
| #12 (PR 2) | Esquema 0.3.0, contratos C16–C18 y HX01–HX03 | `b7c4878` |
| #13 (PR 3) | SPEC-006 0.4: cobertura, linaje y valores alcanzados | `1767b57` |
| #15 (PR 4) | Compromiso estructurado, E1–E3, cobertura y momentos | `35c2452` |
| #17 (PR 5) | Planes de diagnóstico, E4, exclusiones y testigos (incluye el plan #16) | `502c898` |
| #18 | Informe de rendimiento del PR 5 | `9f448d0` |
| #20 (PR 5.1) | Infraestructura de pruebas | `017b4c6` |
| #21 (PR 6 / T1) | E5, atribución con E6 y E7, fila Δ en E4, GitHub Actions, SPEC-008 0.2.3 y 0.2.4, y oráculo r4 | `4d5c2d2` |

## 4. Decisiones científicas ratificadas en T1

Todas están en SPEC-008 0.2.4 y en la trazabilidad (§10, §11 a §11.3).

- **Universo de las premisas (D1).** Lo forman los grupos declarados en `contexto_comun.entradas.perfiles`. Se distinguen el universo de obligaciones y las observaciones autorizadas. Un brazo no declarado deja pendiente su par y no se lee.
- **Igualdad del estado inicial entre brazos (D2).** Tiene dos procedencias, la declarativa y la observacional, esta última por conservación. P1 de los lemas equivale a la igualdad de entradas más la igualdad del estado inicial.
- **G06 (D3).** Es necesaria y suficiente bajo sus premisas exactas, y T1 usa solo la implicación suficiente.
- **Soporte (D4).** Cada premisa registra su soporte.
- **Aceptación dirigida (D5).**
- **Pertinencia entre instancias.** La pertinencia incluye la correspondencia entre la instancia de la condición y la de la conclusión:
  - En G05, la jornada del predicado es la del Δ de E3.
  - En G06, es una de las jornadas cuyas trayectorias compara E4.
  - Una aplicación a otra instancia es una justificación no pertinente (R11.2).
- **G06, proyección y tolerancia.** Se registran, pero no son requisitos de pertinencia. Se distinguen tres cosas:
  - la divergencia de trayectorias completas exactas que demuestra el lema;
  - la correspondencia de instancia;
  - la separación que acredita E4.

## 5. Limitaciones aceptadas

1. La correspondencia de instancia de G06 se contrastó a nivel de componente, no con una adjudicación completa nueva con PySD. Lo mismo vale para el contraste final de GPT.
2. En G06, la proyección parcial y la tolerancia solo se registran. El lema no se extiende a esos casos, y la separación la decide E4.
3. T1 no tiene demostrador. Por eso no detecta una justificación registrada con una traducción incompleta del lema.
4. La única instancia que se representa es la jornada. Los predicados por tramo de minutos quedan para T2.
5. Las limitaciones históricas de las mutaciones de los PR 2–4 y las adaptaciones respecto de r3 y r4 se documentan en la trazabilidad (§11.1 y §11.2) y en los informes de rendimiento.

## 6. Evidencias conservadas

Ninguna de estas evidencias se ha modificado.

- Oráculos: `oraculo/spec008_t0_t1/` (r3) y `oraculo/spec008_t0_t1/r4/`, congelados. No hay r5.
- Expediente histórico: rama `investigacion-caf-411eee5c4607` (`0ae4aa6`, `d931a34`), intacta.
- El linter de Astra no se ha modificado. El incremento 2 sigue congelado en `c15a2dd`.
- Materiales externos de auditoría y contraste: carpeta de proyecto `t0-t1/`. Incluye:
  - `auditoria-astra-cd3041a/`
  - `jornadas-omitidas-a9b71bd/`
  - `brazo-no-declarado-e2d5092/`
  - `evaluacion-prospectiva-c27e8c2/`
  - `astra-diferencial-c27e8c2/`, el paquete de reproducción de G05, congelado
  - `candidato-ce4e684/INFORME.md`

## 7. Fuera del cierre

- T2 no se ha iniciado. Comprende los tramos de minutos, `solo_delta`, la agregación de varias predicciones por rival y modelos parciales y dinámicos.
- No hay optimizaciones ni infraestructura nueva.
- Los PR de plan #14 y #19 siguen abiertos. Son documentos ya superados por las implementaciones fusionadas.
