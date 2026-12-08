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
