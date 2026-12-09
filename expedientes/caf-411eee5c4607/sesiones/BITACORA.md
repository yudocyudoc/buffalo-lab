# Bitácora de sesiones · Investigación caf-411eee5c4607

## Sesión 1 · Paso 1 (revisión 0 → 2)

- Batería de conformidad: pasa (PySD 3.15.0). Expediente creado; E0 importado (dos fuentes admitidas por la conformidad de la entrega).
- La función LLM propuso 11 fenómenos, la ficha del problema y las hipótesis MAQ y PER, solo desde E0. Sin diagnósticos ni rechazos.

## Sesión 2a · Confirmación del paso 1 (revisión 2 → 17)

- Autorización explícita del investigador: «Autorizado confirmar como investigador los 14 elementos propuestos en la revisión 2».
- Los 14 elementos pasan a la versión 2, admitidos. `dec-paso1@1` registra las tres decisiones: desigualdades estrictas (la igualdad queda fuera del espacio de hipótesis), demanda potencial no observable y fuera del modelo, madurez 1 → 4 sin afectación a personas.

## Sesión 2b · Paso 2 (revisión 17 → 20)

- La función LLM propuso un fenómeno auxiliar (`fen-holgura-capacidad`), seis supuestos acotados y dos modelos pareados (`modelos/maq.mdl`, `modelos/per.mdl`), formulados desde E0 sin consultar fixtures.
- Diagnósticos del registro: ninguno. Rechazos: ninguno. Correcciones: ninguna.
- Compuerta de SPEC-002, primer intento: `mod-maq@1` y `mod-per@1` con integridad «pasa» (10 corridas de sonda finitas) y conformidad «pasa» (10 corridas de sonda sin violaciones). Quedan pendientes solo por la confirmación de la persona, que no se pidió.
- Verificación local no registrada de la cota de holgura: con llegadas de 6/min y capacidad limitante 3, la intervención MAQ da Δentregados 60 con holgura 1 y 120 con holgura 2, 3 o 5; REF, PER y AMB no dependen de la holgura.
- Observación de flujo de trabajo (no es un defecto): los modelos citan los supuestos en su versión 1 (pendiente). La confirmación crea versiones nuevas; para que los modelos no hereden la limitación «pendiente», habrá que registrar versiones nuevas de los modelos que citen los supuestos confirmados.

Siguiente parada: revisión del investigador del paso 2. No se pidió E1 ni E2.

## Sesión 3 · Confirmación del paso 2 (revisión 20 → 35)

- Autorización explícita del investigador (22:02): confirmar en orden de dependencias (fenómeno, supuestos y modelos) y actualizar las referencias a las versiones confirmadas.
- `fen-holgura-capacidad@2` confirmado.
- La función LLM versionó los cuatro supuestos de capacidad y holgura para incorporar las precisiones del investigador: positividad, integralidad y cota de 20 como decisiones de modelado aceptadas provisionalmente; la holgura reducida a los representantes 1 y 2 como equivalencia de comportamiento bajo el menú y capacidades enteras (incremento efectivo min(2, h)), no como estimación ni cota física; la corrida local como comprobación exploratoria, no como evidencia; revisión de la cota después de E1 sin confundir el máximo de llegadas con la capacidad. Los de holgura pasan a citar `fen-holgura-capacidad@2`. Confirmados en su versión 3; los dos de cambio, en su versión 2.
- Los modelos se versionaron con referencias a los supuestos y al fenómeno confirmados; la compuerta de SPEC-002 volvió a pasar (integridad y conformidad, 10 corridas de sonda) y quedaron confirmados como `mod-maq@3` y `mod-per@3`, admitidos, con solo limitaciones de tipo «supuesto».
- Diagnósticos, rechazos y correcciones: ninguno.
- Precondición de E1 (SPEC-005 R04) comprobada sin registrar nada: cumplida.
- Observación: `hip-maq@2` y `hip-per@2` citan como rival la versión 1 de la otra hipótesis (`rivales_refs` se fijó al proponerlas). No afecta a admisión ni a limitaciones; se corregirá si el investigador lo pide.

Siguiente parada: el investigador pide E1 al custodio. No se pidió E2 ni se formuló el plan definitivo.

## Sesión 4 · E1 (revisión 35 → 36)

- Autorización explícita del investigador (22:15) para importar E1 por el procedimiento de SPEC-005.
- SHA-256 calculado al recibir: 4ebbea00…96bf43, igual al declarado por el custodio. El archivo original se conserva en `entregas/E1_pos.csv`.
- Importación: formato conforme (R02); `fuente-e1-pos@1` y `so-fuente-e1-pos-pedidos-aceptados@1` admitidos por la conformidad de la entrega. Sin diagnósticos.
- Software sin cambios respecto de `c95babe` (comprobado con git diff).
- Caracterización: 5 jornadas, 1299 pedidos aceptados (252 a 269 por jornada); 2 a 6 por minuto; tramo bajo en los minutos 0 a 9, tramo alto en los minutos 10 a 49 y tramo bajo en los minutos 50 a 59, en todas las jornadas.
- Cota de exploración: el supuesto [1, 20] no se modifica, porque E1 no informa la capacidad. El borrador del plan explora 1 a 6 y 20; la equivalencia de capacidades de 6 o más (sin cola en los perfiles observados) se comprobó con la semántica pública del laboratorio para 7, 8, 12, 20 y 22.
- Borrador del plan (`propuestas/plan_e1.json`, `propuestas/plan_e1_decision.json`): 700 escenarios; `validar_plan` sin diagnósticos en una copia temporal del expediente. No registrado.
- Aporte de E1 calculado sin registrar (R03): ningún observable distingue hipótesis; `pedidos_aceptados` solo corresponde a la entrada de los modelos.
- Defectos del laboratorio: ninguno.

Siguiente parada: revisión del plan por el investigador. No se pidió E2.

## Sesión 5 · Plan de exploración (revisión 36 → 737)

- Autorización explícita del investigador (22:25) para registrar el plan del commit 4e87c91 y ejecutar sus 700 corridas.
- `plan-e1@1` registrado por la función LLM, sin diagnósticos; su justificación conserva que las capacidades positivas y enteras y el intervalo [1, 20] son supuestos de modelado.
- Corridas: 700 de 700 registradas por motor/pysd; 0 rechazadas; sin diagnósticos. Duración de las corridas: 805 s (808 s en total); CPU de usuario 797,7 s; memoria máxima 189 MB; expediente de 0,4 MB a 6,9 MB. El ritmo bajó de unos 0,4 s por corrida al inicio a unos 2 s al final: cada registro valida un expediente que crece (observación de rendimiento, no defecto funcional). Detalle en `sesion_05_resultado.json`.
- Ningún escenario se corrigió ni se excluyó.

## Sesión 6 · Equivalencia, aporte de E1 y necesidad (revisión 737 → 739)

- Equivalencia de capacidades 6 y 20: 100 pares de escenarios comparados (reproducción y predicción, ambos modelos, ambas holguras, cinco jornadas, cuatro intervenciones); 0 diferencias en entregados, pendientes y los tres deltas.
- Aporte de E1 por SPEC-006 R03 (motor/analisis): «insuficiente» para `hip-maq@2` y `hip-per@2`, `discriminante: false`.
- Necesidad de información `dec-necesidad-e2@1`, formulada por la función LLM y derivada de las dos evaluaciones: faltan observaciones del flujo de servicio y de la cola. Queda sin confirmar; la precondición de E2 no se cumple todavía (`SPEC005-ORDEN`: falta la confirmación de una persona).
- Resultado estructural de las corridas: en el brazo de referencia, MAQ y PER producen trayectorias idénticas en 70 de 70 pares con la misma capacidad limitante, holgura y jornada. Es una consecuencia de la formulación: sin intervención, ambos modelos sirven al ritmo de su capacidad limitante. Por tanto, observaciones sin intervención (como E2) pueden acotar la capacidad limitante, pero no pueden distinguir MAQ de PER; la discriminación depende del experimento.
- No se generaron envolventes.
- Software sin cambios respecto de `c95babe`. Defectos del laboratorio: ninguno.

Siguiente parada: el investigador decide si confirma la necesidad y pide E2. No se pidió E2.

## Sesión 7 · Necesidad confirmada y solicitud de E2 (revisión 739 → 741)

- Autorización explícita del investigador (22:48).
- `dec-necesidad-e2@2`, propuesta por la función LLM: incorpora el resultado estructural (E2 puede acotar la capacidad limitante pero no distinguir MAQ de PER bajo la formulación actual sin intervención) y conserva la posibilidad de que ninguna hipótesis reproduzca las observaciones. Deriva de las dos evaluaciones de E1 y de `plan-e1@1`.
- `dec-confirma-e2@1`, decisión del investigador que confirma `dec-necesidad-e2@2`.
- Precondición de E2 (SPEC-005 R05): cumplida.
- La observación de rendimiento queda en `REGISTRO_DE_DEFECTOS.md` como O1, pendiente de investigación posterior; no se modifica el software.
- Instrucciones del investigador para después de E2: determinar, además del estado de cada hipótesis, el conjunto completo de combinaciones paramétricas exploradas compatibles con E2, con simetría entre las rivales; todo plan posterior condicionado a E2 conserva `plan-e1@1` y distingue la calibración dentro de la muestra de la predicción experimental; no generar todavía predicciones experimentales definitivas.

Siguiente parada: el investigador entrega la solicitud de E2 al custodio.

## Sesión 8 · E2 (revisión 741 → 743)

- Autorización explícita del investigador (22:55) para importar E2 y contrastar sobre `plan-e1@1` con las corridas registradas.
- SHA-256 calculado 828915a5…eebd1f, igual al declarado. Original en `entregas/E2_flujo.csv`. Importación: formato (R02) y coherencia física con E1 (R15) conformes; fuente y dos sistemas de observación admitidos.
- Contraste (SPEC-006 R04): `hip-maq@2` compatible y `hip-per@2` compatible, `discriminante: false` en ambas; observables comparados: entregados y pendientes_fin; desviación del mejor conjunto: 0.
- Conjunto completo (L1): reproducen E2 solo capacidad limitante 3 con holgura 1 o 2, en ambas hipótesis (4 de 28 combinaciones). Desviaciones máximas de las demás: capacidad 1, 120; 2, 60; 4, 51; 5, 6 y 20, 90; iguales en ambas hipótesis.
- Exploración no registrada con capacidad 3 sobre corridas de `plan-e1@1`: MAQ separa (MAQ [50, 89] en entregados; PER 0), PER separa de forma simétrica, AMB no separa, REF da 0. No es una predicción.
- Borradores condicionados a E2 (no registrados): supuestos calibrados dentro de la muestra (capacidad limitante [3, 3]), modelos v4 que los citan (compuerta de SPEC-002 aprobada en una copia temporal) y `plan-e2` de 100 escenarios (`validar_plan` sin diagnósticos en la copia).
- Limitaciones L1 y L2 registradas. Software sin cambios. Defectos: ninguno.

Siguiente parada: autorización del investigador para las propuestas de revisión. No se ejecutó un plan nuevo ni se generaron predicciones.

## Sesión 9 · Propuestas derivadas de E2 (revisión 743 → 748)

- Autorización explícita del investigador (23:01) para registrar las propuestas como formulaciones de la función LLM.
- `analisis-compatibilidad-e2@1`: fuente derivada (clase registro) con el análisis complementario de la sesión 8, identificado como no nativo de SPEC-006 R04; incluye la reducción corregida: 28 → 4 combinaciones (85,7 %), 2,807 bits sobre las combinaciones enumeradas y 2,585 bits al descontar la equivalencia 6/20; no es entropía probabilística. Deriva de E2, `plan-e1@1` y las dos evaluaciones de E2. La compuerta de SPEC-005 la reconoce como no entrega.
- `sup-maq-capacidad-maquina@4` y `sup-per-capacidad-personal@4`: intervalo [3, 3], calibración dentro de la muestra condicionada al modelo; derivan también del análisis complementario.
- `mod-maq@4` y `mod-per@4`: mismas ecuaciones; citan el supuesto calibrado. Compuerta de SPEC-002: integridad y conformidad «pasa».
- Todo queda pendiente de confirmación. Sin diagnósticos ni rechazos.
- Observación de trazabilidad: como la calibración deriva de `plan-e1@1`, que incluye a ambas hipótesis, el cierre de cada modelo v4 incluye también los supuestos de la rival (como limitación de tipo «supuesto»). Es simétrico entre las rivales y refleja que la capacidad se calibró con un plan conjunto.
- `plan-e2` sigue en borrador; sus referencias se actualizarán tras las confirmaciones. Software sin cambios.

Siguiente parada: confirmación del investigador (análisis, supuestos y modelos).

## Sesión 10 · Confirmación de las propuestas derivadas de E2 (revisión 748 → 757)

- Autorización explícita del investigador (23:20) para confirmar los cinco elementos en orden de dependencias.
- `analisis-compatibilidad-e2@2` confirmado.
- Supuestos calibrados: la función LLM los versionó para citar el análisis confirmado (v5) y la persona los confirmó (`sup-maq-capacidad-maquina@6`, `sup-per-capacidad-personal@6`).
- Modelos: la función LLM los versionó para citar los supuestos confirmados (v5, mismas ecuaciones); la compuerta de SPEC-002 volvió a pasar; confirmados como `mod-maq@6` y `mod-per@6`.
- Los cinco elementos quedan admitidos, con limitaciones solo de tipo «supuesto»; el cierre conserva los supuestos de ambas hipótesis, sin eliminar referencias. Autoría original (función LLM) y versiones históricas conservadas.
- `plan-e2` regenerado con las versiones confirmadas (`propuestas/plan_e2.json`): 100 escenarios (10 + 40 por modelo), simetría comprobada, `validar_plan` sin diagnósticos en una copia temporal. No registrado ni ejecutado.
- Sin diagnósticos ni rechazos. Software sin cambios.

Siguiente parada: autorización del investigador para registrar y ejecutar `plan-e2`.

## Sesión 11 · plan-e2 (revisión 757 → 860)

- Autorización explícita del investigador (23:28) para registrar `plan-e2` (borrador del commit cb5ef2d) y ejecutar sus 100 corridas.
- `plan-e2@1` registrado por la función LLM. Corridas: 100/100; 0 rechazadas; sin diagnósticos; 243 s (2,4 s por corrida, coherente con O1); CPU 251 s; memoria máxima 194 MB; expediente de 7,1 a 8,1 MB.
- Contraste de E2 sobre `plan-e2@1`: compatible en ambas, `discriminante: false`; la nota declara automáticamente «reproducción dentro de la muestra» (los supuestos de capacidad derivan de E2). No es validación independiente.
- Envolventes de SPEC-006 registradas (2 hipótesis × 4 intervenciones × 3 métricas); ninguna omitida. Tabla de discriminabilidad derivada.

## Sesión 12 · Comparación de intervenciones y métricas (solo lectura)

- REF y AMB no separan; MAQ y PER separan de forma simétrica (brecha 50 en entregados_total y pendientes_final; 40 en pendientes_maximo).
- Δentregados_total = −Δpendientes_final en las 80 corridas de predicción: ambas métricas aportan la misma información.
- La amplitud la domina la holgura: con holgura 1, [50, 51]; con holgura 2, [76, 89] (entregados_total, hipótesis que responde). Sensibilidad a los perfiles con holgura fija: ≤ 13 (entregados) y ≤ 8 (pendientes_maximo). La hipótesis que no responde predice exactamente 0, sin depender de holgura ni perfiles.
- Limitación L3 registrada (hueco dentro de la envolvente).
- Recomendación presentada al investigador (no registrada): intervención PER y métrica entregados_total. Sin predicciones definitivas, sin solicitud.json y sin pedir E4. Software sin cambios.

Siguiente parada: decisión del investigador sobre la intervención y la métrica.

## Sesión 13 · Experimento y predicciones (revisión 860 → 862)

- Autorización explícita del investigador (23:37): PER con entregados_total aceptados; formular y registrar como función LLM `exp-01` y sus predicciones con las envolventes de `plan-e2@1`.
- Envolventes verificadas antes de registrar: `env-plan-e2-hip-maq-per-entregados_total@1` = [0, 0] y `env-plan-e2-hip-per-per-entregados_total@1` = [50, 89], ambas de motor/analisis.
- `exp-01@1` (pendiente): campo, PER, seis criterios justificados (capacidad discriminante alta, costo bajo de 1 punto, riesgo para personas bajo, reversibilidad baja, tiempo bajo, consecuencias de error medias), revisión ética no requerida («mundo sintético, sin personas»). Conserva las condiciones (1) a (5) y los criterios de interpretación (a) a (e) definidos antes de E4, más la comprobación complementaria de la calibración con el brazo de referencia de E4.
- `pred-hip-maq@1` [0, 0] y `pred-hip-per@1` [50, 89] (solo registro), con `cifra_ref` hacia esas envolventes; la de PER incluye los subintervalos por holgura y el hueco L3.
- Limitación L4 registrada (R13 no comprueba la formación de cola).
- Sin diagnósticos ni rechazos. Sin solicitud.json; sin E4. Software sin cambios.

Siguiente parada: confirmación del investigador del experimento.

## Sesión 14 · Corrección de L4, experimento confirmado y verificaciones previas al sellado (revisión 862 → 866)

- Corrección del investigador (23:45): la formación de cola durante la jornada no basta para que entregados_total discrimine; por conservación, Δentregados_total = pendientes_final_ref − pendientes_final_int. Y [50, 89] es la envolvente intervalar de [50, 51] y [76, 89], no su unión.
- `exp-01@2` (función LLM) incorpora ambas precisiones y los criterios (a) y (b) corregidos; confirmado como `exp-01@3`.
- `pred-hip-maq@2` y `pred-hip-per@2` (función LLM) citan `exp-01@3`; intervalos, incertidumbre y cifras de origen idénticos a los de la v1; enunciados con las precisiones.
- Verificaciones previas al sellado, solo lectura, equivalentes a SPEC-005 R07–R09 sin generar la solicitud: experimento admitido, de campo, PER, seis criterios, costo del menú, revisión ética; dos predicciones vigentes, una por mecanismo, misma métrica (entregados_total); envolventes de motor/analisis verificadas contra `plan-e2@1` con `verificar_envolvente`; escenario, periodo y unidad correctos; corridas con modelos que citan exactamente la hipótesis de cada predicción; límites dentro de ±360; intervalos separados; ninguna solicitud ni E4 registrados. Una comprobación de mi guion falló porque buscaba la fórmula de L4 en la nota equivocada; el contenido del experimento era correcto.
- L4 actualizada en `REGISTRO_DE_DEFECTOS.md`. Sin envolventes nuevas, sin corridas, sin cambios de software.

Siguiente parada: autorización del investigador para generar y sellar la solicitud.

## Sesión 15 · Generación de solicitud.json (revisión 866 → 867)

- Autorización explícita del investigador (23:54) para generar la solicitud con el procedimiento nativo, usando solo `exp-01@3`, `pred-hip-maq@2` y `pred-hip-per@2` (comprobado antes de generar).
- `mundo.generar_solicitud` produjo `solicitud/solicitud.json` (258 bytes, sin modificaciones) y registró `fuente-solicitud-1@1` (motor/solicitud, derivada de los tres elementos, cobertura «intervalos separados»).
- SHA-256: 555feea882e72c5710f8dec47c7591454f6b3fb46acddcd4110c8091d6d7e28b.
- Verificaciones: serialización del custodio exacta; hash igual al artefacto registrado; `validar_solicitud` sin diagnósticos; predicciones anteriores a la solicitud en la cadena; presupuesto intacto (ninguna decisión de intervención en el historial).
- Los límites aparecen como números con decimal (0.0, 89.0, 50.0) porque así los guardan las envolventes; la serialización es determinista y el hash corresponde a esos bytes.
- No se registró la decisión de intervención, no se entregó la solicitud y no se pidió E4. Software sin cambios.

Siguiente parada: decisión irreversible del investigador sobre la aprobación de la solicitud.

## Sesión 16 · Solicitud confirmada y decisión irreversible de intervención (revisión 867 → 869)

- Autorización explícita del investigador (8 de diciembre de 2026, 00:04): solicitud aprobada tras verificar de forma independiente sus 258 bytes y su SHA-256; confirmar `fuente-solicitud-1@1`, registrar la decisión irreversible de clase intervencion y preparar la entrega formal al custodio.
- `fuente-solicitud-1@1` confirmada por el investigador como `fuente-solicitud-1@2` (admitida). Artefacto y hash sin cambios: 555feea882e72c5710f8dec47c7591454f6b3fb46acddcd4110c8091d6d7e28b, comprobados antes y después.
- `dec-intervencion-exp-01@1` (persona/investigador, clase intervencion, derivada de `fuente-solicitud-1@2`, afecta a `exp-01@3`, `pred-hip-maq@2` y `pred-hip-per@2`): solo_registro, condición provisional, hereda las limitaciones de supuesto. La justificación cita la autorización, la aceptación de L1 a L4 y la prohibición de modificar después la intervención, la métrica, los intervalos o los criterios.
- Presupuesto: estaba intacto antes de la decisión; ahora `mundo.solicitud_entregada` devuelve `fuente-solicitud-1@2` con el mismo SHA-256. El único presupuesto experimental quedó consumido.
- No se ejecutó el generador privado, no se accedió a la configuración reservada y no se recibió E4. Software sin cambios.

Siguiente parada: el investigador entrega la solicitud al custodio; después, importar E4 cuando el investigador lo autorice.

## Sesión 17 · E4: verificación, importación, contraste R13 y análisis (revisión 869 → 871)

- Autorización explícita del investigador (8 de diciembre de 2026, 00:17) para importar E4 y contrastar conforme a SPEC-005 R13. Los archivos no llegaron en los dos primeros envíos; llegaron a las 00:21.
- Verificación independiente del importador (19 comprobaciones, todas correctas): SHA-256 de `E4_resultado.json` (42614c7c…3bc14) y `E4_experimento.csv` (0db418ae…e85d4) iguales a los declarados; `prediccion_sha256` igual a la solicitud aprobada; case_id, experiment_id, intervención, métrica y jornada 6 coinciden; conservación minuto a minuto, no negatividad, entregas no mayores que los disponibles, agregados del JSON iguales al CSV, misma secuencia de aceptados en ambos brazos.
- Importación por el canal del custodio: dos fuentes y tres series admitidas; `cifra-e4-referencia@1` (180), `cifra-e4-intervencion@1` (180), `cifra-e4-delta@1` (0) y `resultado-exp-01@1`.
- Contraste automático R13 (motor/contraste): `eval-e4-hip-maqv2@1` compatible ([0, 0]); `eval-e4-hip-perv2@1` contradicho ([50, 89]); discriminante. El motor no cambia la disposición de las hipótesis.
- Análisis de solo lectura (`sesion_17b_analisis.py`, sin registro): se aplica el criterio (b) (Δ = 0 con 83 pendientes al final de la referencia; L4 no se activa). El brazo de referencia se reproduce con desviación 0 con capacidad 3 en los dos modelos (perfil de la jornada 6 distinto de los cinco de E1: comprobación fuera de la muestra). Con el perfil de E4, mod-per@6 habría producido Δ = 51 (holgura 1) o 83 (holgura 2), dentro de [50, 89]: el fallo de la predicción PER no se explica por el perfil. mod-maq@6 reproduce también el brazo de intervención con desviación 0.
- Disposición de las hipótesis sin cambios, a la espera del investigador. Software sin cambios.

Siguiente parada: decisión del investigador sobre la disposición de las hipótesis y las propuestas de revisión.

## Sesión 18 · Disposición tras E4, propuesta P2, L5 y desviación D1 (revisión 871 → 874)

- Autorización explícita del investigador (8 de diciembre de 2026, 00:32) de P1 a P5, con registro de la desviación metodológica y preparación de la afirmación final.
- P1: `hip-per@3` (investigador) con disposición suspendida, admitida. Una versión idéntica de `hip-maq` se rechazó en la entrada (`SPEC001-SIN-CAMBIO`): `hip-maq@2` ya es activa y la confirmó el investigador. Su disposición activa tras E4 queda en `dec-disposicion-e4@1` (investigador, clase otra), que cita las evaluaciones de E4, conserva las originales y declara la preferencia por MAQ condicionada al espacio de hipótesis. Incidencias de compuerta, ambas comportamiento previsto: (1) `SPEC001-SIN-CAMBIO` rechazó en la entrada el lote con la versión idéntica de `hip-maq` (el lote completo, sin registrar nada); (2) al reintentar solo con `hip-per` y la misma clave, `SPEC001-IDEMPOTENCIA` («clave ya usada con otro contenido») lo rechazó porque la clave quedó ligada al contenido del primer intento; el reintento usó la clave `sesion-18-disposicion-per`.
- P2: `sup-capacidad-efectiva-referencia@1` (función LLM, pendiente), capacidad efectiva 3 pedidos/minuto, sin atribuirla a un recurso; base: balance discreto de E2 y E4, no las simulaciones de la sesión 17b.
- P3: L5 en `REGISTRO_DE_DEFECTOS.md` y en la justificación de la decisión. P4: holgura sin cambios. P5: modelos sin cambios.
- Desviación D1 registrada en `REGISTRO_DE_DEFECTOS.md`: simulaciones de la sesión 17b fuera del procedimiento formal; se conservan sin admisión del ejecutor ni procedencia retroactiva.
- Borrador de la afirmación final en `propuestas/afirmacion_final_borrador.md`; no está registrado. Software sin cambios.

Siguiente parada: confirmación del investigador de P2 y de la afirmación final; después, informe SPEC-007.

## Sesión 19 · P2 confirmada, afirmación final e informe SPEC-007 (revisión 874 → 878)

- Autorización explícita del investigador (8 de diciembre de 2026, 00:53): confirmar P2, mantener los modelos sin versiones nuevas, aprobar la afirmación final con cinco precisiones, registrarla y confirmarla, y generar el informe sin editar su salida.
- Precisiones aplicadas antes de registrar: (1) razonamiento algebraico posterior a E4 sobre la respuesta positiva bajo PER para ambas clases de holgura, sin cifras ni corridas; (2) recorrido del corte A completado, pendiente de la evaluación privada, sin anticipar el dictamen; (3) citas a `plan-e1@1` y `plan-e2@1`; (4) estados de L1 y L2 actualizados; (5) incidencias `SPEC001-SIN-CAMBIO` y `SPEC001-IDEMPOTENCIA` detalladas en la sesión 18.
- `sup-capacidad-efectiva-referencia@1` → `@2` (investigador), admitido; soporte EVIDENCED, alcance, incertidumbre y procedencia idénticos.
- `afirmacion-final-caf-411eee5c4607@1` (función LLM, pendiente) → `@2` (investigador, respalda, revisor investigador), admitida.
- Informe: `fuente-informe-r877-comentado@1` (motor/informe, admitido), artefacto SHA-256 e264ea012cd24574af9fd01db046f771029432703840e49996726080f7b8a1d4 (143 líneas, 35 116 bytes). Dos generaciones previas en la revisión 877 y una posterior al registro, idénticas byte a byte al artefacto; `informe.verificar` sin diagnósticos. Aviso C11 esperado: el informe cita `hip-per@2`, que tiene una versión posterior (R07 exige citar la anterior). Copia en `informe_final.md`.
- Revisión del informe: defectos 1 (rótulo de la sección 4) y 2 (formato) registrados en `REGISTRO_DE_DEFECTOS.md`; la salida no se editó.
- No se consultó el evaluador privado ni el mundo reservado. Software sin cambios.

Investigación cerrada a la espera de la evaluación privada del custodio.

## Anotaciones posteriores al cierre (8 de diciembre de 2026; sin operaciones en el expediente)

- Autorización explícita del investigador (22:06): registrar L6 y todas las anotaciones pendientes de la fase 1 en la rama de investigación como anotaciones posteriores al cierre, conservando intactos el expediente en la revisión 878, las predicciones, el informe registrado y el software.
- Fuentes: auditorías independientes de Astra. Fase 1: auditoría del cierre `0ae4aa6`. Fase 2: contraejemplo del E4 alterado. Fase 3: propuesta de evolución, ZIP con SHA-256 9b1e7e5bce2798b6feda47e2daa8162b5f4a393de0bec2f1645c772ecb877e00, comprobado por el investigador y por mí; los 33 archivos coinciden con su manifiesto.
- Añadidas a `REGISTRO_DE_DEFECTOS.md`: defecto 3 (H04, linaje de calibración de un solo salto), defecto 4 (H03, cobertura de jornadas de R04, hueco de especificación), observación O2 (H06, `pendientes_maximo`), corrección de L3 (soporte exacto {50, 51, 76, 77, 84, 89}), limitación L6 (adecuación de los brazos de E4 no comprobada por el canal formal) e incidencia de portabilidad (H12).
- Comunicado por el investigador: el custodio ejecutó el evaluador privado después del cierre; resultado favorable según los criterios originales (`identificacion_por_prueba: true`). Este resultado no elimina las limitaciones metodológicas y arquitectónicas registradas (L1–L6, D1, defectos 1–4). La configuración privada y los datos reservados no se incorporan al repositorio y no se consultaron.
- Comunicado por el investigador: Dot revisó el benchmark de Zenodo v2 y los antecedentes de M34; sus propuestas no autorizan modificar M34 ni entrenar encoders.
- Expediente sin cambios (revisión 878); informe `fuente-informe-r877-comentado@1` intacto; software sin cambios respecto de c95babe.
