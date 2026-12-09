# Informe de ejecución y adjudicación · candidato PR 1 · revisión r2

## 1. Dictamen

El oráculo autónomo reproduce los resultados matemáticos principales del contrato congelado. Ejecuta 66 entradas concretas y una batería separada de 46 métodos de prueba. Tras la revisión de Claude se ejecutaron además ocho mutaciones dirigidas en copias temporales: las ocho fueron detectadas mediante fallos de aserción. Las pruebas de las leyes de saturación enumeraron 24 960 combinaciones: horizontes de 1 a 4, llegadas enteras 0–4, estado inicial 0–3, capacidad 1–4, incremento de 1–2. Se comprobó monotonía de la cola, conservación del delta, condición necesaria/suficiente de diferencia de trayectorias por cierre positivo y condición necesaria/suficiente de delta entregado positivo por saldo final positivo, **bajo esas premisas de servicio codicioso y aumento de capacidad constante**. La enumeración no es una demostración universal; el argumento algebraico del anexo aporta esa justificación bajo sus premisas.

El resultado de este trabajo es una referencia ejecutable para comparar con el futuro código de Claude. No acredita conformidad del registro, ejecutor PySD, esquema completo, canal, migración o plantilla futura. El autor GPT también revisó la especificación; Claude reprodujo independientemente las cifras y auditó la versión anterior; la revisión r2 todavía requiere su nuevo dictamen y ratificación de las convenciones. No se modificó el repo ni se hicieron llamadas pagadas de modelos.

## 2. Resultados numéricos reproducidos

| Caso | Resultado |
|---|---|
| G01/G02 | E4 original, 263 aceptados por brazo; 180 entregados, cola final 83, máxima 84; Δ=0. MAQ h1/h2 y EMPATE reproducen; PER h1/h2 fallan en 57/60 minutos del brazo intervenido. E5 no identifica; E6 favorece a MAQ condicionada a la familia estricta. |
| G03/G04/G04b | La mutación 2/4 entregas en los primeros dos minutos del brazo intervenido conserva agregados y balance. MAQ y EMPATE fallan en dos filas, PER en 57. Las cinco realizaciones finitas tienen certificado de exclusión. E6 rechaza la familia en el fixture con su propia huella; si se atribuye la huella histórica a esos bytes, se abstiene por integridad externa. |
| G05/G06/G06b | C1: entradas [6,0,…]; referencia c=3, intervención c=4; total 6 ambos, saldo final 0, máximos 3/2. El agregado no discrimina. Las trayectorias favorecen PER h1 y descartan MAQ; EMPATE también queda excluido cuando se incluye en el dominio. |
| G07/G08 | Una jornada sola no basta para cubrir la afirmación conjunta. Desviaciones máximas por jornada para c=2: (0,60), c=3: (60,0), c=4: (119,42), c=5: (126,42). Mínimos minimax MAQ=60, PER=119. |
| G10/G10b | E1 histórico: diez escenarios PER dan exactamente {50,51,76,77,84,89}. Con entradas 4/min, c=3→4, Δ=60. Pertenece a [50,89] pero no al conjunto alcanzado. Solo preferencia predictiva; E4 queda fuera de alcance. |
| G12 | Q0=0/1/5, servicio 180, saldos finales 83/84/88. Q0=1/5 viola el contexto declarado Q0=0; no es una prueba de capacidad física. |
| K17/K18 | Excluir una muestra de PER no excluye el dominio: E6 parcial. Hallar un vector compatible MAQ con otro pendiente sí acredita existencia, no enumeración completa. |
| K21 | Los tres casos (pendiente, muestra, máscara solo Δ) conservan el testigo no excluido. E5 parcial; E6 como máximo preferencia condicionada por las rivales exhaustivamente comparadas. |

El mutante de E4 se tomó del ZIP de Astra, no se simuló para ajustarlo al resultado deseado. El cálculo de valores alcanzados usa las cinco series E1 y las dos clases de holgura; se deriva de las entradas originales. Se verificaron los blobs Git de E1, E2, E4, el resultado E4 y la solicitud sellada; la huella SHA-256 de esta última coincide con la indicada por el recibo E4. Las fuentes E4 se liberaron originalmente en una investigación de mundo controlado. Se conserva su clasificación de origen documental sin afirmar observación de una empresa real.

## 3. Precisiones normativas y decisiones de referencia

Estas decisiones se exponen para que Claude y el investigador las ratifiquen; no son una modificación silenciosa de SPEC-008 ni una afirmación de que el texto sea unívoco. No requieren motores nuevos ni otra fase arquitectónica. Los casos ejecutados separan propiedades y muestran por qué importan.

| ID | Texto afectado | Contraejemplo / discrepancia | Interpretación ejecutada y corrección mínima propuesta |
|---|---|---|---|
| P1 | R09, definición de dominio vacío y R08 | A01: todas las corridas existen, pero faltan filas y el prefijo observado ajusta. «Ninguna compatible» podría confundirse con «todas excluidas». | Vacío solo cuando cada vector de un dominio exhaustivo tiene certificado de incompatibilidad; no basta que falte un testigo positivo. K15 muestra que sí se puede excluir con filas incompletas si **cada** vector tiene un residuo decisivo. Hacer explícita esa cuantificación en R09. |
| P2 | R04a (E4 parcial impide E6 positiva) y R10/R11 | K21a–c y A06: las rivales están resueltas y solo el testigo queda pendiente o limitado. | Separar dependencias de la vía de atribución y la identificación. La cobertura pendiente de un testigo restringe E5 y el alcance de E6, no borra una preferencia entre rivales ya resueltas. Es el resultado exigido por K21. El resumen de E4 en este oráculo es existencial; los estados por modelo son normativos. |
| P3 | R16 y R05, K06 | Invertir filas cambia los bytes, aunque no la serie ordenada por brazo/jornada/minuto. | K06 es sintético, sin huella externa; solo E2–E5 se comparan con G02 excluyendo uso_autorizado. K06_hash_original conserva la huella externa original, falla E1 y obliga a E6 a abstenerse. La invariancia es de cálculos respecto a permutación de registros, no de huella byte a byte. Una huella calculada para el fixture no es certificación por el custodio. |
| P4 | R04a, R09 y R11 | A03 y A04: E2 falla y además la familia es vacía; con A04 también falla la huella externa. R09 solo excepciona expresamente la huella externa, R04a también ordena abstenerse por E2. | Primero integridad interna (bloquea cálculo), después huella externa e incoherencia física/contexto (abstención de E6), después vacío demostrado y demás reglas. El vacío certificado precede a las condiciones de discriminación y a E3 no evaluado (A12_ausente, A12_falsa, K15). No se atribuye un mecanismo: E6 no_cumple expresa el rechazo de la familia en ese alcance. Conservar el certificado matemático cuando sea calculable. Interpretación candidata a ratificación, no modificación de la SPEC. |
| P5 | R08, R13 y K03 | A07: falta completamente un observable comprometido, pero otro observado excluye a PER; MAQ queda indeterminada. K03 compromete únicamente el observable ausente. | K03 = no_evaluado. A07 conserva el residuo que excluye PER y la cobertura que impide confirmar MAQ. No hay vacío. Aclarar que falta total de base no es lo mismo que base parcial con certificado concluyente. |
| P6 | R02, R04a y K20 | La regla general fuera_de_alcance y el mandato E2–E7 no_evaluado tras fallo de hash interno se solapan. | Se sigue literalmente K20: E2–E7 no_evaluado, motivo integridad interna, no se calculan nuevos resultados. No borrar resultados históricos previos. Aclarar que el fallo operativo antecede la adjudicación. |
| P7 | R11, G10b | Predicción de intervalo acertada sin valor alcanzado en el plan; el perfil nuevo queda fuera del plan. | Se conserva E6 `preferencia_condicionada` según G10b, con `naturaleza: solo_predictiva`, `en_valores_alcanzados:false`. La frase del informe no puede expresar atribución estructural o identificación. E7 contextualiza extrapolación; la preferencia es sobre las predicciones dadas, no sobre el mecanismo. |

### Otras decisiones explícitas de construcción

- G05 usa intervalos sintéticos MAQ [0,0] y PER [1,2], tal como permite la matriz. No son predicciones de un nuevo plan C1; ejemplifican la separación numérica no informativa.
- K16 usa dos rivales con capacidades efectivas constantes 2 y 4 y un testigo de capacidad 3 sobre las trayectorias originales, declaradas aquí como fixture sintético: ninguna rival sobrevive, sí el testigo.
- G07 conserva las dos jornadas esperadas y limita las corridas a la primera. Es posible que vectores ya queden refutados en la primera jornada; otros siguen indeterminados. El caso no se reinterpreta como compromiso de una sola jornada.
- K09 inyecta el agotamiento del presupuesto mediante estados pendientes, no espera 600 s ni mide persistencia real. El comportamiento temporal y el desglose de O1 quedan pendientes de integración.
- K11 utiliza revisiones sintéticas relativas (predicción 8, fuente 10, compromiso y regla 11), no pretende reconstruir la historia de revisiones de E4. Las revisiones en los fixtures son metadatos reducidos de prueba. La precedencia documental no demuestra desconocimiento previo de los datos.
- E5 es una prueba relativa al conjunto de testigos declarados pertinentes a la afirmación, no prueba de identificabilidad general. El formato del fixture supone que los testigos son alternativas de conclusión, no implementa la validación formal de la declaración R01a.
- `justificada`, `premisas_refutadas`, alcance del dominio y estados de corrida son entradas de referencia, no verificaciones automáticas de demostraciones, procedencia real o exhaustividad. Antes de usar en producción, deben sustentarse por los contratos correspondientes.

## 4. Qué está y qué no está comprobado

| Grupo | Estado |
|---|---|
| G01–G12, G04b/G06b/G10b, K01–K21 | Ejecutado en referencia autónoma, con variantes, aserciones y precisiones anteriores. |
| A01–A13 y variantes | Ejecutado. Casos de borde y precedencia explícitos. |
| R01/R01a/R03, R15/R17/R18 y compuertas C16–C18 | Parcial, proyección de las reglas sobre entradas reducidas; no se prueba la integración de esquema/roles/canales, registro de corridas, procedencia real o transacciones. |
| R19 | Solo transición lógica bajo presupuesto agotado; no evaluación de desempeño del producto. |
| HX01 | Pendiente. Abrir r878 con el esquema futuro, comparar revisión/hash/diagnósticos. |
| HX02 | Pendiente. Regenerar informe histórico y verificar SHA `e264ea012cd24574af9fd01db046f771029432703840e49996726080f7b8a1d4`. No se ejecutó plantilla futura. |
| HX03 | Pendiente. Comparar vista r871 antes/después de adjudicación con el registro futuro. |
| Mutaciones de producción por requisito | Pendientes: el código aún no existe. Las variantes adversariales son mutaciones de entradas, no cobertura de mutaciones del código futuro. |

No hay validación de transferencia a sistemas diferentes, ni se han implementado T2–T6. `salidas.json` incluye campos auxiliares del oráculo que **no** son una propuesta de esquema de producción. Los resultados del motor se derivan de entradas, pero las aserciones normativas se redactaron por el mismo autor del oráculo; se pide revisión por separado. No se verificó la cadena criptográfica completa de las 878 revisiones ni el canal nativo de la cafetería.

## 5. Puerta para Claude

Revisar las precisiones P1–P7 y confirmar el contrato de comparación entre los casos de referencia y el código futuro. Mantener este ZIP intacto como artefacto candidato; si hace falta ajustar expectativas, registrar cambios, motivos y hashes en una versión nueva. No hacer que el código del producto importe este oráculo como su implementación. El PR 1 puede incorporar los fixtures y la referencia revisada; PR 2–8 siguen la hoja de ruta, con HX y mutaciones cuando sean ejecutables. No interpretar los 46 métodos en verde como certificación de todo el contrato de integración.
