# Encargo al verificador limpio: búsqueda ciega v2 (S221)

Eres el verificador de una prueba preregistrada que corrió otra sesión. No ves su conclusión a propósito: si la
vieras, heredarías sus supuestos. Ves el preregistro, el código y las salidas. Trabaja en español de Chile, sin
guiones largos (usa coma, dos puntos o paréntesis).

## Por qué importa

VRP Chile es el clon propio de MIROVA que usa SERNAGEOMIN para vigilar volcanes. Esta línea busca campos geotermales o
calor persistente débil que nadie ha nombrado, sumando muchas noches de VIIRS 375 m (bandas I04 a 3,7 µm e I05 a
11 µm) bajo el umbral de detección. Si el método se declara válido sin serlo, el geólogo recibe una lista de «campos
nuevos» que son artefactos de terreno; si se declara fallido por un error de código, se cierra una línea que sí
funcionaba. Un v1 ya falló (su tasa de falsos real era 100 veces la supuesta). La lectura de este v2 decide si se
escala a 11 volcanes o se cierra la línea.

## Qué tienes (todo en sólo lectura salvo tu carpeta)

- Preregistro: `D:\vrp-trabajo\temporales\s221\busqueda_ciega_v2\PREREGISTRO.md`
- Sello del preregistro y del analizador, commiteado y empujado antes de correr: rama `s221-ciega-v2-copahue` del repo
  público `MendozaVolcanic/VRP-chile`, archivo `experiments/_s221_ciega_v2/SELLO.txt` (commit `81ff8a6fd`). El run
  `49072297431` de esa rama lo creó el push (puedes leer su hora con `gh run view 49072297431 --json createdAt`).
- Analizador sellado: `...\busqueda_ciega_v2\ciega2.py`. Descargador: `...\bajar.py`. DEM: `...\dem2.py`,
  `dem_Lastarria.npz`, `dem_Copahue.npz`. Agua: `agua_Lastarria.geojson`, `agua_Copahue.geojson` (de `origin/main`).
  Funciones de producción que el analizador importa: `D:\vrp-trabajo\temporales\s220\senal_persistente\datos\mirova_v750_codigo.py`.
- Salidas por volcán: `ciega2_Lastarria_salida.txt`, `ciega2_Lastarria_resumen.json`, `ciega2_Lastarria_celdas.npz`
  y lo mismo para Copahue; consolas `ciega2_*_consola.txt`. Prueba de código previa en Cordón Caulle (datos ya vistos,
  no es evidencia): `ciega2_PuyehueCordonCaulle_*` y `prueba1_ciega2_PuyehueCordonCaulle_*`.
- Mapas sobre imagen satelital: `...\verificador\entradas\mapa2_<Volcan>*.png`.
- Recortes VIIRS (entrada cruda): `C:\Users\nmend\vrp-recortes\ciega_v2\Lastarria\*.npz` (bajados en este computador)
  y `C:\Users\nmend\vrp-recortes\ciega_v2\Copahue\*.npz` (bajados en Actions), con `bajar_log.txt` y
  `bajar_resumen.json`.
- No abras otros archivos de la carpeta (por ejemplo `posthoc_*`, `costo2*`, `INFORME*`): son del autor y contienen su
  lectura.

## Qué hacer

1. **Antes de leer las salidas**, escribe en tu informe la lista de caminos por los que la lectura del resultado
   podría estar mal (el analizador no hace lo que dice el preregistro, el preregistro cambió después del sello, la
   celda del control positivo está mal ubicada, el umbral no es el escrito, una exclusión no escrita, los recortes no
   cubren la grilla o la ventana, el instrumento no podía dar un resultado distinto, etc.).
2. **Sello:** comprueba que el sha256 de `PREREGISTRO.md` y de `ciega2.py` coincide con `SELLO.txt`, que el sha256 que
   imprime cada salida coincide, y que el sello se empujó antes de las corridas en Lastarria y Copahue (hora de cada
   salida, línea 2).
3. **Código contra preregistro, regla por regla** (tabla: regla, cumple o no, ancla `archivo:línea`). Toda desviación
   cuenta, también las anotadas en «Cambios posteriores» (di si cada una se anotó antes de correr).
4. **Re-cálculo independiente**: con tu propio código (puedes importar `remuestrear_grilla`,
   `radiancia_a_temperatura`, `grilla_del_volcan` y `celda_de` de la copia de producción, que el preregistro manda
   usar), recalcula desde los recortes S, R, m4, m5 y mX para las celdas de los controles positivos y para una muestra
   aleatoria de celdas del nulo (tú eliges el tamaño y la semilla), y el umbral T, los conteos de candidatas y de sitios
   desde `ciega2_<Volcan>_celdas.npz`. Di hasta qué diferencia coinciden.
5. **Las dos preguntas del instrumento**: si el método funcionara, ¿esta prueba podría haber dado éxito? (por ejemplo,
   ¿es alcanzable T con la distribución de S?, ¿la celda del control cae donde dice la fuente?, ¿qué nivel de controles
   tuvo?). Si el instrumento estuviera muerto, ¿el resultado se vería distinto?
6. **Veredicto contra el §7 del preregistro**, por criterio y por volcán (SALE, NO SALE o NO EVALUABLE para cada
   control; número de sitios en el nulo), y el veredicto global del método tal como lo define el preregistro, con la
   «lectura si falla» que corresponde. Cita cada número con su archivo y línea.
7. Lo que encuentres fuera de esto va como hallazgo propio.

## Reglas

- Toda afirmación anclada a un resultado de herramienta de tu propia sesión; lo no verificado se marca SOSPECHA.
- Auditar no es arreglar: no modifiques ningún archivo del autor ni los recortes. No toques git salvo lecturas
  (`git show`, `git log`, `gh run view`, `gh api` de lectura). No bajes nada de LAADS.
- Escribe sólo en `D:\vrp-trabajo\temporales\s221\busqueda_ciega_v2\verificador\` (tope 300 MB) y en tu carpeta
  temporal. Detente si C: o D: bajan de 3 GB libres.
- Nada de citas ni comentarios del usuario del repo en lo que escribas.

## Entregable

`D:\vrp-trabajo\temporales\s221\busqueda_ciega_v2\verificador\VEREDICTO.md`, escrito a medida que avanzas:
encabezado (hora del servidor, modelo, qué NO miraste), «En una pantalla» (cinco líneas, el resultado primero),
caminos de ruptura, tabla de reglas, re-cálculo con salida cruda, hallazgos con ID V1, V2... (título, archivo:línea,
qué pasa, cómo reproducir, confianza, gravedad 1 a 5), VERIFICADO LIMPIO (contra qué vara), SIN DATO. Deja tus scripts
en la misma carpeta. El último mensaje repite «En una pantalla» y la ruta del veredicto.
Éxito no es confirmar: es que cada veredicto se sostenga ante un tercero que repita tus comandos.
