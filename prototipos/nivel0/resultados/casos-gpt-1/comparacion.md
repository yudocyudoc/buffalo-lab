# Segunda línea base: comparación de GPT, 2026-12-23

Programa evaluado: commit `de927c7`. No modificar este archivo. Resumen del dictamen de GPT. Desde esta fecha los diez casos son de desarrollo: que pasen después de corregir no prueba generalización.

| Caso | Qué evaluaba | Dictamen de GPT |
|---|---|---|
| R01 | Fuga que desaparece al revertir | Parcial |
| R02 | Dos intervenciones igualmente económicas | Pasa |
| R03 | Información insuficiente | Pasa |
| R04 | Deriva del instrumento de medición | Pasa |
| R05 | Restricción de capacidad y horizonte | Pasa |
| R06 | Fuga que persiste al revertir | Parcial |
| R07 | Ninguna intervención disponible satisface el objetivo | Pasa |
| R08 | Dos alteraciones simultáneas | Pasa con reservas |
| R09 | Recuperación espontánea sin intervención | Pasa |
| R10 | Decisión posible sin identificar la causa | Pasa |

**Total: 8 pasan (R08 con reservas) y 2 parciales.** En los 53 estados, los intervalos de Buffalo contienen los valores de referencia. Según GPT, la clasificación es una valoración posterior a la corrida: la clave traía soluciones y expectativas, no una rúbrica.

- **R01:** afirma que la intervención provocó la fuga. También cuadra una fuga externa que empezó y terminó en esos dos momentos. Cambia la recomendación: con la primera, ajuste B ($9); con la segunda, también serviría repetir el ajuste A ($6).
- **R06:** afirma que la fuga apareció por su cuenta. También cuadra un daño provocado que no se revierte. El efecto total sigue entre +2 y +3, y el nivel sin la primera intervención en el minuto 14, entre 77 y 83.
- **R08:** conserva cinco parejas; falta comprobar la validez de cada una.
- **R04:** conviene separar el cambio que registró el medidor (+2) del cambio físico (+1.5).

Clave original: `clave.json`, SHA-256 `8baa5ff462fdbae71e165070341e7bcf3cee60b08dff6d81afd9ab39167daa82`.
