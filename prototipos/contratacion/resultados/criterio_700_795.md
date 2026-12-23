# Criterio fijado antes de medir

Se escribe en el mismo commit que congela el código. Las semillas 0 a 17, 100 a 104 y 500 a 547 ya son desarrollo.

- **Casos:** semillas 700 a 795, una sola vez. No se corrige nada después de ver el resultado.
- **Medida principal:** pesos netos por caso en 78 días, ya descontado lo que se paga por observar y probar, la demora, el aprendizaje de alguien nuevo y los cambios que hubo que corregir. Buffalo frente a la regla sencilla, frente a sí mismo sin medir nada y frente a su versión anterior (`5c39e0f`). Hay diferencia solo si el intervalo del 95 % de la diferencia por caso no incluye el cero.
- **Decisiones:** exacta (la mejor opción), tolerada (deja de ganar menos de una cuarta parte del turno por día) o mala. `falta_evidencia` y `sin_modelo` van aparte: no son aciertos ni recomendaciones de no hacer nada.
- **Pruebas:** cuántas hizo, cuántas cambiaron la decisión y cuánto dejó cada una frente a no haberla hecho.
- **Coherencia:** ninguna explicación que cayó al comparar puede seguir en pie. Se cuenta también cuántas veces cae la verdadera.
- **Horizonte:** las semillas 700 a 747 se repiten con plazos de 26 y 156 días.

**Qué no mide.** Los negocios y el modelo son del mismo autor. Una prueba casi no puede descubrir aquí que el modelo está equivocado, y ese puede ser su mayor valor con un dueño real. Si las pruebas salen caras en esta medición, no se sigue que experimentar no sirva. El efecto sobre clientes que regresan tampoco se mide.
