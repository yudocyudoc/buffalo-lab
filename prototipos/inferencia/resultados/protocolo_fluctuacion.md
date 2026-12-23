# Medición de la comparación con la fluctuación propia

Escrito y subido antes de correrla. Se corre una sola vez, con semillas que nadie ha visto, y no se ajusta nada después. El programa es el del commit que sube este archivo.

| Parte | Orden | Semillas |
| --- | --- | --- |
| A. Investigación completa, 32 casos como los de antes | `casos_diarios 30000 30032 --recuerdos` | 30000–30031 |
| B. Solo la cuenta, 200 negocios con un cambio real y 200 sin él, desde casi quietos hasta con rachas intensas y largas | `medir_cambios cuenta 32000 200` | 32000–35192 |
| C. Investigación completa, 8 negocios con cambio y 8 sin él, de los mismos de B | `medir_cambios motor 36000 8` | 36000–36120 |

## Qué cuenta como bueno

1. **Llamar cambio a lo que no lo es:** como mucho 10 de los 200 negocios de B donde nada cambia, 1 de 12 en A y 1 de 8 en C.
2. **Mejor que la regla de 28 días:** en B, menos falsos que ella con los mismos casos. Se informa también cuántos cambios reales reconoce cada una, aunque salga peor.
3. **No callar la duda:** en B, de los cambios reales que se ven y no se reconocen, la mayoría pide más historia en vez de decir que cabe en la fluctuación habitual.
4. **La espera entre las causas:** en A, aparece en al menos 3 de los 4 casos de clientes que se van por la espera.
5. **Causa falsa en firme:** como mucho 1 de 32 en A.
6. **Descripción:** al menos 95 % de las variaciones informadas coinciden con los registros.

Descripción, cambio y causa se califican por separado y no se suman. Si nada encaja y la causa verdadera solo sale como «lo más cercano», se cuenta aparte, no como acierto.

Los casos los fabrica el mismo autor que el programa, y el tamaño de las rachas es un supuesto. Esto mide si hace lo que dice, no si vale en un negocio real.
