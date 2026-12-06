# Auditoría integral S213 (2026-12-06): síntesis

> Pedida por Nicolás el 2026-12-06 («revisa si podemos generar una auditoria de todo el proyecto ... para que no falte
> nada, codigos, visor, reglas etc»). Plan: `docs/PLAN_AUDITORIA_S213.md` (commit `fcca5106e`, sellado antes de lanzar).
> Base: código en main `e956bd923` (ficha v1.160), documentos del loop en `fcca5106e`
> (`experiments/_s213_audit/BASE.txt`). Esta síntesis usa **sólo veredictos de verificador**; lo que no pasó por
> verificador va con su conteo en §5. Decisiones para Nicolás: `docs/ACTA_AUDITORIA_S213_2026-12-06.md`.
> Informes completos: `experiments/_s213_audit/<frente>/INFORME.md` y `experiments/_s213_audit/v<frente>/VEREDICTO.md`.

## 0. En una pantalla

1. **Lo que se publica está sano en lo esencial.** La magnitud coincide con MIROVA en VIIRS 750 y VIIRS 375 (razón
   1,000 por pasada); las tres copias del predicado del tablero dan el mismo valor en 76.078 records; de noche
   capturamos 40 de 41 alertas protegidas de MIROVA en 30 días; la sombra de los 42 no perdió un día del 3-nov al
   2-dic. Lo que se rompe está alrededor: avisos, referencias y vigilancias.
2. **Lo más grave visto por el operador (gravedad 3, confirmado):** el tablero dice «sin publicación de MIROVA» en
   pasadas que MIROVA sí publicó (3 de 5 tarjetas con ese texto el 2026-12-06 12:32 UTC, Chillán 2,04 MW), porque el
   workflow que copia la referencia «cada hora» corrió 7 veces en 47 h (GitHub salta el cron). Mitigado a mano hoy
   (corrida 47650784768); falta el arreglo de fondo.
3. **Una pérdida real de detección (gravedad 3, confirmado):** MODIS de día no publica 3 alertas protegidas de MIROVA
   en Nevados de Chillán (10,26, 3,46 y 8,00 MW): recall protegido diurno 11 de 14, contra 40 de 41 de noche. El NRT
   de esas pasadas también dio 0. Encontrado por dos verificadores por caminos distintos (VD-01, VG-02).
4. **Ceguera ante un sensor ausente:** Aqua no dio noche el 4 y 5-dic; el tablero sigue en «Sistema Operativo», la
   vigilancia por plataforma dice «ok», la de la sombra da verde (mide escrituras, no pasadas) y la cobertura no marca
   la ausencia. Sólo la guardia K avisó (#1196).
5. **Documentos que contradicen al código:** «MIR sólo nocturno» (MODIS procesa de día desde el 21-nov), D27 «el día
   no existe», la ficha que dice que el día no reprocesa historia (el barrido publicó 350 pasadas diurnas con 11
   alertas), la ficha que dice que la saturación sólo afecta a K, y la memoria del proyecto con un estado viejo.

## 1. Cómo se hizo (y sus desvíos)

- Siete frentes con eje propio (A tablero y visores, B reglas contra código, C vencimientos e infraestructura, D paridad
  con MIROVA, E cierres, F sombra y los 87, G magnitudes), cada uno en una sesión de primer nivel; un verificador con
  contexto limpio por frente (recibió título, archivo:línea y gravedad, sin el razonamiento del auditor; escribió sus
  caminos de ruptura con sha256 antes de abrir nada). Prompts sellados: `experiments/_s213_audit/prompts/SHA256*.txt`.
- **Modelos** (`experiments/_s213_audit/REGISTRO_AGENTES.md`): auditores Opus 5.5 `high` (la app no aplica Fable desde
  una sesión Opus), verificadores Sonnet 5.5 `high` explícito, salvo VE (sin `effort`: SIN DATO). El esfuerzo se
  registra desde la app, no del agente: E declaró «bajo» corriendo en `high` (lección llevada a
  `GUIA_MAESTRA_AUDITORIAS.md` §5, commit `dd15e56f` del workspace).
- **Desvíos:** verificadores como subagentes (la app no abre sesiones en turnos de evento); una sola ola (tras medir
  memoria, a pedido de Nicolás); G lo inició Nicolás desde su tarjeta.
- **Conteos** (`experiments/_s213_audit/conteo_sintesis.py`, salida `conteo_sintesis_salida.txt`): 84 hallazgos de
  auditor, 55 al verificador, 29 sin verificar (todos de gravedad 1 o 2), 18 hallazgos propios de los verificadores.

| frente | hallazgos (g3 / g2 / g1) | al verificador | línea base roja reencontrada |
|---|---|---|---|
| A tablero | 16 (0 / 3 / 13) | 5 | sí (306, nombres Yate-Hornopirén) |
| B reglas | 15 (1 / 3 / 11) | 7 | sí (407, «34» con 44 en el yaml) |
| C vencimientos | 13 (2 / 8 / 3) | 13 (todo: no reencontró) | no (la tarde sin disparo en cron-job.org) |
| D paridad | 9 (1 / 4 / 4) | 9 (todo) | no (Chillán 2026-11-28 21:10) |
| E cierres | 8 (1 / 3 / 4) | 8 (todo) | no (A23 frente al encabezado de D9) |
| F sombra | 13 (0 / 7 / 6) | 6 | sí (F-808, vigilancia ciega con volcán nuevo) |
| G magnitudes | 10 (1 / 5 / 4) | 7 | sí (G-907, umbrales del .m en MODIS) |

Tres frentes no reencontraron su línea base: sus ceros quedan en SOSPECHA y sus informes pasaron enteros al verificador.
El eje de esos tres (C, D, E) conviene repetirlo con instrumento mejorado en la próxima auditoría.

## 2. Confirmados de gravedad 3 (según el verificador)

| id | qué | evidencia | arreglo |
|---|---|---|---|
| A-302 + VA-02 | «sin publicación de MIROVA» falso tras el corte de la referencia; `sync-mirova-csv.yml` corre cada 6 a 9 h y no cada hora | `va/VEREDICTO.md`; corridas del workflow | disparador confiable (encadenar al NRT con `workflow_run`, o cron-job.org) y rótulo honesto (decisión 4 del acta) |
| VD-01 = VG-02 | MODIS de día pierde 3 protegidas de Chillán (recall diurno 11 de 14) | `vd/VEREDICTO.md`, `vg/VEREDICTO.md` | diagnóstico en sesión propia antes de tocar `pipeline/` (decisión 2) |

Bajaron de 3 a 2 con el verificador: B-401 (el tablero ya rotula las diurnas), C-501 (dos noches, no tres; la guardia K
avisó), C-504 (el artefacto comprimido de Pages pesa 91 MB), D-601 (la alerta de Cordón Caulle la borró el reemplazo de
la historia K por la vía, no el Standard; el `store.py` de hoy rehúsa los dos casos reales), E-702 (0 casos en 1.146
records MODIS) y G-901 (MIROVA también suma con `omitnan`, y el tablero avisa desde v1.99: marca 13 records reales).

## 3. Confirmados de gravedad 2 (agrupados por familia)

- **Avisos y vigilancias ciegas ante una ausencia:** A-301 (Aqua ausente, tablero verde), C-501, VC-03 (la cobertura no
  marca el hueco de Aqua), F-801 (la vigilancia de la sombra mide escrituras: OK con 0 MODIS el 4 y 5-dic), C-508
  (nadie vigila cron-job.org; sin él, 21 % de las corridas), VC-01 (vigilantes con 2 a 8 h de atraso), VC-02 (las
  sombras fallan 23 % y 32 % de sus corridas programadas; las últimas fallas son de antes de los arreglos de S211),
  VF-02 y F-806 (un día perdido de la sombra no se recupera ni se marca).
- **El tablero dice algo que no es:** A-303 y VA-01 («Sin datos» en 47 de 53 volcanes con pasada en 48 h), F-805 (los
  preliminares no muestran pasadas no medidas, contra la decisión de S180 «misma funcionalidad»).
- **Historia y referencia:** B-402 (el barrido publicó 350 pasadas diurnas MODIS del 31-oct al 14-nov, 11 alertas, sin
  declararlo), VB-03 (el barrido no tiene corte de fecha para el día), D-601 (reemplazar historia puede borrar alertas
  sin inventario), D-603 (el lado del cráter: MIROVA mide desde el centro de la grilla, 7 de 7; nosotros desde el vent;
  14 pasadas cambian de lado), D-605 (4 protegidas no publicadas en 30 días).
- **Magnitud MODIS:** G-904 (±20 % por pasada; de noche sin sesgo, 1,026), VG-01 (cenit de 50° o más: mediana 1,21),
  G-906 (falta un estrato diurno MODIS en la vara).
- **Infraestructura:** C-506 (el aviso del token calla si falta el secreto; el NRT sale rojo igual), C-507 (librerías
  sin versión fija), C-509 (repo de 14,1 GB, crece 16 a 38 MB al día), C-510 (`sync-mirova-csv` sin timeout ni
  `--max-time`, comparte `push-main`), C-504 (Pages 0,850 GB, 520 MB de experimentos).
- **Documentos y cierres:** B-404 (D27 «el día no existe»), E-703 (R8FU-111 no está cerrado: el mutante «NRT sobre NRT»
  sigue vivo), E-704 (MEMORY.md viejo), VE-01 (la marca global S186 «K describe la guardia» es falsa para D20 y D24),
  E-702 (la ficha dice que la saturación sólo afecta a K).

## 4. Lo que quedó limpio (contra qué vara)

Magnitud por pasada contra la tabla de MIROVA (G, VIIRS 750 y 375); las tres copias de `mirovaEqVrp` sobre 76.078
records con control positivo (A); ninguna alerta de MIROVA sin pasada nuestra en 30 días (D); los 11 con el 100 % de
su historia en la vía y ninguna pasada VIIRS de día (E); la sombra de los 42 sin días perdidos hasta el 2-dic (F); el
plazo de las guardias cumplido en los tres sensores (E); el aviso de píxel sin fondo marca 13 records reales y ninguno
de más (VG); `store.py` de hoy rehúsa los dos casos reales de Standard que da vuelta la alerta (VD).

## 5. Sin verificar (puerta de la próxima auditoría)

29 hallazgos de gravedad 1 o 2 no pasaron por verificador (A 11, B 8, F 7, G 3; detalle en `conteo_sintesis_salida.txt`
y en el `hallazgos.csv` de cada frente). Entre ellos: rótulos con «34» donde son 42 (A-305, F-810), orden norte a sur
(A-308), horas de Chile y UTC mezcladas (A-315), guiones largos en texto visible (A-314), 24 citas archivo:línea
corridas (B-408), la ficha sin canal ni acto (B-409, parte), y la etapa 2 de los 87 (F-812, 13 sistemas dentro de la
grilla de un vigilado).

## 6. Cola de arreglos (sin decisión de Nicolás; uno por PR, prueba que falle antes y verificador limpio)

En orden de lo que más le cuesta al operador:
1. Disparo confiable de `sync-mirova-csv.yml` (`workflow_run` tras el NRT) más `timeout-minutes` y `curl --max-time`
   (VA-02, C-510).
2. «Sin datos» que no es tal: usar el rótulo del nivel en el detalle y el mapa (A-303, VA-01).
3. Cobertura y aviso de pasada no medida para los 42 preliminares (F-805).
4. Vigilancia de la sombra por `datetime_utc` y por familia de sensor (F-801); marca de hueco de Aqua en la cobertura
   (VC-03); vigilar el disparador externo del NRT (C-508).
5. Prueba que mate el mutante «NRT sobre NRT» de `store.py` (E-703, sólo prueba).
6. Igualar la copia de `diario.html` del predicado (A-309) y el recorte de potencia negativa en los consumidores
   (G-910).
7. Documentos: regla «MIR sólo nocturno» (texto a aprobar, decisión 9), D27, D23, marcas S186 en D20 y D24, actas de
   las rondas 8 y 9, ficha (saturación, historia diurna, cabeceras FICHA), MEMORY.md, A119 con fecha.
8. Versiones fijas en los workflows (C-507); `token_edad.py` con `exp` en milisegundos (VC-04).
