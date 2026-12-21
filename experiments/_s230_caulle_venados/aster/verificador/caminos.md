# Caminos de error (escritos antes de leer resultados e informes)

ASTER
1. Geolocalizacion: GeoTIFF AST_08 con transformada afin con giro (b, d != 0); usar solo a y e desplaza discos. Chequeo: lago de lava de Villarrica y cumbres frias.
2. Escala y QA: factor 0,1 K; relleno/valores fuera de rango leidos como temperatura; QA 144 = relleno mal interpretado; pixeles de nube o baja calidad dentro del disco.
3. Fondo: anillo 0,75 a 3,0 km contaminado por calor conocido, agua (lagos) o relieve (gradiente altitudinal); mediana vs P95.
4. Controles: control positivo de Villarrica (8 de 16 contra "la mayoria") leido de forma favorable; control negativo sin poder.
5. Regla de decision: cambiada despues de ver datos (orden por exceso sobre P95, orden_aster.py); preregistro modificado tras el primer commit.
6. Seleccion post hoc: escenas filtradas por resultado; numero de escenas por campo distinto; ordenar campos con pocas escenas.
7. Cobertura: pocas escenas nocturnas, sesgo estacional, nube; "no se ve" confundido con "no hay".
8. Maximo del disco es estadistico de extremos: depende del numero de pixeles (areas distintas entre zonas) y se lee como temperatura de fumarola.

Sentinel-2 / NHI
9. Reglas de clase NHI mal copiadas (umbrales, bandas B11/B12, B8A), orden de condiciones, division por cero.
10. Radiancia vs reflectancia, factores de escala, remuestreo 20 m a 10 m y mascara de nube/valido.
11. zonas.csv con 0 pixeles NHI: ausencia por mascara demasiado estricta o por recorte que no cubre la zona (ausencia en CSV no es ausencia en fuente).
12. Cobertura temporal Sentinel-2 y sombra/nieve que anulan la senal; sensibilidad NHI en zonas de baja temperatura (fumarolas <300 C no detectables).
13. Control Villarrica S2 para demostrar que el metodo detecta algo.
14. Conclusion de ausencia de calor leida como "campo frio".
