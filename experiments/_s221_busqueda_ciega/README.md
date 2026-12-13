# Búsqueda ciega de calor persistente débil con VIIRS 375 (S221): resultado negativo preregistrado

**Pregunta:** ¿se pueden encontrar campos geotermales o calor persistente que nadie nombró, apilando cientos de noches de
VIIRS 375 m (I04 a 3,7 µm e I05 a 11 µm) por celda de la grilla de la vía, bajo el umbral de detección? Línea aprobada
por Nicolás el 2026-12-12. Sólo laboratorio: no toca la detección ni ningún valor publicado.

**Respuesta con lo medido: no, con estos dos métodos.** Los dos se preregistraron y los leyó un verificador limpio
(Sonnet, esfuerzo high, sin ver la conclusión del autor).

| Versión | Dónde | Resultado | Documento |
|---|---|---|---|
| v1 | Cordón Caulle (piloto) | Salen el cráter 2011, Las Sopas y El Azufral, pero los dos últimos dentro de la cola del nulo, y 7 celdas sin calor conocido pasan el criterio (0,3 % de las celdas contra 2,5 × 10⁻⁵ supuesto): un sesgo de terreno replica en cualquier partición de noches | `v1_piloto_cordon_caulle/PREREGISTRO.md` (lectura al final) y `v1_piloto_cordon_caulle/verificador/VEREDICTO.md` |
| v2 | Lastarria y Copahue (no vistos) | Falla su criterio: no salen el campo fumarólico 1 de Lastarria ni Las Máquinas o Termas de Copahue; ningún umbral lo arregla (para ver el campo 1 o Termas habría que aceptar 5 sitios sin calor conocido; para Las Máquinas, 40). 0 candidatas nuevas | `v2/INFORME.md` y `v2/verificador/VEREDICTO.md` |

Lo que queda abierto es sólo una hipótesis post hoc: la dilución del exceso con el cenit del sensor separó los campos
del nulo mejor que el espectro (`v2/HIPOTESIS_V3.md`). No es un resultado; si se decide un v3, se escribe antes y se
prueba en volcanes no vistos.

## Contenido

- `v1_piloto_cordon_caulle/`: preregistro con su lectura, `ciega.py`, salidas, costo de 3 pasadas de Lastarria,
  `mapa_ciega.jpg` (reducido del PNG original) y el verificador (veredicto y scripts `a1.py` a `a14.py`). El v1 reusaba
  los recortes y el apilado de la etapa 2b de la sesión de señal persistente (S220), fuera del repo.
- `v2/`: `PREREGISTRO.md` (sellado), `INFORME.md`, `HIPOTESIS_V3.md`, el analizador `ciega2.py`, el descargador
  `bajar.py`, `dem2.py`, `mapa2.py`, `costo2.py`, los post hoc rotulados (`posthoc.py`, `posthoc_R.py`), todas las
  salidas de texto y JSON, los registros de las dos descargas, los mapas sobre imagen Esri en `mapas/` (JPEG reducidos)
  y el verificador (`ENCARGO.md`, `VEREDICTO.md` y sus scripts `v_*`).

Las rutas `D:\vrp-trabajo\temporales\s221\...` y `C:\Users\...\vrp-recortes\ciega_v2\...` que citan los documentos son
donde se corrió; sus archivos de texto están aquí con el mismo nombre.

## Sello del preregistro v2

El sha256 de `v2/PREREGISTRO.md` y de `v2/ciega2.py` quedó en `experiments/_s221_ciega_v2/SELLO.txt` de la rama de
corrida `s221-ciega-v2-copahue` (commit `81ff8a6fd`, empujado a las 05:34:31Z del 2026-12-13, antes de las dos
corridas; la rama no va a main). Los archivos de esta carpeta son byte a byte esos:

```bash
git show 81ff8a6fd:experiments/_s221_ciega_v2/SELLO.txt
sha256sum experiments/_s221_busqueda_ciega/v2/PREREGISTRO.md experiments/_s221_busqueda_ciega/v2/ciega2.py
```

## Qué no está y cómo regenerarlo (datos grandes fuera del repo)

- **Recortes VIIRS 375** (0,32 GB, 882 archivos `.npz`): Lastarria se bajó en el computador local y Copahue en GitHub
  Actions (run 49072297431, artefacto de 7 días). Para rehacerlos: el workflow `ciega-v2-copahue.yml` y
  `experiments/_s221_ciega_v2/{bajar.py, lector_rango.py}` de la rama `s221-ciega-v2-copahue` (commit `81ff8a6fd`), o
  en local `python -I v2/bajar.py <Volcan> <lat> <lon> <carpeta> 2025-12-15T12:00:00Z 2026-06-01T12:00:00Z 4` con el
  centro de la grilla de `pipeline/grillas_mirova.yaml` (Lastarria -25.16858 -68.50762; Copahue -37.85656 -71.18373) y
  el token Earthdata en `~/.earthdata_token`. Unos 35 MB de red por pasada; con 4 procesos, 4,8 s por pasada en Actions
  y 13,7 s en local. Nunca a la vez que otra tanda grande: el token es el mismo del NRT.
- **DEM** (`dem_<Volcan>.npz`): `python -I v2/dem2.py <Volcan>` (Copernicus GLO-30 en AWS, sin credencial).
- **Agua:** `frontend/agua/<Volcan>.geojson` de `origin/main` en el commit de `v2/agua_sha_main.txt`. **Bosque:** polígonos
  WorldCover de la pestaña Laboratorio (`vegetacion/<Volcan>.geojson`, S221).
- **Celdas por volcán** (`ciega2_<Volcan>_celdas.npz`, ~1 MB cada uno): `python -I v2/ciega2.py <Volcan>` con los
  recortes, el DEM y el agua (unos 30 min por volcán). Los mapas: `python v2/mapa2.py <Volcan> [umbral_post_hoc]`.
- Las rutas de entrada están escritas en `CONF` y al inicio de `ciega2.py`; para correrlo en otro lugar hay que
  cambiarlas, lo que cambia su sha256 (el sello vale para el archivo tal cual).
