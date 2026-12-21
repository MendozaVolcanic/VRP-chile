# S231: Los Venados en el térmico nocturno de ASTER (90 m), preregistro escrito antes de bajar ninguna escena

Seguimiento del estudio S230 (`D:\vrp-trabajo\temporales\s230\caulle\INFORME.md`): con VIIRS 375 de noche Los Venados no
se distingue del fondo; aquí se mira con un píxel unas 17 veces menor en área (90 m contra 375 m). Laboratorio.

## Inventario (consultado el 2026-12-21, CMR y STAC de USGS, sin bajar datos)

* **Landsat 8/9 TIRS (100 m):** 0 escenas nocturnas sobre Los Venados entre 2024 y 2026 (273 escenas, todas diurnas,
  elevación solar mínima 18,5°, catálogo `landsat-c2l1` de landsatlook.usgs.gov); las últimas nocturnas son 4 de mayo
  de 2015. Sin Landsat.
* **ASTER TIR (90 m, 5 bandas de 8 a 12 µm), producto AST_08 v004** (temperatura cinética de superficie, separada de la
  emisividad, LP DAAC): 17 gránulos nocturnos que contienen Los Venados entre 2024-01-04 y 2026-01-16
  (`ast08_noche.json`); el 2025-06-28 aparece dos veces (reproceso de 2026-11-17): se usa el de producción más
  reciente. Villarrica, para el control positivo: 20 nocturnos (`ast08_villarrica_noche.json`), mismo criterio.
  Terra dejó de adquirir: no habrá escenas nuevas.

## Bajada

Sólo el archivo `_SKT.tif` (temperatura, unos 0,8 MB) y su `_SKT_QA_DataPlane.tif` de cada gránulo, con
`EARTHDATA_TOKEN` (archivo local), en serie, una sola vez: 36 gránulos, unos 60 MB. Tanda chica, sin el par usuario y
clave (A71).

## Medida por escena

Con la escala y el valor de relleno del propio archivo. Para cada área (cráter 2011-2012, El Azufral, Las Sopas, Los
Venados, Trahuilco; centros y radios de `config/areas_laboratorio.yaml`):
* **ΔT medio** (primaria) = media de la temperatura de los píxeles cuyo centro cae en el disco menos la mediana de un
  anillo de 0,75 a 3,0 km del borde, sin píxeles a menos de 0,75 km de todo calor conocido ni en agua o junto a ella
  (las reglas de S223, `comun.py`).
* **ΔT máximo** (secundaria) = píxel más caliente del disco menos la misma mediana. POR QUÉ: un campo de fumarolas
  puede calentar uno o dos píxeles de 90 m y nada más; la media del disco lo diluye.
* **Controles:** los discos de control de S223 para cada radio (malla de 1 km a 12 km o menos de Las Sopas, lejos de todo
  calor conocido y sin agua), medidos igual en la misma escena. Escena utilizable para un área si su disco y su anillo
  tienen dato válido (QA sin relleno) en al menos el 90 % de los píxeles y la escena tiene al menos 10 controles
  utilizables de ese radio.

## Reglas de decisión

1. Un área está **sobre el fondo** en una escena si su ΔT supera el percentil 95 de los ΔT de sus controles en esa
   escena.
2. **Los Venados se ve en ASTER** si está sobre el fondo, en ΔT medio o en ΔT máximo, en al menos 3 escenas utilizables
   y en más de un tercio de ellas (por azar, una de cada veinte). Si no, «NO SE VE EN ASTER».
3. **¿Es la más caliente?** Sólo si se ve: en las escenas utilizables por los cuatro campos, Los Venados tiene el
   mayor ΔT medio en más de la mitad, y su mediana de ΔT medio es la mayor. Si no se ve, no se ordena.
4. **Control positivo:** (a) el lago de lava de Villarrica (disco de 0,3 km en el cráter, -39,4205, -71,9393, con el
   mismo anillo; controles: discos de 0,3 km en malla de 1 km a 8 km o menos del cráter, a 1,5 km o más de su borde y sin agua según `frontend/agua/Villarrica.geojson`) debe estar sobre el fondo en ΔT máximo en la mayoría de sus escenas
   utilizables; (b) el cráter 2011-2012 de Cordón Caulle, que VIIRS ve más tibio que su entorno (+1,1 K en I4 en el
   promedio de tres meses), debería quedar con ΔT medio positivo en la mayoría de las escenas. Si (a) falla, el método
   no ve calor y no se informa ningún veredicto.

## Lo que no se puede

Con 90 m una fumarola de pocos metros sigue siendo una fracción chica del píxel: «no se ve» acota el área caliente,
no la temperatura de la fumarola. Cuántas escenas despejadas quedan no se sabe hasta bajarlas.
