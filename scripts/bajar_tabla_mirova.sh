#!/usr/bin/env bash
# S246: baja las dos tablas de MIROVA (Mirova-v1) a la carpeta DESTINO. Uso: bajar_tabla_mirova.sh DESTINO
# POR QUÉ: los avisos diarios comparan con la tabla de esta noche. El 2026-12-28 raw.githubusercontent.com respondió 503 y botó
# la comparación diaria a las 03:01 UTC (con 8 intentos en un minuto) y el aviso a las 04:04 UTC (sin reintento). Es el mismo
# archivo por otra puerta: si raw no responde, se pide a la API de GitHub. Y una página de error con código 200 no es la tabla.
set -u
DEST="$1"; mkdir -p "$DEST"
REPO=MendozaVolcanic/Mirova-v1; DIR=monitoreo_satelital
es_tabla() { [ -s "$1" ] && head -1 "$1" | grep -q "Fecha_Satelite_UTC" && [ "$(wc -l < "$1")" -ge 2 ]; }
for f in registro_vrp_consolidado.csv registro_vrp_ocr.csv; do
  rm -f "$DEST/$f"
  curl -fsSL --connect-timeout 20 --max-time 90 --retry 5 --retry-all-errors --retry-delay 10 --retry-max-time 60 \
    -o "$DEST/$f" "https://raw.githubusercontent.com/$REPO/main/$DIR/$f" && es_tabla "$DEST/$f" && continue
  echo "::warning::$f no llegó por raw.githubusercontent.com; se pide a la API de GitHub"
  rm -f "$DEST/$f"
  AUTH=(); [ -n "${GH_TOKEN:-}" ] && AUTH=(-H "Authorization: Bearer $GH_TOKEN")
  curl -fsSL --connect-timeout 20 --max-time 90 --retry 5 --retry-all-errors --retry-delay 10 --retry-max-time 60 \
    ${AUTH[@]+"${AUTH[@]}"} -H "Accept: application/vnd.github.raw" \
    -o "$DEST/$f" "https://api.github.com/repos/$REPO/contents/$DIR/$f?ref=main" && es_tabla "$DEST/$f" && continue
  echo "::error::$f no es la tabla de MIROVA por ninguna de las dos vías"; exit 1
done
