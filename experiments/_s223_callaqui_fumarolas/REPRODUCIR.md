# Cómo reproducir (S223 Callaqui)

`datos/` y `fuentes/` no van al repo (copias de data/ del repo, un PDF de terceros, un DEM de 42 MB y una copia de
una página web). Se rearman así, desde esta carpeta, en Git Bash:

```bash
REPO=/ruta/a/un/clon/de/VRP-chile   # cualquier clon con origin/main
C=c889efcb19ae1336619fa4956926ef827f54fffb
mkdir -p datos/repo/pipeline datos/dem fuentes/dl3 fuentes/dl5
for f in historia_34 sombra_34; do git -C "$REPO" show $C:data/$f/Callaqui.json > datos/${f}_Callaqui.json; done
git -C "$REPO" show $C:frontend/agua/Callaqui.geojson > datos/agua_Callaqui.geojson
git -C "$REPO" show $C:pipeline/mirova_v750_codigo.py > datos/repo/pipeline/mirova_v750_codigo.py
git -C "$REPO" show $C:pipeline/grillas_mirova.yaml > datos/repo/pipeline/grillas_mirova.yaml
git -C "$REPO" show $C:volcanoes.yaml > datos/repo/volcanoes.yaml
touch datos/repo/pipeline/__init__.py
curl -sL -o datos/dem/cop30.tif https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_S38_00_W072_00_DEM/Copernicus_DSM_COG_10_S38_00_W072_00_DEM.tif
curl -sL -A "Mozilla/5.0" -o fuentes/dl3/raga_793.pdf https://revista.geologica.org.ar/raga/article/download/793/836/2611
curl -sL -o fuentes/dl5/gvp.html "https://web.archive.org/web/20251231040510/https://volcano.si.edu/volcano.cfm?vn=357091"
python s01_fumarola_mapa.py && python s02_posiciones_nulo.py && python s03_estacion.py
```

Comprobar que el PDF empieza con `%PDF-` y pesa 2.186.934 bytes, y el DEM 42.428.723 bytes. Python 3.12 con fitz
(PyMuPDF), numpy, pandas, pyproj, shapely, rasterio y scipy.
