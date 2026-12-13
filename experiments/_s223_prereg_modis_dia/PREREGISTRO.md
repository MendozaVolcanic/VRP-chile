# Preregistro S223: ¿MODIS de día ya llega al tablero a la par de MIROVA?

Escrito y sellado el 2026-12-13 (UTC), antes de que exista ningún dato de la ventana. El sello es
`PREREGISTRO.sha256`, en esta carpeta (`D:\vrp-trabajo\temporales\s223\modis_dia_prereg\`): cubre este archivo,
`leer_prereg.py` y `bajar_pages_por_dia.py`. Para que el sello pruebe la fecha y no sólo el contenido, los cuatro
archivos van además en un commit empujado el mismo día a la rama `s223-prereg-modis-dia` de
MendozaVolcanic/VRP-chile, carpeta `experiments/_s223_prereg_modis_dia/` (PR #1339, sin mergear hasta que lo revise
la coordinadora). La fecha la fija un comentario del PR que empieza con «SELLO S223» y lleva el sha256 de
`PREREGISTRO.sha256`: GitHub pone su hora de creación y marca si se edita. Vale el primer comentario así creado antes
del 2026-12-14 00:00 UTC y no editado; el bloque de lectura lo comprueba, y comprueba también que ningún commit
posterior a esa hora tocó la carpeta. Nada de lo que sigue se cambia después; una
corrección va en un archivo nuevo con su propio sello y la lectura dice cuál usó.

## Por qué

La medición de S222 (`D:\vrp-trabajo\temporales\s222\latencia\INFORME.md`, línea 13) dio, para las pasadas diurnas de
MODIS pareadas con MIROVA del 2026-11-29 al 2026-12-12, VRP menos MIROVA +1,53 h de mediana: más lento. El corte de
la segunda semana (12-06 a 12-12, +0,29 h) se eligió después de mirar: es una sospecha, no una prueba (A111, A90).
Sólo una ventana fijada antes de que existan los datos, leída con una regla fijada antes, puede decir si los disparos
de tarde del cron externo pusieron a MODIS de día a la par.

La ventana de S222 además mezcla satélites: del 11-29 al 12-01 hay Terra y Aqua (Terra, último record el
2026-12-01; las medianas diarias de esos días mixtos fueron 1,17, 6,69 y 29,35 h) y desde el 12-02, sólo Aqua. Desde el 2026-12-02 el único MODIS que existe es Aqua
(verificado: en `data/mirova_equivalent/` de origin/main c889efcb1 los 192 records MODIS desde el 2026-12-02 son
`MODIS_AQUA`; Terra cesó el 2026-12-01 según `reference_s202_cmr_congelado_lance_carpetas.md`). La ventana nueva es
entera de Aqua.

## Pregunta y unidad

Pregunta: en las pasadas diurnas de MODIS de los 11 Tier A, ¿el tablero de VRP Chile publica a la par de MIROVA?

Unidad de observación: la pasada pareada (volcán y pasada con fila en ambos sistemas, adquisición a 3 min o menos,
como en latencia.py). Unidad de independencia: el **día UTC**. Las pasadas de un mismo día salen del mismo gránulo o de
dos órbitas seguidas y las procesa el mismo disparo del cron, así que su diferencia es casi idéntica; contarlas como
independientes sería pseudorreplicación. Y días vecinos se parecen cuando cambia el régimen (un arreglo del cron, Aqua
a la deriva): en S222 las medianas diarias bajan de unas 2,5 h a unas 0,1 h en una semana. Por eso el intervalo
remuestrea **bloques de 3 días seguidos**, no pasadas ni días sueltos.

## Ventana (fija)

**Del 2026-12-14 00:00 al 2026-12-27 23:59 UTC** (14 días). Por qué 14 y no 7: la unidad independiente es el día; 7
días dan a lo más 7 grupos (la segunda semana de S222 tuvo 6, porque el 12-08 Aqua no dio pasada de día) y no
alcanzan el mínimo de abajo. 14 días es además el largo de la ventana de S222. Empieza mañana para que ningún dato suyo
exista hoy.

**Fecha de lectura: el 2026-12-30 UTC**, o el primer día siguiente en que el bloque de lectura termine sin error.
latencia.py excluye records que entraron más de 48 h después de la adquisición; a las 48 h del fin de la ventana, más
un día para el scraper de Mirova-v1 y los despliegues de Pages, el conjunto de pasadas queda cerrado. Leer un día más
tarde no cambia el conjunto: las exclusiones son por hora de entrada, la hora de MIROVA es la primera vez que el
scraper vio la pasada y los despliegues se bajan día por día (abajo).

**Extensión única, automática:** si la lectura da `SIN_LECTURA` (falta de pasadas), la ventana se extiende una sola vez
hasta el 2027-01-10 23:59 UTC (del 2026-12-14 al 2027-01-10) y se lee el 2027-01-13 UTC (o el primer día siguiente
sin error) con el mismo bloque, cambiando sólo `HASTA=2027-01-10` y `SALIDA=lectura_ext`. Si la extensión tampoco
alcanza, el resultado final es `SIN_LECTURA` y hace falta un preregistro nuevo. No hay otra extensión ni otro recorte.

## Métrica primaria

`grupos["MODIS|dia"]["diferencia_tablero_menos_mirova"]` de `resumen.json` de latencia.py: mediana, p10 y p90 de
(hora de publicación en el tablero menos hora en que el scraper vio la pasada en MIROVA), en horas, sobre las pasadas
pareadas. Positivo: VRP más lento. `leer_prereg.py` recalcula la mediana desde `pasadas.csv`; si no coincide con
`resumen.json` (n y mediana), el veredicto es `SIN_LECTURA_INCONSISTENTE` (un desacuerdo entre dos cálculos
deterministas es un defecto, no un dato).

**Intervalo:** IC 90 % de esa mediana por remuestreo circular de bloques de 3 días seguidos (en el orden de los días
con pasada pareada), B = 10.000, semilla 20261213, percentiles 5 y 95 de las 10.000 medianas. Todo en
`leer_prereg.py::ic90_bloques`.

## Umbral de empate: ±0,25 h (15 min)

1. Lo que el instrumento no mide suma del orden de 10 min y va en sentidos opuestos (SIN MEDIR, cota de diseño): la
   hora de MIROVA es la del scraper de Mirova-v1, que consulta cada 5 min (de 0 a 5 min del lado de MIROVA); la hora
   del tablero es el término del despliegue de Pages, sin caché de CDN ni de navegador (del orden de minutos del lado
   nuestro, INFORME de S222, línea 39). Una diferencia menor que eso no se puede atribuir a ninguno de los dos.
2. Coherencia con lo ya dicho: MODIS de noche se llamó empate en S222 (INFORME, líneas 20 y 38) con medianas de 2,41
   contra 2,35 h y una mediana de la diferencia de +0,16 h (línea 10). Un umbral de 15 min mantiene ese criterio; uno más estrecho lo contradiría sin motivo nuevo.
3. Se fija sin haber visto ningún dato de la ventana y no se ajusta a la potencia que muestre la corrida en seco.

## Regla de veredicto (sin grados de libertad)

**Suficiencia:** al menos **40 pasadas pareadas** y al menos **8 días UTC distintos con pasada pareada**. Si no,
`SIN_LECTURA` (y corre la extensión única). Con Aqua sola hay unas 8 a 16 pasadas diurnas pareadas por día; 8 días es
el mínimo para que los bloques de 3 días tengan variedad, y 40 pasadas descartan una ventana con medio sistema caído.

**Dos lecturas, una regla.** Con IC 90 % = [lo, hi]:
- `ADELANTE` si hi < -0,25 h; `ATRAS` si lo > +0,25 h; `EMPATE` si -0,25 ≤ lo y hi ≤ +0,25 h; `INDETERMINADO` en
  cualquier otro caso.

La regla se aplica dos veces: (a) a las pasadas pareadas; (b) al **peor caso**, que agrega, en su día, cada pasada
diurna de MODIS que MIROVA tiene para los 11 Tier A en la ventana (consolidado bajado en la misma corrida, sin
duplicados por volcán y minuto) y que no tiene pasada pareada nuestra a 3 min o menos, con atraso infinito. Por qué:
latencia.py parte de nuestros records; una pasada que nunca publicamos, que entró por relleno a más de 48 h o que no
llegó al tablero no aparece en la diferencia y la haría ver mejor de lo que es. **El veredicto es el de (a) si (a) y
(b) coinciden; si no, `INDETERMINADO`.** No hay otra marca ni reserva que matice el veredicto.

Respuesta a la pregunta: «sí, a la par» si `EMPATE` o `ADELANTE`; «no» si `ATRAS`; «no se sabe» si `INDETERMINADO`;
«sin lectura» si `SIN_LECTURA` o `SIN_LECTURA_INCONSISTENTE`. El resultado se comunica con la frase que escribe
`leer_prereg.py` en el campo `frase` de `veredicto.json`, tal cual (veredicto, mediana, IC, p90, n, días, peor caso y
cobertura). Un `INDETERMINADO` se informa como tal; no se reinterpreta por el lado en que cae la mediana.

La regla mira sólo la mediana: «a la par» quiere decir que la pasada típica llega a la par. La cola va en la frase
(p90) y no cambia el veredicto.

## Lo que se informa y no cambia nada

- Conteo de pasadas por `sensor` (se espera sólo `MODIS_AQUA`; si aparece `MODIS_TERRA`, entra igual, porque la
  pregunta es por MODIS de día). Si Aqua deja de entregar, decide la suficiencia.
- Mediana por día, `vrp_primero`, fracción de pasadas con más de 1 h de atraso, fracción con la hora de MIROVA a más de
  4 h (`fraccion_mirova_mas_de_4h`).
- Lista de commits en origin/main del 2026-12-14 al 2026-12-28 sobre `.github/workflows/nrt.yml` y
  `.github/workflows/pages-deploy.yml` (`cambios_transporte.txt`). Sólo para el registro: no marca ni matiza el
  veredicto en ningún sentido. El cron externo no está en git y no se lista.

**Límite declarado, sin control:** una caída del scraper de Mirova-v1 atrasa la hora de MIROVA y empuja hacia
`EMPATE` o `ADELANTE`, la dirección favorable a la mejora. No hay forma limpia de separarla de un atraso real de
mirovaweb.it con lo que guarda el consolidado. Se informa `fraccion_mirova_mas_de_4h` (en la ventana de S222, la hora
de MIROVA pareada nunca pasó de 3,77 h) y queda dicho aquí, antes de leer.

## Qué no se mira antes de la lectura

Hasta la fecha de lectura nadie (ninguna sesión, ningún subagente) corre latencia.py ni ningún cálculo de latencia con
adquisiciones desde el 2026-12-14, ni compara horas de publicación de VRP y MIROVA de pasadas MODIS diurnas de la
ventana. Los avisos operacionales (corridas fallidas del NRT, vigilancia de cadencia del cron) se pueden leer para
operar, porque una caída es un hecho de operación, pero no se saca de ellos ninguna cifra de latencia de la ventana.
Si alguien ve una cifra por accidente, se anota en la lectura con fecha y quién.

## Bloque de lectura (Git Bash, se corre entero)

El código de medición es el de origin/main **c889efcb19ae1336619fa4956926ef827f54fffb** (latencia.py blob
4a6de52871f4252c96223bd80b885910a98b8ce2, el mismo de S222). Los datos y la historia de git son los de origin/main del
día de la lectura, porque latencia.py busca el primer commit de cada record en la historia del worktree. Los
despliegues de Pages no los baja latencia.py (`--bajar-pages` pide todo junto y la API de GitHub corta en 1000 runs:
medido el 2026-12-13, 1910 pedidos y 1000 entregados, a unos 35 por día) sino `bajar_pages_por_dia.py`, que pide día
por día y sale con error si un día no cuadra con su total.

```bash
set -euo pipefail
export MSYS_NO_PATHCONV=1
HASTA=2026-12-27; SALIDA=lectura
REPO="C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
WT="D:/vrp-trabajo/worktrees/s223_prereg_lectura"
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
python "$P/bajar_pages_por_dia.py" 2026-12-14 "$P/$SALIDA/pages_runs.json"
python experiments/_s196_latencia/latencia.py --desde 2026-12-14 --hasta "$HASTA" --hasta-dia-modis "$HASTA" \
    --pages "$P/$SALIDA/pages_runs.json" --bajar-mirova --out "$P/$SALIDA"
git log origin/main --since=2026-12-14 --until=2026-12-28 --format='%h %cI %s' \
    -- .github/workflows/nrt.yml .github/workflows/pages-deploy.yml > "$P/$SALIDA/cambios_transporte.txt"
python "$P/leer_prereg.py" --out "$P/$SALIDA" --repo "$WT" --desde 2026-12-14 --hasta "$HASTA"
sha256sum "$P/$SALIDA"/* > "$P/$SALIDA.sha256"
```

**Corrida oficial:** la primera en que existe `$SALIDA/veredicto.json`. `leer_prereg.py` es el último paso que puede
fallar antes de escribirlo; lo que corre después (el hash de la salida) no anula el veredicto. Si el bloque falla
antes, sea cual sea la causa, la carpeta de salida parcial se renombra a `lectura_intento_N` (se conserva, es el
registro de los intentos) sin abrir su contenido, y el bloque se repite igual al día siguiente, sin cambiar ningún
argumento. Si falla en tres días distintos, el resultado es `SIN_LECTURA_INCONSISTENTE` y hace falta un preregistro
corregido con sello nuevo, antes de mirar ninguna cifra. El veredicto es el campo `veredicto` de
`$SALIDA/veredicto.json`, y el texto a comunicar, su campo `frase`.

## Corrida en seco (2026-12-13, ventanas anteriores, ya vistas)

Todo en `D:\vrp-trabajo\temporales\s223\modis_dia_prereg\seco\`. Worktree sparse propio
`D:\vrp-trabajo\worktrees\s223_prereg_modis_dia` en origin/main c889efcb1. Ningún dato con adquisición desde el
2026-12-14 existía ni se leyó (el verificador comprobó que el record más nuevo es del 2026-12-13 08:50).

1. **El bloque corre.** Los scripts y los resultados resumidos del seco (`ensayo_final.sh`, `ensayo_final.log`,
   `controles.py`, `potencia.py`, `potencia_salida.txt` y los `veredicto.json`) van también en el commit, carpeta
   `seco/`, fuera del sello: no son regla, son evidencia. Una versión anterior del bloque (sin el paso 1 del sello y con `--bajar-pages`), copiada con
   sólo fechas, worktree y salida cambiados (`seco\ensayo_bloque.sh`, log `seco\ensayo_bloque.log`), ventana 12-06 a
   12-12: exit 0 y `SIN_LECTURA` por 6 días (la suficiencia actúa como se escribió). La versión final del bloque se
   ensayó entera, sello y remoto incluidos, con la ventana 11-29 a 12-12 (`seco\ensayo_final.sh`,
   `seco\ensayo_final.log`, salida `seco\ensayo_final\`); su resultado queda en la nota viva de S223.
2. **Reproduce S222 y puede dar algo distinto de empate (A116).** latencia.py sobre 2026-11-29 a 2026-12-12 con
   `--bajar-pages` (`seco\a_14d_1129_1212\`): MODIS de día 178 pareadas, mediana +1,53 h (p10 0,05, p90 6,69), igual
   que S222. Con la bajada día por día (`seco\c_14d_pages_por_dia\`): los mismos 521 despliegues (0 de diferencia por id), el mismo veredicto y `control_pages` OK. `leer_prereg.py` sobre a_14d:
   13 días, IC 90 % por bloques [0,29; 2,74], peor caso igual (8 pasadas de MIROVA sin pareo nuestro, cobertura
   0,957), veredicto `ATRAS`.
3. **La regla puede dar cada salida (A110)** (`seco\controles.py`, carpetas `seco\control_*`). Con la hora del
   tablero igual a la de MIROVA más un desfase fijo: 0 h da `EMPATE`, +1 h `ATRAS`, -1 h `ADELANTE`. **Nulo con ruido
   real:** las diferencias de los días sólo-Aqua (12-02 a 12-12, 112 pareadas, 10 días) centradas en su mediana (efecto
   cero, mismo ruido entre días) dan IC 90 % [-0,49; 1,73] y `INDETERMINADO`.
4. **Potencia, dicha antes.** Ese nulo dice que si los días de la ventana varían como entre el 12-02 y el 12-12 (que
   incluye el cambio de régimen de los disparos de tarde), ni un efecto cero llega a `EMPATE`: el desenlace sería
   `INDETERMINADO`. Si el régimen se mantiene estable como del 12-09 al 12-12 (medianas diarias 0,05 a 0,35 h), es alcanzable
   a medias: con la regla final, 200 ventanas de 14 días sorteadas de esos 4 días (`seco\potencia.py`, salida
   `seco\potencia_salida.txt`) dan `EMPATE` en 108, `INDETERMINADO` en 92 (28 de ellas por el peor caso). Es
   optimista (4 días de origen, sin dependencia entre vecinos). Se acepta así: no se agranda el umbral ni la ventana
   por esto. Límite aceptado: los bloques circulares unen el último día con el primero y saltan los días sin pasada;
   con 14 días seguidos es un efecto menor.

## Verificación independiente

Un verificador limpio (Sonnet, sin ver el razonamiento de quien escribió) revisó la versión anterior y su informe
está en `verificacion_sonnet.md`. Lo que cambió por sus hallazgos: sello anclado en el remoto (H1); bajada de Pages día
por día (H2); marcas sin regla eliminadas, el peor caso entra a la regla y la lista de transporte queda sólo para el
registro y acotada a dos archivos (H3, H4); cobertura sobre pasadas pareadas (H4); `set -euo pipefail`, corrida
oficial única y fecha de lectura fija (H5); remuestreo por bloques de 3 días y límite del scraper declarado (H6);
nulo con ruido real (H7); percentiles derivados de B y desacuerdo con `resumen.json` como `SIN_LECTURA_INCONSISTENTE`
(H8). Un segundo verificador (Sonnet, `verificacion_sonnet_2.md`) dio H2 a H7 por resueltos y encontró: el remoto
no ataba la fecha (N1: ahora el comentario «SELLO S223» y la ausencia de commits posteriores), una cifra de potencia
de la regla anterior (N2: rehecha con `seco\potencia.py`), finales de línea CRLF que rompían el sha256 fuera de este
computador (N3: el documento va en LF), reglas de corrida oficial que dependían de un juicio (N4), dos citas de S222
mal puestas (N7) y el seco fuera del commit (N8). Quedan aceptados y dichos arriba: el scraper sin control (N5) y los
bloques circulares (N6).
