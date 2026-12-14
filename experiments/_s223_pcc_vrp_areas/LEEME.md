# S223: VRP nocturna VIIRS 375 por área en Puyehue Cordón Caulle (laboratorio, perfil experimental)

Mide cada noche, haya o no alerta, el exceso de radiancia I4 del cráter 2011-2012 (2,2 km), El Azufral (0,85 km) y
Las Sopas (0,5 km), contra controles del mismo tamaño en el flanco. No toca producción ni lo publicado.

* Método y cambios declarados: `METODO.md` (escrito antes de mirar el resultado).
* Orden de corrida: `bajar_dic.py` (recortes de diciembre por lectura de rango; noviembre y antes, recortes de S220),
  `medir.py`, `apilado.py`, `altura.py`, `diag_crater.py`, `figuras.py`. Período por `VRP_NOCHE_INI` y `VRP_NOCHE_FIN`.
* Salidas de texto y resúmenes: `salidas/mes` (13-nov a 13-dic 2026) y `salidas/tres_meses` (13-sep a 13-dic 2026).
  Figuras, CSV por pasada e informe quedan fuera del repo (`D:\vrp-trabajo\temporales\s223\pcc_vrp_areas\`).
* Resultado corto: el cráter sale sobre el ruido justo las noches despejadas con alerta de la vía y MIROVA, pero la suma
  total incluye un entibiamiento parejo de ~3,5 K de todo el campo de lava (I4 e I5); El Azufral no se distingue del
  ruido; Las Sopas queda en el borde al apilar (pista, no detección). Verificado por un verificador limpio (Sonnet):
  12 de 12 filas reproducidas; sus observaciones de presentación se corrigieron (cambios 4b y 5 de METODO.md).
