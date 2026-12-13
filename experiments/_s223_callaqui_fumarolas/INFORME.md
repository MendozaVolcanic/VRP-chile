# S223 Callaqui: ¿el calor débil publicado cae sobre las fumarolas?

Fecha: 2026-12-13. Datos: origin/main c889efcb (`data/historia_34/Callaqui.json`, `data/sombra_34/Callaqui.json`).
Reglas fijadas antes de mirar las posiciones: `PREREGISTRO.md`. Fuentes con cita: `FUENTES.md`. Verificador limpio
(Sonnet): `verificador/VEREDICTO.md`.

## Conclusión: SOSPECHA

La fuente fija de Callaqui está en la cumbre, donde están las fumarolas documentadas. Pero la posición no alcanza para
separar «fumarola» de «cumbre» ni de «centro de la caja de detección», porque las tres coinciden a 0,4 km o menos.
Una primera versión de este informe decía «CONFIRMADO en posición». El verificador lo rebajó con dos argumentos que
reproduje (H1 y H2 del veredicto), y la regla preregistrada también lleva a SOSPECHA.

## El fenómeno

Callaqui tiene fumarolas y solfataras persistentes en la cumbre. Moreno y Lahsen (1986) describen dos áreas, una en el
borde sur de la cima y otra en el flanco oriental. GVP (BGVN 1997) informa fumarolas continuas en el lado sur de la
cumbre y en el flanco sur alto, y BGVN 1990 otras en el flanco SE, 200 m bajo la cumbre. En enero de 2022
SERNAGEOMIN vio incandescencia en la parte SW del cráter de la cumbre. Un resumen secundario del artículo de
Inostroza et al. (2026), cuyo texto completo no pude leer, da gases a 86 a 215 °C muestreados entre 2017 y 2024. Un
suelo fumarólico de decenas de metros dentro de un píxel de 375 m daría lo que publicamos: un solo píxel, apenas
sobre el umbral (0,03 a 0,05 MW).

## Lo medido (`salidas/s01_salida.txt`, `s02_salida.txt`, `s03_salida.txt`)

- **Fumarola de referencia (F)**: el único símbolo de fumarola del mapa de Moreno y Lahsen (1986, Fig. 2),
  georreferenciado de cuatro maneras, cae en (-37,92974; -71,44814). Las variantes se separan 0,36 km de su media.
  Sumando el tamaño del símbolo (0,66 x 0,36 km según el verificador) y el error del dibujo de 1986, que no se
  conoce, la incertidumbre honesta es de unos 0,5 a 0,8 km. Esa cifra es un juicio, no una medición. F queda a
  0,17 km del punto de `volcanoes.yaml` (-37,93; -71,45, ficha RNVV, S190), que es también el centro de la caja, y a
  0,29 km de la cumbre del DEM Copernicus. El mapa no dice a cuál de las dos áreas del texto corresponde el símbolo.
- **Publicadas nocturnas**: 13 pasadas en 13 noches, entre 2025-04 y 2026-12. Ocho caen a 1 km o menos de F, todas
  VIIRS 375. Siete de esas ocho son un solo píxel en una de dos celdas vecinas de la cumbre (3 y 4 veces), que son la
  celda central de la caja de 13 x 13 y su vecina: a una celda de F, a 3.006 y 3.065 m de altura. La octava
  (2026-08-29, 4 píxeles, 0,359 MW) está en el flanco sur a 2.446 m. Las otras cinco (MODIS, dos V750, dos V375)
  quedan a 1,95 a 2,74 km, repartidas, sin fuente fija: clase d, como en S222.
- **Nulo por pasada (el preregistrado, N1)**: 8 contra un percentil 99 de 5, p < 0,0001. **Este p está inflado**
  porque cuenta como sorteos independientes las repeticiones del mismo píxel. Que el píxel se repita mide
  persistencia, que ya midió S222; no mide que esté en F.
- **Nulo por sitio distinto** (agregado después, por el verificador): 3 de 8 sitios a 1 km o menos de F, p_K =
  0,066, y la mediana de distancia no se distingue del azar (p_D = 0,56). Si se miran sólo los sitios V375, 3 de 5,
  contra un 13 % de celdas de la caja a 1 km o menos de F: binomial p = 0,018. Ninguna variante baja de 0,01.
- **Agua (A54)**: ninguna publicada a 1 km o menos; la más cercana a 1,80 km. No es clase c. La capa JRC no
  incluye hielo ni nieve.

## Por qué no se puede pasar de «está en la cumbre» a «es la fumarola»

1. **F, la cumbre y el centro de la caja quedan dentro de una celda y media de VIIRS 375.** El control de S222 (4 de
   32 preliminares con fuente fija que pase el nulo estricto: Callaqui, dos volcanes con fumarolas, Irruputuncu y
   Guallatiri, y un lago) mide recurrencia, no concentración hacia el centro de la caja. No descarta un efecto de
   cumbre propio de Callaqui.
2. **Agrupación en el tiempo (exploratorio)**: 6 de 8 noches caen entre diciembre y marzo, y 5 en 12 días de enero
   de 2026. Por noche, Fisher da p = 0,006, pero contando episodios (4) da p = 0,29: es un episodio, no una estación
   demostrada. El denominador tampoco corrige por nubes: cuenta pasadas, no noches despejadas.
3. **Señal en el límite**: S222 midió que la tasa no baja con el ángulo de visión y que ninguna detección se repite
   en otra pasada de la misma noche. Con 8 casos, esas pruebas tienen poco poder.
4. **Fuentes del sector**: la descripción general de GVP y el BGVN de 1997 citan a Moreno, el mismo autor del mapa.
   La única fuente del todo independiente es SERNAGEOMIN 2022, que habla de la parte SW del cráter de la cumbre.

## Para el turno

Una anomalía de un píxel, de menos de 0,1 MW, en las celdas centrales de la cumbre de Callaqui coincide en posición
con el sistema fumarólico conocido. El estudio no demuestra que sea fumarólica ni que deba ignorarse. El precedente
de enero de 2022 (aumento de temperatura en los conductos de la cumbre) indica que una racha de noches seguidas, como
la de enero de 2026, merece cotejarse con la cámara y la sismicidad de OVDAS.

## Lo que falta

- Las coordenadas de muestreo de Inostroza et al. (2026), detrás de acceso cerrado y verificación anti-bot.
  Reducirían el error de F de cientos de metros a metros, y podrían ubicar también el área del flanco oriental.
- Un control de cumbre: volcanes nevados sin fumarolas, con la cumbre en el centro de su caja, medidos en las mismas
  noches de verano.
- Cotejar las noches del 19 al 30 de enero de 2026 con la cámara de SERNAGEOMIN y los reportes de OVDAS.

## Qué se hizo con el veredicto del verificador

Aceptados todos. H1: nulo por sitio en `s02`. H2: veredicto SOSPECHA. H3: «Para el turno» ya no dice que se ignore.
H4: el punto del catálogo se lee de `volcanoes.yaml` (-37,93); la caja V375 del nulo quedó centrada donde la del
código. H5: episodios en `s03`. H6: incertidumbre de F de 0,5 a 0,8 km. H7 y H8: dos áreas e independencia de las
fuentes, en `FUENTES.md`. H10: distancias como «a una celda». H11: cifras de Inostroza marcadas como secundarias. H13:
periodo de la memoria UdeC y diferencias entre calibraciones corregidas. Se mantienen tal cual los scripts del
verificador (`verificador/v01` a `v12`); sus PNG de páginas del artículo no se suben (material de terceros).
