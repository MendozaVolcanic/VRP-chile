# S223: VRP nocturna por área en Puyehue Cordón Caulle con VIIRS 375, VIIRS 750 y MODIS (laboratorio, perfil experimental)

Mide cada noche, haya o no alerta, el exceso de radiancia I4 del cráter 2011-2012 (2,2 km), El Azufral (0,85 km) y
Las Sopas (0,5 km), contra controles del mismo tamaño en el flanco. No toca producción ni lo publicado.

* Método y cambios declarados: `METODO.md` (escrito antes de mirar el resultado).
* Orden de corrida: `bajar_dic.py` (VIIRS por lectura de rango con los lectores de S220 copiados en `lectores/`;
  `VRP_LECTOR` para VIIRS 750) y `bajar_modis.py` (MODIS, gránulo entero recortado y borrado); `medir.py`, `apilado.py`,
  `figuras.py`, y para los tres sensores juntos `tres_sensores.py`. Sensor por `VRP_SENSOR` (V375, V750, MODIS);
  período por `VRP_NOCHE_INI` y `VRP_NOCHE_FIN`; carpeta de insumos y recortes por `VRP_BASE`. Pruebas físicas:
  `altura.py`, `prueba_altura.py`, `diag_crater.py`, `hora_noche.py`.
* Salidas de texto y resúmenes: `salidas/<sensor>/mes` (13-nov a 13-dic 2026) y `salidas/<sensor>/tres_meses`
  (13-sep a 13-dic 2026). Los recortes de VIIRS 750 y MODIS se bajaron en Actions con la rama de corrida
  `s223-pcc-tanda` (no va a main).
  Figuras, CSV por pasada e informe quedan fuera del repo (`D:\vrp-trabajo\temporales\s223\pcc_vrp_areas\`).
* Resultado corto: los tres sensores ven el cráter (VIIRS 375 sobre el ruido justo las noches despejadas con alerta de
  la vía y MIROVA; con MODIS ninguna de las dos alertó en tres meses y la medida sin umbral igual lo saca del ruido),
  con un entibiamiento parejo de todo el campo de lava dentro de la suma; El Azufral no sale en ninguno; Las Sopas deja
  un exceso a 4 µm que ni la altura ni la banda de 11 µm explican en los dos VIIRS (pista, no detección); MODIS no
  resuelve los campos geotermales. Dos verificadores limpios (Sonnet) reprodujeron las cifras; sus observaciones se
  corrigieron (cambios 4b, 5 y 8 de METODO.md).
