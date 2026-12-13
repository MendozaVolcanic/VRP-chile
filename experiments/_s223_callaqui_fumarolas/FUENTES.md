# Fuentes sobre la posición de las fumarolas de Callaqui (S223)

Búsqueda local primero (A1, guía maestra §1): `documentacion/` sólo trae Reath et al. 2019 (ASTER, rasgo térmico
aparente 10,63 K en Callaqui, sin posición; `documentacion/AVTOD_Reath_2019_SupplementaryS1.md`, fila Callaqui). Vault y
Zotero: sólo la nota de Reath 2019. Luego en línea.

## Con posición (coordenada derivada)

1. **Moreno, H. y Lahsen, A. (1986).** El volcán Callaqui: ejemplo de volcanismo fisural en los Andes del Sur (Chile,
   38° L.S.). *Revista de la Asociación Geológica Argentina* XLI (1-2): 1-8. PDF:
   https://revista.geologica.org.ar/raga/article/download/793/836/2611 (copia local
   `fuentes/dl3/raga_793.pdf`, 2.186.934 bytes, `%PDF-`). El año 1986 corresponde al tomo XLI, que la portada no
   imprime; confirmar al citar.
   - Fig. 2, p. 4 (mapa geológico simplificado, rotado: norte a la izquierda): un símbolo sólido de «Fumarolas»
     (leyenda) en la cumbre de «Vn. Callaqui». Es el único símbolo de fumarola visible en el mapa.
   - p. 1 (resumen): la cima presenta «fumarolas de gran actividad en el flanco oriental y en el borde sur de la cima».
   - p. 7: «en la cima del volcán y en el flanco oriental, hay fumarolas activas»; Cuadro I: actividad fumarólica con
     emanaciones sulfurosas «en dos lugares»; «resplandor rojizo» en la fumarola principal 1966-1978.
   - Georreferencia del símbolo (`s01_fumarola_mapa.py`, `salidas/fumarola_mapa.csv`): cuatro variantes (etiquetas
     geográficas del marco o grilla interna de 5 km; datum PSAD56 o WGS84, el artículo no lo dice). Media
     (-37,92974; -71,44814) WGS84; cada variante a 0,360 km o menos de la media y 0,685 km entre las dos más
     separadas. Residuos de la grilla 12 a 24 m; las dos calibraciones difieren 0,286 km (WGS84) y 0,342 km (PSAD56).
     Ni el tamaño del símbolo (unos 0,66 x 0,36 km, medida del verificador) ni el error del dibujo de 1986
     (desconocido) entran en esa cifra: incertidumbre honesta del orden de 0,5 a 0,8 km (juicio, no medición).
   - El texto describe dos áreas (borde sur de la cima y flanco oriental) y el mapa tiene un solo símbolo: no se sabe
     a cuál corresponde.

## Sin coordenada, con sector (independientes del mapa)

2. **Global Volcanism Program, Smithsonian.** Callaqui (357091). Página leída en la copia de Wayback del 2025-12-31:
   https://web.archive.org/web/20251231040510/https://volcano.si.edu/volcano.cfm?vn=357091 (el sitio vivo responde 403
   a lectores automáticos; copia local `fuentes/dl5/gvp.html`).
   - Descripción general: «Intense solfataric activity occurs at the southern portion of the summit».
   - Pie de foto: dos cráteres grandes rellenos de hielo en la cumbre; actividad solfatárica intensa en el lado sur.
   - BGVN 15:03 (marzo 1990): chorros de vapor desde fumarolas del flanco SE, 200 m bajo la cumbre.
   - BGVN 22:03 (marzo 1997): fumarolas continuas en el lado sur de la cumbre y en el flanco sur alto, en la cabecera
     de los glaciares del río Malla; rocas muy alteradas.
   - Weekly Report 26 ene a 1 feb 2022, citando a SERNAGEOMIN (declaración especial del 27-ene-2022): pequeña zona de
     incandescencia en la parte SW del cráter de la cumbre, persistente de noche, probablemente por aumento de
     temperatura en conductos fumarólicos; la primera desde que se instaló la cámara en 2012.
   - Coordenadas del volcán en GVP: 37,92° S, 71,45° W, 3.164 m (no de fumarolas). El `volcanoes.yaml` del proyecto
     usa -37,93; -71,45 desde S190 (ficha RNVV).
   - Independencia: la descripción general cita a Moreno (com. pers. 1985) y el BGVN 22:03 lista a Moreno entre los
     contactos; no son del todo independientes del mapa. La declaración de SERNAGEOMIN de 2022 sí lo es.

3. **Inostroza, M., Aguilera, F., Tassi, F. y otros (2026).** High-temperature magmatic-hydrothermal systems inferred
   by fumarolic fluids from Callaqui volcano, Biobio region, Chile. *J. Volcanol. Geotherm. Res.* 478, 108701.
   https://doi.org/10.1016/j.jvolgeores.2026.108701 (Crossref). Muestreo directo de fumarolas en 2017, 2019, 2023 y 2024,
   86,3 a 215 °C, señal magmática creciente hacia el final del periodo (estas cifras vienen del resumen publicado en
   ckelar.org y de cienciaenchile.cl, no del artículo). **Texto completo NO leído**: acceso cerrado
   (Unpaywall `closed`), y ScienceDirect, el repositorio UNAB y research.unipg.it piden verificación anti-bot. Sus
   coordenadas de muestreo, si las publica, cerrarían la incertidumbre del mapa de 1986. Resumen leído en
   https://ckelar.org/publicaciones/high-temperature-magmatic-hydrothermal-systems-inferred-by-fumarolicfluids-from-callaqui-volcano-biobio-region-chile/

## Leídas sin posición útil

- Acuña Romero, G. A. (2024). Caracterización de las emisiones subaéreas de los volcanes Copahue y Callaqui
  (memoria de título, Universidad de Concepción). https://repositorio.udec.cl/server/api/core/bitstreams/e9491e27-3a05-49e0-9ebf-5c2afa0a4079/content
  Para Callaqui, 500 días de registro por cámara, del 1 de enero de 2021 al 13 de mayo de 2022 (p. 37; los años 2019
  a 2022 son los de Copahue). No da posición de fumarolas.
- OpenStreetMap (Overpass): consulta rechazada por el servidor; no se usó.

## Cumbre topográfica

- Copernicus DEM GLO-30, tile `Copernicus_DSM_COG_10_S38_00_W072_00_DEM` (AWS Open Data, sin credencial): máximo
  (-37,92722; -71,44722), 3.090 m (`s02_posiciones_nulo.py`). La fumarola del mapa queda a 0,291 km.
