# S230 y S231: Los Venados y las otras zonas de Puyehue Cordón Caulle en VIIRS, Sentinel-2 y ASTER (laboratorio)

Continúa `experiments/_s223_pcc_vrp_areas`: mide por separado el cráter 2011-2012, El Azufral, Las Sopas, Los Venados y
Trahuilco (radios de `config/areas_laboratorio.yaml`) contra discos de control del flanco sin calor conocido. No toca
la detección ni lo publicado.

* **VIIRS 375 nocturno, 13-sep a 13-dic 2026** (`PREREGISTRO.md`, `INFORME.md`, `scripts/`, `salidas/viirs/`,
  `verificador/`): método de S223 con dos áreas más. Recortes desde los SDR de NOAA en NODD, sin token, con la rama de
  corrida `s230-caulle-venados-nodd` (no va a main; workflow `s230-caulle-venados-nodd.yml` en esa rama), que reproducen
  el L1B de S223 (correlación noche a noche 0,97 a 0,99). Los Venados no se distingue del fondo; sólo el cráter sale.
* **Sentinel-2 NHI, 2025 a 2026** (`s2/`): 339 tomas L1C, NHI de la herramienta de Genzano et al. 2020 por intensidad;
  0 píxeles en las cinco zonas y en los controles (esperable: de día el NHI sólo ve cientos de grados); control positivo
  en el lago de lava de Villarrica. El lector es una copia de `swir/lector_s2.py` con la banda B05.
* **ASTER nocturno, 90 m, 2024 a 2026** (`aster/`): a 90 m El Azufral, Las Sopas y Los Venados muestran un foco de 1 a
  3 píxeles (Trahuilco, apenas); el de Los Venados sale en 6 de 10 escenas y nunca es el más intenso (Las Sopas y El
  Azufral lo superan); el cráter es lo más caliente. **Resultado condicional:** el control positivo (lago de lava de
  Villarrica) falló por la letra de su regla (8 de 16 escenas, pedía más de la mitad). Texto para comunicar en
  `aster/INFORME_ASTER.md`; verificador limpio en `aster/verificador/`.

Orden de corrida y datos pesados (fuera del repo): ver cada informe. Las cifras salen de `scripts/cifras.py`,
`s2/codigo/decidir_nhi.py`, `aster/codigo/decidir_aster.py` y `aster/codigo/orden_aster.py`.
