#!/bin/bash
# vb_s7_comprobaciones.sh (verificador B, S213). Comprobaciones de lectura sobre la instantanea de e956bd923
# (D:\vrp-trabajo\temporales\s213-audit\main, verificada IGUAL por git hash-object a e956bd923 para los archivos citados).
# P1/P2: cada bloque imprime el denominador (n de archivos o lineas) junto al conteo; un 0 sin su n no se acepta.
S=/d/vrp-trabajo/temporales/s213-audit/main
cd "$S"
echo "## A. flag efectivo ENABLE_DAYTIME_MODIS por perfil (carga real de pipeline.profile, control: perfiles guardia/sombra deben dar False)"
for p in mirova_equivalent guardia_k_modis guardia_k_viirs experimental sombra_34 sombra_codigo_mirova; do
  VRP_PROFILE=$p PYTHONIOENCODING=utf-8 python -I -c "
import sys; sys.path.insert(0,'.')
from pipeline import profile as P
print('$p', 'DAY_MODIS=',P.ENABLE_DAYTIME_MODIS,'DAY_VIIRS=',P.ENABLE_DAYTIME_VIIRS)" 2>&1 | tail -1
done
echo "## B. nrt.yml corre --profile mirova_equivalent"; grep -n -- "--profile mirova_equivalent" .github/workflows/nrt.yml | head -3
echo "## C. yaml l.539"; grep -n "enable_daytime_modis" pipeline/profiles/mirova_equivalent.yaml
echo "## D. CLAUDE.md l.76"; sed -n 76p CLAUDE.md | cut -c1-60
echo "## E. D27 titulo y l.3176"; sed -n 3102p docs/MIROVA_DIVERGENCES.md | cut -c1-120; sed -n 3176p docs/MIROVA_DIVERGENCES.md | cut -c1-110
echo "## F. D27: menciones de S193 dentro de D27 (l.3102-3178)"; sed -n 3102,3178p docs/MIROVA_DIVERGENCES.md | grep -c "S193"
echo "## G. D23 l.2970-2972"; sed -n 2970p docs/MIROVA_DIVERGENCES.md | cut -c1-140; sed -n 2972p docs/MIROVA_DIVERGENCES.md | cut -c1-140
echo "## H. via: l.519, 561-564, 571, 577"; sed -n '519p;562p;564p;571p;577p' pipeline/mirova_v750_codigo.py | cut -c1-120
echo "## I. ficha l.12,16,21,29(datos personales),37 y encabezado l.4-5"
for n in 4 5 12 16 21 37; do printf "l.%s: " $n; sed -n ${n}p docs/FICHA_SDA_VRP_CHILE.md | cut -c1-140; done
python -I -c "
t=open('docs/FICHA_SDA_VRP_CHILE.md',encoding='utf-8').read().split('\n')[28]
i=t.find('Datos personales'); print('l.29 contiene \"Datos personales\":', i>=0, '| ...', t[i-1:i+40].encode('ascii','replace').decode())"
echo "## J. cabeceras FICHA en pipeline/*.py (primeras 30 lineas, sin distinguir mayusculas) n="$(ls pipeline/*.py | wc -l)
for f in pipeline/*.py; do c=$(grep -c -i ficha "$f"); [ "$c" = "0" ] && echo "SIN: $f ($(wc -l < $f) lineas)"; done
echo "## K. cabecera banderas_viirs_l1b l.1"; sed -n 1p pipeline/banderas_viirs_l1b.py | cut -c1-100
echo "## L. tests que exigen la cabecera (grep FICHA SDA en tests)"; grep -rl "FICHA SDA" tests | head
echo "## M. via l.3-8"; sed -n 3,8p pipeline/mirova_v750_codigo.py | cut -c1-140
echo "## N. guiones largos/medios (regla de Nicolas: 0)"
for f in CLAUDE.md docs/FICHA_SDA_VRP_CHILE.md docs/MIROVA_DIVERGENCES.md; do printf "%s largos=%s medios=%s\n" $f "$(grep -o '—' $f | wc -l)" "$(grep -o '–' $f | wc -l)"; done
echo "## O. store/process_modis importan ENABLE_DAYTIME_MODIS por valor; diurno.py lo lee vivo"; sed -n 57p pipeline/store.py; sed -n 142p pipeline/process_modis.py; sed -n 96,99p pipeline/diurno.py | cut -c1-120
echo "## P. docs del loop (fcca5106e) vs main: lineas"
wc -l docs/MIROVA_DIVERGENCES.md docs/FICHA_SDA_VRP_CHILE.md ../loop/docs/MIROVA_DIVERGENCES.md ../loop/docs/FICHA_SDA_VRP_CHILE.md
