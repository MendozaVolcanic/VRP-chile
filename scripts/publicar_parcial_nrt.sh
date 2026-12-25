#!/usr/bin/env bash
# R9FW-111 (S234): publica lo que el NRT procesó antes de fallar. Lo llama nrt.yml sólo cuando el pipeline falló y sin
# overwrite. El trabajo queda rojo igual (nrt-retry.yml y los avisos no cambian). El commit normal es otro paso.
# Prueba: tests/test_nrt_dia_nuevo_primero_r9fw111_s234.py
set -u
VOLCAN="$1"
# Segundo candado, además del `if` de nrt.yml: el push de abajo va a main, así que desde otra rama subiría su código.
[ "$(git rev-parse --abbrev-ref HEAD)" = "main" ] || { echo "::error::sólo se publica desde main"; exit 1; }
python scripts/validar_parcial_nrt.py "$VOLCAN" || exit 1
# Un corte por tiempo puede dejar el índice de miniaturas a medias: se vuelve al publicado, el dato sale igual.
MINI="data/miniaturas/$VOLCAN"
if [ -f "$MINI/indice.json" ] && ! python -c "import json,sys; json.load(open(sys.argv[1], encoding='utf-8'))" "$MINI/indice.json" 2>/dev/null; then
  echo "::warning::$VOLCAN: índice de miniaturas ilegible, se conserva el publicado"
  git checkout HEAD -- "$MINI"
fi
git config user.name  "vrp-bot"
git config user.email "vrp-bot@github-actions"
git add "data/mirova_equivalent/$VOLCAN.json"
git add -A -- "$MINI" 2>/dev/null
git add "data/cobertura/$VOLCAN.json" 2>/dev/null
git diff --staged --quiet && { echo "Nada nuevo antes de la falla en $VOLCAN"; exit 0; }
git commit -q -m "NRT update $VOLCAN $(date -u '+%Y-%m-%d %H:%M UTC') (parcial, la corrida fallo despues)" || exit 1
# S236 (A-09): validar_parcial_nrt.py comparó con lo que había al partir; si otro proceso subió este volcán después, se
# vuelve a comprobar contra la punta remota tras cada rebase (en un rebase, -X theirs hace ganar al commit propio).
PROPIO=$(git rev-parse HEAD); SUBI=
for attempt in 1 2 3 4 5 6 7 8; do
  # S238: sólo la punta de main (un merge ajeno bajaba 1 GB de historia), y encima el commit propio. SUBI: si la punta
  # es lo que ya se intentó subir, la subida llegó aunque respondiera error.
  git fetch --no-tags --depth=1 origin main && { [ "$(git rev-parse FETCH_HEAD)" != "$SUBI" ] || exit 0; } && git reset -q --keep "$PROPIO" && git rebase -X theirs --onto FETCH_HEAD "$PROPIO^" && python scripts/validar_tras_rebase.py "$PROPIO" && SUBI=$(git rev-parse HEAD) && git push origin HEAD:main && exit 0
  git rebase --abort 2>/dev/null
  sleep $((attempt * 5 + RANDOM % 16))
done
echo "::error::$VOLCAN: no se pudo subir lo parcial en 8 intentos"; exit 1
