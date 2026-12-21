# Veredicto del verificador: piso de la auditoría para el día VIIRS (rama s231-fn69-dia-viirs) y medición de destellos

## Encabezado

- Hora de cierre: 2026-12-21 03:59 UTC (inicio 03:36 UTC; `CAMINOS.md` escrito antes de abrir el INFORME y `salidas\`).
- Código mirado: `git -C C:/vrp-trabajo/worktrees/s231-fn69-dia-viirs diff origin/main -- scripts tests docs` (3 archivos
  modificados: `scripts/auto_audit_weekly.py`, `tests/test_frontera_dia_viirs_piso_r13faa102_s216.py`, `docs/SINTOMAS.md`,
  más el test nuevo sin rastrear). `scripts/corte_dia_barrido.py` NO está en el diff (DIA_DESDE intacto).
- Datos: los 11 JSON de main de hoy (`D:\vrp-trabajo\temporales\s231\fn69_datos\`, SHA 6caad1a0e) y la tabla de MIROVA de
  `C:\vrp-trabajo\temporales\s230\discrepancias\ref_remota\` (CONS y OCR, hasta 2026-12-19 21:25 UTC).
- Todo lo mío vive en `C:\vrp-trabajo\temporales\s231\fn69_seguimiento\verificador\` (guiones `v01` a `v10`, salidas
  `v0N_salida.txt`, árboles privados `arbol_nuevo`, `arbol_viejo`, `arbol_mut`). No toqué el worktree, ni git, ni workflows.
- NO miré: los workflows corriendo de verdad (no corrí ninguno), la vigilancia de la guardia K ni la de la sombra con sus
  datos (`data/guardia_k_viirs`, `data/experimental_v2` no están en disco), el M13 de los 8 casos de destellos, las imágenes
  de MIROVA, el contenido del PR en GitHub (sólo el worktree), el texto completo de `docs/SINTOMAS.md` más allá del diff.
- Las salidas de la INFORME (`impacto_piso_salida.txt`, `cobertura_desde_1sep_salida.txt`) las abrí DESPUÉS de mis cálculos.

## Resultado en una pantalla

1. **El cambio hace lo que dice**: con los datos de hoy la frontera pasa de 2026-12-02 17:36 a 2026-09-01 17:12 UTC y entran
   93 alertas VIIRS diurnas de MIROVA (88 de 1 MW o más), de las que publicamos 89 (84): mis cifras coinciden con las del autor.
2. **Hallazgo principal (V1, confianza 5)**: con ese piso la auditoría semanal real **pasa de VERDE a FUERA_DE_BANDA con 4
   flags** (las 4 pérdidas diurnas de Chillán). El INFORME dice «puede marcar»; con los datos de hoy lo hace seguro, y el cron
   corre los lunes 09:00 UTC (hoy es lunes) y abre un issue solo. No es un error del cambio sino un efecto que hay que decidir
   antes de mergear (aceptar las 4 o aceptar el issue).
3. **La cobertura diurna es pareja**: 0 días sin record diurno en 110 días, en los 11 volcanes y en 375 y 750 por separado;
   frente a las pasadas de MIROVA, 750 tiene 100 % y 375 tiene 98 %, igual antes y después del 2-dic (99,1 y 98,8 %).
4. **Las pruebas matan las mutaciones** (7 de 7 por aserción) y el ajuste del fixture es necesario, no esconde nada.
5. **Destellos**: mis dT4, dT4min y dT5 coinciden con los del autor (diferencia máxima 0,005 K); la lectura «4 destellos
   conservadores sin M13, 2 compatibles bajo 15 K, 2 sin firma» se sostiene.
6. Alcance mayor que el declarado (V3): el piso también mueve la cuenta de otros 6 scripts. Efecto sin medir (SIN DATO).

## Hallazgos

### V1. La semanal de hoy cambia de veredicto: VERDE a FUERA_DE_BANDA (4 flags). Confianza 5
- Archivo: `C:\vrp-trabajo\worktrees\s231-fn69-dia-viirs\scripts\auto_audit_weekly.py:454` (el piso), consecuencia en
  `.github/workflows/audit-weekly.yml` (paso «Open issue if out of band», que abre un issue por semana ISO si el veredicto es
  FUERA_DE_BANDA; cron `0 9 * * 1`).
- Qué pasa: corrí `auto_audit_weekly.py` completo en dos árboles privados con los mismos datos de hoy y la tabla de MIROVA:
  con el código de origin/main sale `VEREDICTO: VERDE`; con el de la rama sale
  `VEREDICTO: FUERA_DE_BANDA, 4 flags`, las 4 «alerta protegida sin publicar» de Chillán: V750 2026-10-24 18:12 (8,41 MW),
  V375 11-04 18:48 (4,4), V750 11-18 18:42 (3,36) y V375 11-28 18:54 (3,58). Los otros números que se mueven: recall cráter
  V375 99,1 a 99,5 % (n 221 a 222), V750 98,7 a 97,4 % (n 75 a 76; sigue sobre su banda de 79,5 %), falsas V375 1,3 a 0,9 % de
  1200 negativos limpios (antes 878), falsas V750 0,1 a 0,0 %. MODIS y el resto de las líneas no cambian.
- Esas 4 no están en el registro de pérdidas aceptadas (en mi corrida aparecen las 5 de MODIS como APARTE, no las 4 de VIIRS).
- Cómo reproducir: `C:\vrp-trabajo\temporales\s231\fn69_seguimiento\verificador\audit3_viejo.out` (línea 80) y `audit3_nuevo.out`
  (líneas 84 a 88); salidas generadas con `cd arbol_viejo` (o `arbol_nuevo`) y `python scripts/auto_audit_weekly.py`.
- Matiz honesto: el INFORME ya avisa «puede marcar pérdidas» y deja la aceptación como decisión 2 del dueño. Lo que no dice es
  que con los datos de hoy el veredicto cambia de color y que el issue sale hoy mismo si el PR se mergea antes de las 09:00 UTC.
  Mi árbol privado usa la tabla de MIROVA de ayer 06:35 UTC; si la de la corrida real trae otra alerta nueva, el resultado
  puede variar, pero las 4 son de octubre y noviembre.

### V2. La cifra «93 (88) y publicamos 89 (84)» es del universo de la tabla sola; el universo de la auditoría es mayor. Confianza 4
- Archivos: docstring de `tests/test_piso_dia_viirs_auditoria_s231.py` y INFORME §3.
- Qué pasa: con sólo `ALERTA_TERMICA` (CONS) salen 93 (88) y 89 (84), como dice el autor. El universo que cuenta la auditoría
  (CONS u OCR, `ALERTA_TERMICA` y `ALERTA_TERMICA_OCR`, dedup por timestamp) da 98 (93); con mi criterio (VRP > 0 y clase
  summit a 7 minutos o menos) publicamos 90 (85) y quedan 8 de 1 MW o más sin publicar: las 4 de Chillán más 4 filas OCR de
  septiembre donde sí tenemos pasada con VRP > 0 pero con clase `far`: Isluga V750 09-04 18:30 (22 MW; nuestro 22,985 MW,
  far), Chaitén V375 09-11 18:12 (1,89), Isluga V375 09-14 18:42 (4,0), Láscar V375 09-19 17:30 (1,86).
- No entran a la semanal de hoy (su ventana parte el 10-22), sí a lo que mire desde el 1-sep. No apliqué `tabla_sobre_ocr` ni D-9,
  que podrían quitar alguna: es SOSPECHA de cifra, no de pérdida demostrada.
- Reproducir: `v04_salida.txt` bloques B1 y B2.

### V3. El piso llega a más consumidores que la auditoría semanal. Confianza 4 (alcance), SIN DATO (efecto)
- `inicio_dia_viirs()` alimenta `es_pasada_diurna_descartada`, que usan `scripts/banco_paridad.py:288,347`,
  `scripts/clasificacion_referencia.py:188`, `scripts/evaluador_comun.py:770,793` y `scripts/vigilancia_sombra.py:128`; las dos
  vigilancias de la guardia K (`vigilancia_guardia_viirs.py`, `vigilancia_guardia_modis.py`) las heredan y su workflow diario
  (`.github/workflows/vigilancia-guardia-viirs.yml`, cron 22:55 UTC) las corre sin `VRP_PROFILE`, o sea con el perfil de
  producción, con ventana desde (encendido menos 14 días), unas semanas atrás.
- Lectura del código: la guardia K no procesa de día (`enable_daytime_viirs: false`), así que su record falta (None) y no dispara
  reversión; `protegidas_sin_publicar_sin_aviso` es informativo. Todas las 98 alertas del tramo tienen record de producción, así
  que `sin_record` no se activa. Pero no pude correr esas vigilancias (sin datos de la guardia): el efecto es SIN DATO. El
  indicio que sí tengo va a favor: las falsas V375 de la semanal bajan al agregar 322 negativos diurnos.
- Los perfiles `experimental`, `sombra_34` y las guardias no tienen entrada en `PISO_DIA_AUDITORIA` ni `enable_daytime_viirs`
  encendido: sin cambio (confirmado por el test `test_otro_perfil_no_hereda...` y por los YAML).

### V4. El tramo nuevo (1-sep a 25-nov) es Standard reprocesado, no NRT. Confianza 3 (SOSPECHA)
- Todos los records diurnos VIIRS de septiembre, octubre y noviembre tienen `product_version: standard` y `via_codigo_mirova: true`;
  `nrt` aparece sólo en diciembre (136 de 1.239). Las 4 pérdidas de Chillán son Standard (margen de la celda decisiva 76 a 98,5 %,
  `v09_salida.txt`, coincide con lo que dice el INFORME).
- Por qué importa: una pérdida «de borde» medida con Standard puede no repetirse en el NRT de la operación (lección S208). La
  semanal pasa a juzgar con 40 días de Standard diurno una operación que es NRT. No es un error del cambio; es una limitación
  de lo que va a flaggear y conviene escribirla al aceptar o investigar las 4.

### V5. Acoplamiento manual sin guarda. Confianza 4, impacto bajo
- El comentario dice que el piso «se corre hacia atrás» cuando otra sesión reprocese antes del 1-sep, pero ninguna prueba lo
  obliga. La dirección del fallo es segura: un record anterior al piso no mueve la frontera y se cuentan menos alertas, no más.
  Con los datos de hoy el piso y «sin piso» dan la misma frontera (el mínimo diurno de la serie es 2026-09-01 17:12), así que el
  piso no recorta nada hoy, sólo protege a futuro (`v04_salida.txt`, tres fronteras).

### V6. Un píxel aislado con salto de I4 de 21 K cerca del objetivo «sin firma» de Lastarria 08-09. Confianza 2 (SOSPECHA)
- En el recorte de `Lastarria_VIIRS_NOAA20_2026-08-09T0612.npz`, a 7 píxeles I del objetivo (≈2,6 km), el píxel (13,19) tiene
  dT4 21,1 K, dT4min 17,9, dT5 1,2 (`v10_salida.txt`). El objetivo mismo no tiene firma (dT4 1,6), así que la lectura no cambia, pero
  es el único píxel de los 8 recortes (≈ 12.000 píxeles) fuera de los objetivos con dT4 de 15 K o más. Si fuera la ubicación real
  del cúmulo (corrimiento de geolocalización) el caso sería un 7.º destello. No lo puedo decidir sin la imagen de MIROVA.

## VERIFICADO LIMPIO (contra qué vara)

- **Intención y alcance del código**: el diff toca una constante, 3 líneas de `_piso_dia` y un fixture; `corte_dia_barrido.py`
  no está en el diff; `DIA_DESDE` sigue decidiendo el barrido y `avisos_dia_viirs_sin_records` (que lee `DIA_DESDE` directo).
  Consumidores de `_piso_dia`: sólo `inicio_dia_viirs` (grep `_piso_dia|inicio_dia_viirs|DIA_DESDE` sobre scripts, pipeline,
  frontend y `.github`). MODIS no usa `_piso_dia` (`inicio_dia_modis` llama `_primer_record_diurno(d, "MODIS")` sin piso).
- **Cobertura diurna parejo** (`v02_salida.txt`, `v03_salida.txt`): por volcán y por sensor (375 y 750), 0 días en cero entre
  2026-09-01 y 2026-12-20 (110 días); mínimo de 2 records por día por sensor y volcán (4 a 12 sumando los dos). Contra las 6.150
  pasadas diurnas VIIRS distintas que MIROVA anota desde el 1-sep (cualquier tipo de fila): 750 con record nuestro a 7 min o
  menos en 100 % por volcán y por mes; 375 en 97,8 a 98,5 % por mes (95,5 a 100 % por volcán; faltan 56 pasadas); sumando ambos sensores, antes del 2-dic 99,1 %,
  desde el 2-dic 98,8 %. Ninguna de las 98 alertas del tramo carece de record nuestro. SNPP termina en noviembre (12 records
  en el mes), coherente con el cese de plataforma.
- **Pruebas** (`v05_pytest.txt`, `v06_salida.txt`): los 5 archivos pedidos pasan (53 pruebas) en el worktree. Mutaciones sobre una
  copia privada: quitar el piso fijo, fecha 2-sep, fecha 1-ago, clave de sensor MODIS, ignorar el perfil, 2-dic como piso y
  `days=0` en la regla derivada: las 7 son detectadas por aserción (no por error de importación): 4 de 5 pruebas nuevas caen
  con las fechas y claves malas, `test_otro_perfil...` cae al ignorar el perfil y `test_borde_un_record_en_el_piso...` de la
  regla derivada cae con `days=0`. Sin la línea nueva del fixture, 4 de las 7 de R13FAA-102 fallan (`v06b_fixture_sin_ajuste.txt`):
  el ajuste es necesario y las 7 siguen midiendo la regla derivada, que ninguna otra cosa ejercita ya (por eso la mutación
  `days=0` es la que protege esa regla). Las 3 pruebas de `test_corte_dia_barrido_s214` y `test_la_ayuda...` que fallan en mi
  copia privada (falta `.github`) pasan en el worktree real (19 y 53 pruebas).
- **Recuento propio de alertas** (`v04_salida.txt`): coincide con el autor en el universo de la tabla sola (93 y 88; 89 y 84;
  las mismas 4 sin publicar, con sus 4 records de VRP 0).
- **Destellos** (`v07_salida.txt`, `v08_salida.txt`, `v10_salida.txt`): recalculé dT4, dT4min y dT5 de los 8 píxeles lejanos en
  los recortes crudos (`salidas\crudo\*.npz`); coinciden con `saa_crudo.json` a 0,005 K. Los 4 con dT4 de 15 K o más
  (17,4; 15,7; 24,7; 17,6) cumplen dT4min > 0 y dT5 < 1 K; los 2 de 13,2 y 14,2 K tienen dT4min 12,6 y 12,3 y dT5 0,83 y 0,46
  (compatibles bajo 15 K, como dice el INFORME); los 2 restantes (2,0 y 1,6 K) no tienen firma. En Láscar V750 el pixel I declarado
  está a 1,16 km de la ubicación de la alerta M (el más cercano por lat/lon, a 0,16 km, da dT4 0,2): igual sin firma. Los
  recortes sólo permiten medir 2 de los 8 píxeles de cráter (los otros 6 caen fuera del recorte de 41 × 41, que se centra en
  el lejano); para los 6 sólo puedo repetir la aritmética del JSON: 7 de 8 con dT5 de cráter de 1 K o más. Mi nulo propio
  (1.500 puntos, misma selección de máximo en 5 × 5): 5 puntos con dT4 de 15 K o más (todos del mismo píxel de la escena de
  Lastarria 08-09, V6) y 0 con la regla conservadora sin M13; el nulo del autor, 0 de 160, es compatible. Recuerda que sin el M13 la
  lectura es SOSPECHA fuerte, como el propio INFORME dice, no certeza.

## SIN DATO

- Efecto real de V3 en las vigilancias de la guardia y la sombra (faltan sus datos y la ejecución de sus workflows).
- Si la semanal real de hoy, con su tabla fresca, repite exactamente las 4 banderas (mi tabla es de ayer).
- Si `tabla_sobre_ocr` o D-9 quitan alguna de las 4 filas OCR de septiembre de V2.
- Si las 4 pérdidas de Chillán se repiten con el producto NRT (sólo tengo Standard en ese tramo).
- La ubicación real del cúmulo de Lastarria 08-09 (V6) y los M13 de los 8 casos (NODD ya no los guarda).
- El contenido del PR en GitHub (descripción, CI, ficha SDA): sólo miré el worktree.
