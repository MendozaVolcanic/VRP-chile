# Informe del verificador independiente: P0 (2) aviso de foco nuevo (S222)

Worktree D:/vrp-trabajo/worktrees/p0_2, datos del commit bbed6f6ab. Caminos de ruptura escritos antes de abrir las salidas del autor:
D:/vrp-trabajo/temporales/s222_p0_2/verificador/caminos.md (sha256 bb48986ad94c53461de93d8567fbe9fdbc845343568c62d7008464743211abc2, 2026-12-13 15:46:48 UTC).
Scripts propios: verif.py (carga y avisos, con series booleanas y sumas acumuladas en vez de los bucles del autor; sólo importa
particion.Areas.asignar), calc.py, comp.py, lect.py, en la misma carpeta. No edité nada del worktree (pytest con -p no:cacheprovider;
`git status` sólo muestra los archivos que ya eran del autor).

## En una pantalla
1. El código cumple el preregistro: mi reimplementación independiente reproduce las 324 comparaciones (18 combinaciones x 11 volcanes de
   avisos y noches evaluables, más 18 x 7 episodios de avisos y p del placebo) sin ninguna diferencia (comp.py: «diferencias 0»).
2. Cifras pedidas: celda N30 M2, media 0,202 y máximo 0,482 avisos/volcán/mes (Lastarria); sector N30 M1, media 0,724 y máximo 1,399
   (Copahue). E2 (Chillán, celda N30 M2): 1 aviso (2026-09-27, cráter 2,1 km), p = 0,280 (94 de 336 ventanas). E3 (Villarrica): 1 aviso
   (2026-05-10), p = 0,466 (151 de 324). Idénticas a las del autor.
3. El problema no está en el código sino en la lectura: las 667 noches de los 11 volcanes salen «observadas» (todo record existe aunque
   haya nubes), así que la exigencia de N/2 noches observadas nunca filtra nada y «silencio» incluye «nublado».
4. Los avisos de la combinación recomendada (celda N60 M2) son 24 de 36 en «resto» (12 a 32 km del cráter); el único CREÍBLE que la
   sostiene (E5, Láscar, p = 0,09) son dos avisos en «resto» a 20,5 y 20,9 km, no en el edificio. Es INVENTARIO de todos modos.
5. Veredicto del autor (INVENTARIO, ninguna combinación UTIL_AVISO) es consistente con los números; ver H1 a H6 por lo que habría que decir al leerlo.

## HALLAZGOS

### H1. «Noche observada» es siempre verdadera: la exigencia N/2 es letra muerta y el silencio incluye nubes
- Dónde: foco_nuevo.py:96-104 (obs se llena con cualquier record de la vía nocturno sin motivo_vacio); PREREGISTRO §2 y §3.
- Qué pasa: el pipeline escribe un record por cada pasada (en Láscar, 5.820 pasadas nocturnas válidas, 2.870 con píxeles, 4 a 12 por
  noche, mediana 9; ninguna noche con una sola pasada). Resultado: 667 de 667 noches observadas en los 11 volcanes (la salida del autor
  lo imprime). La base «al menos N/2 observadas» y las «noches evaluables» (631/601/571 = total menos N menos 6) no excluyen nada. El
  docstring (foco_nuevo.py:132-135) dice que protege contra rachas nubladas: no protege, porque un record sin alertados de una pasada
  nublada es indistinguible de una pasada despejada sin calor. En los records no encontré campo de nubosidad (celdas_sin_dato vale
  3 o más en 3 a 5 % de las pasadas; t_bg_k es None en la mayoría de las pasadas vacías).
- Cómo se ve: un «foco nuevo» tras un mes nublado puede ser calor que ya existía. Eso infla avisos con N chico, y es sesgo hacia más avisos
  (conservador para C1/C2, optimista para C3).
- Reproducir: lect.py (primer bloque) y `len(obs)` por volcán en verif.py.
- Confianza 5, gravedad 3 (lectura; no cambia ningún veredicto, pero el preregistro afirma una protección que no existe).

### H2. Los avisos en «resto» (12 a 32 km) no son del edificio y dominan la combinación recomendada
- Dónde: PREREGISTRO §3 (sector «resto»); foco_nuevo.py:358-370 (la recomendación no mira distancia).
- Qué pasa: en celda N60 M2, 24 de 36 avisos están en «resto», 3 en flanco, 6 en vegetación, 3 en cráter. Láscar 7 de 7 y Planchón-Peteroa
  3 de 3 en «resto» (18 a 30 km); Lastarria 7 de 10. En celda N30 M2: 26 de 46 en «resto». En celda N30 M1, Láscar 261 de 304 en «resto».
  El CREÍBLE de E5 en N60/N90 M2 son los avisos de Láscar 2026-01-11 (20,5 km) y 2026-03-16 (20,9 km), ambos «resto».
- Qué significa: un geólogo recibiría «zona nueva» a 20 km del cráter con 1 sola celda y BT 264 a 297 K (lista de avisos de lect.py); eso es
  calor de otra cosa (salares, minería, quemas, bordes de nube: SOSPECHA, no lo investigué). La pregunta del preregistro §1 es «un foco nuevo en
  otra parte del edificio»; el aviso mide «cualquier calor nuevo en la grilla de 51 x 51 km».
- Reproducir: lect.py (composición) con avisos_todos.csv.gz.
- Confianza 5, gravedad 3 (lectura). Coincide con el segundo punto que me pidieron revisar.

### H3. La recomendación descansa en un p marginal sobre avisos que no son del edificio
- Dónde: foco_nuevo.py:328-334 y salida: celda_N60_M2 recomendada por E5 CRE(2, p = 0,09).
- Qué pasa: la recomendada difiere de celda_N90_M2 (E5 CRE p = 0,00) sólo por el desempate N menor; con C3 y C4 ambas fallan. Se eligió entre 18
  combinaciones x 5 episodios (unas 90 pruebas) con umbral p < 0,10: bajo el nulo se esperarían varios CREÍBLE por azar, y hay 6 (E4 en tres
  N con M1, que es NO_REVISABLE; E5 en N60 y N90 con M2; un control, C2, en sector_N90_M1). Que un control salga CREÍBLE es, según el §4, «alarma
  sobre el método», y la salida no lo marca.
- Reproducir: lectura de salida_foco_nuevo.txt (línea sector_N90_M1, C2:CRE(2,0.08)).
- Confianza 4, gravedad 2.

### H4. Ventanas de placebo solapadas: los p no son independientes
- Dónde: foco_nuevo.py:211-219 (ventanas corridas de a una noche, 324 a 360 por episodio).
- Qué pasa: ventanas de 91 noches desplazadas de a una comparten 90 noches; los 336 «ensayos» equivalen a unos 4 a 6 tramos independientes. El p
  tiene granularidad de ese orden (p = 0,09 puede ser 1 o 2 tramos). Es lo que dice el preregistro, no un error de código, pero el p se lee
  con más precisión de la que tiene.
- Confianza 4, gravedad 2.

### H5. Referencia de C2 distinta de la descrita en el preregistro
- Dónde: PREREGISTRO §5 («la cuenta de m0d sin persistencia, extendida a toda la historia») contra foco_nuevo.py:56 (REF = celda N30 M1) y :287.
- Qué pasa: m0d no tenía vecindad 3 x 3 ni agrupación 8-conexa (§7: 10 a 47 % pegadas); REF sí. REF = 7,38 avisos/volcán/mes y el umbral C2 es
  0,738; con una referencia tipo m0d (más alta) C2 sería más fácil. Ningún veredicto cambia salvo en el borde: sector_N30_M1 pasa C2 con 0,724
  contra 0,738 (margen de 2 %). INVENTARIO igual con cualquiera de las dos referencias porque C3/C4 no se cumplen.
- Confianza 4, gravedad 1.

### H6. T0 es fecha UTC y los avisos llevan noche UTC-12 h
- Dónde: foco_nuevo.py:191-192 (ventana_de usa la fecha de T0 como noche).
- Qué pasa: desfase de 0 a 1 día entre la noche del aviso y la fecha de T0. Irrelevante frente a 91 noches (confianza 4, gravedad 1). Además, la noche
  2025-02-14 entra por pasadas del 2025-02-15 madrugada UTC: el «desde 2025-02-15» del preregistro es sobre datetime_utc, no sobre la noche
  (ambos códigos hacen lo mismo).

### H7 (menor). Los avisos en «avisos_recomendada» del JSON etiquetan el sector del píxel más caliente de la agrupación, no del aviso
- Dónde: foco_nuevo.py:267-270. En celda, a["sector"] y dist_km son los del píxel de mayor bt_k, aunque la agrupación tenga celdas en dos sectores.
  Con n_celdas = 1 en la mayoría no cambia nada (SOSPECHA de efecto pequeño; no medí el caso con n_celdas > 1 y sectores mezclados).
- Confianza 3, gravedad 1.

## VERIFICADO LIMPIO
- Tasas por volcán, por combinación: 18 combinaciones x 11 volcanes, avisos y noches evaluables idénticos, contra mi implementación con series
  booleanas y sumas acumuladas (comp.py). Vara: mi script, no el código del autor.
- Tasa por volcán y mes: reconstruí avisos por mes calendario para celda N30 M2 y sector N30 M1 (calc.py); mensuales 0 a 3 avisos, salvo Copahue
  2026-12 (1 aviso en pocas noches evaluables, 5,07/mes por borde de mes parcial: artefacto del denominador). El «máx en un mes» del autor es
  conteo, no tasa; aceptable.
- Episodios: 18 combinaciones x 7 (E1 a E5, C1, C2): avisos en ventana, noches evaluables y p del placebo idénticos hasta 1e-12 (comp.py). E2 y E3
  detallados arriba. Vara: PREREGISTRO §4 (ventana [T0-30, T0+60], exclusión de ventanas del mismo volcán que se solapan, >= 45,5 noches evaluables,
  p = fracción con >= avisos).
- Noche UTC-12 h, vecindad 3 x 3, base [d-N, d-1], persistencia [d, d+K-1] con d contado, M-ésima noche como disparo, agrupación 8-conexa, rango de noches
  evaluables: coinciden con el preregistro en el código (foco_nuevo.py:132-160, 163-184).
- Criterios C1 a C4 y regla de recomendación (foco_nuevo.py:289-334): recalculados a mano sobre la salida; con celda_N60_M2 y celda_N90_M2 empatadas en
  CREÍBLE y M, gana N menor, como pide el §5.
- Sellos: sha256 de foco_nuevo.py y test_foco_nuevo.py iguales a PREREGISTRO.sha256 y al §8. La prueba del autor pasa (7 en 1,08 s).
- Los 11 volcanes de config/areas_laboratorio.yaml son los Tier A (667 noches cada uno).

## SIN DATO
- Si los avisos en «resto» de Láscar, Lastarria y Planchón-Peteroa son salares, minería, quemas, nieve o bordes de nube: no lo investigué.
- Si el record trae alguna señal de nubosidad por pasada que permitiera definir «observada» de verdad: no la encontré en el diag; no inspeccioné los
  gránulos ni el pipeline.
- Si hay duplicación de pasadas entre sensores (el mismo evento visto por MODIS y VIIRS cuenta una sola noche, por diseño de la noche; no medí cuánto
  adelanta la persistencia M2 cuando las dos pasadas son de la misma noche, que es 1 noche y no 2: correcto por construcción).

## Qué NO miré
- INFORME.md, posthoc_edificio.py y salida_posthoc_edificio.txt del autor (no pedidos; evité sesgarme), ni avisos_todos.csv.gz salvo para H2 después de terminar mis cálculos.
- La correctitud de particion.Areas.asignar (polígonos de agua, bosque, campos): la usé tal cual.
- La calidad física de los alertados (bt_k, artefactos), ni la lógica de detección de la vía.
- test_foco_nuevo.py más allá de ejecutarlo.
