# S214, decisión 2 del acta S213: las 3 alertas MODIS diurnas de Nevados de Chillán que MIROVA publica y la vía no

2026-12-07 UTC. Sesión lateral de la coordinadora S214. Worktree `D:\vrp-trabajo\worktrees\s214-chillan` (rama
`s214-chillan-dia`, desde `origin/main` ddf2db062). Nada tocó `pipeline/`, `data/` ni `frontend/`.

## Respuesta corta

| Pasada (UTC) | MIROVA | Etapa donde se pierde | Margen (Standard publicado / NRT que lee MIROVA) |
|---|---|---|---|
| 2026-11-13 12:55 Terra | 10,26 MW, 1,0 km | Test contextual, pase 1, región sensible: el contraste NTI de la celda vecina al cráter queda bajo μ + 15σ de la escena | 0,972 / SIN DATO (nunca hubo NRT en el store; CMR ya no lo tiene) |
| 2026-11-29 21:50 Aqua | 3,46 MW, 2,24 km | Igual (manda NTI; ETI pasa justo, 1,002) | 0,913 / 0,881 |
| 2026-11-30 20:50 Aqua | 8,17 MW, 1,41 km | Igual (NTI y ETI bajo umbral) | 0,883 / 0,774 |

Descartado, medido en cada pasada: elección de pasada o gránulo, reflejo solar, escena sin dato, NTI absoluto (K1),
pisos mínimos de contraste (dNTI y dETI 0,02), constantes diurnas, saturación de la banda 22, versión NRT contra
Standard. Descartado antes en S208 con el mismo L1B: fase de la grilla, geolocalización de 5 km y banda 21 primaria.
Descartado por el verificador de #1212 sobre las mismas grillas: otro interpolador, otro tamaño de ventana y la regla
«o» literal del paper (ver «Alternativas medidas por el verificador de #1212»).

**Recomendación: no tocar `pipeline/`.** No hay ninguna diferencia entre la vía y el `.m` de MIROVA (el publicado, que
es el de VIIRS 750), ni entre la vía y la Tabla 1 del paper para MODIS, que explique las pérdidas. Lo único que las recuperaría es cambiar cómo se calcula la σ
de la escena (fuera del `.m`: falla la pregunta 1 de `docs/MISSION.md`), y aun así mete tantas falsas alarmas como
alertas recupera. Las tres siguen bien juzgadas como «alertas marginales de MIROVA no reproducibles» (ficha v1.133 y
v1.140, `PERDIDAS_ACEPTADAS` del audit). No se pide nada a Nicolás bajo A45 porque no hay propuesta.

## Qué pasa, como geólogo

De día el terreno de Chillán se calienta con el sol y el infrarrojo medio suma reflejo: la escena entera es
"ruidosa" en el índice térmico. El detector de MIROVA es contextual: exige que una celda destaque sobre sus vecinas
por más de 15 veces la dispersión del contraste en toda la grilla de 51 × 51 km (de noche son 5 a 10 veces). El foco
de Chillán de día es chico frente al píxel de 1 km, de unos 300 a 310 K de temperatura de brillo en la celda contra un
fondo cercano a 280 K, y su contraste queda justo en el borde de esa barra. Además, el propio foco aporta entre un
quinto y un tercio de la dispersión que fija su umbral (sus vecinos quedan con contraste negativo): un foco moderado
sube su propia barra. En esa franja, cualquier diferencia pequeña de insumo o de implementación lo deja de un lado u
otro, y MIROVA y nosotros caemos a lados distintos en las dos direcciones: 3 pérdidas y 3 publicaciones que MIROVA no
hace (4-nov 13:35, 25-nov 20:55, 28-nov 21:10) en las mismas 28 pasadas.

## Mecanismo, etapa por etapa (orden del `.m`)

Sonda: `experiments/_s214_chillan_dia/bajar_grillas.py`, run de Actions
[47727186116](https://github.com/MendozaVolcanic/VRP-chile/actions/runs/47727186116) (verde, sólo `EARTHDATA_TOKEN`),
28 pasadas del manifiesto S208 en Standard y, donde CMR aún lo tenía, NRT (2 pasadas). Guarda la grilla remuestreada; el
resto es local (`analizar_grillas.py`, salida `D:\vrp-trabajo\temporales\s214-chillan\salida_analisis.txt`).

0. **Control del instrumento (V1).** El control independiente es contra el record publicado, que escribió producción
   por su propio camino: `procesar_grilla` sobre la grilla guardada da la misma celda decisiva y margen (a 1e-3) en 29
   de 30 corridas. La que difiere es la del 30-nov 20:50: el manifiesto guarda el record NRT (0,774) y la corrida
   Standard da 0,883, que es lo publicado hoy; la corrida NRT reproduce 0,774418 exacto. La igualdad con la vía en
   Actions (30 de 30) es en parte circular (el mismo código sobre la misma grilla): sólo prueba que guardar y releer la
   grilla no cambia nada.
1. **Elección de pasada.** El cenit de vista de nuestros records iguala al «ZEN» que MIROVA imprime en su imagen en 20 de
   20 pasadas de las dos imágenes leídas, a menos de 1° (`angulos_vs_mirova.py`, `salida_angulos_vs_mirova.txt`;
   13-nov 12:55: 3,01° contra 3°). MIROVA tiene una sola fila por pasada en esas horas. Mismo gránulo.
2. **Reflejo solar** (corta bajo 12°): 47,3°, 130,3° y 33,7°. No corta.
3. **Escena sin dato:** 0 celdas sin dato en las 3.
4. **NTI absoluto (K1):** NTI máximo de la región sensible −0,780, −0,794 y −0,788 (NRT −0,795), contra −0,5 del `.m` y
   −0,6 de la Tabla 1 de Coppola 2016a para MODIS de día. Ninguno dispara en ninguna de las 28 pasadas (el más alto,
   −0,702). La diferencia de K1 entre `.m` y paper no mueve nada aquí.
5. **Test contextual, pase 1, región sensible (zona 2):** aquí se pierden las tres. El umbral es max(μ + 15σ, 0,02); en
   las 28 pasadas manda siempre μ + 15σ y nunca el piso 0,02. Cociente contraste/umbral:
   13-nov NTI 0,972 (ETI 1,154); 29-nov NTI 0,913 (ETI 1,002); 30-nov NTI 0,883 y ETI 0,923 (NRT 0,774 y 0,809).
   Manda el NTI en las tres.
6. **Constantes diurnas.** El `.m` leído es el de VIIRS 750 (`MIROVA_VIIRS750_hotspot_detection.m` l. 177-199), el
   único código de MIROVA publicado; el de MODIS no es público. Para MODIS la igualdad se apoya en la Tabla 1 de
   Coppola 2016a, leída en la imagen del PDF (A95; recorte con los nombres de fila en
   `D:\vrp-trabajo\temporales\s214-chillan\tabla1_coppola2016_completa.png`), y en D36, que declara que la vía MODIS
   hereda el detector de 750. De día la Tabla 1 da C1 = 0,02 y C2 = 15 en las dos regiones, iguales al `.m` y al port
   (`pipeline/mirova_v750_codigo.py` l. 561-564). Sólo K1 difiere (−0,6 contra −0,5), sin efecto (paso 4).
7. **Saturación:** temperatura MIR de la celda decisiva 301,3, 308,7 y 304,3 K; máximo nativo en 30 km 314,2 K
   (`bt_celda.py`). Lejos de la saturación de la banda 22.
8. **NRT contra Standard:** MIROVA lee el NRT de LANCE. Con el NRT el margen es peor que con el Standard en las dos
   pasadas que se pueden medir (29-nov 0,881 contra 0,913, `margen_nrt_git.py` sobre el commit 5cefcbde2; 30-nov 0,774
   contra 0,883). No es la causa.
9. **¿Es el mismo píxel que alertó MIROVA?** Compatible, no identificado. La celda decisiva queda a 1,00, 2,24 y 1,41 km
   del cráter, las mismas distancias que publicó MIROVA; pero en las 12 alertas que ambos ven coincide sólo en 6
   (`distancia_control.py`), con 6 valores posibles en el 5 × 5 (A107: la distancia descarta, no identifica). Y la
   potencia que daría esa celda si se alertara sola (7,8; 4,4; 6,7 MW) está en el mismo rango que la de MIROVA (10,3;
   3,5; 8,2 MW), con la misma dispersión que en las alertas compartidas (por ejemplo 4,3 contra 10,1 MW el 2-nov).
   Lectura: ambos sistemas ven la misma radiancia en la misma zona; difiere sólo de qué lado del umbral cae.

## Qué recuperaría las pérdidas y cuánto cuesta

Medido sobre las 28 pasadas (Standard), recalculando sólo la σ de la escena con el mismo `.m` en lo demás
(`analizar_grillas.py`, `salida_resumen_anatomia.txt`). Ninguna de estas palancas está en el `.m` de MIROVA:

| Cambio de la σ | Pérdidas recuperadas (de 3) | Pasadas sin alerta de MIROVA que pasarían a alertar |
|---|---|---|
| Sacar de la población el 3 × 3 del foco | 2 (13-nov, 29-nov) | 2 (31-oct 12:40, 8-nov 12:55) |
| Sacar el 5 × 5 del foco | 2 | 3 (más 12-nov 12:15) |
| Sacar el 1 % más extremo de la escena | 3 | 4 (más 30-nov 12:30) |

Ninguna es limpia (A98, A116): cada pérdida recuperada cuesta una falsa alarma o más sólo en Chillán, antes de medir
los otros 10 volcanes y la noche. Con las 3 preguntas de `docs/MISSION.md`, la pregunta 1 (¿lo hace MIROVA?) da NO
para las tres. Por eso no corrí el A/B de toda la historia: no hay propuesta que merezca A45. Las palancas de insumo
(fase de grilla, geolocalización de 5 km, banda 21 primaria) ya las midió S208 con el mismo resultado: recuperan 2 y
apagan 3 a 9 alertas que MIROVA también ve.

## Alternativas medidas por el verificador de #1212

Sobre las mismas 28 grillas, con referencia MIROVA (alerta = `ambos` y `solo_mirova`; 27 pasadas con tabla). La vía de
producción da 12 aciertos, 3 falsas alarmas y 3 pérdidas. Scripts y salidas del verificador en `verificador_1212/`
(copia de `D:\vrp-trabajo\temporales\s214-chillan\verif_1212\`); la regla «o» la rehice con un script propio,
`regla_min_paper.py`, que da su misma cifra:

| Alternativa | Resultado | Lectura |
|---|---|---|
| Interpolador vecino más cercano (`verificador_1212/alt_remuestreo_salida.txt`) | recupera 13-nov (1,532) y 30-nov (1,243), empeora la 29-nov (0,599); 12 aciertos, 6 falsas alarmas, 3 pérdidas | recupera 2 y duplica las falsas alarmas (3 a 6) |
| Promedio por celda (misma salida) | 14 aciertos, 7 falsas alarmas, 1 pérdida | gana 2 y mete 4 falsas alarmas más |
| Regla «o» literal del texto del paper, umbral min(C1, μ + C2σ) (`salidas/salida_regla_min_paper.txt`) | alerta en las 27 pasadas: 15 aciertos y 12 falsas alarmas, 0 negativos correctos | MIROVA no publica así |
| Ventana de 61 celdas (`verificador_1212/alt_ventana_grande_salida.txt`) | márgenes de las pérdidas 1,000, 0,931 y 0,910 (suben 3 a 4 %); 13 aciertos, 5 falsas alarmas, 2 pérdidas | no resuelve |
| Ventanas de 41 y 31 (`verificador_1212/alt_ventana_salida.txt`) | las pérdidas bajan (29-nov 0,777 y 0,629); 8 y 5 aciertos | peor |

Lectura: el margen de una celda cambia de 30 a 60 % según el interpolador, mucho más que lo que falta, y ninguna
variante reproduce a MIROVA sin sumar falsas alarmas. No medible con lo que hay: la geolocalización NRT de LANCE con
otra versión del MxD03 y el orden de pases de MIROVA.

## SIN DATO

- Por qué MIROVA cae del otro lado del umbral en esas tres pasadas. Su código MODIS no es público (lo publicado es el
  de VIIRS 750; D36). No es un umbral global más bajo: en las mismas 28 pasadas hay 3 que sólo publica la vía, con
  margen 1,18 a 1,32 (MIROVA no alerta), y 3 que sólo publica MIROVA, con 0,88 a 0,97. Un cambio escalar de la σ no
  explica las dos direcciones a la vez. La diferencia está en el valor de la celda (remuestreo, fase y geolocalización):
  medio píxel de fase cambia el margen en una mediana de 17 a 23 % (S208) y el interpolador de 30 a 60 % (verificador).
  Cabe en ese ruido, pero no se puede atribuir a una pieza.
- Margen NRT del 13-nov 12:55: la pasada nunca tuvo NRT en el store (entró con el barrido del 30-nov) y CMR ya no lo
  tiene.

## Dato lateral (no es causa, sí ayuda a leer el régimen)

- El máximo nativo de 314,2 K del 13-nov queda en 301,3 K en la celda de la grilla: la interpolación lineal a la grilla
  de 1 km diluye un foco sub-píxel. Es la regla GEO validada contra MIROVA (S159), no un defecto, pero explica por qué
  de día la decisión depende tanto de dónde cae el foco respecto de las celdas.
- El 13-nov 12:55 Terra miró casi en el nadir (3°): no es un problema de borde de franja.

## Archivos

Scripts (rama `s214-chillan-dia`, `experiments/_s214_chillan_dia/`): `bajar_grillas.py`, `analizar_grillas.py`,
`angulos_vs_mirova.py`, `margen_nrt_git.py`, `distancia_control.py`, `bt_celda.py`, `regla_min_paper.py`; los del
verificador en `verificador_1212/`. Salidas en
`D:\vrp-trabajo\temporales\s214-chillan\`: `salida_analisis.txt`, `salida_resumen_anatomia.txt`,
`salida_angulos_vs_mirova.txt`, `salida_margen_nrt_git.txt`, `salida_distancia_control.txt`, `salida_bt_celda.txt`,
artefacto de la sonda en `art\` (JSON, log y 30 grillas npz) e imágenes de MIROVA en `mirova_img\`.
