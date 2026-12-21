# S230: píxeles NHI de Sentinel-2 por zona en Cordón Caulle (preregistro, escrito con 14 de 339 escenas bajadas)

Encargo adicional de S230 (2026-12-20): mosaico de recortes Sentinel-2 por fecha con los píxeles NHI pintados por
intensidad en las cinco zonas (cráter 2011-2012, El Azufral, Las Sopas, Los Venados, Trahuilco; radios de
config/areas_laboratorio.yaml) y la serie de conteos por intensidad. Laboratorio: no toca lo publicado.

Escrito cuando sólo 14 escenas (enero 2025) estaban procesadas; en ellas, 0 píxeles NHI en zonas y controles. Lo que
cambie después se declara en el informe.

## Qué puede ver y qué no (física, `codigo/planck_swir.py`, salida en `planck_swir_salida.txt`)

Sentinel-2 pasa de día (~14:30 UTC). En B11 (1,61 µm) y B12 (2,19 µm) llega sobre todo luz solar reflejada: con
reflectancia 0,1 a 0,3 y sol a 40° de cenit, 6 a 18 W m⁻² sr⁻¹ µm⁻¹ en B11 y 2,1 a 6,4 en B12. Un suelo entero a 96 °C
emite 0,0003 en B11 y 0,044 en B12: cuarenta a ciento cincuenta veces menos que lo reflejado en B12, y con B12 menor que
B11, así que no puede invertir el signo del NHI. Hacen falta cientos de grados (a 400 °C, 19 y 137) en una fracción
apreciable del píxel de 20 m. **Expectativa preregistrada: 0 píxeles NHI por calor en los cuatro campos geotermales**;
si aparecen, se buscan primero causas de reflectancia (nieve, nube, borde de nube, superficie brillante).

## Datos y método

* Sentinel-2 A, B y C, L1C (techo de atmósfera), Earth Search (AWS), sin credencial; 339 tomas del 2025-01-01 al
  2026-12-19 que cubren la caja de ±7 km centrada en -40,498, -72,200 (contiene las cinco zonas con al menos 1,9 km de
  margen). Lector: copia de `swir/lector_s2.py` de origin/main con la banda B05 agregada (la pide el NHI).
* NHI de la herramienta de Genzano et al. 2020 (Remote Sens. 12:3232), copiado de su fuente GEE v1.5
  (`D:\vrp-trabajo\temporales\citas_repos\NHI-v1\nhi_tool_source.js`): pruebas NHI_SWIR_S2, NHI_SWNIR_S2 y
  EXTREME_PIXEL_S2 sobre radiancia TOA. Intensidad (inferida, sin fuente escrita leída): baja-media = NHI_SWIR, alta =
  NHI_SWNIR, extrema = EXTREME. Se pidió el método a la sesión de las series SWIR y NHI; si ella fija otro, se rehace.
* Conteo por zona: píxeles cuyo centro cae en el disco. Escena «despejada» en un disco: < 10 % de sus píxeles válidos
  con nube (MSK_CLASSI de ESA) y ≥ 90 % de píxeles válidos.
* Controles: 64 discos de 0,6 km en malla de 1 km dentro de la caja, a 1,5 km o más del borde de todo calor conocido y
  sin agua (`codigo/zonas_nhi.py`), medidos en las mismas escenas.

## Controles

* **Positivo** (ya corrido): el mismo código sobre el lago de lava de Villarrica el 27 y el 28-nov-2026, fechas en que
  el detector SWIR del repo (piso A, Massimetti 2020) marcó 6 y 3 píxeles: el NHI marca 6 y 2 (baja-media). El código
  ve calor de lava.
* **Negativo**: los 64 discos de control. Tasa de falsos = escenas despejadas con algún píxel NHI en un disco de control,
  sobre discos despejados.

## Regla de decisión

Una zona tiene **señal térmica NHI** si en al menos 3 escenas despejadas tiene píxeles NHI y su fracción de escenas
despejadas con píxeles NHI es mayor que el percentil 95 de la misma fracción en los 64 controles. Si no, «SIN SEÑAL NHI».
El cráter 2011-2012 se lee igual. Nada de esto ordena los campos por temperatura de fumarola.
Limitación declarada: los controles son de 0,6 km (unos 2.800 píxeles); el cráter (38.000) y El Azufral (5.700) tienen
más píxeles y por azar más ocasiones de un falso, así que para ellos la regla favorece la «señal»: un «SEÑAL» en esas
dos zonas se revisa en el mosaico antes de creerlo.
