#!/usr/bin/env bash
# S160 (R13, hallazgo H-V1 de la auditoría de Mirova-v1): baja los dos CSV de MIROVA y regenera
# data/mirova/<Vol>.json. Es el cuerpo de los pasos de `.github/workflows/sync-mirova-csv.yml`
# movido tal cual a un archivo, para que el bucle de push lo pueda volver a correr sobre
# origin/main en vez de rebasar.
#
# POR QUÉ un archivo y no los pasos del workflow: si el push pierde la carrera, lo correcto es
# volver a origin/main y rehacer el trabajo, no mezclar el CSV como texto (`git pull --rebase
# -X theirs` dejaba filas dos veces o ninguna: commit 81dd25ce3, 822 duplicados y 163 llaves
# menos). Rehacer el trabajo exige correr la misma descarga y la misma regeneración dos veces,
# y dos copias del mismo código en el yml envejecen por separado (A102).
#
# Qué se baja y cómo se regenera no cambia respecto del workflow anterior (mismas URL, mismas
# defensas del OCR, mismo comando de rebuild). S216: el rebuild corre cuando cambió el consolidado o el OCR.
#
# Escribe en $GITHUB_OUTPUT (si existe): changed, ocr_changed, ocr_bad, reintento, rebuild_fallo.
# Sale en rojo sólo si no se pudo bajar el consolidado (igual que antes, con `set -e`); un rebuild que falla sale
# en rojo en el último paso del workflow (rebuild_fallo, S216 R13FAA-108).
set -eu

salida() { echo "$1" >> "${GITHUB_OUTPUT:-/dev/null}"; }

# S213 (C-510 de la auditoría integral): cada curl lleva tope. Sin él, un servidor que acepta la conexión y no
# responde cuelga el job, y como el workflow comparte `group: push-main` con el NRT, el push del NRT queda en cola
# hasta el tope de 6 h de GitHub. Los dos CSV pesan 10 MB y 0,7 MB y bajan en segundos; 90 s es holgura, no
# expectativa. Test: tests/test_sync_mirova_disparo_s213.py.
# S243: con reintento acotado. Antes no lo tenía porque «el bucle de push ya vuelve a correr este script», pero ese
# bucle sólo corre si la descarga salió bien: del 2026-12-24 al 26 cinco corridas quedaron rojas al primer error 503 de
# GitHub. Hasta 5 reintentos cada 10 s y ninguno después de los 60 s (`--retry-max-time`): una caída larga suelta
# push-main pronto y una conexión colgada (90 s) no se repite. `--retry-all-errors` cubre también el archivo cortado.
# Test: tests/test_sync_comparacion_sectores_vigilados_s243.py.

# --- Consolidado (antes: pasos "Download fresh CSV" y "Check if changed") ---
curl -fsSL --connect-timeout 20 --max-time 90 --retry 5 --retry-all-errors --retry-delay 10 --retry-max-time 60 \
  "https://raw.githubusercontent.com/MendozaVolcanic/Mirova-v1/main/monitoreo_satelital/registro_vrp_consolidado.csv" \
  -o latest_consolidado.csv.new || { echo "::error::no se pudo bajar el consolidado desde Mirova-v1"; exit 1; }
# S243: una página de error servida con código 200 no es la tabla de MIROVA. Se mira sólo la cabecera y que haya filas:
# que falten llaves se avisa más abajo y no se rechaza (S160).
if [ "$(wc -l < latest_consolidado.csv.new)" -lt 2 ] || ! head -1 latest_consolidado.csv.new | grep -q "Fecha_Satelite_UTC"; then
  echo "::error::consolidado inválido: sin la cabecera esperada o sin filas; sigue la copia vigente"
  rm -f latest_consolidado.csv.new
  exit 1
fi

if cmp -s latest_consolidado.csv latest_consolidado.csv.new; then
  echo "CSV sin cambios, skip commit"
  changed=false
  rm latest_consolidado.csv.new
else
  # S160 (hallazgo 245 de docs/AUDIT_S160.md): avisa si la copia nueva perdió llaves de la vigente.
  # Avisa, no rechaza (puede congelar la referencia): escribe llaves_perdidas en $GITHUB_OUTPUT y el
  # último paso del workflow pone la corrida en rojo. Test: tests/test_avisar_llaves_perdidas_s160.py.
  python scripts/avisar_llaves_perdidas_consolidado.py latest_consolidado.csv latest_consolidado.csv.new || true
  mv latest_consolidado.csv.new latest_consolidado.csv
  changed=true
  echo "Rows: $(wc -l < latest_consolidado.csv)"
  echo "Latest date: $(awk -F, 'NR==2{print $2}' latest_consolidado.csv | head -c 16)"
fi
salida "changed=$changed"

# --- OCR (antes: paso "Download fresh OCR CSV from Mirova-v1") ---
# Mismas defensas que el consolidado (archivo temporal + cmp) más dos que el consolidado no
# tiene y que acá hacen falta: el OCR es la entrada de un rótulo que lee el geólogo, así que un
# archivo vacío o truncado es peor que un archivo viejo.
#
# POR QUE no aborta: este sync también trae el consolidado. Si el OCR viene mal, se salta el
# OCR, el consolidado igual se commitea, y el último paso del workflow deja la corrida en ROJO
# para que el fallo no pase en silencio (A87).
OCR=data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv
URL=https://raw.githubusercontent.com/MendozaVolcanic/Mirova-v1/main/monitoreo_satelital/registro_vrp_ocr.csv
ocr_changed=false; bad=false
if ! curl -fsSL --connect-timeout 20 --max-time 90 --retry 5 --retry-all-errors --retry-delay 10 --retry-max-time 60 "$URL" -o "$OCR.new"; then
  echo "::error::no se pudo bajar el OCR desde Mirova-v1"
  bad=true
else
  nuevas=$(wc -l < "$OCR.new"); viejas=$(wc -l < "$OCR")
  cabecera=$(head -1 "$OCR.new")
  # Vacío / sin la cabecera esperada / más corto que lo que ya tenemos:
  # el registro de MIROVA sólo crece, así que encogerse es truncamiento.
  if [ "$nuevas" -lt 2 ] || ! printf '%s' "$cabecera" | grep -q "Fecha_Satelite_UTC" \
     || [ "$nuevas" -lt "$viejas" ]; then
    echo "::error::OCR invalido: lineas=$nuevas (previas=$viejas) cabecera='${cabecera:0:60}'"
    rm -f "$OCR.new"
    bad=true
  elif cmp -s "$OCR" "$OCR.new"; then
    echo "OCR sin cambios, skip commit"
    rm -f "$OCR.new"
  else
    mv "$OCR.new" "$OCR"
    ocr_changed=true
    echo "OCR rows: $nuevas (antes $viejas)"
    echo "OCR latest date: $(tail -1 "$OCR" | cut -d, -f2)"
  fi
fi
salida "ocr_changed=$ocr_changed"
salida "ocr_bad=$bad"

# --- JSON por volcán (antes: paso "Rebuild data/mirova/<Vol>.json from CSV (F54 fix)") ---
# F54/S77: el dashboard frontend NO lee latest_consolidado.csv directamente. Lee
# data/mirova/<Volcano>.json (records filtrados por volcán) generados por
# scripts/rebuild_mirova_from_consolidado.py. Sin esto, sync del CSV mantenía latest_consolidado
# fresh pero data/mirova/*.json quedaban congelados meses -> banner stale F49 aparecía aunque el
# sync funcionaba. Detectado S77 2026-05-25.
#
# Mapping JSON_stem -> "Volcan" en CSV (verificado 2026-05-25).
# 11 Tier A según volcanoes.yaml mirova_monitored=true.
# S216 (R12FZ-110, decisión 3 del acta de la ronda 12 de Codex): también cuando cambió sólo el OCR. El JSON por
# volcán se arma con el consolidado Y el OCR; si sólo llegaba una fila del OCR, el CSV nuevo se commiteaba pero el
# tablero seguía con la referencia vieja hasta el siguiente cambio del consolidado (3 de 72 commits del OCR desde el
# 1-nov, 0,84 h de mediana de rezago, medido por el verificador). Un OCR inválido deja ocr_changed=false y no entra.
# Prueba: tests/test_sync_mirova_ocr_regenera_s216.py.
#
# S216 (R13FAA-108, decisión 3 del acta de la ronda 13 de Codex): un rebuild que falla ya no queda en un WARN. Antes el
# script salía 0, el workflow commiteaba el CSV nuevo con el JSON viejo de ese volcán y el sync siguiente, con los CSV
# iguales, no regeneraba: el tablero mostraba la referencia de MIROVA atrasada sin aviso hasta el siguiente cambio del
# consolidado. Ahora los demás volcanes se regeneran y se commitean igual (el script sigue saliendo 0), rebuild_fallo=true
# deja la corrida en rojo en el último paso (como ocr_bad), y PENDIENTE guarda los volcanes que fallaron: mientras exista,
# el sync siguiente regenera aunque los CSV no cambien (reintento=true) y la quita cuando todos salen bien.
PENDIENTE=data/mirova/.rebuild_pendiente
reintento=false; fallaron=""
[ -f "$PENDIENTE" ] && reintento=true
if [ "$changed" = true ] || [ "$ocr_changed" = true ] || [ "$reintento" = true ]; then
  for entry in \
    "PuyehueCordonCaulle|Puyehue-Cordon Caulle" \
    "Villarrica|Villarrica" \
    "Lascar|Lascar" \
    "Copahue|Copahue" \
    "NevadosDeChillan|Nevados de Chillan" \
    "Llaima|Llaima" \
    "Chaiten|Chaiten" \
    "PlanchonPeteroa|PlanchonPeteroa" \
    "Lastarria|Lastarria" \
    "Isluga|Isluga" \
    "Tupungatito|Tupungatito"
  do
    stem="${entry%%|*}"
    csvname="${entry##*|}"
    echo "Rebuilding data/mirova/${stem}.json from CSV (Volcan='${csvname}')"
    python scripts/rebuild_mirova_from_consolidado.py \
      "$stem" "$csvname" \
      --source latest_consolidado.csv \
      --ocr data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv \
      || { echo "::error::falló el rebuild de data/mirova/${stem}.json (sigo con los demás; queda en $PENDIENTE)"; fallaron="$fallaron $stem"; }
  done
  if [ -n "$fallaron" ]; then
    mkdir -p "$(dirname "$PENDIENTE")"; echo "$fallaron" > "$PENDIENTE"
  else
    rm -f "$PENDIENTE"
  fi
fi
salida "reintento=$reintento"
salida "rebuild_fallo=$([ -n "$fallaron" ] && echo true || echo false)"
exit 0
