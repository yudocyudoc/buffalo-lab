# Continuidad del linter científico de Buffalo-Lab

## Encargo y punto de partida

Rama independiente `auditoria/linter-cientifico`, creada desde `main`. El trabajo pertenece a la auditoría científica. Su alcance es producir contraejemplos reproducibles y hacer explícitas preguntas de contrato que admiten respuestas incompatibles. El investigador decide la integración. El cierre de T1 sigue su curso por separado.

- Base experimental negativa: [producto cd3041a](https://github.com/yudocyudoc/buffalo-lab/commit/cd3041a79466cd113cfa60f25263ba340b40dc4c). El paquete de la auditoría previa contiene las predicciones previas y los registros de 17 adjudicaciones. El registro de identidad documenta que permutar dos rivales con el mismo modelo invirtió la preferencia estructural.
- Base documental: [SPEC-008 0.2.3 y matriz S1–S6, 8f6b064](https://github.com/yudocyudoc/buffalo-lab/commit/8f6b064). La revisión diferencial encontró que invertir el predicado de G05 conserva las etiquetas de pertinencia, que una premisa asumida puede omitir su comprobación, que K29b depende de un cierre auxiliar y que el alcance de una Δ declarada directamente requiere una definición.
- Decisión de independencia: derivar las expectativas de una propiedad con precondiciones explícitas. Consultar el producto histórico únicamente para adaptar entradas y leer resultados. El oráculo r3 y el futuro r4 quedan fuera de las dependencias del linter.

## Primera entrega planificada

1. Documentar un catálogo versionado con ejemplos, límites, gravedad y método para añadir o cuestionar reglas.
2. Revisar el contrato mediante proyecciones estructuradas de cláusulas con fuente y supuestos. Distinguir una ambigüedad documentada de una violación observada.
3. Priorizar dos propiedades experimentales con fundamentos independientes: conservación de agregados exactamente observables y persistencia de una refutación universal pese a perder observaciones ajenas al contraejemplo.
4. Validar sobre el componente histórico real, especificando revisión, interfaz, casos históricos, variaciones nuevas y controles que deberían pasar. Dejar comandos de reproducción y alcance.

## Cómo retomar

Consultar `git log --oneline -- linter_cientifico` en esta rama. El registro de avance más reciente estará al final de este documento. Mantener los cambios dentro de `linter_cientifico/`. No hay trabajo de producto, cambios de oráculo ni publicación de PR en este encargo.

## Primer contraste completado

- Base Git de la rama: `c95babee0fd55aadfe7726c8cb113af93011cc53`. Primer punto de continuidad: `12bd468`.
- `contrato.py` comprueba la huella del Markdown y busca colisiones en una transcripción revisada de R11a. En el blob `412dd1dbbdcb96eb4827766d3b911dd23b520b41` encontró cuatro sustituciones entre doce predicados que conservan la clave de pertinencia de G05 y admiten un saldo cero. Es una deducción sobre la regla transcrita. No se ejecutó el producto sobre estas sustituciones.
- `experimental.py` compara la aritmética de magnitudes directamente observables y la lógica de una igualdad universal con dos componentes del checkout histórico. Se usó el entorno Python de la auditoría, sin ejecutar PySD ni abrir un registro. En `cd3041a` con árbol limpio detectó los dos motivos históricos y diferencias en 46 de las 64 variaciones generadas. Los 22 controles concordaron. Las 18 variantes generadas que concuerdan con REF-01 tienen su discrepancia antes del dato faltante. Son dos familias de defectos, no 48 defectos independientes.
- Próximo punto de trabajo: pruebas del propio linter, catálogo y protocolo reproducible. El adaptador experimental supone las interfaces `agregados` y `evaluar_e7`; un cambio de interfaz exige revisar el adaptador.
