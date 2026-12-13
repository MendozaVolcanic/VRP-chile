> Verificador limpio del código (S221, subagente Sonnet, esfuerzo alto): vio el diff y las fuentes, no la conclusión. Copia de su veredicto; los hallazgos 1 y 2 se corrigieron después (ficha y constante OFF).

# Veredicto del verificador: piso B sin la resta de 0,29 (banda 10, Landsat 8)

**APROBAR CON CAMBIOS** (el cambio de código es correcto; falta corregir documentación que lo contradice).

## Física y fuentes
Restar 0,29 a la banda 10 en Colección 2 nivel 1 es doble corrección, tanto para escenas de 2013 como de 2026.
- Layana 2020, p. 8 (imagen a 200 dpi, §2.5): "it is necessary to subtract 0.29 W/m2 sr um to the equation from Equation (31) [27]".
- Blackett 2014, PDF p. 7: primera imagen Landsat 8 del 29-abr-2013 bajada de GloVis; "Subsequent calibrations have shown that the subtraction of an additional 0.29 ... will correct for discrepancies in band 10". Es decir, el producto no traía la corrección.
- Gerace y Montanaro 2017 (rit_gerace.pdf, PDF p. 2): "The current Landsat 8 L1 T product ... has the average absolute error removed (0.29 W/m2/sr/um for Band 10 ...)".
- Barsi et al. 2017 (resumen en usgs_status_70193256.html): el error medio -0,29 "was corrected in operational processing in January 2014"; la luz parásita se implementó en febrero de 2017.
- Aviso USGS (WebFetch hoy): 14-nov-2013 "users may subtract 0.29"; 29-ene-2014 reprocesamiento desde el 3-feb-2014 "These offsets remove 0.29"; 15-dic-2019 "was removed with the Collection 1 implementation of the comprehensive stray light correction".
- DFCB LSDS-1822 v7.0, PDF p. 34: campo DATA_SOURCE_TIRS_STRAY_LIGHT_CORRECTION en Landsat 8 de C2. Es evidencia indirecta (el DFCB no dice en prosa que C2 aplique la corrección). La refuerza `experiments/_s221_piso_b/mtl_luz_parasita_salida.txt` (MTL de una escena de 2013 reprocesada en 2020: campo = "TIRS", RADIANCE_ADD_BAND_10 = 0.1 igual que Blackett). No la reproduje yo.
- El lector sólo consulta `landsat_ot_c2_l1` (swir/lector_landsat.py:39).
Conclusión: el offset de 2013 lo absorbió el procesamiento desde 2014 y C2 trae además la corrección completa. No quedan indicios de que C2 requiera restarlo.

## Hallazgos
1. **Media.** `docs/SWIR_FICHA.md` sigue contradiciendo el cambio: línea 154 ("radiancia de la banda 10 menos 0,29 ... en Landsat 8") y líneas 187-188 ("En Colección 2 puede ser una doble corrección: pendiente de decisión"). Ninguna prueba lo guarda (test_swir_ficha_s216 pasa). Hay que actualizar ambas líneas.
2. **Baja.** `tests/test_swir_piso_b_s216.py:23` conserva `OFF = 0.29` y su comentario; ya no se usa fuera de ese comentario (el uso de la línea 147 es literal 0.29). El parametrize de la línea 598 quedó con `off` 0.0 en ambos casos: redundante.
3. **Baja.** Fecha de corte: el código dice "antes del 3-feb-2014" (inicio del reprocesamiento según el aviso USGS); Barsi dice "January 2014". Es inofensivo; conviene redactar "desde el reprocesamiento de ene/feb 2014".
4. **Baja.** No pude leer impreso el número de página 247 de Gerace (la capa de texto no lo trae); el contenido está en la p. 2 del PDF.
5. **Baja (observación).** El worktree ya tiene cambios nuevos que no estaban en el diff pedido (`frontend/swir.html`, `tests/test_swir_pagina_piso_b_validacion_s221.py`); no los revisé.

## Código
- Ningún camino resta 0,29: grep de `0,29|0.29|OFFSET|offset_b10` en swir/*.py, frontend/swir.js, registro.py y correr.py sólo da comentarios y el parámetro `offset_b10=0.0` por defecto, que `medir()` ya no pasa (detector_piso_b.py:321-323). El lector no resta nada (lector_landsat.py:396, probado en test_swir_leer_s216.py:485).
- Detección TIR: umbral media + 2 desvíos es invariante a un desplazamiento constante, así que los píxeles que pasan no cambian. Única excepción teórica (leída, no corrida): la condición `r_term > 0` (línea 346) con fondo de radiancia casi nula, físicamente inalcanzable en banda 10. SWIR no se toca. Cambian sólo `radiancia`, `mu`, `tb_max_k` y `flujo` de Landsat 8, como dice el esquema.
- Consumidores: `registro.py` no usa la versión (la clave ignora versión), `frontend/swir.js` no la lee. `ya_registrada` salta escenas ya guardadas, así que la coexistencia v1/v2 de la nota de ESQUEMA es cierta. Hay registros v1 de Landsat 8 con TIR no nulo (p. ej. radiancia 187,609 y 222,195 en dos escenas 233085) que quedan con el valor viejo; ya está documentado.

## Pruebas
- Con `detector_piso_b.py` de origin/main (copia en mi carpeta): las 3 pruebas relevantes de la prueba nueva fallan, la de Ec. 32 pasa (esperable, no cambió).
- Con el cambio: 78 pruebas pasan (nueva, s216, esquema, registro). En `tests/test_swir_*.py` hay 4 fallos que son del sparse-checkout del worktree (faltan `.gitignore`, `frontend/index.html`, `celular_index.css`), no del cambio.
- Mutaciones (8) en copias: resta en L8, en todas las plataformas, sólo L9, valor por defecto 0,29, resta sólo en Tb, sólo escenas 2013, sólo escenas 2026, VERSION=1. Todas muertas por la prueba nueva. Las de "sólo 2013" y "sólo 2026" las mata únicamente la nueva. Sobrevive sólo una resta añadida en el lector, pero la cubre test_swir_leer_s216.py:485.
