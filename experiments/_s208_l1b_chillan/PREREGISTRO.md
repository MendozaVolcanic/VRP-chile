# S208, issue #1166: sonda L1B de las pasadas MODIS diurnas de Nevados de Chillán (pre-registro)

2026-12-01. Escrito y commiteado antes de despachar la sonda y antes de ver ningún dato del L1B. Solo lectura: nada toca
`pipeline/`, `data/` ni `frontend/`.

## 1. Pregunta

Desde el 2026-10-31, en MODIS de día, MIROVA alertó en 15 pasadas de los 11 Tier A y la vía en 15; coinciden en 12 y
discrepan en 6 (3 sólo MIROVA, las de #1158 y #1166; 3 sólo la vía). **Las 15 alertas diurnas de MIROVA son todas de
Chillán** (`D:\vrp-trabajo\temporales\s207\i1166\regla_or_dia.json`, 708 filas): que las 3 pérdidas sean de Chillán no
dice por sí solo que Chillán tenga algo distinto. La pregunta es si las 6 discrepancias vienen de una diferencia
sistemática de **insumo** entre la vía y MIROVA (versión del gránulo, geolocalización, fase de la grilla, banda MIR
primaria) o si son el ruido esperable de dos sistemas en el borde de un umbral de 15 σ del fondo diurno.

Ya descartado (S206, `experiments/_s206_modis_dia_1158/INFORME.md`): el K1 diurno (el test absoluto nunca dispara) y la
regla «o» del texto del paper (dispararía en al menos 32 pasadas sin alerta de MIROVA).

## 2. Pasadas

`manifiesto_s208.json` (`armar_manifiesto.py`): las 28 pasadas MODIS diurnas de Chillán desde el 2026-10-31 con margen
de la celda decisiva de 0,6 o más: 3 sólo MIROVA, 3 sólo vía, 12 ambos, 9 ninguno y 1 sin fila de tabla (descriptiva,
no puntúa). Puntúan 27.

## 3. Brazos (la misma vía, `pipeline/mirova_v750_codigo.calcular_vrp_granulo`, familia MODIS)

| Brazo | Qué cambia respecto de producción |
|---|---|
| A | nada: el gránulo y la versión publicados, MxD03 de la misma versión, grilla de MIROVA, banda 22 primaria |
| X | la otra versión del gránulo (NRT si se publicó con Standard y al revés), con su MxD03; MIROVA trabaja con NRT |
| GN | grilla corrida media celda al norte |
| GE | grilla corrida media celda al este |
| G5 | posiciones interpoladas de la grilla de 5 km del MxD021KM (la geolocalización de K) en vez del MxD03; ángulos del MxD03 |
| B21 | banda 21 primaria y la 22 sólo donde la 21 falte (en vez de 22 primaria) |

## 4. Validez y veredicto (fijados antes de ver datos)

- **V1**: A reproduce lo publicado (mismo número de píxeles, misma celda decisiva, margen a 1e-3) en al menos 24 de las 27
  que puntúan cuyo gránulo publicado se pudo bajar. Si no, la sonda no mide la producción y no hay veredicto.
- Para cada brazo, **concordancia** = pasadas que puntúan en que «el brazo alerta» coincide con «MIROVA alerta».
  A, por construcción, tiene 21 de 27.
- **Un brazo explica las discrepancias** si a la vez: (a) alerta en al menos 2 de las 3 sólo MIROVA, (b) su concordancia
  supera la de A en 3 o más, y (c) no apaga ninguna de las 12 «ambos». Si ninguno cumple, la lectura es «borde del
  umbral»; se informa además cuántas pasadas da vuelta cada brazo y en qué dirección (si las perturbaciones dan vuelta
  pasadas en los dos sentidos, el lado lo decide el ruido de insumo, como en S190 con VIIRS 750).
- **Brazo X sin gránulo**: el NRT de CMR dura unos 7 días; si falta, se anota y la concordancia de X se informa sólo
  sobre las pasadas con gránulo (no puntúa para el veredicto si quedan menos de 10).
- Lo que no cambia el veredicto pero se informa: σ del fondo (`sd_nti`) por brazo y posición de la celda decisiva.

## 5. Qué NO decide esta sonda

Ningún cambio de `pipeline/` sale de aquí sin A45 (tag defensivo y sí de Nicolás). Si un brazo cumple, el paso siguiente
es un A/B con los 11 Tier A y controles nocturnos, no un cambio directo.
