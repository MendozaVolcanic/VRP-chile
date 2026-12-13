# S222: reemplazo de la serie VIIRS 750 de Copahue con la caja `circulo` (PR #1327)

## Por qué

El PR #1327 cambia la región sensible de la vía «código MIROVA» en VIIRS 750 de Copahue: deja de ser el cuadro `def`
de MIROVA y pasa a ser `circulo` (el cuadro `def` más toda celda a 4 km o menos del centro de la grilla). Desde el
merge (2026-12-13 06:05 UTC), el NRT escribe con `circulo`. Si la historia sigue con `def`, la serie muestra un cambio
que no es del volcán. Reproceso de la historia aprobado por Nicolás el 2026-12-13.

## Qué hay aquí

| Archivo | Qué es |
|---|---|
| `historia_circulo/Copahue.json.gz` | Unión de los 34 trozos del reproceso, hecha con `experiments/_s180_reemplazo_via/unir_trozos.py`: 33 del run 49108404781 (desde main `13437f5ad`, perfil `_s172_retro_paquete`) y el trozo 34 del run 49126127887 (mismo commit, tag `s222-copahue-reproc-13437f5`, 2026-11-27 a 2026-12-12) |
| `historia_circulo/informe_union.json` | 34 trozos, 2025-02-15 a 2026-12-12, 666 días, 0 huecos, 7.154 records (VIIRS 750: 2.910) |
| `aplicar_copahue_v750.py`, `aplicar_copahue_v750.sh` | Reemplazo sólo de VIIRS 750 de Copahue; reglas en el docstring; lo corre `.github/workflows/aplicar-reemplazo.yml` |
| `ensayo/informe.json` | Ensayo (sin escribir) sobre la serie publicada de `origin/main` `c4e386a37` |
| `ensayo/inventario_alertas_salida.txt` | `scripts/inventario_alertas_reemplazo.py` sobre una copia de esa serie, antes y después de aplicar |
| `ensayo/chequeo_caja_salida.txt` | `chequeo_caja_copahue.py` sobre la copia ya aplicada |
| `efecto_reemplazo.py`, `efecto_reemplazo_salida.txt` | Qué cambia en la serie, comprobado por fuera del script |
| `chequeo_caja_copahue.py` | Cuenta las pasadas VIIRS 750 de Copahue por caja; sale con 1 si queda alguna sin `circulo` que no sea de día, anterior a #1327 y de 0 MW |

Pruebas: `tests/test_aplicar_copahue_circulo_s222.py`.

## Diferencias con el reemplazo de Cordón Caulle (S184)

- **Misma detección, mismo record.** Si el reproceso da el mismo número de píxeles, la misma potencia y las mismas
  celdas, se conserva el record publicado y sólo se anota `diag_codigo_mirova.roi = "circulo"`. Así no se aplican de
  rebote cambios de código posteriores a la publicación (la clase desde el centro de la grilla de S216 rige sólo hacia
  adelante). Consecuencia: esas pasadas dicen `roi = "circulo"` pero conservan el `regimen.codigo_sha` con que se
  publicaron y no traen los campos de diagnóstico que el código agregó después; la caja anotada dice con qué región
  quedó la detección, no qué código escribió el record (para eso, `regimen`).
- **Lo que ya dice `circulo` no se toca.** Lo escribió el NRT con la detección vigente; además el script queda
  idempotente frente a un main que el NRT sigue escribiendo entre intentos del workflow.
- **Las pasadas de día se conservan.** El perfil del reproceso no procesa VIIRS de día. Las 52 pasadas de día
  publicadas (2026-11-26 17:48 a 2026-12-12 19:30) quedan con `def` y sin reproceso: son 0 MW, el día en la réplica es
  una decisión abierta (#813) y reprocesarlas pediría despachar desde una rama con un perfil que no está en main;
  desde #1327 el NRT ya las escribe con `circulo`.

## Resultado del ensayo

De `ensayo/informe.json`, `efecto_reemplazo_salida.txt` y `ensayo/inventario_alertas_salida.txt`:

- 2.910 pasadas nocturnas VIIRS 750 en la ventana, 2.910 con par en el reproceso: 0 sin par, 0 agregadas (el .sh no
  tolera ninguna de las dos).
- 2.909 con la misma detección: se conservan y sólo cambia la caja anotada.
- 1 cambia: 2026-08-10 05:54 NOAA-20, de 0 a 0,422 MW (1 píxel, clase `summit`, a 3,716 km). Es la pasada que cambió en
  el A/B que motivó #1327, y pasa a ser una alerta nueva del tablero.
- Quedan iguales 55: las 52 de día y 3 del 2026-12-13 que el NRT ya escribió con `circulo` (fuera de la ventana).
- Alertas publicadas de Copahue VIIRS 750 intactas: 2026-01-19 05:06 NOAA-21 (5,074 MW) y 2026-10-19 05:24 SNPP
  (0,912 MW). Además, las 25 pasadas VIIRS 750 con potencia de la serie (las 2 alertas y otras 23 que el tablero no
  publica como alerta) quedan con la misma potencia. Inventario de alertas: 0 perdidas, 1 nueva.
- Los 4.377 records de MODIS y VIIRS 375 del archivo no cambian.
- Tras aplicar, el chequeo de caja da: 52 sin circulo, las 52 de día anteriores a #1327, sin reproceso, todas 0 MW.

## Aplicación

Con `aplicar-reemplazo.yml`: script `experiments/_s222_copahue_circulo_aplicar/aplicar_copahue_v750.sh`, pruebas
`tests/test_aplicar_copahue_circulo_s222.py`, tag defensivo `pre-s222-copahue-circulo`. Después, sobre main:
`python experiments/_s222_copahue_circulo_aplicar/chequeo_caja_copahue.py data/mirova_equivalent/Copahue.json`.
