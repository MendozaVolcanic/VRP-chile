#!/bin/bash
# Frente E S213: simula, sin worktree y sin tocar el checkout, si el `git revert -m 1` del merge de cada
# PR de encendido choca sobre la base e956bd923. Un revert -m 1 de M equivale a una mezcla de tres vias con
# base = M, nuestro = la base, el otro = M^1. `git merge-tree --write-tree` la hace en memoria.
# Pregunta 1: si el revert chocara, esto lo veria? Si: merge-tree lista los archivos en conflicto.
# Pregunta 2: control positivo: el revert de cada merge sobre SU PROPIO commit (nuestro = M) no puede chocar
# (debe dar 0) y el revert de M sobre M^1 deshace todo; control negativo de conflicto: revertir #934
# sobre su punta con un cambio en una linea del flag lo provoca (no se puede sin escribir; se omite y se dice).
export MSYS_NO_PATHCONV=1
cd "/c/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
BASE=e956bd92364a2f460b7097304c1cad1003b9fc8d
for M in 499935c37:934_MODIS e23054dcb:974_V375 9a6cf976d:983_V750; do
  c=${M%%:*}; n=${M##*:}
  echo "== revert -m 1 de $n ($c) sobre la base ${BASE:0:9}"
  out=$(git merge-tree --write-tree --name-only --merge-base=$c $BASE $c^1 2>&1); rc=$?
  echo "codigo $rc (0 limpio, 1 conflicto)"
  echo "$out" | sed -n '2,/^$/p' | grep -v '^$' | sed 's/^/  conflicto: /'
  echo "-- control: el mismo revert sobre el propio merge ($c)"
  git merge-tree --write-tree --name-only --merge-base=$c $c $c^1 >/dev/null 2>&1; echo "codigo control $?"
done
