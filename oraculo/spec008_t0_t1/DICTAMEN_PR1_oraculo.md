# Dictamen sobre el oráculo candidato al PR 1

Fecha: 9 de diciembre de 2026. Revisor: Claude (Opus 5.5). Paquete revisado: `BuffaloLab_PR1_oraculo_SPEC008_v0_2_1.zip` (autor GPT). Referencia normativa: SPEC-008 0.2.1 y `T0_T1_REGRESIONES.md` en el commit `0d6a5f69c9de54ff517842c8ebd41c1696b6ed08`. Solo revisión: sin commits, sin PR, sin incorporar el oráculo al producto.

## Dictamen

**Aceptable con correcciones.** El núcleo numérico es correcto y lo reproduje con una recurrencia propia, sin importar el oráculo. Las 44 entradas normativas dan los estados que exige la matriz, con una excepción material (K06). Hay además una discrepancia con R09 en un campo, dos precedencias que el informe no declara y huecos de cobertura que conviene cerrar antes de usar el paquete como referencia para el código de producción.

## 1. Verificación del paquete

| Comprobación | Resultado |
| --- | --- |
| Zip | 31 entradas, 21,2 MB descomprimido, sin rutas peligrosas |
| Manifiesto SHA-256 | 30/30 archivos OK (el manifiesto se excluye a sí mismo) |
| `verificar.py` | OK: 30 archivos, 51 entradas reproducidas byte a byte |
| `pruebas.py` | 40/40 OK (Python 3.13.18, `-I -B`, copia aislada) |
| `oraculo.py --salida` | Salida idéntica byte a byte a `resultados/salidas.json` |
| `generar_fixtures.py` (en copia) | Fixtures regenerados idénticos a los congelados |
| Fuentes E1, E2, E4, E4_resultado, solicitud | Blobs Git presentes en `d931a34` de `investigacion-caf-411eee5c4607`; `prediccion_sha256` del recibo coincide con la solicitud |
| `E4_hipotetico.csv` | No verificable contra el zip de Astra (no disponible). Su diferencia con E4 es exactamente la descrita en G03: brazo intervenido, minutos 0 y 1, entregados 2/4, saldos 2/1 |
| Fixture C2 | Llegadas idénticas a `tests/test_analisis.py` en `c95babe` |

## 2. Recalculo independiente de las cifras

Recurrencia propia (stdlib, sin importar el paquete):

| Caso | Spec | Recalculado |
| --- | --- | --- |
| E4 original | 180 / 83 / 84 en ambos brazos; llegadas idénticas entre brazos | igual |
| G02 | MAQ y EMPATE compatibles; PER h1 y h2 fallan 57 de 60 minutos | igual |
| G03/G04 | agregados intactos; MAQ/EMPATE fallan minutos 0 y 1; PER 57 | igual |
| G05/G06 | totales 6/6, saldo final 0/0, máximos 3/2; solo PER h1 (c=4) reproduce | igual |
| G08 | c=2: 0/60; c=3: 60/0; c=4: 119/42; c=5: 126/42; minimax MAQ 60, PER 119 | igual |
| G10 | valores alcanzados {50,51,76,77,84,89}; Δ=60; saldo final de referencia 60 | igual |
| G12 | entregados 180; saldos 83/84/88 | igual |

Esto importa porque algunas cifras de la matriz vienen marcadas «revisor 2026-12-09». Si ese revisor es el mismo autor del oráculo, que las reproduzca no las confirma. Este recalculo sí es independiente.

## 3. Discrepancias materiales

### D1. K06 fabrica una autenticación empírica (corregir)

`generar_fixtures.py` construye K06 reserializando el CSV en orden inverso y le asigna `procedencia: importado`, `canal: importador`, `soporte: EVIDENCED` y, como huella «externa», el SHA-256 que el propio autor calcula sobre el archivo derivado. Resultado: `uso_autorizado: empirico_autenticado` y E6 `cumple`, y `test_K06` exige que E2–E6 (incluido `uso_autorizado`) sean idénticos a G02.

Eso contradice R05 (la huella externa es la «declarada por un tercero») y R04a (las copias alteradas son de origen `sintetico`). El propio INFORME, en P3, dice que «una huella calculada para el fixture no es certificación por el custodio», pero la salida la trata como tal. K12 muestra la lectura coherente: otros bytes con la huella del custodio dan E1 `no_cumple` y E6 `abstencion`.

Corrección mínima: K06 sin huella externa y de origen `sintetico` (o con la huella original, que es K06_hash_original). La aserción de R16 se limita a E2–E5 y a los vectores y certificados de E4, comparados sin `uso_autorizado`. Propuesta de texto para la matriz: «K06: E2–E5 idénticos a G02; E1 y E6 según R04a».

### D2. `sin_supervivientes_en_busqueda_incompleta` se activa fuera del supuesto de R09 (corregir o ratificar)

El oráculo lo calcula como «ninguna realización compatible y dominio no vacío». R09 lo reserva para el caso en que ninguna realización ejecutada es compatible **y** quedan realizaciones fallidas o pendientes, o el dominio es una muestra. Sale `true` en G07, A01, K03 y A07, donde nada de eso ocurre. En G07, MAQ c=2 reproduce exactamente la jornada evaluada. En K03 no se evaluó ninguna fila. Llamar a eso «sin supervivientes» es engañoso. Solo K10 lo comprueba, y ahí el supuesto de R09 sí se da.

Corrección: aplicar la condición de R09 tal cual. Si se quiere señalar que la cobertura de filas es incompleta sin refutación, usar un indicador distinto en vez de reutilizar este.

### D3. Precedencias de E6 que el informe no declara (ratificar)

En `attribution()` el dominio vacío se comprueba **antes** que las condiciones informativas y que E3 `no_evaluado`. Las consecuencias:

- Con dominio vacío y una condición ausente o incumplida, el oráculo da E6 `no_cumple`. La precedencia general de R04 (la abstención va antes que `no_cumple`) y el orden de R11 (pasos 1–4 antes del 6) darían `abstencion`. Ninguna prueba lo cubre: el mutante que invierte el orden pasa las 40 pruebas.
- K15: E3 queda `no_evaluado` (falta la mitad del brazo intervenido) y E6 da `no_cumple` por dominio vacío. R04a dice «E3 o E4 parcial/no_evaluado → E6 parcial o no_evaluado si depende de ella». La matriz no fija E6 para K15.

Lo científicamente defendible es lo que hace el oráculo: un dominio vacío certificado es un resultado matemático que no depende de si la separación entre rivales era informativa. Pero es una decisión, no una lectura literal. Debe sumarse a P4 y cubrirse con un caso explícito.

### D4. Huecos de cobertura: reglas no ejercitadas (añadir casos)

Introduje 18 mutaciones en el oráculo. 13 las detectan las pruebas. Pasan sin detectarse:

| Mutación | Por qué pasa |
| --- | --- |
| Quitar la comprobación «entrada distinta» de E2 | `perfiles` se toma de los propios datos de cada brazo, así que la regla de R06 «entradas idénticas entre brazos» nunca se pone a prueba. Ningún caso tiene brazos con llegadas distintas |
| Derivar `empirico` solo con `procedencia = importado` | No hay ningún caso importado sin canal importador, sin EVIDENCED o con `ficticio`. Las condiciones de origen de R04a no se prueban |
| E6 prospectiva aunque use E4 | Ningún caso tiene predicción, compromiso y regla anteriores a la fuente con atribución |
| Ignorar `premisas_refutadas` | Siempre vale `false`. El paso 4 de R11 nunca se ejercita |
| Condiciones antes del dominio vacío | Ver D3 |

Para una referencia que va a servir para juzgar el código de producción, estos huecos importan: el oráculo no detectaría esos errores en el producto. Se cierran con cuatro o cinco entradas adversariales pequeñas.

## 4. Revisión de P1–P7

| ID | Juicio |
| --- | --- |
| P1 | De acuerdo. «Ninguna compatible» no equivale a «todas excluidas»; A01 queda `parcial` y K15 excluye con filas incompletas porque hay certificado por vector. Basta aclarar la cuantificación en R09 |
| P2 | De acuerdo. Es lo que exigen K21 y R11 (E5 `parcial` lleva a `preferencia_condicionada`). En la tabla de R04a conviene precisar «si E6 depende de la E4 de una **rival**» |
| P3 | De acuerdo con la distinción (invariancia del cálculo, no de la huella). En desacuerdo con cómo se implementó K06: ver D1 |
| P4 | De acuerdo con integridad interna > huella externa / E2 > dominio vacío; A03 queda en `abstencion`. Ampliar con las dos precedencias de D3 |
| P5 | Aceptable. K03 da `no_evaluado`. En A07, PER queda `no_cumple` (certificado en el observable recibido) y MAQ queda `no_evaluado` por la regla específica de R08 («no recibido»), no `parcial` como daría la precedencia general de R04. Ratificar explícitamente qué regla prevalece |
| P6 | De acuerdo. K20 se aplica literalmente |
| P7 | De acuerdo. G10b da `preferencia_condicionada`, `solo_predictiva`, con `en_valores_alcanzados: false`, como exige la matriz |

Esto también confirma la pregunta abierta 3 de la sección 8 de la spec: ninguna regresión necesita la regla contraria a «`no_cumple` con cobertura incompleta si el fallo está demostrado» (G07 con PER, K15).

## 5. Circularidad

- **Anclas numéricas: no hay circularidad material.** Las cifras clave se afirman como literales tomados de la spec, y las recalculé por mi cuenta (sección 2).
- **Fixtures sintéticos: circularidad estructural inevitable y declarada.** C1, C2, C4 y C6 se generan con `rows_for`/`trayectoria` del propio oráculo, y después ese mismo simulador decide qué vector es compatible. Por construcción, el vector «verdadero» siempre reproduce. Lo compensan las anclas literales y el recalculo independiente.
- **Pruebas tautológicas.** `test_propiedades_transversales` vuelve a calcular `dominio_compatible_vacio` con la misma fórmula que el oráculo. `test_leyes_finitas` usa la `trayectoria` del oráculo. Las leyes son correctas (comprueban también la necesidad en G06, lo cual va más allá de la spec), pero no prueban la adjudicación. K05, K06, K12 y K19 son metamórficas respecto de G02: son legítimas para R16 y R04a, pero no fijan G02 por sí mismas.
- **Expectativas de estado.** Coinciden con la matriz donde la matriz es explícita. Donde no lo es (P1–P7, D3), las pruebas codifican la interpretación del mismo autor que revisó la spec. Por eso hay que ratificarlas.
- **Entradas declarativas.** `justificada`, `premisas_refutadas`, el alcance del dominio, `ejecucion` y la contradicción de `conclusion_diferente` son entradas, no comprobaciones. Así lo declara el informe, y es aceptable para T0/T1, pero los estados que dependen de ellos solo prueban la regla de propagación.

## 6. Menores (no bloquean)

- `E4.estado` agregado no es normativo y puede confundir. K16 da `cumple` aunque solo es compatible el testigo; K09 y A06 dan `cumple` con una rival `parcial`. Conviene marcarlo como auxiliar o quitarlo.
- `jornada_delta` toma por defecto 6, una constante del caso E4 dentro del código (R03).
- En G01 la «huella del custodio» es el SHA-256 de los bytes del expediente, idéntico a la huella interna. G01 no distingue integridad interna de externa; G03 y K12 sí.
- E7 en G10 se emite como `no_cumple` sin un predicado de aplicabilidad declarado. Es razonable para «señalar» el perfil (R12), pero es una convención.

## 7. Condiciones para aceptar como referencia del PR 1

1. Corregir K06 (D1) y su prueba.
2. Corregir o ratificar `sin_supervivientes_en_busqueda_incompleta` (D2).
3. Ratificar las precedencias de D3 y de P4/P5 y cubrirlas con un caso cada una.
4. Añadir casos para las reglas no ejercitadas de D4.
5. Publicar una versión nueva del paquete con manifiesto, motivos y hashes, sin modificar el zip actual.

HX01–HX03 y las mutaciones del código de producción siguen pendientes, como declara el paquete.
