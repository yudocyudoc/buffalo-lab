# Bitácora de sesiones · Investigación caf-411eee5c4607

## Sesión 1 · Paso 1 (revisión 0 → 2)

- Batería de conformidad: pasa (PySD 3.15.0). Expediente creado; E0 importado (dos fuentes admitidas por la conformidad de la entrega).
- La función LLM propuso 11 fenómenos, la ficha del problema y las hipótesis MAQ y PER, solo desde E0. Sin diagnósticos ni rechazos.

## Sesión 2a · Confirmación del paso 1 (revisión 2 → 17)

- Autorización explícita del investigador: «Autorizado confirmar como investigador los 14 elementos propuestos en la revisión 2».
- Los 14 elementos pasan a la versión 2, admitidos. `dec-paso1@1` registra las tres decisiones: desigualdades estrictas (la igualdad queda fuera del espacio de hipótesis), demanda potencial no observable y fuera del modelo, madurez 1 → 4 sin afectación a personas.

## Sesión 2b · Paso 2 (revisión 17 → 20)

- La función LLM propuso un fenómeno auxiliar (`fen-holgura-capacidad`), seis supuestos acotados y dos modelos pareados (`modelos/maq.mdl`, `modelos/per.mdl`), formulados desde E0 sin consultar fixtures.
- Diagnósticos del registro: ninguno. Rechazos: ninguno. Correcciones: ninguna.
- Compuerta de SPEC-002, primer intento: `mod-maq@1` y `mod-per@1` con integridad «pasa» (10 corridas de sonda finitas) y conformidad «pasa» (10 corridas de sonda sin violaciones). Quedan pendientes solo por la confirmación de la persona, que no se pidió.
- Verificación local no registrada de la cota de holgura: con llegadas de 6/min y capacidad limitante 3, la intervención MAQ da Δentregados 60 con holgura 1 y 120 con holgura 2, 3 o 5; REF, PER y AMB no dependen de la holgura.
- Observación de flujo de trabajo (no es un defecto): los modelos citan los supuestos en su versión 1 (pendiente). La confirmación crea versiones nuevas; para que los modelos no hereden la limitación «pendiente», habrá que registrar versiones nuevas de los modelos que citen los supuestos confirmados.

Siguiente parada: revisión del investigador del paso 2. No se pidió E1 ni E2.

## Sesión 3 · Confirmación del paso 2 (revisión 20 → 35)

- Autorización explícita del investigador (22:02): confirmar en orden de dependencias (fenómeno, supuestos y modelos) y actualizar las referencias a las versiones confirmadas.
- `fen-holgura-capacidad@2` confirmado.
- La función LLM versionó los cuatro supuestos de capacidad y holgura para incorporar las precisiones del investigador: positividad, integralidad y cota de 20 como decisiones de modelado aceptadas provisionalmente; la holgura reducida a los representantes 1 y 2 como equivalencia de comportamiento bajo el menú y capacidades enteras (incremento efectivo min(2, h)), no como estimación ni cota física; la corrida local como comprobación exploratoria, no como evidencia; revisión de la cota después de E1 sin confundir el máximo de llegadas con la capacidad. Los de holgura pasan a citar `fen-holgura-capacidad@2`. Confirmados en su versión 3; los dos de cambio, en su versión 2.
- Los modelos se versionaron con referencias a los supuestos y al fenómeno confirmados; la compuerta de SPEC-002 volvió a pasar (integridad y conformidad, 10 corridas de sonda) y quedaron confirmados como `mod-maq@3` y `mod-per@3`, admitidos, con solo limitaciones de tipo «supuesto».
- Diagnósticos, rechazos y correcciones: ninguno.
- Precondición de E1 (SPEC-005 R04) comprobada sin registrar nada: cumplida.
- Observación: `hip-maq@2` y `hip-per@2` citan como rival la versión 1 de la otra hipótesis (`rivales_refs` se fijó al proponerlas). No afecta a admisión ni a limitaciones; se corregirá si el investigador lo pide.

Siguiente parada: el investigador pide E1 al custodio. No se pidió E2 ni se formuló el plan definitivo.
