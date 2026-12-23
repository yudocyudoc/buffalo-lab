# Medición de las señales que conviene investigar

Escrito y subido antes de correrla. Se corre una sola vez, con semillas nuevas, y no se ajusta nada después. Los parámetros del detector de cambios no se movieron.

`python -m prototipos.inferencia.medir_senales 50000 300`: 300 negocios con un cambio y 300 sin él (semillas 50000–54792), con precio, margen y un costo de averiguar de $500 a $20,000.

## Qué cuenta como bueno

1. **Señales falsas:** de los 300 negocios donde nada cambia, recomienda investigar como mucho en 45 (15 %).
2. **Rescate:** de las bajas en curso que el detector no afirma, recomienda investigar al menos la mitad.
3. **Dinero:** gana más pesos netos que investigar solo lo que el detector afirma, tanto con esta mezcla de casos como si solo 1 de cada 10 negocios tuviera un cambio.
4. **Contra la regla sencilla** («las últimas 4 semanas vendieron 10 % menos»): se informa quién gana en las dos mezclas. Si la regla sencilla gana, se dice.

Se informa también cuánto cuestan las falsas, cuánto queda en juego en las bajas que no recomienda investigar, y los pesos netos si averiguar a tiempo solo evitara la cuarta parte de la pérdida en vez de la mitad.

Que averiguar evite la mitad de la pérdida, que la espera sea de 13 semanas y que 1 de cada 10 negocios tenga una baja antes de mirar son supuestos, no datos.
