#!/usr/bin/env bash
# S225 Villarrica: medir_r.py (copia sin cambios de S224) y analisis_v.py para un juego de geometría.
# Uso: bash correr.sh <Villarrica_v1|Villarrica_v2|Villarrica_grande> [carpeta_recortes] [sufijo_salida]
set -e
B=C:/vrp-trabajo/temporales/s225/villarrica
K=$1
REC=${2:-$B/recortes_nodd/v375}
O=$B/medir/salidas/$K${3:-}
mkdir -p $O
export VRP_GEOM=$B/medir/geom/villarrica.json VRP_INS=$B/medir/insumos VRP_SIN_COMPARAR=1
export VRP_NOCHE_INI=2026-09-14 VRP_NOCHE_FIN=2026-12-13 VRP_REC=$REC VRP_OUT=$O
python -I $B/medir/scripts/medir_r.py v375 $K > $O/medir_salida_consola.txt 2>&1
python -I $B/medir/scripts/analisis_v.py $O/pasadas.csv $B/insumos/registro_vrp_consolidado.csv 2026-09-14 2026-12-13 $O/analisis.json > $O/analisis_salida.txt 2>&1
echo "listo $K"
