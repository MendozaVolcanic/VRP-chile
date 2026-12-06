#!/bin/bash
# m701: simulación de git revert -m 1 sobre main e956bd923 sin tocar árbol ni índice (reproduce m701_salida.txt)
R="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"; M=e956bd92364a2f460b7097304c1cad1003b9fc8d
TMPO="D:/vrp-trabajo/temporales/s213-audit/ve/objs"; mkdir -p "$TMPO"; REAL="$R/.git/objects"
for pair in "MODIS_934:499935c37" "V375_974:e23054dcb" "V750_983:9a6cf976d"; do n=${pair%%:*}; c=${pair##*:}
 GIT_OBJECT_DIRECTORY="$TMPO" GIT_ALTERNATE_OBJECT_DIRECTORIES="$REAL" git -C "$R" merge-tree --write-tree --name-only --messages --merge-base=$c $M ${c}^1 > salida_$n.txt 2>&1
 echo "$n: $(grep -c '^CONFLICT' salida_$n.txt) lineas CONFLICT"
done
