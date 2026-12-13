# Búsqueda ciega v2 de calor persistente débil: informe (S221, 2026-12-13)

Carpeta: `D:\vrp-trabajo\temporales\s221\busqueda_ciega_v2\`. Preregistro: `PREREGISTRO.md` (sellado en git antes de
correr). Veredicto del verificador limpio: `verificador\VEREDICTO.md`. Todo número sale de un script con su salida al
lado (se cita el archivo).

## 0. En una pantalla

- **El método v2 falla su propio criterio preregistrado en los dos volcanes no vistos.** No sale el campo fumarólico 1
  de Lastarria (el control fácil, con 690 píxeles alertados publicados) ni Las Máquinas o Termas de Copahue (la prueba
  exigente). Según el §7 del preregistro, la línea se cierra con el resultado negativo documentado. El verificador
  limpio lo confirma, recalculando todas las celdas, y muestra que ningún umbral lo arregla.
- **Especificidad perfecta, sensibilidad nula:** 0 candidatas y 0 sitios en el nulo en los dos volcanes. El umbral
  quedó sobre el máximo del nulo en ambos (2,13 contra 1,39 K en Lastarria; 0,78 contra 0,51 K en Copahue). Pero
  aunque se bajara al máximo del nulo, ningún control saldría: la conclusión no depende de esa regla.
- **Candidatas nuevas para el geólogo: ninguna.** Hay mapas post hoc (rotulados, no candidatos) de lo que saldría si se
  bajara el umbral hasta ver cada campo.
- **Hallazgo post hoc que no decide nada:** la dilución con el cenit (R, más exceso con píxel chico) separa los campos
  reales del nulo mucho mejor que el estadístico de dos bandas: el campo 1 (R = 1,37 K) y Termas de Copahue (0,44 K)
  superan a todas las celdas nulas en R. Es una hipótesis para un v3, que habría que preregistrar y probar en otros
  volcanes.
- **Costo medido:** Actions baja 2,8 veces más rápido que este computador (4,8 contra 13,7 s de reloj por pasada, mismo
  lector y 4 procesos); los 11 Tier A serían unas 6,5 h de runner y 173 GB de red.

## 1. La pregunta y el fenómeno

Un campo geotermal irradia por superficie: fumarolas a ~90 a 150 °C y suelo tibio. En un píxel de 375 m eso es un foco
chico y caliente: sube mucho la radiancia a 3,7 µm (banda I04) y algo la de 11 µm (I05). Bajo el umbral de detección
no se ve en una noche, pero quizá sí sumando cientos de noches contra celdas parecidas. El v1 (Cordón Caulle) falló
porque los contrastes de superficie (emisividad, mezcla de roca y cubierta, laderas) dan el mismo exceso persistente
que un campo débil. El v2 agregó tres cosas pensadas para separar calor de superficie (preregistro §0):

1. **Dos bandas** (S = mín(I04 menos I05, I05)): un foco sube las dos bandas; un contraste de superficie sólo I04.
2. **Dilución con el cenit** (R = exceso con cenit ≤ 40° menos exceso con cenit > 40°): un foco chico pesa menos en
   los píxeles grandes del borde del barrido.
3. **Controles igualados por altura, pendiente, orientación y bosque**, con niveles escritos y sin exclusiones mudas.

Y un umbral desde el cuerpo del nulo (mediana y MAD), para que el número de falsos fuera una medición.

## 2. Resultado preregistrado (analizador sellado, sha256 `cdae38a1...`)

Salidas: `ciega2_Lastarria_salida.txt`, `ciega2_Copahue_salida.txt`.

| | Lastarria | Copahue |
|---|---|---|
| Pasadas en la ventana (2025-12-15 a 2026-05-31) | 399 | 483 |
| Celdas analizables / nulo / prueba | 17.956 / 16.840 / 1.041 | 17.908 / 15.087 / 2.656 |
| Sin controles | 0 | 48 (la cumbre; ninguna es control positivo) |
| Umbral T (mediana, MAD, z del nulo) | 2,125 K (-0,230; 0,363; 4,38) | 0,777 K (-0,104; 0,136; 4,36) |
| Máximo de S en el nulo | 1,394 K | 0,510 K |
| Candidatas / sitios / sitios en el nulo | 0 / 0 / 0 | 0 / 0 / 0 |
| Comparación v1 (sólo I04 menos I05): sitios con celda nula | 8 | 7 |

Controles positivos (mejor celda del vecindario 3 × 3):

| Control | S (K) | R (K) | m4 / m5 (K) | Celdas nulas con S mayor o igual | ¿Sale? |
|---|---|---|---|---|---|
| Lastarria, campo 1 | 1,081 | 1,368 | 2,31 / 1,08 | 20 | NO |
| Copahue, Termas de Copahue | 0,391 | 0,439 | 0,89 / 0,39 | 11 | NO |
| Copahue, Las Máquinas | 0,199 | 0,255 | 0,41 / 0,20 | 284 | NO |

Criterio de éxito del §7: (1) campo 1 NO, (2) Máquinas o Termas NO, (3) sitios en el nulo 0 y 0, cumple. **Método no
validado; lectura del §7: el método no ve ni un campo que MIROVA ya alerta, y la línea se cierra.**

Informativos: el cráter de Lastarria da S = -1,9 K con controles de nivel 4 (hasta ±500 m de altura; la celda llega a
5.650 m de altura media, así que sus controles quedan casi todos más abajo y más tibios), y la celda del cráter de
Copahue no tiene controles (no evaluable; su mejor vecina da -2,9 K). El método no puede ver las cumbres altas, y la
salida lo dice. El campo 1 usó controles de nivel 2; Las Máquinas y Termas, de nivel 1.

Prueba de código en Cordón Caulle (datos ya vistos, no es evidencia; `ciega2_PuyehueCordonCaulle_salida.txt`): ahí sí
salían Las Sopas, El Azufral, el cráter y Los Venados con 2 sitios en el nulo, contra 14 del estadístico v1. El v2
funcionaba en el volcán con el que se diseñó y no en los dos que no había visto: el sobreajuste que el preregistro
buscaba detectar.

## 3. Lectura del verificador limpio

Sonnet con esfuerzo high configurado desde aquí, sin ver mi conclusión ni los archivos post hoc:
`verificador\VEREDICTO.md` (scripts `v_*` en la misma carpeta). Veredicto: **el método no queda validado y el fallo se
sostiene con cualquier umbral.**

- Sello íntegro: sha256 del preregistro y del analizador iguales a `SELLO.txt` y a la línea 1 de cada salida; el sello
  se empujó a las 05:34:31Z, 5 s antes de la corrida de Lastarria.
- Recálculo independiente de todas las celdas (17.956 y 17.908, no una muestra) con su propio código: coincide hasta
  0,0007 K (Lastarria) y 0,011 K (Copahue) donde los controles son los mismos, y hasta 0,15 K donde su submuestra de 300
  controles difiere; T, candidatas y sitios iguales. Tabla de 33 reglas del preregistro contra `ciega2.py:línea`.
- **V1 (gravedad 4):** T quedó sobre el máximo de S de toda la tierra (2,125 contra 1,394 K; 0,777 contra 0,627 K). La
  cola alta de S es mucho más delgada que la normal ajustada al cuerpo y la cola baja, gruesa. El criterio 3
  («0 sitios en el nulo») se cumplió de forma vacía: no es una medición de pocos falsos.
- **V2 (gravedad 4):** no existe umbral que cumpla a la vez el criterio 1 o 2 y el 3. Con el umbral justo bajo cada
  control: campo 1, 5 sitios nulos; Termas, 5; Las Máquinas, 40. El cierre no depende de la regla de T.
- **V3 (gravedad 3):** el «control fácil» no lo era para este estadístico: el campo 1 promedia +2,0 K en I04 y +1,3 K
  en I05, y con señal inyectada hacen falta de +5/+2,5 a +8/+4 K para cruzar T en Lastarria. La línea no puede ver
  campos más débiles que el campo 1 con este diseño.
- **V4 (gravedad 3, post hoc):** la dilución R separa: R del campo 1 = 1,37, sobre las 16.840 celdas nulas (máximo
  0,43); Termas 0,44, igualada o superada por 3 de 15.087; Las Máquinas 0,31, por 92. K2 usaba sólo el signo de R, que
  pasa la mitad del nulo. Sólo justifica un v3 preregistrado en volcanes no vistos.
- V5 a V9 (gravedad 1 a 2): el estadístico v1 (mX sólo) sí dejaba salir al campo 1 y a Termas, pero con 8 y 7 sitios
  nulos; las pasadas no son independientes (2 a 4 por noche, no se usa n en ninguna prueba); desviaciones menores sin
  efecto (el estado SALE se decide antes que NO evaluable; pendiente en la celda más caliente); y la trazabilidad (V8): el
  preregistro dice haberse escrito antes de bajar, y así fue en esta sesión (antes de que arrancara la descarga, a las 03:48Z), pero sólo
  se selló en git después de la descarga y antes del análisis, así que su texto anterior a la descarga no es
  comprobable. Bajar no mira resultados.
- SIN DATO para el verificador: coordenadas de los campos contra sus fuentes, origen de los polígonos de bosque y las
  690 alertas del campo 1 (vienen de la aprobación de áreas de S221).

## 4. Candidatas nuevas y mapas

**Ninguna.** Mapas del resultado preregistrado: `mapa2_Lastarria_sin_posthoc.png|html`, `mapa2_Copahue_sin_posthoc.png|html`.

Mapas post hoc (capa amarilla, rotulada «POST HOC, no candidata»), con el umbral bajado hasta que sale el campo de
control: `mapa2_Lastarria_posthoc.png|html` (umbral 1,081 K, el del campo 1) y `mapa2_Copahue_posthoc.png|html`
(0,391 K, el de Termas), y zoom a cada sitio nulo en `mapa2_<Volcan>_posthoc<k>.png`. Sirven para que el geólogo vea
qué tipo de terreno compite con un campo real; no son hallazgos.

## 5. Post hoc (escrito después de ver el resultado; no decide nada)

Scripts y salidas: `posthoc.py` → `posthoc_<Volcan>_salida.txt`; `posthoc_R.py` → `posthoc_R_salida.txt`;
`posthoc_mapa_<Volcan>.txt`.

- **Costo en falsos de ver cada campo** bajando el umbral: el campo 1 de Lastarria sale con 5 sitios en el nulo
  (2,1 por 1.000 km²); Termas de Copahue con 5 (2,4 por 1.000 km²); Las Máquinas con 40 (18,9 por 1.000 km²).
- **Qué compite con los campos:** los 5 sitios nulos de Lastarria están en laderas que miran al norte (orientación 0°
  a 29° y 348°, salvo uno a 65°), cuatro en el borde occidental junto al salar, con m4 de +2,3 a +6,0 K, m5 de +1,1 a +4,6 K y R de
  0,01 a 0,20 K. En Copahue los cinco miran al norte o noreste (330° a 56°), con R de 0,07 a 0,21 K. Es lo esperable de calor solar residual
  de la tarde en el hemisferio sur, que el control por orientación (±45° a ±90°) no alcanzó a cancelar.
- **R separa mejor que S** (`posthoc_R_salida.txt`): celdas nulas con S > 0 y R mayor o igual que el del control:
  campo 1 de Lastarria 0 (de 16.840), Termas de Copahue 0 (de 15.087), Las Máquinas 36; en Cordón Caulle, Las Sopas 5,
  El Azufral 1, el cráter 0, Los Venados 5 (de 6.325). El percentil 99,9 de R en el nulo es 0,27 K en Lastarria y
  0,33 K en Copahue. La firma de un foco chico parece estar más en cómo se diluye con el tamaño del píxel que en la
  forma del espectro. **Esto salió de mirar los datos de tres volcanes y no prueba nada**: R tiene más ruido donde hay
  pocas pasadas de cenit bajo, y su poder sobre campos más débiles que Las Máquinas no está medido.

## 6. Costo medido (`costo2.py` → `costo2_salida.txt`)

| | Lastarria, este computador | Copahue, GitHub Actions (run 49072297431) |
|---|---|---|
| Pasadas (CMR) / recortes / fuera / errores | 410 / 399 / 11 / 0 | 487 / 483 / 4 / 0 |
| Red | 14,0 GB (34,9 MB por pasada) | 16,8 GB (34,5 MB por pasada) |
| Reloj | 91,6 min, 13,7 s por pasada | 38,6 min, 4,8 s por pasada |
| Por pasada y proceso (mediana, p10 a p90) | 43 s (36 a 88) | 19 s (17 a 21) |
| Disco | 145 MB (0,36 MB por recorte) | 174 MB (0,36 MB por recorte) |

Con 4 hilos en un solo proceso el ritmo era peor que con uno (h5py serializa las lecturas): 10 pasadas en 12 min; con 4
procesos, normal. Proyección a los 11 Tier A (unas 448 pasadas por volcán): 6,5 h de runner en Actions o 18,8 h aquí,
173 GB de red, 1,8 GB de disco. Actions además no compite con la red de este computador. Ojo: el token es el mismo
del NRT, así que nunca dos tandas a la vez (un bloqueo por abuso apagaría producción).

## 7. Recomendación

1. **No escalar el v2 a los 11 Tier A.** Falla su propio criterio en los dos volcanes no vistos, y el verificador
   muestra que ningún umbral lo arregla (V2). Funcionó sólo en Cordón Caulle, donde se diseñó.
2. **Cerrar la línea con este resultado negativo documentado** es lo que manda el §7 del preregistro, y es mi
   recomendación por defecto: con apilado de I04 e I05 y controles de terreno, un campo como el 1 de Lastarria (con
   alertas publicadas) no se distingue de unas 5 laderas soleadas por cada 2.400 km², y uno como Las Máquinas, de unas
   40.
3. **Lo único que justificaría un intento más** es la pista de R (V4 y §5): la dilución con el cenit separó al campo 1
   y a Termas de Copahue del nulo entero, y en Cordón Caulle también a Las Sopas y El Azufral. Si se decide intentarlo,
   que sea un único v3, escrito antes: R (estandarizado por su ruido) como criterio primario, el exceso I04 menos I05
   sólo como signo, umbral y tasa de falsos medidos por bloques del nulo, y validación en 2 o 3 volcanes que el método
   no haya visto, con campos de coordenada citable de la aprobación de áreas (por ejemplo El Azufre de
   Planchón-Peteroa, Termas de Chillán y Aguas Calientes, Baños del Toro cerca del Llaima), con regla de cierre
   escrita: si no sale, se cierra la línea. Costo: unos 40 min de runner y ~17 GB de red por volcán en Actions, en
   serie, más ~30 min de análisis aquí. Las Máquinas, el caso más débil, quedaría al borde aun con R (92 celdas nulas
   lo igualan), así que el techo de sensibilidad esperable es un campo del tamaño de Termas de Copahue.
4. **Si algún día se escala**, que sea en Actions: 6,5 h de runner en total para los 11 Tier A (contra 18,8 h aquí),
   173 GB de red, 1,8 GB de recortes, un volcán por vez (mismo token que el NRT).

La decisión entre 2 y 3 es de Nicolás.

## 8. Archivos

- Preregistro y sello: `PREREGISTRO.md`; sello en la rama `s221-ciega-v2-copahue`, `experiments/_s221_ciega_v2/SELLO.txt`
  (commit `81ff8a6fd`, empujado antes de las corridas; la rama no va a main).
- Código: `ciega2.py` (analizador sellado), `bajar.py` (descargador), `dem2.py` (DEM), `mapa2.py`, `costo2.py`,
  `posthoc.py`, `posthoc_R.py`.
- Salidas: `ciega2_<Volcan>_salida.txt|resumen.json|celdas.npz|consola.txt` para Lastarria, Copahue y la prueba en
  Cordón Caulle (`prueba1_*` es la primera corrida de esa prueba, idéntica).
- Recortes (fuera del repo, irreemplazables sólo en tiempo de red): `C:\Users\nmend\vrp-recortes\ciega_v2\Lastarria\`
  y `...\Copahue\` (0,32 GB en total).
