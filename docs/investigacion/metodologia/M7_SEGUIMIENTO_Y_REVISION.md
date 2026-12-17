# M7. Seguimiento y revisión

[Serie de metodología](README.md) · [M6. Decisión](M6_DECISION_Y_PRUEBAS.md) · [Auditoría](../04_TRANSPARENCIA_Y_AUDITORIA.md)

**Propósito.** Después de una decisión o una prueba, comparar lo que pasó con lo que se predijo, revisar las conclusiones que dependían de lo que cambió y decidir si se cierra, se ajusta o se reabre la investigación.

**Cuándo termina.** Cuando cada pregunta de la ficha (M1) está cerrada hasta el límite acordado, o reabierta con una razón, y el dueño recibió la versión actualizada.

**Estado del ejemplo.** Sin ejemplo calculado. El caso de Julia no tiene todavía una prueba con predicciones registradas antes del resultado.

---

## 1. Entradas y salidas

| Entra | Sale |
|---|---|
| Predicciones registradas antes de la prueba (M6) | Contraste predicción frente a resultado |
| Resultado de la prueba o del seguimiento | Estado actualizado de cada hipótesis |
| Nueva evidencia, incluida la que contradice | Conclusiones sostenidas, limitadas o retiradas, con su motivo |
| | Recomendación actualizada para el dueño |

## 2. Durante una prueba: vigilancia de daños

- Las métricas de daño se revisan con la frecuencia acordada en M6.
- Si un daño supera su umbral, la prueba se detiene y se avisa al dueño. No se espera a «tener más datos».
- Las incidencias (ausencias, fallas de equipo, días atípicos) se registran el mismo día. No se excluyen días después de ver el resultado.

## 3. Contrastar el resultado

Orden de revisión cuando el resultado no coincide con lo predicho:

1. **La ejecución.** ¿Se hizo la prueba como se diseñó? Personal efectivo, días asignados, cumplimiento del sorteo.
2. **La medición.** ¿El instrumento midió lo que debía? Cobertura, sellos, cambios de definición.
3. **Los supuestos.** ¿Qué supuesto acotado de M5 quedó fuera de su rango?
4. **La estructura.** ¿Falta un mecanismo? ¿La frontera del sistema era demasiado estrecha?

Solo después de los tres primeros se concluye que el modelo o la hipótesis fallaron.

| Resultado | Lectura |
|---|---|
| Dentro de la envolvente de una sola hipótesis | Apoya esa hipótesis frente a las rivales, dentro de los escenarios explorados |
| Dentro de las envolventes de varias | No discrimina; se declara indeterminado |
| Fuera de todas | Ninguna hipótesis del catálogo lo explica; revisar en el orden anterior |

## 4. Propagar una revisión

Cada conclusión registra de qué datos y supuestos depende. Cuando uno cambia, se revisan las dependientes. Ejemplo del documento 4: si las comandas incluyeran pedidos de prueba, E01 y E02 dejan de acreditar compras, E04 pierde sus cotas superiores, el sensor y el fechado de M3 se sostienen.

La versión anterior se conserva. El informe nuevo dice qué cambió y por qué.

## 5. Efectos retardados

Un cambio puede mejorar la espera en días y el regreso de clientes en semanas (antecedente E07: el servicio se recuperó en la segunda semana y las visitas tardaron más). Por eso:

- El seguimiento tiene al menos dos fechas: una para el efecto inmediato y otra para el retardado. En el documento 3 se propusieron los días 28 y 56 como orientación.
- Si el efecto retardado sigue abierto en la segunda fecha, se dice así. No se atribuye a la medida una recuperación que puede deberse a otra cosa.

## 6. Cerrar o reabrir

| Situación | Acción |
|---|---|
| La pregunta está contestada hasta el límite acordado | Cerrar, aunque no haya intervención |
| La recomendación se sostiene y los daños están bajo control | Cerrar con fecha de revisión |
| Aparece evidencia que contradice una conclusión | Reabrir la parte afectada, conservar la anterior |
| La decisión del dueño cambió | Volver a M1 con la nueva pregunta |
| Seguir investigando no cambiaría ninguna decisión | Cerrar y registrar lo que quedó abierto |

## 7. Lo que se entrega al dueño

> «Hace cuatro semanas te dijimos que, si el problema era la barra, al proteger la preparación bajaría la espera total sin que más gente se fuera antes de pagar. Esto es lo que pasó: [resultado]. Coincide [o no] con lo que esperábamos. [Si no:] Revisamos primero si la prueba se hizo como acordamos y si medimos bien, y encontramos [hallazgo]. Por eso ahora recomendamos [recomendación actualizada]. Lo que dijimos antes sobre [conclusión] sigue en pie; lo de [conclusión] lo retiramos por [motivo].»

## 8. Errores que esta fase evita

| Error | Control |
|---|---|
| Excluir días incómodos después de ver el resultado | Registro de incidencias el mismo día |
| Culpar al modelo de un error de ejecución o de medición | Orden de revisión |
| Declarar éxito con el efecto inmediato cuando importa el retardado | Dos fechas de seguimiento |
| Borrar la conclusión anterior | Versiones conservadas con motivo |
| Seguir investigando por inercia | Criterio de cierre por decisión |
