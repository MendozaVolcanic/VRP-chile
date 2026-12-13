set -euo pipefail
export MSYS_NO_PATHCONV=1
HASTA=2026-12-12; SALIDA=seco/ensayo_final
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
WT="D:/vrp-trabajo/worktrees/s223_prereg_ensayo_final"
P="D:/vrp-trabajo/temporales/s223/modis_dia_prereg"
SELLO=c889efcb19ae1336619fa4956926ef827f54fffb
RAMA_SELLO=s223-prereg-modis-dia
# 1. El sello local cuadra con sus archivos y con el del remoto (origin/main si ya se mergeó; si no, la rama).
(cd "$P" && sha256sum -c PREREGISTRO.sha256)
git -C "$REPO" fetch origin --prune
REF=origin/main; git -C "$REPO" cat-file -e "$REF:experiments/_s223_prereg_modis_dia/PREREGISTRO.sha256" 2>/dev/null || REF="origin/$RAMA_SELLO"
git -C "$REPO" show "$REF:experiments/_s223_prereg_modis_dia/PREREGISTRO.sha256" | diff - "$P/PREREGISTRO.sha256"
[ -z "$(git -C "$REPO" log "$REF" --since=2026-12-14T00:00:00Z --format=%H -- experiments/_s223_prereg_modis_dia)" ]
SELLO_PR=$(gh api repos/MendozaVolcanic/VRP-chile/issues/1339/comments --paginate --jq '.[] | select(.body | startswith("SELLO S223")) | select(.created_at < "2026-12-14T00:00:00Z") | select(.created_at == .updated_at) | .body' | head -1 | grep -o '[0-9a-f]\{64\}' | head -1)
[ -n "$SELLO_PR" ] && [ "$SELLO_PR" = "$(sha256sum "$P/PREREGISTRO.sha256" | cut -c1-64)" ]
# 2. La salida no existe todavía: la corrida oficial es la primera que termina este bloque sin error.
[ ! -e "$P/$SALIDA" ] || { echo "ya existe $P/$SALIDA: renombrarla a ${SALIDA}_intento_N sin leerla y repetir"; exit 1; }
# 3. Worktree sparse desechable con los datos de hoy y el código sellado.
if [ -e "$WT" ]; then git -C "$REPO" worktree remove --force "$WT"; fi
git -C "$REPO" worktree add --detach --no-checkout "$WT" origin/main
cd "$WT"; [ "$(git rev-parse --show-toplevel)" = "$WT" ]
git sparse-checkout set --cone experiments/_s196_latencia scripts pipeline data/mirova_equivalent
git checkout --detach origin/main
git checkout "$SELLO" -- experiments/_s196_latencia scripts pipeline volcanoes.yaml
[ "$(git hash-object experiments/_s196_latencia/latencia.py)" = 4a6de52871f4252c96223bd80b885910a98b8ce2 ]
mkdir -p "$P/$SALIDA"; git rev-parse HEAD > "$P/$SALIDA/head_datos.txt"
# 4. Medición y lectura.
python "$P/bajar_pages_por_dia.py" 2026-11-29 "$P/$SALIDA/pages_runs.json"
python experiments/_s196_latencia/latencia.py --desde 2026-11-29 --hasta "$HASTA" --hasta-dia-modis "$HASTA" \
    --pages "$P/$SALIDA/pages_runs.json" --bajar-mirova --out "$P/$SALIDA"
git log origin/main --since=2026-11-29 --until=2026-12-28 --format='%h %cI %s' \
    -- .github/workflows/nrt.yml .github/workflows/pages-deploy.yml > "$P/$SALIDA/cambios_transporte.txt"
python "$P/leer_prereg.py" --out "$P/$SALIDA" --repo "$WT" --desde 2026-11-29 --hasta "$HASTA"
sha256sum "$P/$SALIDA"/* > "$P/$SALIDA.sha256"
