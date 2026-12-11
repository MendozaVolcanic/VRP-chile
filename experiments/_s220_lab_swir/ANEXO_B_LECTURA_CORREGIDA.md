# Anexo B al preregistro S220: lectura corregida de la vía rápida (POSTERIOR al resultado, descriptivo)

Escrito el 2026-12-11 **después** de ver el resultado del anexo A, tras la segunda verificación limpia de #1304
(APROBAR CON CAMBIOS). No cambia el veredicto por regla del anexo A (NO CUMPLE, regla 8); corrige su **lectura**, que
exageraba. Todo lo de abajo es descriptivo y posterior: no tiene la fuerza de una prueba preregistrada. Números de
`anexo_b_descriptivo.py`, salida `anexo_b_salida.txt`.

## B.1 Por qué la lectura del anexo A no se sostiene

- **Unidades sin información.** Una unidad con q = 0 está en un día en que el SWIR no veía ninguna fuente en toda la
  región del cráter: una FALSA ahí dice que la vara estaba ciega, no que el laboratorio vio algo falso. En producción,
  ninguna de las 12 unidades con q = 0 se confirmó (Chillán 0 de 7, Villarrica 0 de 5).
- **Villarrica**: de 10 noches S juzgadas, 6 tienen q = 0. Quedan **4 informativas, con 1 confirmada**. CUMPLE exigía 5
  confirmadas: con estas noches era **inalcanzable**. Comparación posterior con producción en días informativos:
  S 1 de 4 contra A 11 de 15 (Fisher de una cola p 0,117); con todas las juzgadas, 1 de 10 contra 11 de 20 (p 0,021).
  Apunta en contra, débil.
- **De las cuatro FALSAS de Villarrica a menos de 1 km del cráter** (0,23 a 0,83 km), tres tienen q = 0 (días sin fuente
  visible); sólo la del 2026-05-20 (0,23 km, q 0,069) es una FALSA con el SWIR viendo la fuente en la región.
- **Chillán**: en la historia de Sentinel 2, la región del cráter tiene píxeles calientes en 0 escenas de febrero a
  agosto, 1 de 16 en septiembre, 9 de 16 en octubre y 7 de 11 en noviembre. Las 9 noches S juzgadas son de marzo a
  septiembre (todas con q = 0) y las 4 confirmaciones de producción, de octubre y noviembre. La ventana retrospectiva
  casi no solapa con el periodo en que la vara ve a Chillán, que es justamente el que cubre la prospectiva. Por qué el
  domo no se ve antes de octubre (cambio de actividad, nieve, geometría): SIN DATO.

## B.2 Lectura corregida

**La vía rápida no es informativa para decidir.** Señal débil en contra en Villarrica (1 de 4 noches informativas
confirmada, contra 11 de 15 en producción). Chillán no es evaluable con historia anterior a octubre. **La prospectiva
sigue siendo la prueba válida**; la frase «no gastar la prospectiva en estos dos volcanes» del anexo A queda retirada.
Con la regla de unidades informativas de B.3, la vía rápida habría dado SIN PODER (J informativa 4, menor que 8).

## B.3 Cambio previo a la prospectiva (nadie la ha corrido ni mirado)

J_MIN y la regla de la mitad confirmada se cuentan sólo sobre unidades **informativas (q > 0)**; la p no cambia
(una unidad con q = 0 no aporta a la cola). Prueba roja: `test_j_min_cuenta_solo_unidades_informativas` y
`test_la_mitad_confirmada_se_cuenta_sobre_informativas` caen con el evaluador anterior. La sensibilidad C2 sigue
contándose sobre todas las juzgadas (más exigente; se declara). Sello nuevo en PREREGISTRO §11.

Poder con esa regla (`poder_s220_salida.txt`, sección 4; fracción de noches elegibles con fuente visible medida en la
capa del 2026-11-10 al 12-09: Chillán 8 de 8, Villarrica 6 de 12; sensibilidad en días informativos medida en la
producción de la vía rápida: Chillán 4 de 5, Villarrica 11 de 15):

- vota sólo Chillán: J informativa esperada a la fecha límite **6,8**, bajo J_MIN 8: SIN PODER probable;
- votan los dos: **10,2**; con J 10 la potencia de CUMPLE es 0,47, 0,61, 0,74 y 0,92 para f = 0,4, 0,5, 0,6 y 0,8.

## B.4 Insumos de la vía rápida (sha256)

- `escenas.json` de Nevados de Chillán: `a6a92b850e698ed27149fae2ece482a43e0724dce29756e0de5256aebb86361d`
- `escenas.json` de Villarrica: `7d3aa34ed6388b16e9d4df4594182526b5cda1ba24c3029f51434c33abbee539`
- código `swir/` con que corrió `swir.correr` (commit 56a2b2fbe, igual a main en esa carpeta): árbol git
  `0f13c7d9827c3036d6bdac7fd6e332e6b2974afb`; sha256 de cada archivo en `anexo_b_salida.txt`.
