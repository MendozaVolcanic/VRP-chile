# Preregistro: causa de las 69 D1 (MIROVA alerta y no publicamos), sesión hija de S230

Escrito antes de clasificar ningún caso. Ya vi la lista de las 69 (volcán, sensor, hora, MW de MIROVA, número de
píxeles nuestros) en `C:\vrp-trabajo\temporales\s230\discrepancias\salidas\unidades.csv` y un record de ejemplo
(Nevados de Chillán MODIS 2026-11-13 12:55, margen 0,97; Cordón Caulle V750 2026-08-22 06:18, margen 0,45). No vi el
margen ni la geometría de las otras 67. Lo que se agregue después va abajo, rotulado post hoc, con hora.

## Insumos (fijados)

- Las 69 unidades D1 (59 D1b, 10 D1a) de `unidades.csv` del estudio S230 (pareo de 7 min, sin D-9, tabla sola).
- Records: los de `origin/main` `b66b3d782dd22920cebbd80a39e1e1c20fba9cac` extraídos en
  `C:\vrp-trabajo\temporales\s230\discrepancias\main\` (el mismo commit del estudio). Control: se compara cada uno de
  los 69 records contra `origin/main` de hoy (`487a6e1e`) y se informa si alguno cambió.
- Geometría: funciones del propio repo en ese commit (`pipeline/mirova_v750_codigo.py`: `grilla_del_volcan`,
  `posicion_de`, `posicion_centro_grilla`, `n_celdas`), y `volcanoes.yaml` para el cráter.

## Qué dice el record

El record de la vía guarda, aunque no publique, la «celda decisiva»: entre las celdas del cuadro de 7 × 7 alrededor del
cráter, la que quedó más cerca de alertar, con su margen = min(contraste NTI / umbral NTI, contraste ETI / umbral ETI)
de su zona (alerta si supera 1). Si el píxel de MIROVA cae dentro de ese 7 × 7, su margen en nuestra grilla es menor
o igual que el de la celda decisiva. La distancia de la tabla de MIROVA se mide desde el centro de su grilla (X0, Y0)
(S175, hallazgo 303). Una distancia escalar sirve para descartar, no para identificar (A107).

## Categorías (una por caso, en este orden; la primera que se cumple)

- **K1 D-9**: VIIRS 375 y alerta de MIROVA ≤ 0,05 MW. Regla ya decidida («MIROVA no vio nada»). CONFIRMADO.
- **K2 posición radiante (D8')**: D1a con algún píxel alertado nuestro a ±1 paso de grilla (MODIS 1 km, V375 0,375 km,
  V750 0,75 km) de la distancia de MIROVA, medida desde (X0, Y0). Vimos el calor de MIROVA y lo rotulamos por el cúmulo
  más radiante, que quedó lejano. CONFIRMADO de que tenemos un píxel compatible (A107: compatible, no identificado).
- **K3 cráter no medido**: `motivo_vacio` no nulo, o celda decisiva nula, o algún contador de cráter > 0
  (`px_saturados_crater`, `px_mir_invalido_crater`, `px_mir_hueco_crater`, `px_tir_hueco_crater`, `px_bowtie_crater`),
  o `crater_sin_posicion`. CONFIRMADO de que el record lo marca.
- **K4 píxel de MIROVA fuera del 7 × 7**: la distancia de MIROVA queda fuera del rango [mín - 1 paso, máx + 1 paso] de
  las distancias desde (X0, Y0) de las 49 celdas del 7 × 7 del cráter. El record no trae margen para ese píxel: SIN
  DATO del record (se resuelve sólo con el gránulo). Si es D1a sin K2, va aquí igual.
- **K5 borde de umbral**: el píxel de MIROVA puede estar en el 7 × 7 y el margen de la celda decisiva es ≥ 0,75.
  Nuestro detector vio el calor y le faltó menos de un 25 %. SOSPECHA de borde.
  - Subrótulo **K5z zona conservadora**: si la celda decisiva está en zona 1 (conservadora) y su margen contra los
    umbrales sensibles del mismo pase (`u_nti2`, `u_eti2`) es ≥ 1. Diferencia de ROI, SOSPECHA.
- **K6 calor débil bajo umbral**: igual que K5 con margen entre 0,40 y 0,75. SOSPECHA de borde ancho.
- **K7 no vimos nada**: margen < 0,40. SIN EXPLICACIÓN desde el record.

Contexto que se informa en cada caso, sin cambiar la categoría: grilla incompleta (`celdas_sin_dato` > 0), cenit
> 50°, versión del gránulo (`product_version`), perfil y fecha de proceso, estudio previo del caso si existe (#1107 y
#1109 para Chaitén 2026-11-19; S206 y S208 para el MODIS diurno de Nevados de Chillán).

## Otras causas que pide la tarea, y cómo se miden

- **Fila del gránulo vecino**: la fila de MIROVA a más de 120 s de nuestra pasada. Ya visto en la lista: las 69 están
  a 0 a 2 s, así que se espera 0; se cuenta igual.
- **Pasada que no procesábamos** (día antes del encendido diurno): por construcción no entra en las 69 (el estudio las
  descartó con `es_pasada_diurna_descartada`). Se informa aparte cuántas alertas de MIROVA son, cuántas de 1 MW o más,
  y cuáles cubre el PR #1378, leyendo su rango en GitHub.

## Conteo de 1 MW o más

Se cuentan las D1 con alerta de MIROVA ≥ 1 MW y, de ellas, cuántas quedan en K7 o K4 (sin explicación desde el record).

## Verificador

Subagente en otro modelo (Sonnet), contexto limpio: recibe este preregistro, las rutas y la tabla final, reimplementa
la clasificación con código propio, escribe sus caminos de ruptura antes de abrir mi tabla, y lee la parte de
Tupungatito 2026-07-31 sin mi razonamiento.

## Agregado después del dato (post hoc)

(vacío al sellar)

### Agregado antes de abrir el gránulo de Tupungatito 2026-07-31 06:24 (Date: Sun, 20 Dec 2026 12:18:19 GMT)

Post hoc respecto del sello, pero escrito antes de leer el crudo. El M13 y el M15 de esa fecha ya no están en NODD
(conserva 91 días); se usan las bandas I de 375 m del mismo paso de NOAA-21 (I4 3,74 µm, I5 11,45 µm, GITCO) y la
banda día-noche (DNB, con luz de luna si la hay). Lectura del parche (8 píxeles de 750 m en -33,36 a -33,37,
-69,75 a -69,77) contra un entorno de 15 km:

- **Nube fina o borde de nube**: en el parche el I5 no es más tibio que el suelo despejado vecino (o es más frío) y la
  diferencia I4 - I5 es mayor que en el entorno despejado (la nube de hielo fina deja pasar más a 3,7 µm que a 11 µm);
  la DNB muestra nube sobre el parche o a su lado, o hay estructuras frías en el I5 adyacentes.
- **Contraste de superficie** (roca o suelo sin nieve): I4 e I5 los dos más tibios que el entorno con I4 - I5 parecida
  a la del suelo despejado; en la DNB el parche es más oscuro (roca) que la nieve; la forma sigue el relieve. Control:
  el mismo parche en otra pasada de esa noche (NOAA-20 05:42, si NODD la tiene).
- **Artefacto del sensor**: salto de uno o dos píxeles en I4 con I5 plano (destello SAA, S223), o franja a lo largo
  del barrido.
- Certeza: ALTA si dos líneas independientes coinciden (bandas y DNB, o bandas y otra pasada); MEDIA con una; BAJA si
  sólo descarta.
