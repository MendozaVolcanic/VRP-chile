# S230: Los Venados y Trahuilco junto al cráter, El Azufral y Las Sopas (Puyehue Cordón Caulle, VIIRS 375 nocturno)

Laboratorio, perfil experimental: no cambia la detección ni lo publicado. Sesión hija de S230, 2026-12-20.
Preregistro: `D:\vrp-trabajo\temporales\s230\caulle\PREREGISTRO.md`, commit c0d67f8bf de la rama de corrida
`s230-caulle-venados-nodd` (no va a main), sellado antes de bajar un solo dato medible. Recortes: run 50614949356 de
GitHub Actions (NODD, sin token). Todas las cifras salen de `scripts\cifras.py` (`cifras_salida.txt`); ninguna está
transcrita a mano. Hecho por Claude Opus 5.5; verificador limpio en Claude Sonnet (sección final).

## En una pantalla

1. **Los Venados no se ve desde VIIRS 375 de noche.** En tres meses (92 noches, 272 pasadas válidas) no supera el piso
   de ruido ninguna noche, y su promedio de tres meses queda dentro del ruido de los discos de control: en la medida
   preregistrada, más frío que su entorno (-0,037 MW, sobre sólo el 17 % de los controles).
2. **No hay evidencia de que sea la zona más caliente; tampoco de lo contrario.** El único campo con una señal es
   Las Sopas en la medida sin el entibiamiento parejo (`vrp_corr_mw`: sobre el 98 % de sus controles con todas las
   pasadas, 92 % con cenit < 40°), la misma pista que dejó S223; El Azufral queda en 89 % y Los Venados en 74 %, el
   más bajo de los tres. Comparados entre sí contra la vara correcta, ninguno se distingue de otro. Sólo el cráter
   2011-2012 sale con claridad, y por mucho.
3. **Sensibilidad:** con unos 0,13 MW persistentes más de lo que muestra (medida preregistrada), o 0,007 MW en
   `vrp_corr_mw`, el promedio de Los Venados quedaría justo en el P95 de sus controles, es decir, se marcaría la mitad
   de las veces; para marcarlo 8 de cada 10 veces harían falta unos 0,17 y 0,014 MW (cálculo del verificador,
   `verificador\mio*.py`). El control positivo de 0,5 MW sube el promedio exactamente 0,500 MW: prueba que la suma y la
   cadena de cálculo funcionan, no que un foco real de ese tamaño se vea igual contra el fondo.
4. **«Más caliente» no es lo que mide el satélite.** Una fumarola de 96 °C de pocos metros en un píxel de 375 m casi
   no cambia su radiancia. Lo que el satélite puede ordenar es potencia radiada por todo el campo; para la pregunta de
   temperatura hace falta terreno o un sensor de 90 a 100 m.
5. **Sentinel-2 (encargo adicional): 0 píxeles NHI en 339 tomas de dos años** en las cinco zonas y en los controles,
   con el control positivo de Villarrica marcando lava. Es lo esperable: de día, a 1,6 y 2,2 µm, un suelo a 96 °C
   emite entre cuarenta y miles de veces menos de lo que refleja del sol; el NHI sólo ve cientos de grados.
6. El producto NODD reproduce lo que S223 midió con el L1B de NASA (correlación noche a noche 0,97 a 0,99 en las tres
   áreas viejas, pisos iguales al 2 %), así que las cinco áreas quedan en la misma vara.

## Por qué se mide así

MIROVA y la vía publican un número sólo cuando algún píxel cruza su umbral; un campo geotermal débil vale 0 casi todas
las noches. Aquí se mide todas las noches el exceso de radiancia a 3,74 µm de cada área sobre su entorno inmediato (un
anillo de 0,75 a 3,0 km de su borde), con o sin alerta, y se compara con la misma medida en discos del flanco del mismo
tamaño y sin calor conocido. Lo que el área tiene por sobre esos discos es calor que el sensor ve aunque ningún umbral
lo marque (método de `experiments/_s223_pcc_vrp_areas/METODO.md`, sin cambios salvo los declarados aquí).

Dos medidas, las mismas de S223:
* `vrp_mw` (preregistrada): suma de Wooster del exceso de radiancia I4 sobre la mediana del anillo.
* `vrp_corr_mw`: lo mismo, pero restando lo que I5 (11,45 µm) predice para I4. Un suelo apenas más tibio o más frío que
  su entorno (por altura, pendiente, tipo de roca o inercia térmica) mueve I4 e I5 juntos y aquí se cancela; un calor
  concentrado en una fracción chica del píxel (fumarolas, suelo caliente) sube I4 mucho más que I5 y queda. Para un
  campo geotermal, ésta es la medida físicamente más pertinente.

## Datos

* VIIRS 375 m, I4 e I5, NOAA-20 y NOAA-21, las 276 pasadas nocturnas de Cordón Caulle que tiene la vía (records de
  `data/mirova_equivalent/PuyehueCordonCaulle.json`, origin/main), noches del 2026-09-13 al 2026-12-13, la misma
  ventana de tres meses de S223 (S223 tenía 272).
* Fuente: los SDR de NOAA en NODD (AWS, anónimo), leídos en Actions con el lector de S225 sin cambios, caja de ±17 km
  alrededor de Las Sopas (42 MB en total). POR QUÉ: los recortes L1B de S220 y S223 se borraron del disco el
  2026-12-20, y NODD no gasta el token del NRT. La geolocalización de NOAA se corrió a la de NASA con el desplazamiento
  medido en S225 (NOAA-20, 71 m al este y 31 m al norte; NOAA-21, 19 m al este); sin esa corrección los veredictos son
  los mismos (abajo).
* **Identidad con S223** (regla 6 del preregistro, `linea_base.py`): en el cráter, El Azufral y Las Sopas, la
  correlación de Spearman noche a noche contra el L1B de S223 es 0,994, 0,974 y 0,987 (`vrp_mw`) y 0,993, 0,988 y
  0,969 (`vrp_corr_mw`); los pisos P95 quedan entre 0,98 y 1,01 veces los de S223; las noches sobre el piso coinciden
  (19 y 19 en el cráter; 3 contra 2 en El Azufral; 5 contra 7 en Las Sopas con `vrp_corr_mw`). Producto aceptado.
* Cobertura: El Azufral, Las Sopas, Los Venados y el cráter se miden en 270 a 276 pasadas; Trahuilco, a 9,4 km de
  Las Sopas, en 243. De sus 33 pasadas perdidas, 8 son porque el recorte no alcanza a su anillo y 25 porque el disco de
  0,3 km no contiene el centro de ningún píxel (en las válidas tiene 1,3 píxeles en promedio: Trahuilco está al límite
  de lo que VIIRS 375 resuelve). Los Venados tiene píxeles en las 276 pasadas (5,4 en promedio). Las 92 noches tienen
  dato en las cinco áreas.
* Nota de geometría: Los Venados está a 3,87 km de Las Sopas (no 2,9 km), a 7,19 km del cráter y a 8,38 km de El
  Azufral; con su anillo llega a 7,5 km de Las Sopas, dentro del recorte en todas las pasadas útiles. Los controles por
  radio son los de S223 (22, 105, 127) más 119 de 0,6 km y 152 de 0,3 km de la misma malla.

## Resultado por área

Promedio de tres meses («apilado», todas las pasadas válidas), su posición entre los promedios de los discos de
control del mismo radio, y la serie noche a noche (máximo por noche) contra el piso P95 de los controles. «SOBRE EL
RUIDO APILADO» exige quedar sobre el 95 % de los controles. Entre paréntesis, sólo pasadas con cenit < 40°.

**`vrp_mw` (preregistrada)**

| Área | Radio | Noches sobre el piso (de 92) | Piso P95 de una noche | Promedio 3 meses | Controles bajo el área | Veredicto |
|---|---|---|---|---|---|---|
| Cráter 2011-2012 | 2,2 km | 19 | 5,05 MW | +1,550 MW | 100 % (100 %) | SOBRE EL RUIDO APILADO |
| El Azufral | 0,85 km | 3 | 0,84 MW | +0,052 MW | 52 % (67 %) | DENTRO DEL RUIDO |
| Las Sopas | 0,5 km | 3 | 0,30 MW | -0,068 MW | 5 % (4 %) | DENTRO DEL RUIDO |
| **Los Venados** | 0,6 km | **0** | 0,42 MW | **-0,037 MW** | **17 % (14 %)** | **DENTRO DEL RUIDO** |
| Trahuilco | 0,3 km | 5 | 0,12 MW | +0,017 MW | 83 % (92 %) | DENTRO DEL RUIDO |

**`vrp_corr_mw` (sin el entibiamiento parejo de I4 e I5)**

| Área | Noches sobre el piso (de 92) | Piso P95 de una noche | Promedio 3 meses | Controles bajo el área | Veredicto |
|---|---|---|---|---|---|
| Cráter 2011-2012 | 6 | 1,70 MW | +0,277 MW | 100 % (100 %) | SOBRE EL RUIDO APILADO |
| El Azufral | 6 | 0,28 MW | +0,019 MW | 89 % (90 %) | DENTRO DEL RUIDO |
| Las Sopas | 5 | 0,10 MW | +0,011 MW | 98 % (92 %) | SOBRE EL RUIDO sólo con todas las pasadas |
| **Los Venados** | **0** | 0,15 MW | **+0,005 MW** | **74 % (77 %)** | **DENTRO DEL RUIDO** |
| Trahuilco | 3 | 0,04 MW | +0,002 MW | 76 % (81 %) | DENTRO DEL RUIDO |

Por azar, con un piso P95, un área sin calor sale sobre el piso unas 5 de cada 100 noches (unas 4 o 5 de 92). Los
Venados sale 0 veces en las dos medidas: no sólo no muestra calor, queda algo más fría que lo esperable. Las noches de
El Azufral, Las Sopas y Trahuilco sobre el piso (3 a 6) están en lo que da el azar.

Figura: `D:\vrp-trabajo\temporales\s230\caulle\fig_serie_cinco_areas.png` (serie por noche de las cinco áreas en las
dos medidas, con el piso; rojo, noche despejada según la imagen; gris, nublada).

**Contraste de temperatura de brillo promedio respecto del anillo** (`apilado.py`, medias de tres meses): cráter
+1,09 K en I4 y +0,97 K en I5; El Azufral +0,31 y +0,14 K; Las Sopas -0,87 y -1,06 K; **Los Venados -0,40 y -0,46 K**;
Trahuilco +0,44 y +0,46 K. En Los Venados, I4 e I5 bajan lo mismo: es un suelo algo más frío que su entorno en las
dos longitudes de onda, que es la firma de una diferencia de superficie (altura, pendiente, cubierta, emisividad), no
la de un calor concentrado, que subiría I4 bastante más que I5. Cuál de esas causas es, no se midió (SOSPECHA: la
altura, como en Las Sopas en S223; el DEM de S223 se borró con los recortes).

## ¿Es Los Venados la zona más caliente? Respuesta y certeza

**No se puede sostener con VIIRS 375 nocturno, y los datos no apuntan en esa dirección.**

* Los Venados no se distingue de un trozo cualquiera de flanco sin calor (veredicto preregistrado: DENTRO DEL RUIDO en
  las dos medidas y en los dos conjuntos de pasadas).
* Contra El Azufral y Las Sopas no se distingue (abajo, comparación calibrada): las diferencias entre Los Venados y
  cada uno son del tamaño de las que hay entre dos discos de flanco cualesquiera.
* El único lugar del sistema que el satélite ve irradiar de noche, con certeza, es el cráter 2011-2012: su promedio
  queda sobre el 100 % de sus controles en las dos medidas, y la diferencia con Los Venados está fuera de todo lo que
  dan los pares de control.
* Control positivo (regla 5): se sumaron 0,5 MW parejos a los píxeles de Los Venados en cada pasada; el promedio
  subió de -0,037 a +0,463 MW (`vrp_mw`) y de +0,005 a +0,505 MW (`vrp_corr_mw`), exactamente 0,500 en ambas, y el
  veredicto pasó a SOBRE EL RUIDO APILADO (100 % de los controles). Es una prueba de la cadena de cálculo (la suma es
  lineal), no de la sensibilidad a un foco real subpíxel. Le faltan 0,126 MW persistentes en `vrp_mw` y 0,007 MW en
  `vrp_corr_mw` para llegar al P95 de sus controles (se marcaría la mitad de las veces; 0,17 y 0,014 MW para 8 de cada
  10, según el verificador).
* Por mitades de la ventana (verificador, SOSPECHA de señal temporal débil): Los Venados -0,012 MW en la primera mitad
  y -0,062 MW en la segunda; un sitio persistentemente más frío que su entorno, sin cambio de veredicto.

Qué quiere decir eso en el terreno: lo que VIIRS deja descartado es que Los Venados irradie, en promedio y por sobre
su entorno, unas décimas de MW como lo hace el cráter. No descarta una fumarola muy caliente de pocos metros: 96 °C
(Dorsch 2003) sobre unos pocos metros cuadrados es una fracción ínfima de un píxel de 0,14 km². La temperatura máxima
de una fumarola y la potencia radiada de un campo son dos preguntas distintas; el satélite sólo responde la segunda.

## El placebo falló y la comparación preregistrada quedó SIN CALIBRAR

La regla 2 del preregistro comparaba Los Venados con cada área contra el 0, con un intervalo por remuestreo de noches.
El placebo (regla 4) hizo lo mismo entre 200 pares de discos de control sin calor: «se distinguieron» entre el 60 y el
75 % de los pares con `vrp_mw` y entre el 26 y el 44 % con `vrp_corr_mw`, muy por encima del 10 % tolerado. Por eso,
como estaba escrito, los veredictos de la regla 2 van rotulados SIN CALIBRAR y no se usan: por ejemplo, la regla 2 daba
«AZUFRAL SUPERA A VENADOS» (-0,089 MW, intervalo -0,124 a -0,053) y «VENADOS SUPERA A SOPAS» (+0,032, intervalo +0,015
a +0,051) en `vrp_mw`, y el placebo muestra que diferencias así aparecen entre dos sitios sin calor.

Por qué falla: cada sitio tiene un desvío propio y persistente contra su anillo (altura, pendiente, suelo, nieve) que
se repite todas las noches; remuestrear noches no lo toma como ruido. La vara correcta es cuánto difieren entre sí dos
sitios sin calor.

**Cambio declarado 1 (post hoc, después de ver el placebo; `comparar_calibrado.py`).** La diferencia Los Venados menos X
se compara con las diferencias de todos los pares (control de 0,6 km, control del radio de X), en las mismas pasadas.
Resultado con todas las pasadas, en total:

| Par | `vrp_mw`: diferencia | Pares de control P5 a P95 | Veredicto | `vrp_corr_mw`: diferencia | P5 a P95 | Veredicto |
|---|---|---|---|---|---|---|
| Venados - El Azufral | -0,089 | -0,211 a +0,205 | NO SE DISTINGUEN | -0,013 | -0,029 a +0,027 | NO SE DISTINGUEN |
| Venados - Las Sopas | +0,032 | -0,107 a +0,111 | NO SE DISTINGUEN | -0,005 | -0,017 a +0,016 | NO SE DISTINGUEN |
| Venados - Trahuilco | -0,056 | -0,099 a +0,101 | NO SE DISTINGUEN | +0,004 | -0,015 a +0,014 | NO SE DISTINGUEN |
| Venados - cráter | -1,587 | -0,979 a +0,195 | CRÁTER SUPERA A VENADOS | -0,271 | -0,118 a +0,102 | CRÁTER SUPERA A VENADOS |

Por km² y con cenit < 40° los veredictos contra los tres campos son los mismos; contra el cráter, por km² en
`vrp_corr_mw` tampoco se distinguen (el cráter reparte su exceso en 15 km²). Detalle en
`medir_corr\comparar_calibrado_salida.txt`.

## Sensibilidad y controles

* Sin la corrección de geolocalización (`medir_sin`): Los Venados -0,033 MW, sobre el 18 % de los controles; las
  otras áreas cambian en la segunda cifra decimal o menos y ningún veredicto cambia.
* Cobertura pareja: las cinco áreas tienen dato las 92 noches; las pasadas válidas por área van de 243 (Trahuilco) a
  276; el recorte cubre al menos 16,6 km alrededor de Las Sopas en el 95 % de las pasadas (mínimo 4,3 km en una pasada
  de borde de gránulo, que la regla de cobertura de S223 descarta para las áreas que no alcanza).
* Control de sentido del cráter contra la vía y MIROVA (de `medir.py`, igual que S223): 43 noches con alerta del
  cráter; el cráter queda sobre el piso en 17 (vía) y 18 (MIROVA) de ellas, con `vrp_mw`.

## Encargo adicional: píxeles NHI de Sentinel-2 por zona (2025-01 a 2026-12)

Pedido por S230 a partir de una lámina con un mosaico de recortes Sentinel-2 por fecha con los píxeles «calientes»
pintados por intensidad. Preregistro: `s2\PREREGISTRO_S2.md` (commit e917e51cb de la rama de corrida, escrito con 14 de
339 escenas bajadas). Código en `s2\codigo\`.

**Resultado: 0 píxeles NHI en las 339 tomas** (Sentinel-2 A, B y C, L1C, del 2025-01-02 al 2026-12-18), en toda la caja
de 14 × 14 km que contiene las cinco zonas: ni en el cráter 2011-2012, ni en El Azufral, Las Sopas, Los Venados o
Trahuilco, ni en los 64 discos de control del flanco. Veredicto preregistrado: SIN SEÑAL NHI en las cinco zonas
(`s2\decision.json`). Escenas despejadas por zona (menos del 10 % con nube según la máscara de ESA): cráter 130,
El Azufral 163, Las Sopas 152, Los Venados 156, Trahuilco 135.

**Por qué era lo esperable** (`s2\codigo\planck_swir.py`, `s2\planck_swir_salida.txt`). Sentinel-2 pasa de día y en
B11 (1,61 µm) y B12 (2,19 µm) mide sobre todo luz solar reflejada: con reflectancia 0,1 a 0,3 y sol a 40°, 6,0 a 18,1
W m⁻² sr⁻¹ µm⁻¹ en B11 y 2,1 a 6,4 en B12. Un suelo entero a 96 °C emite 0,0003 en B11 y 0,044 en B12; a 400 °C, 19
y 137. El NHI marca lo que tiene cientos de grados en una parte apreciable de un píxel de 20 m (lava, domo
incandescente, incendio). Las fumarolas de los campos geotermales hierven a ~90 a 96 °C: el NHI no las puede ver, y su
silencio no dice nada sobre cuál campo es más caliente. Que el cráter 2011-2012 tampoco aparezca dice que en estos dos
años no hubo superficie incandescente expuesta en él; su calor residual sí lo ve VIIRS de noche (primera parte).

**Cuán lejos del umbral** (`s2\codigo\margen_nhi.py`, `s2\margen_salida.txt`, sólo píxeles con B12 > 2 W m⁻² sr⁻¹ µm⁻¹,
la prueba de radiancia común a las dos clases): el máximo de NHI_SWIR en cada zona, escena despejada por escena, tiene
mediana entre -0,43 y -0,59 y nunca pasa de -0,26 (el umbral es 0); NHI_SWNIR, mediana -0,51 a -0,67. La única vez
que un índice pasó de 0 fue NHI_SWNIR en Los Venados (+0,17, una escena), en un píxel que no cumple las otras pruebas
del NHI (SOSPECHA: nieve o nube, que suben B11 sobre B8A). Sin las sombras profundas (DN + offset < 0, radiancia
negativa) aparecen índices mayores que 1, que la prueba de B12 descarta.

**Controles.**
* Positivo: el mismo código sobre el lago de lava de Villarrica el 27 y el 28-nov-2026 marca 6 y 2 píxeles (baja-media),
  todos juntos en el cráter, en fechas en que el detector SWIR del repo marcó 6 y 3
  (`s2\fig_control_villarrica.png`). El código ve calor de lava cuando lo hay.
* Identidad de reglas: la sesión de series SWIR y NHI de S230 tiene el mismo NHI (clases exclusivas copiadas del código
  GEE de la herramienta NHI v1.5, Genzano et al. 2020) verificado por un Sonnet limpio; su función `clases()`, aplicada
  tal cual a mis radiancias, da 0 diferencias en las 341 escenas (`s2\identidad_clases_salida.txt`). Mi radiancia usa el
  cenit solar interpolado en la caja y no el medio de la tesela; con el margen de arriba eso no puede cambiar un píxel.
* Negativo: 64 discos de control de 0,6 km, 9.073 discos-escena despejados, 0 píxeles NHI.

**Figuras** (`s2\figuras\`): `mosaico_<zona>.png` (primera escena despejada de cada mes, 24 por zona, fondo gris con la
media de B12, B11 y B8A; los píxeles NHI irían en amarillo, rojo y magenta, y no hay ninguno) y `serie_nhi_zonas.png`
(conteo por escena y zona, con las escenas nubladas marcadas, y la suma de los controles). Los mosaicos «con NHI» no
existen porque no hubo escenas con NHI. Ojo: la máscara de nube de ESA (60 m) deja pasar nubes finas y bordes: en
Los Venados, 3 de las 24 teselas «despejadas» (2025-03-05, 2026-06-03, 2026-10-11) se ven nubladas o en sombra.

**Qué falta para la pregunta de temperatura.** Ni VIIRS de noche ni Sentinel-2 de día ordenan los campos por la
temperatura de sus fumarolas. Lo que sí podría: térmico nocturno de 90 a 100 m (ASTER TIR, Landsat 8/9 TIRS) o
mediciones en terreno. Inventario y medida en `aster/INFORME_ASTER.md`.

## Decisiones (aprobadas por Nicolás el 2026-12-21)

1. **Comunicación de Los Venados:** el texto vigente está en `aster/INFORME_ASTER.md` (incluye el resultado de ASTER, que
   cambia la conclusión: a 90 m Los Venados sí se ve, pero no es el campo más caliente).
2. **Fuente de mayor resolución:** hecho en `aster/` (ASTER nocturno, 90 m, 2024 a 2026; Landsat no tiene escenas
   nocturnas en esos años).
3. **Al repo:** este directorio (código y salidas chicas, sin datos pesados ni `pipeline/`).
4. **Regla de comparación entre áreas:** dos áreas no se comparan contra el 0 sino contra las diferencias entre pares de
   discos de control del mismo radio (el placebo de la regla 2 falló). S223 comparaba cada área contra sus controles,
   la vara correcta, así que sus conclusiones no cambian.
5. **Visor NHI:** las cinco zonas se sumarán al visor del laboratorio NHI en el PR de las series SWIR y NHI.

## Verificador limpio

Claude Sonnet 5.5 con contexto limpio y código propio (`verificador\INFORME_VERIFICADOR.md`, caminos de error sellados
antes de ver resultados en `verificador\caminos.sha256.txt`). Reprodujo a la cifra las medias, las posiciones entre
controles de las cinco áreas, las diferencias de los pares y su posición en el nulo calibrado, la inyección (+0,5000 en
las 272 pasadas), la geometría de Los Venados y Trahuilco sobre los recortes, y que el preregistro es anterior a la
medida (mismo sha256 con y sin fin de línea CR). Sus hallazgos, ya corregidos en este informe: H1 (Las Sopas sí sale en
`vrp_corr_mw`; antes decía que ningún campo salía), H2 (la «cota» es de poder ~50 %, no una detección segura), H3 (el
control positivo prueba la cadena, no la sensibilidad), H4 (causa de las pasadas perdidas en Trahuilco), H7 (Los
Venados más frío en la segunda mitad, sin cambio de veredicto). H5 (cambio post hoc) y H6 (400 réplicas en el placebo
contra 2.000 en la regla 2, no escrito en el preregistro) quedan declarados aquí. Lo que no verificó: la identidad NODD
contra L1B en Los Venados y Trahuilco (S223 no los midió), la altura de los sitios (sin DEM) y el control del cráter
contra la vía y MIROVA.

## Archivos (todo en `D:\vrp-trabajo\temporales\s230\caulle\`)

* `PREREGISTRO.md` y `PREREGISTRO.sha256.txt` (sello; commit c0d67f8bf en `s230-caulle-venados-nodd`).
* `scripts\`: `comun.py` (cinco áreas), `medir.py` (más la inyección del control positivo), `apilado.py`, `comparar.py`
  (preregistrado), `comparar_calibrado.py` (cambio declarado 1), `linea_base.py`, `cifras.py`, `figura.py`,
  `lista_pasadas.py`, `leer_nodd_v375.py` y `geoloc_corr.py` (de S225, sin cambios).
* `medir_corr\` (primaria), `medir_sin\` (sin corrección de geolocalización), `medir_inyeccion\` (control positivo).
* `rec_nodd\` y `rec_corr\` (276 recortes cada uno), `crudo\` (artefactos de Actions), `insumos\`, `listas\`.
* `cifras_salida.txt` y `cifras.json` (fuente de todas las cifras de este informe), `fig_serie_cinco_areas.png`.
* `verificador\` (informe del verificador limpio).
* `s2\`: `PREREGISTRO_S2.md`, `codigo\` (lector con B05, NHI, zonas, decisión, margen, figuras, Planck, identidad),
  `recortes\` (339 .npz, 1,4 GB), `control_villarrica\`, `zonas.csv`, `decision.json`, `margen_salida.txt`,
  `planck_swir_salida.txt`, `identidad_clases_salida.txt`, `figuras\`, `fig_control_villarrica.png`.
