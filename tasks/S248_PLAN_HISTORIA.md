# Rehacer una sola vez la historia medida con el método anterior

Escrito el 2026-12-28. Sólo lectura: no se tocó el repo, no se despachó nada, no se bajó nada de NASA. Datos de `origin/main` f7264cebb (18:50 UTC aprox.).
Al escribirlo, el PR 1524 (MODIS) seguía abierto. **Nada parte hasta que esté en main**: si no, MODIS habría que rehacerlo otra vez.
Guiones y salidas en esta carpeta: `inventario.py`, `tabla.txt`, `huecos.py`, `costo.txt`, `granulos.txt`, `etapas.txt`, `grupo_a.py`, `dias.py`.

## 0. Por qué hay que rehacerla

La serie quedó con dos formas de repartir el calor entre celdas y, en MODIS, con dos fondos. Cerca de una de cada cinco potencias VIIRS se mueve más de 10 % (D40).
En el gráfico eso se vería como un escalón el 28 de diciembre que no es del volcán.

## 1. Qué hay publicado con el método anterior (CONFIRMADO, `tabla.txt`)

Ningún record publicado trae todavía la marca `triangulos`: son todos del método anterior.

| Carpeta | Volcanes | Fechas | Records | MODIS noche / día | VIIRS 375 noche / día | VIIRS 750 noche / día |
|---|---|---|---|---|---|---|
| `data/mirova_equivalent` (los 11) | 11 | 2025-02-15 a hoy | 88.592 | 15.417 / 2.427 | 30.054 / 4.533 | 31.420 / 4.741 |
| `data/historia_atras` | 11 | 2024-01-01 a 2025-02-14 | 46.768 | 9.501 / 0 | 18.246 / 0 | 19.021 / 0 |
| `data/historia_34` | 42 | 2025-02-15 a 2026-11-02 | 291.368 | 59.667 / 59 | 114.812 / 1 | 116.828 / 1 |
| `data/sombra_34` | 42 | 2026-11-03 a hoy | 17.657 | 3.752 / 23 | 6.881 / 0 | 7.001 / 0 |

- El día de los 11 empieza el 2026-09-01. Antes hay 5 pasadas MODIS sueltas de junio y julio con el Sol cerca del horizonte.
- `data/mirova_equivalent` tiene además 2.843 records de abril de 2026 de 34 volcanes, del detector K. El sitio no los publica (`scripts/podar_sitio_pages.py`): no se rehacen.
- `sombra_codigo_mirova`, `guardia_k_*` y `_k_residuales_via` no son la serie publicada: no se rehacen.

**Se regenera solo en cada despliegue** (`pages-deploy.yml:117-134`): JSON recientes, `data/serie`, `data/archivo`, `data/marcas_preliminares.json` y los CSV de OVDAS (`scripts/build_ovdas_csv.js`).
OVDAS lee por clave y fecha de actualización: **toda la historia va a aparecer como actualizada**. Hay que avisar a quien llene la base (SOSPECHA: su programa todavía no existe).

**Hay que regenerar o revisar a mano:**
- `docs/alertas_perdidas_explicadas.json` (30 entradas; el inventario bloquea si falta una).
- Juzgadas: `experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json` (5) y `experiments/_s176_v375e_adopcion/sombra_pasadas_juzgadas_viirs.json` (4). Las diurnas VIIRS de Chillán ya aparecen con el método nuevo.
- `config/controles_datos_conocidos.json`: cada excusa caduca si el record cambia.
- `data/clasificacion_referencia`, `data/audit_continuous`, la comparación vía, K y MIROVA, y `frontend/experimental/radios/calor.json` (`scripts/radios_laboratorio.py`).
- `data/experimental_v2` es del laboratorio y tiene su propia serie: SIN DATO si conviene rehacerla.

## 2. Con qué se produjo y con qué hay que recalcular

| Tramo | Perfil que lo produjo | Records |
|---|---|---|
| 11, noche, 2025-02-15 a nov-2026 | `_s172_retro_paquete` | 72.988 |
| 11, día, 1-sep a 25-nov-2026 | `_s172_retro_s228dia` | 8.696 |
| 11, día VIIRS, 26-nov a 2-dic | `_s172_retro_s217dia` | 364 |
| 11, saturadas llevadas al techo | `_s172_retro_s218sat` | 32 |
| 11, MODIS de noviembre a versión definitiva | `_s172_retro_s219std` | 44 |
| 11, NRT vivo | `mirova_equivalent` | 6.468 |
| 42 | `_s172_retro_paquete` y `sombra_34` | 291.368 y 17.657 |

**Para los 11, `_s172_retro_paquete` NO sirve (CONFIRMADO).** Ya mide en grados y con el fondo nuevo, pero en su yaml tiene en `false`:
- `enable_daytime_modis` y `enable_daytime_viirs`: no produce el día. Se conservarían 11.701 records diurnos con el método viejo, mezclados con la noche nueva.
- `enable_v375_saturadas_al_techo`: las pasadas con lava saturada bajarían. Chillán 2026-12-03 19:42 pasaría de 116,74 a unos 44 MW (MIROVA: 113,55). Hay 60 pasadas con esa marca.
- `enable_via_clase_desde_centro_grilla`: la clase saldría desde el cráter. La decisión «sólo hacia adelante» de S216 quedó superada: el 2026-12-21 (ficha v1.337, PR 1392) toda la serie de los 11 pasó al centro de la grilla.

**Recomendado para los 11: un perfil nuevo en main**, por ejemplo `_s172_retro_s248`: `extends: mirova_equivalent` y sólo cambia `data_subdir`. Es la receta ya usada cuatro veces (S217 a S228) en ramas.
Produce día, techo, clase y cajas vigentes (Copahue, Cordón Caulle, Tupungatito) igual que el NRT. El nombre debe empezar con `_s172_retro_` por el control del flujo.

**Para los 42, `_s172_retro_paquete` SÍ sirve (CONFIRMADO):** sus interruptores son los de `sombra_34`, con el día y el techo apagados.
Para 2024 a feb-2025 de los 11, conviene también el perfil nuevo, por el techo: hoy `historia_atras` se calculó sin él y no hay marca que diga cuántas pasadas afecta (SIN DATO).

**Aqua, lo que no se puede recuperar.** Desde el 2026-12-28 está aprobado conservar la versión rápida de Aqua y guardar la definitiva al lado. Para fechas viejas la rápida ya no existe:
la historia de Aqua saldrá sólo con la definitiva, que calza menos con MIROVA (34 % contra 88 % de Terra, de noche). La serie de Aqua tendrá un cambio de versión a fines de diciembre. Hay que rotularlo.
- El recálculo debe terminar **antes** del primer día en que el NRT guarde la rápida, y no pisarla.
- SOSPECHA con plazo: NASA conserva la rápida unos 7 días. Si se quiere salvar del 21 al 27 de diciembre, es lo primero, hoy o mañana. Los recortes de `experiments/_s248_aqua_rapida` son sólo de esa prueba.

**Regla «el Standard no da vuelta una alerta del NRT».** Vive en `pipeline/store.py:736-770` y un reproceso en carpeta propia no pasa por ella.
Hoy ningún record de los 11 trae `standard_alternativo`, así que no hay alertas retenidas por esa regla que perder (CONFIRMADO, 0 en los 11 archivos).
Quedan 26 records MODIS con versión rápida: 11 de hoy, 11 del 11-dic y 4 del 20-dic; los 15 viejos marcan 0 MW.

## 3. Lo que NASA no entrega

- CONFIRMADO: 31-jul y 1-ago de 2024, archivos dañados en NASA (fallaron igual en 9 máquinas durante 12 horas, nota S244). Es el único hueco total en los 11 desde 2024. La ventana ya lo salta (`scripts/cola_historia.py`, `VENTANA_2024`).
- Días sin ningún record de un satélite en los 11 (`huecos.py`): Terra 39 (26 son el cese, desde el 2-dic-2026), Aqua 9, NOAA-20 4, NOAA-21 7, Suomi NPP 102 (56 desde el 2-nov-2026). Que sean cortes del satélite y no fallas nuestras: SOSPECHA.
- Un trozo con un archivo malo no se sube: se pierden 20 días, no uno. Por eso hay que relanzar los rojos y, si repiten, partir la ventana.

## 4. Costo real (CONFIRMADO, `costo.txt`)

| Corrida | Qué | Horas por volcán-año |
|---|---|---|
| 52168601576 | 12 volcanes, 2024, noche: 252 trozos, 111,0 h de trabajo en 18,7 h de reloj | 8,3 |
| 52039973071 | 10 de los 11, 2024, noche | 8,4 |
| 51823305836 y 51823334139 | 10 preliminares, noche | 8,5 y 10,5 |
| 49618672733, 50721764130, 50846251001 | los 11, **día y noche** | 18,7, 20,2 y 21,4 |

El día y la noche juntos cuestan 2,4 veces la noche.

**Un gránulo, todos los volcanes.** Una misma imagen cubre 4,9 de los 11 volcanes y 14,1 de los 42 (`granulos.txt`). Hoy se baja de nuevo para cada uno. En los registros del piloto la bajada ocupa 60 % del tiempo.
Compartiéndola se ahorraría cerca de 48 % en los 11 y 56 % en los 42 (SOSPECHA: cálculo, no medición), y las bajadas a NASA caerían unas 5 y 14 veces, que es lo que más protege al NRT.
**Exige código nuevo**: `run_pipeline.py:201` guarda los archivos por volcán y día. Existe el precedente `scripts/reproc_brazos.py`, que ya los comparte entre perfiles, no entre volcanes. También cambian el planificador y el control por trozo.

**Más trabajos a la vez.** No exige código: basta subir `max-parallel` de 6 a 8 (25 % menos de reloj, cero menos de trabajo). Las 72 corridas del NRT que coincidieron con reprocesos de 6 terminaron bien, con mediana de 7 minutos, igual que sin reproceso; una llegó a 46.
Pero con 4 a la vez NASA ya falló en 11 de 49 trabajos (S231). Recomiendo quedarse en 6 y no correr dos reprocesos juntos.

## 5. Grupo a de 2024

52.477 records de 12 preliminares, todos sin las marcas nuevas (`grupo_a.py`; código 0af1e0d51). **No publicarlo**: estrenaría un año con el método que se está reemplazando.
Sirve para una cosa: comparar el mismo volcán y noche antes y después, y como lista de pasadas esperadas. Se guarda hasta terminar la etapa 6 y ahí se borra, con el sí de Nicolás.
El día histórico de enero a agosto de 2026 (`C:\vrp-trabajo\temporales\s231\diahist_antes_sep`, 25.609 records) también es del método viejo: sirve sólo de comparación.

## 6. Propuesta por etapas

| Etapa | Qué | Records | Trabajo | Reloj con 6 |
|---|---|---|---|---|
| 0 | Preparar (código y pruebas) y piloto corto | | | |
| 1 | Los 11, 1-sep a 28-dic-2026, día y noche | 23.269 | 72 h | 12 h |
| 2 | Los 11, 1-ene a 31-ago-2026 | 27.892 | 148 h con día, 62 h sólo noche | 25 o 11 h |
| 3 | Los 11, 15-feb a 31-dic-2025, noche | 37.357 | 82 h | 14 h |
| 4 | Los 11, 2024 a feb-2025, noche | 46.768 | 105 h | 18 h |
| 5 | Los 42, feb-2025 a hoy, noche | 308.747 | 705 h (unas 310 compartiendo imágenes) | 119 h (unas 52) |
| 6 | Los 42, 2024, y recién después 2023 y 2022 | nuevos | 423 h por 2024 | 71 h |

Etapas 1 a 4: unos 2,5 a 3 días corridos. La etapa 5 pide 5 días como está hoy; por eso el código para compartir imágenes se escribe mientras corren las primeras.

**Etapa 0, código que falta (CONFIRMADO leyendo los guiones).** Va en un PR con pruebas antes y verificador:
1. Perfil `_s172_retro_s248` y su prueba de que resuelve igual que producción salvo la carpeta.
2. `experiments/_s180_reemplazo_via/plan_trozos_historia.py` y `unir_trozos.py` aceptan sólo `_s172_retro_paquete`: agregar el nuevo.
3. El reemplazo. **Ninguna pieza sirve tal cual**: `reemplazar_ventana_via` nunca pisa un record de la vía (y todos lo son), y `armar_historia_atras.py:157` y `aplicar_historia_34.py` dejan ganar a lo que ya estaba. Partir de `experiments/_s222_copahue_circulo_aplicar/aplicar_copahue_v750.py`, todo o nada.
   Reglas: sólo entra un record con `triangulos` en grados (y `fondo` de vecinas en MODIS); no pisa uno que ya las trae; no pisa la rápida de Aqua; una escena no medida no borra una alerta medida, se lista; lo que no vino se conserva y se informa; un día sin dato previo no se agrega sin decirlo.
4. `scripts/cola_historia.py`: queda en pausa. Sus pasos cambian a este orden, y 2024_a se repite.
5. Piloto: Láscar y Chillán, 10 días, comparado celda por celda con lo que escribió el NRT nuevo en días comunes. Deben ser iguales salvo la versión del archivo.

**Comando de cada etapa** (después del sí):
`gh workflow run reproc-historia-via.yml -f profile=_s172_retro_s248 -f volcanoes=<los 11> -f ventanas=2026-09-01:2026-12-28 -f max_days=20`
Luego `gh run download`, unir, ensayo del reemplazo y `aplicar-reemplazo.yml` con tag `pre-s248-historia-<etapa>`. Ese flujo regenera sobre el main del momento y no choca con el NRT. Los archivos de la corrida vencen a los 30 días.

**Control antes de reemplazar.** Regla escrita y sellada antes de mirar resultados:
- Cobertura: toda pasada publicada tiene su par, salvo las listadas con causa. Sin trozos rojos.
- Contra lo publicado: `scripts/inventario_alertas_reemplazo.py`. Ninguna alerta perdida sin explicación; en 1 MW o más se mira la imagen de MIROVA.
- Contra MIROVA: `scripts/banco_paridad.py`, antes y después, por sensor y por día o noche. Ninguna alerta de MIROVA de 1 MW o más que hoy se publica se pierde; las cifras iguales suben cerca de lo ya medido (VIIRS de noche 89 a 96 %, Terra de noche 88 %); las publicadas con MIROVA en 0 no aumentan. Para 2024 y 2025, el archivo público de MIROVA, que no trae a Tupungatito.
- Los 42 no tienen referencia: sólo se comparan consigo mismos, con las clases de las marcas y con un mapa de las que aparecen. Es la etapa con menos respaldo.
- Después: sitio en vivo, CSV de OVDAS y `controles-datos.yml`.

**Vuelta atrás.** Cada etapa es un commit de datos con tag previo: se vuelve restaurando desde el tag sólo la ventana de esa etapa, con el mismo guion. **No con `git revert`**: el NRT escribe cada hora en esos archivos y se borrarían noches nuevas.

**Peso.** `historia_34` son 573 MB de JSON y el repo ya pesa unos 15 GB: publicar la etapa 5 en una sola entrega, no por volcán.

## 7. Decisiones de Nicolás

1. Aprobar el recálculo y el reemplazo de datos publicados (A45), por etapa. Recomiendo sí a la 1 y ver el resultado antes de la 2.
2. Etapa 2, ¿con día? Recomiendo **calcularlo** (86 h más) para no repetir la bajada, y decidir aparte si se publica: antes dio DETIENE, por alertas MODIS que siguen sin explicación (D39).
3. Aqua: aceptar la historia con la versión definitiva y rotular el cambio. Y si se rescata la rápida de los últimos 7 días, que tiene plazo.
4. Etapa 5: ¿esperar el código que comparte imágenes? Recomiendo sí.
5. Avisar a OVDAS antes de la etapa 1.
6. Mantener la cola en pausa hasta terminar la 4, y borrar el grupo a al final.
7. El permiso de NASA vence el 2027-01-22: renovarlo antes de la etapa 5.
