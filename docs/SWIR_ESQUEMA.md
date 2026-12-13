# Esquema de los datos de la capa SWIR: `data/swir/<Volcan>/escenas.json` (versión `swir-escenas-v1`)

Contrato entre el orquestador (`swir/correr.py`), el registro (`swir/registro.py`) y la página (`frontend/swir.html`).
S216, tarea del 2026-12-09. La prueba `tests/test_swir_esquema_s216.py` exige que cada campo que el
código escribe esté aquí y que el vocabulario de advertencias del piso B coincida con el del detector.

**Qué es cada piso.** El piso A replica el algoritmo SWIR de MIROVA (Massimetti et al. 2020, DOI 10.3390/rs12050820).
El piso B es experimental y no es MIROVA (Layana et al. 2020, DOI 10.3390/rs12101589, adaptado a proceso automático).
Ninguno de los dos es el VRP en MW de la vista principal, y la vista principal no lee estos archivos.

## Documento

| Campo | Qué es |
|---|---|
| `esquema` | siempre `"swir-escenas-v1"` |
| `volcan` | nombre del volcán en `volcanoes.yaml` |
| `generado_utc` | hora de la última escritura, ISO 8601 con Z |
| `escenas` | lista de escenas ordenada por `fecha_utc`, una por toma física |
| `prueba` | opcional, sólo en ejemplos de `tests/fixtures/swir/`: la página muestra «DATOS DE PRUEBA». El código real nunca lo escribe |

## Escena

| Campo | Qué es |
|---|---|
| `id_escena` | identificador del proveedor: nombre del producto S2 L1C sin `.SAFE`, o `LANDSAT_PRODUCT_ID` |
| `plataforma` | `Sentinel-2A/B/C`, `Landsat-8`, `Landsat-9` |
| `sensor` | `MSI` u `OLI` |
| `fuente` | `earth-search` (S2) o `usgs-m2m` (Landsat) |
| `nivel` | `L1C`, `L1TP` o `L1GT` |
| `categoria` | Landsat `T1`, `T2` o `RT`; S2 `null` |
| `fecha_utc` | hora de paso sobre la tesela (S2, del STAC) o de adquisición (Landsat), ISO 8601 con Z. Ojo: MOUNTS fecha S2 por el inicio de la toma, que va en el nombre del producto y en el sur de Chile es unos 16 minutos antes |
| `pixel_m` | 20 (S2) o 30 (Landsat) |
| `caja` | `crs`, `semilado_km`, `centro_lat`, `centro_lon`: cuadrado de 2 × `semilado_km` centrado en el punto de `volcanoes.yaml` |
| `calidad` | `pix_total`, `pix_validos`, `pix_saturados`, `frac_nube_caja` (fracción de los válidos con nube, redondeada hacia arriba a 4 decimales: un solo píxel nublado da al menos 0,0001 y el cero de la caja deja de ser limpio; en Landsat cuenta nube del QA_PIXEL, bit 3, o cirro, bit 2, y en Sentinel-2 la nube opaca o el cirro de MSK_CLASSI; `null` si el producto no trae máscara), `metodo_nube` (desde S217, decisiones 3 y 4 del acta de la ronda 14; registros anteriores: redondeo común y, en Landsat, sólo el bit 3) |
| `piso_a` | bloque del piso A, o `null` si la caja no tuvo ningún píxel con dato |
| `piso_b` | bloque del piso B, o `null` si `piso_a` es `null` |
| `error` | `null`, o el motivo por el que no hay dato (sin URLs) |

**Sin dato contra cero (A7).** `piso_a: null` con `error` dice «no se miró»; `piso_a.n_pix_alerta: 0` dice «se miró y
no hubo alerta». El registro rechaza un conteo con error y un `null` sin error. Una escena que falló al leerse no se
registra: se reintenta al día siguiente mientras siga en la ventana.

**Una toma, una escena.** Landsat: satélite, path y fecha (sin la fila WRS: dos filas vecinas que cubren la caja son la
misma toma, y gana la que cubre más). Sentinel-2: misión e inicio de la toma (sin la tesela: la misma toma vista desde otra tesela es la misma escena). La versión definitiva T1 o T2
reemplaza a la RT; una baseline nueva de S2 reemplaza a la vieja; nunca al revés.

## Bloque `piso_a` (réplica de Massimetti et al. 2020)

| Campo | Qué es |
|---|---|
| `metodo`, `version` | `"massimetti2020"`, entero |
| `n_pix_paso1` | píxeles que pasan alguna prueba α, β, S o γ (Ec. 1 a 4) |
| `n_pix_alerta` | píxeles calientes tras el paso 3 (Ec. 6 y 7): el equivalente de `NPixHot` de MIROVA y `S2Pix` de MOUNTS |
| `n_cumulos` | cúmulos que conservan al menos un píxel |
| `area_caliente_m2` | `n_pix_alerta` × área del píxel |
| `ti_suma`, `ti_max` | suma y máximo del índice térmico TI = ρ8a + ρ11 + ρ12 (Ec. 5) de los calientes |
| `centroide_lat`, `centroide_lon` | centro geométrico de los calientes (`null` sin alerta) |
| `dist_crater_km` | distancia del centroide al punto del volcán en `volcanoes.yaml` (el centro de la caja) |
| `pixeles` | hasta 200 `[lat, lon, ti, etiqueta]`, por TI descendente; etiqueta `beta`, `alfa`, `s` o `gamma` |

## Bloque `piso_b` (experimental, no es MIROVA)

| Campo | Qué es |
|---|---|
| `metodo`, `version` | `"layana2020_adaptado"`, entero. `version` 1 hasta S220: en Landsat 8 la banda 10 se corregía restando 0,29 W m⁻² sr⁻¹ µm⁻¹ (doble corrección en Colección 2); `version` 2 desde S221, sin esa resta. Sólo cambian los valores de `tir` de Landsat 8 (radiancia, temperatura y flujo; la detección no). El flujo diario no relee escenas ya registradas: conviven las dos versiones |
| `experimental`, `rotulo` | siempre `true` y `"No es MIROVA"` (el registro rechaza otra cosa) |
| `mascara_partida` | `"piso_a"`: los candidatos son los píxeles finales del piso A (divergencia propia) |
| `swir1`, `swir2` | por banda: `n_pix`, `radiancia_w_m2_sr_um` (suma del exceso sobre los píxeles térmicos), `mu`, `sigma`, `k` (3, Ec. 10). `null` en los valores que no se pudieron medir |
| `tir` | sólo Landsat: `n_pix`, `radiancia_w_m2_sr_um`, `tb_max_k`, `flujo_radiativo_mw`, `mu`, `sigma`, `k` (2, Ec. 33); `null` en S2 |
| `n_pix_dudosos_planck` | píxeles medidos cuyo exceso en SWIR1 supera al de SWIR2 sin saturación (posible reflejo). `null` si las bandas SWIR no se midieron (sin radiancia, sin fondo o ningún candidato del piso A medible): no es 0 |
| `advertencias` | lista de palabras del vocabulario de abajo |

### Vocabulario de advertencias del piso B

| Advertencia | Qué significa | Cómo se lee |
|---|---|---|
| `sin_candidatos_piso_a` | el piso A no dejó píxeles calientes | cero medido |
| `candidatos_sin_dato` | algún candidato tiene una banda sin dato | la suma es un mínimo |
| `candidatos_bajo_nube` | candidatos bajo nube, excluidos de la medición | la suma es un mínimo; un cero es dudoso |
| `sin_fondo` | no hubo píxeles de fondo para μ y σ | sin dato (valores `null`) |
| `sin_mascara_nube` | el producto no trae máscara de nube | un cero es dudoso |
| `nube` | hay nube en la caja | un cero es dudoso |
| `saturado` | algún píxel térmico está saturado | la radiancia es un mínimo |
| `reflejo_posible` | exceso SWIR en píxeles con NIR muy alto | medida dudosa |
| `reflejo_posible_planck` | hay píxeles con `n_pix_dudosos_planck` | medida dudosa (sobre nieve la marca no separa calor de reflejo) |
| `descartado_planck` | sólo si se enciende el descarte (apagado por defecto) | la suma es un mínimo |
| `sin_radiancia` | el lector no entregó radiancia | sin dato |
| `tir_sin_k1_k2` | el MTL no trae K1 y K2 de la banda 10 | sin dato en el TIR |
