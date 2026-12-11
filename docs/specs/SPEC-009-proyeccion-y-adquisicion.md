# SPEC-009 · Proyección de una región parcial y adquisición de evidencia (T2 / D1)

| Campo | Valor |
| --- | --- |
| Estado | Aprobada 0.1.1 para implementar T2/D1 (el investigador, 11 de diciembre de 2026, ratificación de Q1–Q8 del [plan](../propuestas/PLAN_T2_D1.md)). La aprobación no ratifica resultados futuros |
| Versión | 0.1.1 · 11 de diciembre de 2026 |
| Responsable científico | El investigador (autoridad única para aprobar, ratificar y fusionar) |
| Implementador | Claude Code |
| Revisión | GPT (revisión diferencial; oráculo independiente de gpt-web); Astra solo ante incertidumbre científica material |
| Base congelada | `propuesta-t0-t1@49035d94fc2bf4bbc739b3f418ead94087eb98be` |
| Dependencias | SPEC-008 0.2.4 (cerrada), registro SPEC-001 y contratos vigentes de identidad, integridad y alcance |
| Rama de trabajo | `propuesta-t2` (derivada de la base congelada, no de main) |
| Origen | Propuesta Astra fase 3, 8 dic 2026: C/T2, D/D1, contrato_corte.json y corte.py; memoria científica v1.1 y continuidad T2 del 11 dic |
| Alcance autorizado | Implementar y evaluar T2/D1 offline. No T3/D2, no fusión en main, no gasto en proveedores ni infraestructura nueva. |

**Cambios 0.1.0 → 0.1.1 (11 de diciembre de 2026, decisiones Q1–Q8 del investigador sobre el [plan de T2/D1](../propuestas/PLAN_T2_D1.md)).** Son precisiones de contrato; no cambian la tabla de §3, las reglas R01–R06 ni las expectativas de §9.

1. *Aprobación (Q1).* Esta versión autoriza implementar T2/D1. La autoridad es «el investigador», sin otra designación nominal. Las fusiones requieren su autorización. SPEC-008 solo cambia su estado documental (0.2.4 cerrada), no su contenido.
2. *Persistencia (Q2).* Delta aditivo del esquema del expediente 0.3.1 → 0.4.0 y de SPEC-001 con cuatro tipos: `contrato_proyeccion` (compromiso: pregunta, familia, física, operador, menú y regla), `solicitud_lectura`, `lectura` y `proyeccion` (solo registro). La semántica científica no se encapsula en artefactos opacos ni en un registro paralelo. Se implementa en el segundo PR (T2-2).
3. *Oráculo (Q3).* El oráculo exhaustivo independiente de §8 lo construye gpt-web, separado del producto, con las expectativas de §9 congeladas antes. Es independiente del implementador (Claude) en código y en autoría; no lo es respecto de la SPEC, que GPT también redactó (precisión de la revisión diferencial de T2-1). `verificar/corte.py` del paquete original de Astra (huellas de §11) es un contraste externo **solo de los casos que cubre**: su `signos()` fija el objetivo central (u=2 frente a u=0) y s_q=6, así que no es oráculo general de las extensiones de esta SPEC. No se modifica para obtener concordancia.
4. *Capacidades diferidas (Q4).* Los predicados por tramo de minutos, `solo_delta`, la agregación de varias predicciones por rival, las cotas con observaciones incompletas (SPEC-008 R06a), la relación múltiple modelo–hipótesis en la vía E4 y la derivación automática de condiciones son **capacidades diferidas del programa científico**, fuera de T2/D1. No son defectos pendientes de T1 y no tienen todavía corte asignado. Los proponentes LLM quedan fuera de D1.
5. *Premisas de transporte (Q5).* Son entradas con procedencia. Se registran por separado la declaración (`asumida`, `a_verificar`) y el estado observacional (`verificada`, `refutada`, `desconocida`). D1 no infiere esos estados; una declaración no equivale a verificación. Una premisa `a_verificar` con estado `desconocida` impide la inferencia que la exige; una `asumida` y `desconocida` permite una conclusión condicionada; una `refutada` la bloquea aunque se hubiera asumido. El costo del menú base incluye la disponibilidad material s_m como supuesto explícito del caso.
6. *Conjuntos de evidencia (Q6).* T2-02 y T2-09 son contrastes del componente matemático sobre conjuntos de evidencia dados. La limitación de una adquisición por episodio corresponde a la política (§6, R06), no al número de observaciones que puede evaluar el componente. Raíces independientes e idempotencia son propiedades distintas: lecturas con raíces distintas son observaciones distintas aunque coincidan; la misma identidad con el mismo cuerpo es el mismo recibo.
7. *Entregas (Q7).* Dos PRs contra `propuesta-t2`, en este orden: T2-1 (evaluador exacto, admisión, adquisición, comparadores y controles; T2-01 a T2-20, T2-23 y T2-24) y T2-2 (registro, idempotencia y reapertura, T2-21 y T2-22, e informe). T2-1 se presenta primero para revisión diferencial de GPT.
8. *Ejecución (Q8).* El workflow existente se amplía a `propuesta-t2` y a la aceptación de T2. Las mutaciones de T1 no se repiten por rutina; en T2-2 se ejecutan las regresiones de los componentes compartidos que toque el delta del esquema. r3 y r4 siguen congelados.
9. *Espacios de nombres (H9).* Los requisitos de esta SPEC se citan como `SPEC-009-R01`…`R06`, los casos como `T2-01`…`T2-24` y el corte como `T2/D1`, para no confundirlos con los requisitos de SPEC-008, las evaluaciones E1–E7 ni las decisiones D1–D6 de T1.

## 1. Pregunta y propósito

**En un banco de material, ¿cambiar el nivel de operación de 0 a 2 deja más o menos piezas al final de un turno con seis piezas disponibles al inicio? ¿Qué nueva observación, dentro de un presupuesto, permite contestar esa pregunta sin identificar el mecanismo interno?**

P2: una región parcial con una ley de comportamiento compartida entre condiciones basta para proyectar consecuencias, reconocer alternativas con respuestas opuestas y adquirir evidencia útil para la pregunta. El producto debe representar el desconocimiento, no rellenarlo. Identificar una consecuencia no equivale a identificar el mecanismo. La familia es declarada, no inferida exhaustivamente del mundo real.

Se trata de un caso de desarrollo hipotético, no de evidencia de una organización, ni de una réplica de la cafetería, ni de prueba de transferencia. D1 termina al incorporar observaciones y proyectar una consecuencia condicionada o una abstención. D2 (historial de retractación, soportes alternativos y selección adaptativa) queda para T3.

**Hipótesis de ingeniería:** una tabla exhaustiva de cuatro leyes y un evaluador exacto son suficientes en este fragmento. No construir otro motor si una función local y el registro existente satisfacen el contrato. No atribuir ganancia científica al software solo por reproducir la tabla.

## 2. Base y antecedentes que condicionan el diseño

El [acta de cierre](../propuestas/CIERRE_T0_T1.md) y [SPEC-008](SPEC-008-adjudicacion-con-alcance.md) delimitan T1. No reabrir sus adjudicaciones, modificar sus oráculos r3/r4, expediente histórico, linter ni semánticas ratificadas. Ejecutar la regresión existente pertinente, sin repetir experimentos históricos ni cambiar expectativas para acomodar T2.

| Antecedente recuperado | Decisión de reutilización en D1 |
| --- | --- |
| MC-01, CAF-11 | Conservar separación entre testigo, cobertura y exclusión certificada. Cuatro realizaciones enumeradas de manera exhaustiva; no hay rejilla de un continuo, ni motivo para importar branch-and-bound. |
| CAF-13/14/15B, F4 | Comparar imágenes de observación y preservar testigos de confusión; no confundir disjunción con fallo de búsqueda. La nueva física no es FIFO. |
| CAF-16 | No trasladar una garantía determinista al ruido físico. Ruido, tolerancias positivas y probabilidades fuera de alcance. |
| X1b, CAF-10 | Adoptar minimax sobre respuestas a la pregunta y costo de desempate; comparar con reglas simples. No invocar LLM para elegir la sonda. |
| M34 | Familia fijada y conocida; separar recuperación/asignación de roles del filtro matemático. No recuperación semántica, ranking ni entrenamiento. |
| SPEC-001, 008 y memoria MEM-01 a MEM-19 | Reutilizar identidad, registro, roles y evidencia autorizada. Separar consistencia física, compatibilidad, cobertura, conclusión y pertinencia de instancia. |

Esta matriz recoge métodos y límites documentados, no una nueva reproducción de los seis repositorios. No importar sus módulos ni volver a ejecutar sus lotes. Si el implementador propone reutilizar código externo, debe identificar fuente y SHA, necesidad y equivalencia de contrato antes de incorporarlo; no está autorizado por conveniencia.

## 3. Dominio físico y objeto parcial

- Sistema: banco-de-material@1; familia: salida@1; régimen: equipo-y-canal-estables@1. Caso sintético/de desarrollo.
- Horizonte: un turno de duración exactamente 1 turno. Cantidades enteras no negativas. Stock en piezas; capacidad f(u) en piezas/turno; u adimensional, uno de 0, 1, 2. Sin entradas, producción, pérdidas adicionales ni arrastre durante el turno. Orden: disponibilidad inicial → salida → censo de cierre.
- Ley física: d = min(s, f(u) × 1 turno); z = s − d. Para cualquier capacidad no negativa y stock inicial no negativo, 0 ≤ z ≤ s y 0 ≤ d ≤ s. Esta conclusión de balance depende de la física declarada, no de que una de las cuatro tablas sobreviva.
- Hueco: f, la respuesta externa del equipo. Una realización liga una tabla íntegra y fija a todos los brazos y ensayos del mismo régimen. No elegir f por brazo, por observación ni por coordenada. No completar valores internos ni afirmar que las plantillas son mecanismos identificados.

| ID | Plantilla | f(0) | f(1) | f(2) | z(0;6) | z(1;6) | z(2;6) | Δ(6) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| A0 | menor | 2 | 1 | 0 | 4 | 5 | 6 | +2 |
| A1 | menor | 2 | 1 | 1 | 4 | 5 | 5 | +1 |
| B3 | mayor | 2 | 3 | 3 | 4 | 3 | 3 | −1 |
| B4 | mayor | 2 | 3 | 4 | 4 | 3 | 2 | −2 |

Las dos plantillas contienen exactamente estas cuatro realizaciones. Monotonicidad por sí sola permitiría otras; no extender el dominio por inferencia. Una quinta tabla con f(2)=2 sería una hipótesis nueva, no parte del compromiso. Mantener la relación plantilla-realización, el identificador estable y la procedencia de cada tabla. Una permutación o renombrado biyectivo preserva todos los resultados científicos (se transportan sus identificadores); no elegir por orden o nombre.

## 4. Contrato de pregunta, observación y transporte

### 4.1 Pregunta y escenarios

Pregunta versionada efecto_stock@1, referencia u=0, intervención u=2, objetivo signo(Δ), donde Δ_l(s_q)=z_l(2;s_q)−z_l(0;s_q), con s_q=6 en el caso central. Ambos brazos parten del mismo s_q y se calculan con la misma ley l. La dirección de Δ, unidad, operador, régimen, duración, comparandos, autoridad, dominio y objetivo se comprometen antes del contraste. No comparar stock final de un ensayo con disponibilidad distinta como si fuera el par.

**Precisión introducida por esta SPEC:** s_q (stock de la pregunta) y s_m (stock de una sonda) son campos distintos, aunque ambos sean 6 en el caso central. Una lectura filtra con su propio s_m; la consecuencia siempre se recalcula en s_q. El costo de crear la disponibilidad se incluye en el costo declarado o se marca desconocido; no se supone gratuito. No se cambia la pregunta cuando cambia el stock de medición.

### 4.2 Operador y evidencia

Único operador admitido: censo exacto de stock final z, posterior a salida, en la frontera y unidad comprometidas; tolerancia 0. Cada lectura tiene ID/versión, raíz de origen, solicitud o compromiso que la autoriza, nivel, disponibilidad, cierre, régimen, instante, unidad, uso por fila, momento de registro/liberación, clase sintética y huella del contenido canónico/bytes. La solicitud identifica el ensayo exacto (incluido s_m), no solo un nivel. Declarar datos ausentes; no imputar cero. Los metadatos y unidades no autorizan otro operador.

Separar al menos:
1. Integridad e identidad (incluida correspondencia con la solicitud).
2. Autorización y pertinencia (operador, nivel, disponibilidad, régimen, ámbito, rol).
3. Coherencia física (entero 0 ≤ z ≤ s_m).
4. Compatibilidad con las cuatro leyes.
5. Transportabilidad hacia la pregunta.

Una lectura íntegra pero no autorizada no restringe la familia. Un registro físicamente inválido se conserva como bytes/diagnóstico y no se usa para certificar exclusión. Un cierre físicamente válido que contradice a todas las leyes sí permite certificar familia incompatible cuando la evidencia es admisible y el dominio fue cubierto. Un fallo de integridad impide usar la lectura. Dato ausente, inadmisible, fuera de dominio, incompatible e incertidumbre computacional deben distinguirse. No reducir el universo comprometido porque falten lecturas.

### 4.3 Transporte

El caso original supone ensayo repetible, stock de prueba conocido, mismo equipo y ley estable, mismo operador y frontera, sin daño ni arrastre, con factibilidad y costo definidos. Registrar estas premisas como asumidas o verificadas según su procedencia, no simular verificación empírica. Si el ensayo altera el equipo, consume el único stock necesario sin reposición o pertenece a un régimen no comparable, no transportar automáticamente su lectura ni prometer su ejecución. La falta de transporte da conclusión condicionada al régimen original, no una certeza sobre otro sistema. Una refutación pertinente bloquea la inferencia que depende de ella.

## 5. Semántica exacta de proyección y restricción

Sea L el conjunto de cuatro leyes originales, D el conjunto de lecturas admisibles para el régimen y uso comprometidos. Definir:

- F(D) = {l ∈ L : para toda lectura r ∈ D, z_l(r.u;r.s_m)=r.z}.
- E(D) = {Δ_l(s_q) : l ∈ F(D)} (conjunto exacto de valores alcanzados).
- S(D) = {signo(v) : v ∈ E(D)}, con signo en {−1,0,+1}.

**R01.** Preservar L inmutable, F antes/después y el conjunto de exclusiones con testigo por ley (lectura autorizada, valor previsto, valor observado, residuo exacto). No exigir que todas las leyes sean refutadas por la misma lectura. Cobertura de realizaciones distinta de cobertura de observaciones. La ausencia de una lectura no descarta ninguna ley por sí sola. Una lectura autorizada presente puede excluir aunque otra falte. Informar si la evidencia comprometida está incompleta y limitar las conclusiones a lo utilizado.

**R02.** Enumerar exactamente las realizaciones declaradas; devolver testigos de cada valor alcanzado y signo. No sustituir conjunto exacto por envolvente; si se presenta intervalo, etiquetarlo por separado y conservar huecos. No declarar vacío si quedó una realización sin verificar y sin certificado. Un límite operativo produce resultado incompleto, no exclusión ni identificación. Una búsqueda completa con F vacío produce incompatibilidad de la familia, sin signo, sin ganador y sin diagnóstico causal automático.

**R03.** F no vacío y |S|=1: signo robusto condicionado a la familia y premisas, incluso si hay varias leyes. S={0}: efecto nulo dentro del alcance, no falta de evidencia ni identificación del mecanismo. |S|>1: signo abierto; conservar todos los signos y testigos. Distinguir magnitud identificada (|E|=1) de signo identificado. No hacer afirmación universal por vacuidad de F. Si un conjunto completo se obtiene con evidencia parcial, su garantía sigue referida a esa evidencia y no a observaciones faltantes.

**R04.** La cota física de §3 sigue disponible aun cuando F quede vacío, siempre condicionada a la física y no cuando una premisa física pertinente sea refutada. No emitir «el equipo tiene tal mecanismo». No usar la envolvente ni el signo para elegir automáticamente una plantilla o inventar una rival. Una discrepancia de familia abre una necesidad de revisión: respuesta constante, intervención no realizada o error instrumental pueden ser hipótesis humanas posteriores, no causas comprobadas ni ampliación automática de L.

## 6. Política de adquisición (P2)

Menú base declarado: nivel 0 (costo 0), nivel 1 (costo 1), nivel 2 (costo 3), s_m=6 para cada ensayo, régimen estable; presupuesto 1 unidad de costo abstracta (no dinero). La ejecución de adquisición es simulada mediante lecturas de desarrollo, no hay sensores reales ni llamadas a proveedores.

Para acción factible a=(u,s_m,costo,operador,régimen), calcular para cada salida alcanzable y:

- Celda F_a(y) = {l ∈ F : z_l(u;s_m)=y}.
- Conjunto de efectos de esa celda en la pregunta fija y sus signos S_a(y).
- Peor ambigüedad W(a)=max_y |S_a(y)|, solo sobre celdas no vacías.
- Costo y partición esperada (y → IDs, efectos y signos); registrar la celda realizada al recibir una lectura compatible.

**R05.** Evaluar todas las acciones del menú declarado. Registrar factibilidad, costo, presupuesto restante, premisas de transporte, y razones por las que se excluye una acción. Desconocido no es costo cero ni acción factible. No se recomienda una acción si no hay beneficio estricto W(a)<|S|. Entre acciones factibles dentro del presupuesto con beneficio, minimizar lexicográficamente (W,costo). Si quedan empates, conservarlas como coóptimas y elegir una por criterio de presentación determinista previamente declarado (orden de menú, independiente del orden/nombre de realizaciones); no interpretar desempate como evidencia. No usar probabilidades, priors uniformes, entropía de un prior inventado ni promedio de tamaños de celdas.

**R06.** Si F vacío: no adquirir para confirmar una rival eliminada; abrir revisión humana. Si |S|=1: detener por pregunta resuelta (no hace falta distinguir leyes). Si faltan transporte, menú o costos, distinguir no evaluable de no informativo. Si no hay acción factible informativa dentro de presupuesto: entregar conjunto condicional y razón (presupuesto, falta de excitación, no factibilidad, no transporte). No reiterar indefinidamente sondas gratuitas. Primer corte: una decisión de adquisición y una incorporación por episodio; no diseñar política secuencial multietapa. Nuevas consultas pueden usar la región ya restringida con presupuesto consumido explícito.

### 6.1 Resultados de referencia

Con F=L, s_q=s_m=6:
| Acción | Partición por cierre | W | Costo |
| --- | --- | ---: | ---: |
| u=0 | 4:{A0,A1,B3,B4} | 2 | 0 |
| u=1 | 3:{B3,B4}; 5:{A0,A1} | 1 | 1 |
| u=2 | 2:{B4}; 3:{B3}; 5:{A1}; 6:{A0} | 1 | 3 |

Con presupuesto 1, u=2 no es factible; con presupuesto 3 ambas sondas discriminan el signo pero u=1 sigue siendo óptima por costo. u=2 identifica la tabla en este ejemplo y por ello puede servir a otra pregunta (no evaluada aquí). Con s_m=1 para todas las sondas y s_q=6, u=0 y u=1 dan 0 para las cuatro leyes; u=2 separa A0 (cierre 1) de A1/B3/B4 (cierre 0). Esta última celda conserva ambos signos, W=2: tampoco garantiza resolver el signo en el peor caso. No confundir la pregunta fija con una de stock bajo. Si s_q=1, el objetivo u=2−u=0 tiene efectos {0,+1}, no {0}; el control original de empate u=1−u=0 con s_q=1 tiene {0}.

## 7. Recorrido implementable (D1)

La solución mínima es contrato/fixture, registro de eventos o extensión versionada compatible de la infraestructura local existente, evaluador puro exacto, función de selección y vista/exportación reproducible. Interfaz local o CLI de pruebas basta. No interfaz web, servicio, otro ledger, simulador o schema universal.

1. Registrar pregunta, dominio, plantillas, régimen, origen, física, operador, regla y menú, con versiones y huellas. Recuperar contenido sin depender de un LLM.
2. Proyectar sin evidencia discriminante; registrar cuatro realizaciones y dos signos opuestos con testigos.
3. Evaluar una basal autorizada o compromiso sin lectura; conservar cobertura y resultado condicionado.
4. Diseñar la adquisición con §6. Registrar antes de abrir la lectura: pregunta, región previa y su digest, solicitud versionada, predicciones por ley/celda, acción, costo, condiciones y regla de contraste. No atribuir ceguera real a estos fixtures conocidos.
5. Incorporar lectura de desarrollo ligada a solicitud, separar recibo/integridad/coherencia del filtro. Misma identidad con contenido distinto → conflicto; misma clave y cuerpo → mismo recibo, sin doble costo ni nuevo evento científico.
6. Restringir, proyectar y reportar antes/después, dato original, partición esperada/realizada, exclusiones, costo comprometido/consumido, consecuencia, condiciones y razón de parada. Una lectura fuera de la partición esperada pero físicamente admisible no se descarta; es incompatibilidad del conjunto (si todas excluidas).
7. Persistir las entradas, solicitudes, observaciones y resultados con linaje y revisión en el registro local o extensión mínima versionada que conserve sus invariantes. Reabrir y reconstruir el resultado D1 sin datos externos ni depender de la memoria del chat. No sobrescribir familia original, pregunta o evaluación previa. No implementar aún retract/restore, consulta histórica general nueva, soportes mínimos ni ATMS.

Campos mínimos de salida: versión, pregunta/autoridad, familia y hash de candidatos con su selección declarada, régimen, unidad/operador/horizonte, cuantificador y comparandos, s_q y s_m por sonda, IDs de evidencia y roles, cobertura esperada/recibida/usada por observación y ley, F antes/después, E y S, testigos y certificados de exclusión, estado científico y de ejecución, garantías y premisas, menú/particiones/W, presupuesto/costo, decisión/abstención, linaje y momento. Nombres de campos y organización interna son decisión del coder si preservan semántica y compatibilidad. No introducir nuevas etiquetas E1–E7 que colisionen con T1. Si una extensión del registro resulta necesaria, documentar el delta aditivo y probar lectura de expedientes anteriores; no migración masiva ni cambio de SPEC-008.

## 8. Comparadores, protocolo y métricas

Fijar casos, dominio, menú, disponibilidad, costos, regla y expectativas antes del contraste del producto. Los comparadores reciben la misma familia, misma evidencia inicial y mismas opciones factibles. La ley que genera una lectura de desarrollo solo la conoce el evaluador que entrega la observación; la política no puede verla. Todas las ramas posibles de la partición se contrastan; no solo el cierre 3.

- Tabla manual de las cuatro leyes: referencia mínima para filtros y efectos; resolver también la elección por inspección.
- No adquirir: conservar F y S, costo 0.
- Medir siempre basal: acción u=0 cuando factible; una lectura como máximo por episodio.
- Medir siempre la opción más costosa: elegir la acción factible de mayor costo; para presupuesto 1 es u=1, para presupuesto 3 es u=2. Reportar adicionalmente u=2 como referencia fuera de presupuesto cuando corresponda, no ejecutarla ni otorgarle ventaja artificial. Esta explicitación de factibilidad hace comparables las políticas.
- Oráculo exhaustivo independiente: evaluar todas las acciones factibles y todas las respuestas posibles de cada celda, con minimax y costo de desempate; no importar código del producto.

Comparar presupuesto 0/1/3, s_q=6 y s_m=6/1, ambos signos, ausencia, contradicción y casos de frontera. Reportar por caso: cobertura, F/E/S exactos, falso descarte/retención, certificación falsa, elección, W, costo, reducción de signos, adquisición que cambia respuesta/decisión, parada e insuficiencia. Separar número de leyes restantes de reducción de incertidumbre relevante. Para comparar costo operativo, registrar entorno, tiempo humano aproximado cuando se pueda medir, ejecución y memoria si disponible; sin inventar presupuesto temporal ni benchmark de desempeño. No declarar ganancia por microtiempos sin comparación equitativa. D1 no exige ventaja temporal sobre una tabla de cuatro filas.

## 9. Aceptación mínima y controles negativos (expectativas fijadas)

Todos los controles usan física y familia de §3 salvo modificación indicada. Son ensayos sintéticos, no estimación de una tasa general de fiabilidad.

| ID | Caso | Resultado requerido |
| --- | --- | --- |
| T2-01 | Sin lectura | F=L, E={−2,−1,+1,+2}, S={−1,+1}; no mecanismo identificado; testigos ±2, no cero alcanzado. |
| T2-02 | Basal u0,s6,z4; repetir hasta 100 veces (raíces explícitas) | Cuatro leyes y dos signos; no ganancia por multiplicidad. |
| T2-03 | Menú base, presupuesto 1 | Tres particiones registradas con factibilidad; recomendar u1, W=1, costo=1; u2 no factible. |
| T2-04 | Presupuesto 3 | u1 sigue óptimo por costo; u2 cuatro celdas. |
| T2-05 | Presupuesto 0 | Sin adquisición informativa; E completo y motivo; no bucle basal. |
| T2-06 | u1,s6,z3 autorizado | B3/B4, E={−2,−1}; signo negativo, magnitud abierta, costo 1, detener por signo. |
| T2-07 | u1,s6,z5 autorizado | A0/A1, E={+1,+2}; signo positivo; mismo costo y parada. |
| T2-08 | u1,s6,z4 autorizado | F=∅ certificado por cuatro exclusiones; dato físicamente admisible; sin signo ni causa automática; conservar balance. |
| T2-09 | u1,s6,z3 y z5, ambas independientes/autorizadas, mismo régimen | F=∅ certificado conjuntamente; no exigir una única fila refutadora de toda familia. Caso de contraste, no dos adquisiciones con presupuesto 1. |
| T2-10 | u1,s1,z0, pregunta s_q=6 | F=L, E={−2,−1,+1,+2}; W(u1)=2; no solicitar sonda no informativa. Si s_m=1 en todo el menú, no mejora garantizada aun con presupuesto 3. |
| T2-11 | Pregunta u1−u0, s_q=1 | E={0}, S={0}, detener sin identificar mecanismo. |
| T2-12 | Pregunta u2−u0, s_q=1 | E={0,+1}; no colapsar cero con positivo. |
| T2-13 | Faltan cierre o fila comprometida | No convertir ausencia en cero ni certificado; cobertura pendiente; conservar exclusiones autorizadas de otras lecturas. |
| T2-14 | Lectura u1,s6,z7 o z−1 | Diagnóstico físico inválido; conservar original, no usarlo para exclusión ni emitir signo acreditado por ese dato. |
| T2-15 | Lectura discriminante no autorizada, operador anterior a salida, unidad incorrecta o instancia de solicitud distinta | Rechazo/no utilización con causa; no filtrar familia; no borrar evidencia legítima restante. |
| T2-16 | Otro régimen o premisa de estabilidad/refill refutada; disponibilidad desconocida | No transportar ni recomendar ensayo no factible; informar límite. |
| T2-17 | Costo ausente, mayor que presupuesto, o menú sin acción informativa | Motivos diferenciados; sin acción inventada ni gasto. |
| T2-18 | Permutar leyes, lecturas y renombrar IDs biyectivamente | Misma E/S, exclusiones/particiones transportadas y elección científica equivalente; orden no crea evidencia. |
| T2-19 | Leyes correlacionadas por tabla fija | No combinar cierres de A0 y B4 entre brazos ni elegir ley distinta por lectura; efecto por realización verificable. |
| T2-20 | Enumeración interrumpida, no evaluadas leyes no excluidas | No certificado de vacío, ni signo identificado ni conjunto exacto completo; estado computacional explícito. |
| T2-21 | Identidad repetida misma/diferente carga; recibo/sello alterado | Idempotencia/conflicto y diagnóstico de integridad; sin nueva evidencia ni doble costo. |
| T2-22 | Reabrir registro | Pregunta, dominio, solicitud previa, lectura, región y resultado recuperables; vistas T1 antiguas intactas. |
| T2-23 | Cota física exhaustiva para s=0..6, u=0..2, cuatro leyes (84 combinaciones) | 0≤z≤s y d+z=s en todas; distinguir prueba finita de argumento general por min. |
| T2-24 | Menú con empate W y costo entre acciones factibles; variar nombres/orden de leyes | Conservar coóptimas; criterio operativo no altera partición ni signo. |

Añadir controles dirigidos de mutación para errores de alto impacto: elegir f por brazo, convertir ausencia en cero, completar la familia, introducir cero por envolvente, excluir por lectura no autorizada, usar s_q en lugar de s_m, saltar condición de transporte, seleccionar medición más cara sin desempate, ignorar presupuesto, declarar vacío tras búsqueda incompleta, eliminar alternativas compatibles, doble costo por replay. No fijar un porcentaje artificial de mutaciones; reportar cada control, denominador, mutantes equivalentes o no alcanzables. Oráculo y tabla no importan el evaluador ni se generan de sus resultados. Mantener pruebas originales de T1 sin alterar r3/r4.

**Puerta de aceptación:** cero certificaciones falsas en casos comprometidos; igualdad de F/E/S y testigos verificables con tabla/oráculo; igualar W y costo de desempate en el menú declarado; conservar datos inválidos o incompatibles con diagnósticos separados; demostrar abstenciones correctas y reproducibilidad. Si falla una expectativa, localizar contrato, adaptador, oráculo o producto; no mover el criterio después del resultado. Si tabla simple iguala garantías/costos, adoptarla y parar complejidad adicional. Un negativo interpretable puede cerrar el corte sin expandir el programa.

## 10. Entrega a Claude y límites

Implementar **un incremento pequeño T2/D1**. Primero inspeccionar SPEC-001/008, registro y pruebas existentes, declarar SHA base y plan breve; elegir el camino de menor cambio. No abrir fase documental interminable. La implementación puede realizarse en una rama hija de `propuesta-t2` y presentar un PR contra `propuesta-t2`, dejando la SPEC como base de revisión. No fusionar sin autorización del investigador.

Entregar código local, fixture/contrato de desarrollo, pruebas, evaluación de comparadores, informe reproducible por SHA con comandos/entorno y resultados por caso, costo y alcance, diferencias respecto de esta SPEC y decisión de cierre/abandono. Mantener fuentes/artefactos y huellas; si falta un material, documentar ausencia y no atribuirle reproducción. Si se necesita una modificación material de semántica, proponer delta explícito, no cambiar expectativas silenciosamente. No exigir Astra ni ampliación del linter como compuerta.

**Fuera de alcance:** las capacidades diferidas de 0.1.1 (punto 4); T3 (retiro, restauración, ATMS, selección adaptativa); tramos temporales de T1, solo_delta y agregación múltiple (pendientes separados, no incluidos por el nombre T2); ruido, dominio continuo, calibración, búsqueda de topologías, proponentes LLM, encoders, integración de simuladores, UI, servicios, transferencia real, optimización o recomendaciones de negocio. No importar código histórico, modificar main ni expediente de cafetería. Presupuesto de proveedores, llamadas pagadas y nuevas simulaciones físicas: cero. Regresiones locales/CI existentes según contrato; contabilizar y no repetir lotes de investigación.

## 11. Procedencia del corte y decisiones explícitas de esta redacción

Fuente primaria: ZIP `buffalo-lab-propuesta-fase-3(1).zip` (Astra, 8 dic). GPT verificó 33/33 entradas de MANIFIESTO.sha256 y ejecutó `verificar/corte.py::ensayo()` offline; devolvió cuatro leyes, efectos iniciales [-2,-1,1,2], adquisición (W=1,costo=1,nivel=1), cierre 3 → [-2,-1], cierre 5 → [1,2], empate del objetivo alternativo y contradicción vacía. El oráculo incluye además controles de T3 que no se convierten en aceptación de D1. No se reejecutaron sus investigaciones históricas. SHA-256 de los materiales:
- C-hoja-de-ruta.md: 12620a5bc103f52646ca9b6b417d717d1e0cdfa71d53936fbd87d54d8ea0c548
- D-primer-corte.md: d529683a450f3688bc52f51db667acc162c711ccc7f7ed281cea087d8935f752
- datos/contrato_corte.json: 5ddc472148c26acb474378fb19353ab9de74cbc1c236180cb5a18f82e09ad6b8
- verificar/corte.py: dd144d532108ceaef3429a58a9c0167f391f06188b477b2f91876b3c981580bd

La tabla, contrato, reglas y expectativas se transcriben aquí para que el coder pueda comenzar sin disponer del ZIP. No presentar el oráculo original como componente del producto ni modificarlo.

Precisiones de GPT para D1, separadas de los resultados originales: s_q distinto de s_m, menú costoso sujeto a presupuesto, control de efecto cero frente a mezcla cero/positivo, tratamiento explícito de cobertura parcial y transporte, empate de acciones, integridad/idempotencia y una sola adquisición por episodio. Son decisiones de especificación de este corte (no nuevas garantías verificadas), revisables por el investigador. La selección fija de cuatro leyes y el criterio minimax proceden de Astra. Se adopta la rama separada para conservar T1 y main intactos. La creación de esta SPEC no constituye ejecución del producto ni ratificación de resultados futuros.
