# Mutaciones de T0/T1 (PR 5.1 y PR 6)

Desde el PR 6 las mutaciones se ejecutan en GitHub Actions (`.github/workflows/pruebas.yml`), con
`workflow_dispatch` o con un commit cuyo mensaje contiene `[mutaciones`. Lo que sigue describe también su uso
local, que queda para depuración puntual.

Infraestructura de pruebas: no forma parte del producto ni de la batería (pytest solo recoge `tests/test_*.py`).

## Archivos

- `pr2.json` … `pr5.json`: manifiestos por PR. Su contenido es el de los scripts originales
  (`/mnt/project-files/t0-t1/mutaciones_prN.py`), sin cambios. Cada uno registra:
  - el commit de referencia y el commit donde se verificó originalmente;
  - la política de ocurrencias del script original: `primera` en PR 2–3, `unica` en PR 4–5.

  Cada mutación registra el archivo, el SHA-256 del archivo en el commit de referencia, las sustituciones
  exactas, la selección de pruebas y, si es equivalente, su motivo.
- `pr6.json` (PR 6): mutaciones de E5–E7, de la atribución, de la fila Δ y de las invariantes del contrato,
  con el SHA-256 de cada archivo en su commit de referencia.
- `agregar.py` (PR 6): une la preparación y los fragmentos de una ejecución de Actions y comprueba que cada
  mutación aparece una sola vez.
- `ejecutar.py`: ejecutor común (P1–P4). En el PR 6 añade `--fragmento i/N`, `--almacen`, `--solo-linea-base` y
  `--sin-linea-base` para repartir las mutaciones entre trabajos de Actions. Clasifica cada mutación como `detectada`, `sobrevive`,
  `equivalente`, `no_aplicable` o `error_infraestructura`. Ni las no aplicables ni los errores de
  infraestructura cuentan como detectadas.
- `comparar.py`: compara dos pasadas por mutante (clasificación, pruebas que fallan y motivo normalizado) y
  sus tiempos.
- `comprobar_infraestructura.py`: controles de la vigilancia de consumidores, de la huella del código y de la
  inmutabilidad del almacén. Indica también qué mutaciones conservan la clave de las instantáneas.

## Uso

Con el Python que tiene PySD 3.15.0, desde la raíz del repositorio:

```
python tests/mutaciones/comprobar_infraestructura.py tests/mutaciones/pr5.json
python tests/mutaciones/ejecutar.py tests/mutaciones/pr5.json --modo frio --salida /tmp/pr5_frio.json
python tests/mutaciones/ejecutar.py tests/mutaciones/pr5.json --modo reutilizacion --salida /tmp/pr5_reut.json
python tests/mutaciones/comparar.py /tmp/pr5_frio.json /tmp/pr5_reut.json --markdown /tmp/pr5.md
```

Para comparar tiempos hay que usar el mismo número de trabajadores y no tener otra batería en marcha (P4).

## Reutilización de instantáneas

Está desactivada por defecto (P3). Se activa con `BUFFALO_INSTANTANEAS=<directorio>`; el diseño completo está
en `tests/instantaneas.py`.

- En la modalidad `reutilizacion`, la línea base publica las instantáneas en un almacén vacío. Por eso su
  tiempo incluye la preparación.
- Las mutaciones solo leen el almacén. Una mutación que cambia la huella del código productor no encuentra
  su clave y lo construye todo en local, igual que en frío.

## Medición

Se activa con `BUFFALO_MEDICION=<archivo.json>` (P5); el ejecutor la activa en ambas modalidades. Mide, en
tiempo exclusivo y sin contar nada dos veces, estas categorías:

- PySD;
- validación estructural;
- contratos de entrada;
- persistencia;
- apertura del registro;
- adjudicación;
- copias;
- almacén.

La implementación está en `tests/medicion.py`.
