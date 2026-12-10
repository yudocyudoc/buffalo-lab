| | frio | reutilizacion |
|---|---|---|
| Pared total (incluida línea base y preparación) | 36.9 min | 36.2 min |
| Línea base / preparación del almacén | 4.3 min | 3.9 min |
| Mutaciones (pared) | 32.5 min | 32.3 min |
| Suma de tiempos individuales | 62.6 min | 61.5 min |
| Clasificaciones | {'detectada': 76, 'error_infraestructura': 2, 'no_aplicable': 2} | {'detectada': 76, 'error_infraestructura': 2, 'no_aplicable': 2} |

Desglose acumulado (segundos de proceso, tiempo exclusivo, línea base y mutaciones):

| Categoría | frio | reutilizacion |
|---|---|---|
| adjudicacion | 5.7 | 5.5 |
| almacen | 0.0 | 0.0 |
| apertura | 4.5 | 4.3 |
| contratos | 1.4 | 1.3 |
| copia | 15.6 | 16.9 |
| persistencia | 5.8 | 5.5 |
| pruebas_pared | 2208.9 | 2121.7 |
| pysd | 418.3 | 403.6 |
| validacion | 1608.3 | 1541.0 |

| Mutación | frio | reutilizacion | Almacén (reutilizacion) | Igual |
|---|---|---|---|---|
| pr2.json · C17 también prohíbe nuevos | detectada 9.6 s | detectada 7.7 s | — | sí |
| pr2.json · C18 sin confirmación de persona | detectada 9.2 s | detectada 8.0 s | — | sí |
| pr2.json · C18 sin vigencia | detectada 9.1 s | detectada 8.3 s | — | sí |
| pr2.json · C18 solo 'no pendiente' | detectada 9.1 s | detectada 7.5 s | — | sí |
| pr2.json · abrir migra la cabecera a 0.3.0 | detectada 14.9 s | detectada 12.1 s | — | sí |
| pr2.json · abrir migra solo en memoria | detectada 15.3 s | detectada 12.4 s | — | sí |
| pr2.json · compromiso sin exigir artefacto | detectada 2.6 s | detectada 2.2 s | — | sí |
| pr2.json · compromiso solo_registro | detectada 8.9 s | detectada 7.6 s | — | sí |
| pr2.json · crear sigue en 0.2.0 | detectada 9.5 s | detectada 8.0 s | — | sí |
| pr2.json · enum version solo 0.2.0 | detectada 3.2 s | detectada 2.4 s | — | sí |
| pr2.json · enum version solo 0.3.0 (rompe históricos) | detectada 8.0 s | detectada 7.4 s | — | sí |
| pr2.json · producto importa el oráculo | detectada 2.0 s | detectada 1.5 s | — | sí |
| pr2.json · sin C16 | detectada 9.4 s | detectada 7.8 s | — | sí |
| pr2.json · sin C17 | detectada 8.6 s | detectada 7.8 s | — | sí |
| pr2.json · sin C18 | detectada 9.0 s | detectada 7.8 s | — | sí |
| pr2.json · sin C19 | detectada 2.5 s | detectada 2.6 s | — | sí |
| pr2.json · sin SPEC008-COMPROMISO | detectada 2.9 s | detectada 2.7 s | — | sí |
| pr2.json · valores_alcanzados sin exigir intervalo | error_infraestructura 1.7 s | error_infraestructura 1.7 s | — | sí |
| pr3.json · coincidencia por id@version exacto | detectada 36.9 s | detectada 37.8 s | — | sí |
| pr3.json · combinar jornadas de vectores distintos | detectada 65.5 s | detectada 61.6 s | — | sí |
| pr3.json · compatibilidad no existencial (exige todos los conjuntos) | detectada 64.0 s | detectada 60.9 s | — | sí |
| pr3.json · comprobar como conjunto (ignora duplicados y orden) | detectada 91.5 s | detectada 92.6 s | — | sí |
| pr3.json · comprobar por intervalo y no por igualdad | detectada 95.3 s | detectada 90.0 s | — | sí |
| pr3.json · contradicho con cobertura incompleta | detectada 63.1 s | detectada 59.7 s | — | sí |
| pr3.json · exigir el campo en lectura histórica | detectada 89.9 s | detectada 89.9 s | — | sí |
| pr3.json · exigir el campo solo con cabecera 0.3.0 | detectada 91.9 s | detectada 93.2 s | — | sí |
| pr3.json · jornada parcial oculta (recibida = completa) | detectada 65.8 s | detectada 61.2 s | — | sí |
| pr3.json · linaje de un solo salto | detectada 34.5 s | detectada 31.8 s | — | sí |
| pr3.json · no exigir el campo al registrar | detectada 92.3 s | detectada 91.4 s | — | sí |
| pr3.json · no registrar valores_alcanzados | detectada 81.0 s | detectada 81.7 s | — | sí |
| pr3.json · nota sin distinguir versión | detectada 37.1 s | detectada 37.1 s | — | sí |
| pr3.json · recorrido sin control de ciclos (no termina) | error_infraestructura 1800.3 s | error_infraestructura 1800.3 s | — | sí |
| pr3.json · solo jornadas del plan (sin exigir cobertura) | detectada 64.4 s | detectada 58.0 s | — | sí |
| pr3.json · valores alcanzados con duplicados | detectada 82.7 s | detectada 80.9 s | — | sí |
| pr4.json · D4 grupo sin contexto no vuelve parcial a E2 | detectada 18.4 s | detectada 17.2 s | — | sí |
| pr4.json · E1 sin huella externa | detectada 9.4 s | detectada 11.2 s | — | sí |
| pr4.json · E3 con intervalo abierto | detectada 12.0 s | detectada 15.0 s | — | sí |
| pr4.json · H1 booleano sellada como acreditación | detectada 14.1 s | detectada 12.8 s | — | sí |
| pr4.json · H1 experimento sin comprobar | detectada 5.6 s | detectada 4.6 s | — | sí |
| pr4.json · H1 hash del acuse sin comprobar | detectada 17.7 s | detectada 16.3 s | — | sí |
| pr4.json · H1 periodo de la cifra sin comprobar | detectada 7.4 s | detectada 6.3 s | — | sí |
| pr4.json · H1 sellado declarado tomado por acreditado | detectada 18.6 s | detectada 15.8 s | — | sí |
| pr4.json · H1 unidad no declarada aceptada | detectada 10.4 s | detectada 9.1 s | — | sí |
| pr4.json · H1b acuse de cualquier canal | detectada 33.2 s | detectada 32.1 s | — | sí |
| pr4.json · H1b experimento, intervención y métrica sin comprobar | detectada 30.9 s | detectada 30.6 s | — | sí |
| pr4.json · H1b solicitud sin comprobar su derivación | detectada 32.9 s | detectada 32.7 s | — | sí |
| pr4.json · H2 estado inicial supuesto sin contexto | detectada 2.4 s | detectada 3.2 s | — | sí |
| pr4.json · H2 grupos sin contexto sin examinar | detectada 24.0 s | detectada 22.2 s | — | sí |
| pr4.json · H2 negatividad solo con la fila completa | detectada 2.6 s | detectada 2.3 s | — | sí |
| pr4.json · H3 E4–E7 con resultados | detectada 29.3 s | detectada 28.5 s | — | sí |
| pr4.json · H3 K20 sin proteger | detectada 30.0 s | detectada 29.1 s | — | sí |
| pr4.json · H3 afirmación inexistente admitida | detectada 26.2 s | detectada 28.4 s | — | sí |
| pr4.json · H3 tipo no soportado admitido | detectada 27.5 s | detectada 25.9 s | — | sí |
| pr4.json · H3 uso empírico con origen no empírico | detectada 25.4 s | detectada 24.3 s | — | sí |
| pr4.json · H3b campos de resultado en E4–E7 fuera de alcance | detectada 27.8 s | detectada 24.5 s | — | sí |
| pr4.json · H3b fuentes adjudicadas sin contrastar | detectada 25.8 s | detectada 25.8 s | — | sí |
| pr4.json · H3b indicadores estructurados de E4–E6 | no_aplicable 0.0 s | no_aplicable 0.0 s | — | sí |
| pr4.json · H3b origen registrado sin contrastar con origen_de | detectada 27.1 s | detectada 24.7 s | — | sí |
| pr4.json · adecuación registrada sin E4 (Q5) | detectada 5.3 s | detectada 5.2 s | — | sí |
| pr4.json · ausencia de valores alcanzados tratada como false | detectada 12.1 s | detectada 11.2 s | — | sí |
| pr4.json · cobertura que oculta lo recibido fuera de alcance | no_aplicable 0.0 s | no_aplicable 0.0 s | — | sí |
| pr4.json · compromiso sin comprobación referencial | detectada 19.1 s | detectada 20.6 s | — | sí |
| pr4.json · contrato que no valida compromisos | detectada 37.0 s | detectada 35.4 s | — | sí |
| pr4.json · dato mal formado tratado como violación física | detectada 34.0 s | detectada 30.2 s | — | sí |
| pr4.json · empirico_autenticado sin huella | detectada 17.1 s | detectada 17.8 s | — | sí |
| pr4.json · entradas idénticas entre brazos sin comprobar | detectada 2.7 s | detectada 2.2 s | — | sí |
| pr4.json · falta de integridad interna que conserva resultados | detectada 10.4 s | detectada 11.0 s | — | sí |
| pr4.json · huella externa calculada con los bytes examinados | detectada 24.2 s | detectada 24.2 s | — | sí |
| pr4.json · momento con <= en lugar de < | detectada 11.6 s | detectada 12.0 s | — | sí |
| pr4.json · momento_regla tomado de la versión del código | detectada 12.3 s | detectada 12.6 s | — | sí |
| pr4.json · máscara escalar parcial aceptada | detectada 20.1 s | detectada 18.3 s | — | sí |
| pr4.json · origen derivado sin la limitación ficticio | detectada 16.5 s | detectada 18.5 s | — | sí |
| pr4.json · origen simulado heredado ignorado | detectada 17.5 s | detectada 18.3 s | — | sí |
| pr4.json · perfil declarado no contrastado con las entradas | detectada 2.1 s | detectada 1.9 s | — | sí |
| pr4.json · pertenencia al intervalo como valor alcanzado | detectada 12.8 s | detectada 15.0 s | — | sí |
| pr4.json · precedencia con parcial antes de no_cumple | detectada 2.7 s | detectada 2.2 s | — | sí |
| pr4.json · recibo no comparado con el CSV | detectada 2.6 s | detectada 2.6 s | — | sí |
| pr4.json · testigo que es modelo de una rival | detectada 20.2 s | detectada 19.6 s | — | sí |
| pr4.json · uso global más permisivo | detectada 16.7 s | detectada 16.7 s | — | sí |
| pr4.json · validación del compromiso solo con el contrato instalado | detectada 7.9 s | detectada 7.3 s | — | sí |
