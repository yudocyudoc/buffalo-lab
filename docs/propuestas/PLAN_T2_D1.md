# Plan de T2/D1 · revisión de SPEC-009 0.1.0 y PRs de implementación

| Campo | Valor |
| --- | --- |
| Fecha | 11 de diciembre de 2026 |
| SPEC revisada | `docs/specs/SPEC-009-proyeccion-y-adquisicion.md` en `2220e55f4c8a3b47b50463612033b83cae1d19e0` |
| Rama de la SPEC | `propuesta-t2` = `propuesta-t0-t1@49035d9` + `2220e55` (un solo commit, solo la SPEC). `main` intacta en `c95babe` |
| Estado | **Ratificado** por el investigador el 11 de diciembre de 2026 (Q1–Q8, con las precisiones de §5). T2-1 autorizado; T2-2 después. Sin fusiones sin su autorización |

## 1. Comprobaciones hechas

1. **Base.** `2220e55` solo está en `propuesta-t2`; su padre es `49035d9` (base congelada declarada en la SPEC). El diff respecto de la base es exactamente el archivo de SPEC-009 (203 líneas).
2. **Aritmética de la SPEC, recalculada de forma independiente** (script ad hoc, no el producto ni el ZIP de Astra). Todo coincide:
   - Tabla §3: z(·;6) y Δ(6) = +2, +1, −1, −2 para A0, A1, B3, B4.
   - §6.1 con s_m = 6: u0 → una celda, W = 2; u1 → {5: A0, A1; 3: B3, B4}, W = 1; u2 → cuatro celdas, W = 1.
   - §6.1 con s_m = 1: u0 y u1 → una celda (cierre 0), W = 2; u2 → {1: A0; 0: A1, B3, B4}, W = 2.
   - T2-11 (u1−u0, s_q = 1) → E = {0}. T2-12 (u2−u0, s_q = 1) → E = {0, +1}.
   - T2-08 (u1, s6, z4) → ninguna ley da 4 en u1, así que F = ∅.
   - T2-23: 84 combinaciones (7 × 3 × 4) con 0 ≤ z ≤ s y d + z = s.
3. **Material de origen.** El ZIP `buffalo-lab-propuesta-fase-3(1).zip` (C, D, `contrato_corte.json`, `corte.py`) no está en el repositorio ni en los archivos del proyecto. Tampoco la memoria científica v1.1 (MEM-01 a MEM-19). La SPEC transcribe lo necesario, pero sin el ZIP no puedo verificar las cuatro huellas SHA-256 de §11 ni usar `corte.py` como contraste externo.

## 2. Hallazgos de la revisión

Ninguno es un error matemático. Son huecos de contrato o choques con reglas y documentos vigentes.

**H1. Estado de la SPEC frente a la regla 5 del índice.** `docs/specs/README.md` dice que solo una especificación *aprobada* autoriza implementación. SPEC-009 se declara «especificación inicial de implementación, pendiente de revisión del resultado» y su cabecera dice «Alcance autorizado: implementar». No figura en el índice. Además, la cabecera nombra como responsable científico a «José (investigador)», y la autorización de fusión es «del investigador»: hay que fijar quién autoriza. → **Q1**.

**H2. Higiene documental heredada.** En la base congelada, la cabecera de SPEC-008 sigue diciendo «Borrador para revisión» y el índice dice «Borrador 0.2.3», aunque el acta de cierre y SPEC-009 la tratan como 0.2.4 cerrada. Propongo corregir solo esas dos líneas (cabecera e índice) en el primer PR de T2, sin tocar el contenido de SPEC-008. → incluido en **Q1**.

**H3. Lo que SPEC-008 y el acta de cierre asignan a T2 y SPEC-009 no recoge.** El acta (§5.4 y §7) y SPEC-008 (tabla de alcance y R11a, R06a) asignan a «T2»: predicados por tramo de minutos, `solo_delta`, agregación de varias predicciones por rival, cotas con observaciones incompletas (R06a), relación múltiple modelo–hipótesis en la vía E4 y derivación automática de condiciones. SPEC-009 excluye expresamente los tres primeros como «pendientes separados», pero no dice nada de R06a ni de la relación múltiple. Además, SPEC-008 dice «el LLM participa como proponente desde T2», y SPEC-009 excluye los proponentes LLM. Hay que dejar escrito adónde van esos pendientes. → **Q4**.

**H4. Persistencia: el esquema del expediente está cerrado.** `tipo` es un enum de 19 valores y cada `contenido` tiene `additionalProperties: false`. Ninguno de los tipos existentes (`experimento`, `prediccion`, `fuente`, `decision`, `resultado`) admite los campos de §4.2 y §7 (u, s_m, solicitud, digest de la región previa, particiones, W). Así que §7.7 exige o un delta aditivo del esquema (y de SPEC-001) o meter la semántica en artefactos opacos. → **Q2**.

**H5. Oráculo independiente sin autor definido.** §8 exige un oráculo exhaustivo que no importe el producto. En T1 lo construyó GPT (r3, r4). Si lo escribo yo, la independencia es solo de código, no de autor. → **Q3**.

**H6. Refutación de premisas de transporte sin fuente.** T2-16 pide reaccionar a «premisa de estabilidad o reposición refutada», pero D1 no define ningún operador ni evidencia que la refute. Lo mismo para el costo de crear la disponibilidad s_m en el menú base (§4.1: «incluido en el costo declarado o desconocido»). → **Q5**.

**H7. Varias lecturas frente a «una incorporación por episodio».** T2-02 (hasta 100 basales) y T2-09 (z3 y z5) evalúan F sobre varias lecturas. T2-09 aclara que es un caso de contraste y no dos adquisiciones; T2-02 no lo aclara. → **Q6**.

**H8. CI.** `.github/workflows/pruebas.yml` se dispara en `propuesta-t0-t1` y `claude/**`, no en `propuesta-t2`. Las ramas `claude/**` sí ejecutan, pero un merge en `propuesta-t2` no. → **Q8**.

**H9. Colisiones de nombres (sin decisión, solo cuidado).** En T1, «D1» es el universo de premisas, R01–R18 son requisitos de SPEC-008, E1–E7 son evaluaciones y «fila Δ» es otra cosa. En código, pruebas y trazabilidad usaré siempre `SPEC-009-R01`, `T2/D1`, `F/E/S` con prefijo de módulo y los IDs `T2-01…T2-24`, para no mezclarlos con T1.

## 3. Plan de PRs

Dos PRs pequeños contra `propuesta-t2` desde ramas `claude/…`. Ninguno es solo de infraestructura. No se tocan `oraculo/spec008_t0_t1` (r3, r4), el linter (`c15a2dd`), el expediente histórico ni `main`.

### PR T2-1 · evaluador exacto, adquisición y comparadores (T2-01 a T2-20, T2-23, T2-24)

Orden de los commits (las expectativas quedan fijadas antes del producto, §8 y §9):

1. **Expectativas y contraste externo.** `tests/t2/expectativas_d1.json` (los casos de §9 transcritos de la SPEC, con su huella), congelado en un commit anterior al producto. Los archivos originales `corte.py` y `contrato_corte.json` del paquete de Astra, sin modificar y con sus SHA-256 de SPEC-009 §11, en `oraculo/t2_astra_fase3/`, ejecutados como proceso aparte solo para los casos que cubren. El oráculo exhaustivo independiente lo construye gpt-web (Q3).
2. **`buffalo_lab/proyeccion.py`**, función pura y sin estado:
   - Contrato: pregunta (s_q), familia con procedencia de cada tabla, física, operador, menú y presupuesto.
   - Cinco capas de admisión (§4.2), cada una con su diagnóstico: integridad, autorización, coherencia física, compatibilidad y transporte.
   - F, E, S con testigos por valor y signo, y exclusiones con testigo por ley. Estado computacional explícito si la enumeración se interrumpe (T2-20).
   - Particiones, W, selección lexicográfica (W, costo) con coóptimos y desempate por orden de menú, razones de parada y de abstención.
3. **Comparadores** (§8): no adquirir, basal siempre, la más costosa factible y la tabla manual, sobre la misma familia, evidencia y menú.
4. **Pruebas** `tests/test_aceptacion_t2.py` y manifiesto `tests/mutaciones/t2.json` con los 12 mutantes de §9, cada uno con su denominador y su estado (detectado, equivalente o no alcanzable).
5. **CI**: disparo en `propuesta-t2` y trabajo `aceptacion-T2` en el workflow existente (Q8).

### PR T2-2 · registro, idempotencia y reapertura (T2-21, T2-22) e informe

1. Delta aditivo del esquema y de SPEC-001 según Q2, con prueba de lectura de expedientes anteriores (0.2.0, 0.3.x) y vistas de T1 intactas.
2. Recorrido §7 completo: contrato → proyección inicial → solicitud registrada antes de la lectura (región previa y su digest, predicciones por celda) → lectura (recibo, integridad, conflicto o idempotencia sin doble costo) → restricción → resultado con linaje.
3. CLI local que reabre el expediente y reconstruye el resultado sin datos externos.
4. Informe reproducible por SHA (comandos, entorno, resultados por caso, costo, diferencias con la SPEC y decisión de cierre), con copia en los archivos del proyecto.

Si en el PR T2-1 la tabla manual iguala garantías y costos y el PR T2-2 solo añade persistencia, se dice así y no se añade complejidad (§9, puerta de aceptación).

## 4. Decisiones para el investigador

| ID | Pregunta | Recomendación |
| --- | --- | --- |
| Q1 | ¿SPEC-009 0.1.0 queda aprobada para implementar (regla 5 del índice)? ¿Quién es «el investigador» que autoriza fusiones (la cabecera dice José)? | Aprobarla tal cual, añadirla al índice y corregir en el PR T2-1 solo la cabecera de SPEC-008 y su línea del índice (0.2.4, cerrada). Que las fusiones las autorice Enrique |
| Q2 | Persistencia (§7.7) | Delta aditivo del esquema 0.3.1 → 0.4.0 y de SPEC-001, con cuatro tipos nuevos: `contrato_proyeccion` (compromiso), y `solicitud_lectura`, `lectura` y `proyeccion` (solo registro). Alternativa más barata pero opaca: reutilizar `fuente` y `decision` con artefactos JSON sellados |
| Q3 | Autor del oráculo exhaustivo (§8) | Lo escribo yo en `tests/t2/` sin importar el producto, declarando que la independencia es de código y no de autor. Si subes el ZIP de Astra, verifico sus huellas y uso `corte.py` como segundo contraste. GPT revisa el PR |
| Q4 | Destino de lo que SPEC-008 asigna a T2 y SPEC-009 no recoge (tramos, `solo_delta`, agregación, R06a, relación múltiple, derivación de condiciones) y la contradicción del LLM como proponente | Una nota en SPEC-009 0.1.1 que los declare pendientes de T1 fuera de T2/D1, sin destino asignado, y que el LLM no participa en D1. SPEC-008 no se toca |
| Q5 | Fuente de una premisa de transporte refutada (T2-16) y costo de la disponibilidad s_m | En D1, las premisas son entradas declaradas con procedencia (`asumida`, `verificada`, `refutada`) y referencia a su fuente; ningún operador las infiere. En el menú base, el costo declarado incluye la disponibilidad s_m = 6 (asumido y registrado como premisa) |
| Q6 | T2-02 y la regla de una incorporación por episodio | T2-02 y T2-09 son contrastes del evaluador sobre un conjunto D dado. El límite de una adquisición por episodio aplica solo a la política. Las 100 basales llevan raíces distintas; repetir la misma identidad es T2-21 |
| Q7 | ¿Uno o dos PRs? | Dos (T2-1 y T2-2), en este orden, sin fusionar ninguno sin tu autorización |
| Q8 | CI y regresión de T1 | Añadir `propuesta-t2` a los disparos y un trabajo `aceptacion-T2` dentro del PR T2-1. En Actions corren la batería existente y la verificación de r3 y r4. Las mutaciones de T1 (`pr6.json`) no se repiten, porque T2 no toca código de T1 |

## 5. Decisiones ratificadas (11 de diciembre de 2026)

El investigador ratificó Q1–Q8 con estas precisiones, incorporadas a SPEC-009 0.1.1:

- **Q1.** SPEC-009 0.1.1 aprobada para implementar T2/D1. Autoridad: «el investigador». SPEC-008 solo cambia su estado documental. Fusiones con su autorización.
- **Q2.** Esquema 0.3.1 → 0.4.0 y delta de SPEC-001 con `contrato_proyeccion`, `solicitud_lectura`, `lectura` y `proyeccion`. Nada de artefactos opacos ni registro paralelo.
- **Q3.** El oráculo independiente lo construye gpt-web, con expectativas congeladas antes. Precisión de la revisión diferencial de T2-1: independiente del implementador en código y en autoría, no respecto de la SPEC, que GPT también redactó. `corte.py` (verificado 33/33 huellas y `ensayo()` en el entorno de Claude) es contraste externo de los casos que cubre; fija en `signos()` el objetivo central y s_q=6, y no se modifica.
- **Q4.** Tramos, `solo_delta`, agregación múltiple, R06a, relación múltiple modelo–hipótesis y derivación automática de condiciones: capacidades diferidas del programa científico, fuera de T2/D1, sin corte asignado y sin llamarlas defectos de T1. Proponentes LLM fuera de D1.
- **Q5.** Premisas de transporte como entradas con procedencia; declaración (`asumida`, `a_verificar`) separada del estado observacional (`verificada`, `refutada`, `desconocida`); D1 no los infiere. El costo del menú base incluye la disponibilidad material como supuesto explícito.
- **Q6.** T2-02 y T2-09 son contrastes sobre conjuntos de evidencia; una adquisición por episodio es una regla de la política. Raíces independientes e idempotencia, propiedades distintas.
- **Q7.** Dos PRs, T2-1 y luego T2-2; T2-1 primero a revisión diferencial de GPT.
- **Q8.** Workflow ampliado; sin repetir las mutaciones de T1 por rutina; en T2-2, regresiones de los componentes compartidos que toque el esquema; r3 y r4 congelados.
- **H9** aceptado.
