# Comparación de S01–S10 con la clave de GPT

Tercera línea base, con `f0f4d52` sin cambios. La hizo GPT; aquí solo se copia el dictamen. La clave original no está en este repositorio.

| Caso | Dictamen |
|---|---|
| S01, S03, S04, S05, S07, S08, S10 | Pasa |
| S02 | Parcial: cierra la explicación como suficiente cuando una fuga externa coincidente sigue siendo compatible |
| S06 | Parcial: conserva el efecto entre 0 y 3, pero presenta una sola explicación y declara suficiencia |
| S09 | Excluido por un error de la clave, que leyó el límite de cambio como tasa por minuto |

Siete pasan, dos son parciales y uno queda excluido. En los 63 estados los intervalos de Buffalo contienen los valores de referencia del volumen, el balance, la entrada y la salida.

Sobre S09: antes de actuar Buffalo elige C, que es lo correcto. El caso aplica después B, y desde ese estado ninguna acción cumple.

El origen de S02 y S06 está en `../contra-atms/informe.md`. Desde ahora estos diez casos son de desarrollo.
