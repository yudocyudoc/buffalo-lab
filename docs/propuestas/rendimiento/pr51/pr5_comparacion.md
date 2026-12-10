| | frio | reutilizacion |
|---|---|---|
| Pared total (incluida línea base y preparación) | 74.1 min | 33.1 min |
| Línea base / preparación del almacén | 14.8 min | 12.0 min |
| Mutaciones (pared) | 59.3 min | 21.1 min |
| Suma de tiempos individuales | 175.5 min | 62.5 min |
| Clasificaciones | {'detectada': 86, 'equivalente': 4} | {'detectada': 86, 'equivalente': 4} |

Desglose acumulado (segundos de proceso, tiempo exclusivo, línea base y mutaciones):

| Categoría | frio | reutilizacion |
|---|---|---|
| adjudicacion | 17.6 | 14.3 |
| almacen | 0.0 | 28.4 |
| apertura | 29.7 | 13.9 |
| contratos | 7.2 | 2.6 |
| copia | 58.8 | 45.6 |
| persistencia | 5.1 | 2.1 |
| pruebas_pared | 11209.3 | 4294.5 |
| pysd | 474.3 | 182.8 |
| validacion | 9990.4 | 3763.5 |

| Mutación | frio | reutilizacion | Almacén (reutilizacion) | Igual |
|---|---|---|---|---|
| pr5.json · E4 no_evaluado con algún modelo evaluado | detectada 82.6 s | detectada 15.4 s | acierto 2 | sí |
| pr5.json · E4 prospectivo | detectada 99.7 s | detectada 11.6 s | acierto 1 | sí |
| pr5.json · E4 sin diagnostico=true | detectada 108.2 s | detectada 11.9 s | acierto 1 | sí |
| pr5.json · E5 exclusión no exhaustiva tomada por identificación | detectada 106.1 s | detectada 9.3 s | acierto 1 | sí |
| pr5.json · E5 sin rival compatible evaluado | detectada 150.2 s | detectada 13.1 s | acierto 3 | sí |
| pr5.json · E5 sin testigos tratado como identificada | detectada 206.3 s | detectada 6.7 s | acierto 1 | sí |
| pr5.json · E5 testigo compatible no detectado | detectada 203.2 s | detectada 14.0 s | acierto 2 | sí |
| pr5.json · H1 combinación indeterminada contada como certificada | detectada 59.4 s | detectada 9.3 s | acierto 1 | sí |
| pr5.json · H1 enumeración con estados de vectores compartidos | detectada 63.7 s | detectada 8.9 s | acierto 1 | sí |
| pr5.json · H1 sin supervivientes con vectores compartidos | detectada 64.7 s | detectada 9.2 s | acierto 1 | sí |
| pr5.json · H2 entrada como parámetro | detectada 114.4 s | detectada 105.5 s | fallo_lectura 2 | sí |
| pr5.json · H2 experimento del recibo sin comprobar | detectada 22.6 s | detectada 20.5 s | — | sí |
| pr5.json · H2 intervención del recibo sin comprobar | detectada 13.7 s | detectada 12.5 s | — | sí |
| pr5.json · H2 linaje del supuesto de intervención | detectada 113.1 s | detectada 108.8 s | fallo_lectura 2 | sí |
| pr5.json · H2 parámetros de intervención que sobrescriben el dominio | detectada 112.7 s | detectada 111.1 s | fallo_lectura 2 | sí |
| pr5.json · H3 K20 con detalle conservado | detectada 124.6 s | detectada 45.0 s | acierto 1 | sí |
| pr5.json · H3 K20 con indicadores | detectada 136.5 s | detectada 42.4 s | acierto 1 | sí |
| pr5.json · H3 cobertura de filas sin comprobar | detectada 131.8 s | detectada 43.2 s | acierto 1 | sí |
| pr5.json · H3 corrida citada sin su escenario exacto | detectada 135.8 s | detectada 45.5 s | acierto 1 | sí |
| pr5.json · H3 corridas del detalle sin comprobar | detectada 128.9 s | detectada 44.9 s | acierto 1 | sí |
| pr5.json · H3 corridas fuera de base_refs | detectada 126.9 s | detectada 44.2 s | acierto 1 | sí |
| pr5.json · H3 escenarios ejecutados sin corrida | detectada 132.4 s | detectada 42.3 s | acierto 1 | sí |
| pr5.json · H3 escenarios fuera de la máscara sin distinguir | detectada 215.1 s | detectada 9.8 s | acierto 1 | sí |
| pr5.json · H3 familia del detalle sin comprobar | detectada 136.6 s | detectada 44.4 s | acierto 1 | sí |
| pr5.json · H3 jornadas del detalle sin comprobar | detectada 136.1 s | detectada 44.2 s | acierto 1 | sí |
| pr5.json · H3 resumen de realizaciones sin comprobar | detectada 133.7 s | detectada 42.9 s | acierto 1 | sí |
| pr5.json · H3 rol y alcance sin comprobar | detectada 131.2 s | detectada 45.2 s | acierto 1 | sí |
| pr5.json · H3 vectores del detalle sin comprobar | detectada 132.2 s | detectada 43.4 s | acierto 1 | sí |
| pr5.json · alcance por modelo ignorado | detectada 323.1 s | detectada 284.5 s | fallo_lectura 4 | sí |
| pr5.json · brazos con entradas independientes no detectados | detectada 11.1 s | detectada 10.8 s | — | sí |
| pr5.json · cobertura de trayectoria fuera de la máscara oculta | detectada 208.0 s | detectada 6.6 s | acierto 1 | sí |
| pr5.json · conteo declarado sin comprobar | detectada 117.6 s | detectada 104.5 s | fallo_lectura 2 | sí |
| pr5.json · corridas fallidas sin SPEC008-OPERACION | detectada 97.0 s | detectada 8.6 s | acierto 1 | sí |
| pr5.json · dominio del plan en otro orden | detectada 133.1 s | detectada 128.5 s | fallo_lectura 3 | sí |
| pr5.json · dominio vacío con un dominio de muestra | detectada 289.4 s | detectada 9.6 s | acierto 2 | sí |
| pr5.json · dominio vacío por verdad vacía | detectada 21.5 s | detectada 16.9 s | — | sí |
| pr5.json · enumeración completa con pendientes | detectada 214.0 s | detectada 10.1 s | acierto 1 | sí |
| pr5.json · envolvente que cita un plan de diagnóstico | detectada 90.9 s | detectada 82.7 s | fallo_lectura 2 | sí |
| pr5.json · escenarios que no son el producto exacto | detectada 120.1 s | detectada 108.4 s | fallo_lectura 2 | sí |
| pr5.json · estado en t en lugar de t + 1 | detectada 95.5 s | detectada 12.0 s | acierto 1 | sí |
| pr5.json · estado inicial distinto de 0 no detectado | detectada 3.7 s | detectada 3.3 s | — | sí |
| pr5.json · exclusión exhaustiva en un dominio de muestra | detectada 401.1 s | detectada 11.1 s | acierto 3 | sí |
| pr5.json · experimento no exigido con brazo intervenido | detectada 17.1 s | detectada 14.6 s | — | sí |
| pr5.json · filas sin evaluar tomadas por incompatibilidad | detectada 357.0 s | detectada 18.2 s | acierto 3 | sí |
| pr5.json · indicadores fuera del nivel superior (C2) | detectada 98.6 s | detectada 10.4 s | acierto 1 | sí |
| pr5.json · intervención distinta de la del experimento | detectada 116.4 s | detectada 112.6 s | fallo_lectura 2 | sí |
| pr5.json · intervención sin brazo intervenido en la máscara | detectada 11.9 s | detectada 11.3 s | — | sí |
| pr5.json · invariante C1 sin comprobar | equivalente 0.0 s | equivalente 0.0 s | — | sí |
| pr5.json · invariante de cumple sin vector completo | detectada 134.9 s | detectada 43.1 s | acierto 1 | sí |
| pr5.json · invariante de exclusión exhaustiva | detectada 130.7 s | detectada 40.3 s | acierto 1 | sí |
| pr5.json · invariante de indicadores sin comprobar | detectada 141.9 s | detectada 42.7 s | acierto 1 | sí |
| pr5.json · invariante de pendientes y fallidas | detectada 130.7 s | detectada 42.8 s | acierto 1 | sí |
| pr5.json · invariante del estado agregado | detectada 136.6 s | detectada 42.9 s | acierto 1 | sí |
| pr5.json · invariante del plan en base_refs | detectada 129.9 s | detectada 42.8 s | acierto 1 | sí |
| pr5.json · invariante del plan único | detectada 136.9 s | detectada 43.0 s | acierto 1 | sí |
| pr5.json · invariante dominio vacío y sin supervivientes | equivalente 0.0 s | equivalente 0.0 s | — | sí |
| pr5.json · invariante no_cumple sin certificados | detectada 139.2 s | detectada 44.6 s | acierto 1 | sí |
| pr5.json · jornada repetida en los perfiles | detectada 109.7 s | detectada 111.7 s | fallo_lectura 2 | sí |
| pr5.json · libres por jornada sin exigir todas las jornadas | detectada 210.3 s | detectada 6.5 s | acierto 1 | sí |
| pr5.json · libres por jornada tratados como compartidos | detectada 213.5 s | detectada 10.5 s | acierto 1 | sí |
| pr5.json · limitación del ejecutor tratada como evaluable | detectada 11.1 s | detectada 11.0 s | — | sí |
| pr5.json · modelo no pareado admitido | detectada 95.7 s | detectada 86.4 s | fallo_lectura 2 | sí |
| pr5.json · no_cumple con fallidas | detectada 209.9 s | detectada 8.2 s | acierto 1 | sí |
| pr5.json · no_cumple con pendientes (sin exigir ejecución) | detectada 206.9 s | detectada 9.5 s | acierto 1 | sí |
| pr5.json · no_cumple con realizaciones pendientes | detectada 343.6 s | detectada 17.9 s | acierto 3 | sí |
| pr5.json · observable no recibido sin no_evaluado | detectada 54.6 s | detectada 9.2 s | acierto 1 | sí |
| pr5.json · observables de varias fuentes | detectada 17.6 s | detectada 17.6 s | — | sí |
| pr5.json · parámetros efectivos sin comprobar (Q3) | detectada 90.1 s | detectada 5.1 s | acierto 1 | sí |
| pr5.json · pendiente antes que fallida | detectada 223.5 s | detectada 6.7 s | acierto 1 | sí |
| pr5.json · perfil de otro brazo | detectada 109.0 s | detectada 115.1 s | fallo_lectura 2 | sí |
| pr5.json · plan con modelos ajenos a la familia | detectada 128.9 s | detectada 107.3 s | fallo_lectura 2 | sí |
| pr5.json · plan de diagnóstico que produce contrastes | detectada 91.3 s | detectada 80.8 s | fallo_lectura 2 | sí |
| pr5.json · plan sin compromiso en derivado_de | detectada 133.4 s | detectada 112.9 s | fallo_lectura 2 | sí |
| pr5.json · plan y corridas fuera de derivado_de | detectada 104.0 s | detectada 11.7 s | acierto 1 | sí |
| pr5.json · reloj distinto del ejecutor no detectado | detectada 3.2 s | detectada 3.5 s | — | sí |
| pr5.json · rival_compatible que cuenta testigos | detectada 90.7 s | detectada 6.4 s | acierto 1 | sí |
| pr5.json · rol del modelo sin comprobar | detectada 118.8 s | detectada 108.8 s | fallo_lectura 2 | sí |
| pr5.json · segundo plan vigente por afirmación | detectada 116.0 s | detectada 103.7 s | fallo_lectura 2 | sí |
| pr5.json · serie de fuente con brazos sin brazo declarado | detectada 93.4 s | detectada 87.4 s | fallo_lectura 2 | sí |
| pr5.json · serie de una fuente con brazos sin filtrar por brazo | detectada 36.1 s | detectada 36.7 s | fallo_lectura 2 | sí |
| pr5.json · serie_de_fuente que mezcla brazos | detectada 214.9 s | detectada 199.6 s | fallo_lectura 2 | sí |
| pr5.json · sin supervivientes con realización compatible | equivalente 0.0 s | equivalente 0.0 s | — | sí |
| pr5.json · sin supervivientes en una búsqueda completa | detectada 53.7 s | detectada 6.8 s | acierto 2 | sí |
| pr5.json · testigo con subconjunto de observables compatible | detectada 100.9 s | detectada 7.6 s | acierto 1 | sí |
| pr5.json · tolerancia con >= | detectada 33.3 s | detectada 6.6 s | acierto 1 | sí |
| pr5.json · tolerancia ignorada | detectada 33.3 s | detectada 7.2 s | acierto 1 | sí |
| pr5.json · vector compatible con realizaciones sin ejecutar | equivalente 0.0 s | equivalente 0.0 s | — | sí |
| pr5.json · vector de un modelo que no es rival | detectada 19.9 s | detectada 15.4 s | — | sí |
| pr5.json · vector fuera de su supuesto | detectada 109.3 s | detectada 104.2 s | fallo_lectura 2 | sí |
| pr5.json · vector repetido admitido | detectada 22.1 s | detectada 16.3 s | — | sí |
