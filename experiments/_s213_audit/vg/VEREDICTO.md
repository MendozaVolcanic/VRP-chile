# VEREDICTO del verificador del frente G, auditoría S213

## Encabezado

- Fecha y hora del servidor: domingo 2026-12-06 13:32:23 GMT (cabecera Date de `gh api -i repos/MendozaVolcanic/VRP-chile`; `date -u` de este computador coincide: 13:32:27). Inicio de la sesión: 12:47 UTC.
- Base medida: código en main `e956bd92364a2f460b7097304c1cad1003b9fc8d` (ficha v1.160); documentos del loop en `fcca5106e906655bef75194ce1f3429c4a8586dd`. Todos los números de datos salen de `git show e956bd923:<ruta>` (no del checkout, que está en otra rama), y las instantáneas de código de `D:\vrp-trabajo\temporales\s213-audit\main\` (comprobé con `git show e956bd923:pipeline/mirova_v750_codigo.py | diff` que la instantánea es idéntica).
- Modelo: Sonnet 5.5 (`claude-sonnet-5-5`). Esfuerzo: lo fija y lo registra quien orquesta; no lo declaro yo.
- CARPETA: `C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\vg\`. Temporal: `D:\vrp-trabajo\temporales\s213-audit\vg\`.
- caminos.md escrito antes de abrir ningún archivo citado. sha256 del contenido previo al pie: `3b3ac93d032efa4351cb8cdaf19d51d907699dad9eaa72633fe4622443cb1afd`; sha256 del archivo final con su pie (hora 12:50:06 UTC): `09793f85b36b62d34190d6ae5ad43c6c19812acc7c6fe8d65e8cd6df4f67570e`. No se volvió a editar (verificado al final).
- Prompt: `VG.txt`, sha256 `7e2c49ab1e34e6ee2279143736a02a616d1b83c8a5ddd40293387fd6825b14a0`, coincide con la línea VG de SHA256_VERIFICADORES.txt.
- Lo que NO miré: no abrí `experiments\_s213_audit\g\` ni `docs/PLAN_AUDITORIA_S213.md` ni otras carpetas `_s213_*` (indicación del encargo). No corrí pytest ni ningún test del repo. No re-medí los conteos del OSF v2.5 que cita D36 (501 y 464 detecciones con fondo 0 en VIIRS; 262.455 en MODIS sin ninguna): los cito como documentados, no verificados por mí. No recalculé nada desde L1B (no hay gránulos locales). La vara «publica» la ejecuté con el mismo `_JS` de `banco_paridad.py::correr_node`, pero con mi propio runner (apuntado a `frontend/index.html` de la base), no importando `banco_paridad` (que lee `data/` del checkout). Corpus de la referencia: `latest_consolidado.csv` de la base, canal CONS, sin OCR (A119: el canal VIIRS y MODIS del consolidado sólo sirve desde 2026-01-10; lo anterior es SIN DATO de referencia). Sólo los 11 Tier A de `data/mirova_equivalent` salvo donde se dice `sombra_34` o `historia_34`.

## En una pantalla

1. G-901: la mecánica es CIERTA y es fiel al `.m` de MIROVA (`MIROVA_VIIRS750_VRP.m` l. 83-85: `sum(ZI_M13bk(alert),'omitnan')`, el fondo vacío suma como cero), pero «nadie lo avisa» está REFUTADO: el tablero avisa desde v1.99 (#1120). Gravedad mía 2 (la del auditor, 3).
2. G-902, G-903, G-904, G-905, G-906 y G-910 se reproducen en lo que miden, con matices: sólo G-902 (44 de 511) y G-910 son exactos; G-904 y G-906 cambian de lectura al estratificar (el 1,21 diurno es 13 pares de un solo volcán, IC95 % 0,81 a 1,34; MODIS de noche sale sin sesgo, pero 1 de cada 3 pares queda fuera de ±20 % y la dispersión crece con el cenit).
3. Mis hallazgos propios: VG-01 (MODIS de noche con cenit de 50° o más: mediana 1,21 y 39 % dentro de ±20 %, n 28) y VG-02 (MODIS de día: 3 de 16 alertas de MIROVA perdidas, las tres protegidas y de Nevados de Chillán; en la misma ventana de noche 1 protegida de 93).
4. Ninguna decisión urgente: el único punto de gravedad 2 que pide a Nicolás es el estrato diurno/cenital de MODIS (G-904, G-906, VG-01, VG-02), todo medición y A/B, nada que tocar hoy.

## Veredictos (una línea cada uno)

| ID | Veredicto | Gravedad auditor | Gravedad mía | Decisión de Nicolás |
|---|---|---|---|---|
| G-901 | CONFIRMADO EN PARTE (mecánica sí y fiel al `.m`; «nadie lo avisa» REFUTADO) | 3 | 2 | Sólo si quiere cambiar lo ya decidido el 2026-11-20 (opción a) |
| G-902 | CONFIRMADO (44 de 511 exacto; la historia no tiene el campo) | 2 | 1 | No (documental); reprocesar historia sí sería suyo |
| G-903 | CONFIRMADO EN PARTE (414 se reproduce; es la regla D-9 tal como se decidió) | 2 | 1 | Sí, cualquier cambio de D-9 es suyo |
| G-904 | CONFIRMADO EN PARTE (el 1,21 sale 1,206 con n 13; no es distinto de 1; la dispersión sí es real) | 2 | 2 | Sí (área de píxel o constantes MODIS son A45) |
| G-905 | CONFIRMADO (7,63 km medidos), impacto empírico nulo | 2 | 1 | No; si se cambia, A45 |
| G-906 | CONFIRMADO EN PARTE (la herencia es cierta y ya está en D36; «la vara no las evalúa» REFUTADO) | 2 | 2 | Sí (K1 diurno y A/B ya pedidos a él en D36) |
| G-910 | CONFIRMADO (1 record; ningún consumidor relevante lo pinta) | 1 | 1 | No |

## Verificación por hallazgo

Todas las mediciones llevan las dos preguntas del instrumento en el encabezado del script que las produce (carpeta CARPETA). Convención: «base» = e956bd923; «records con alertados» = `primary_cluster` no nulo.

### G-901 Un alertado sin fondo se publica como calor (`pipeline/mirova_v750_codigo.py:731-735,919-929`)

**Veredicto: CONFIRMADO EN PARTE. Gravedad mía 2.**

Lo que es cierto (CONFIRMADO, leído y medido):
- `vrp_mirova` (l. 711-736): un alertado cuyo fondo interpolado queda NaN suma 0 en `L_bk` (`np.nansum`, l. 84) y por tanto aporta su radiancia entera como exceso. `n_sin_fondo` (l. 731-735) lo cuenta.
- Magnitud (script `g901_magnitud.py`, salida `g901_magnitud_salida.txt`): el fondo equivalente de un píxel (L_bk / npix por el coeficiente del sensor) mide, en los records con fondo completo de los 11 Tier A, mediana 1,61 MW en VIIRS 750 (p10 1,20; p90 2,65), 2,51 MW en MODIS y 0,19 MW en VIIRS 375. Es decir, un píxel V750 sin fondo suma del orden de 1,6 MW de más. Es lo que explica que los 4 records V750 con `L_bk = 0` publiquen 1,4 a 4,2 MW con 1 a 3 píxeles.
- Casos reales (`g901_censo.py`, `g901_salida_mirova_equivalent.txt`): en los 11 Tier A hay 13 records publicados con `L_bk = 0` y alertados (V375 9, V750 4), todos anteriores a la marca, ninguno en MODIS; más 11 en `historia_34` (V375 9, V750 2) y 1 en `sombra_34` (MacaCay V750 2026-11-15, 4,12 MW) y 1 en `sombra_34` con la marca nueva (San Pedro V750 2026-11-25, 1,147 MW, `alertados_sin_fondo` 1 de 1).

Lo que NO se sostiene:
- «Nadie lo avisa»: REFUTADO. El tablero avisa desde la ficha v1.99 (#1120, S199, 2026-11-25): `frontend/crater_no_medido.js` l. 169-178 (`fondoNoEstimado`) y l. 180-198 (texto «fondo no estimado en N de M alertados: la potencia puede estar sobreestimada»), usado en la tabla de pasadas, popup del mapa, tarjeta, recuadro y tooltip (`index.html` l. 2444-2451, 4140-4141, 4818, 5008, 5353), mosaico (l. 771, 979-982), diario (l. 810-812) y miniaturas (`miniaturas.js` l. 161-163). Prueba mía: `g901_tablero_aviso.js` ejecutado con node (salida `g901_tablero_aviso_salida.txt`): el caso con marca 2 de 5 devuelve el aviso (control positivo), el caso con marca 0 devuelve `null` (control negativo), el record viejo sin marca con `L_bk = 0` también avisa (inferido). Sobre los records reales (`g901_tablero_real.js`, `g901_tablero_real_salida.txt`, denominador 8.029 V375 + 2.086 V750 + 511 MODIS con alertados): marca 9 de V375 y 4 de V750, todos «total, inferido»; 0 en MODIS.
- Límite real del aviso (por eso no baja a 1): en un record anterior a S192 el aviso sólo cubre el caso total (`L_bk = 0`); un fondo perdido sólo en parte queda SIN DATO (el propio comentario del módulo l. 163-168 lo dice). Ver G-902.
- «Si MIROVA hace lo mismo, dilo»: SÍ lo hace. `MIROVA_VIIRS750_VRP.m` (copia en `experiments/_s158_d17_diseno/osf_codigo_mirova/` en la base; la copié a `D:\vrp-trabajo\temporales\s213-audit\vg\MIROVA_VIIRS750_VRP.m`) l. 83-85, TEXTO: `L_MIRhot = sum(ZI_M13(alert), 'omitnan'); L_MIRbk = sum(ZI_M13bk(alert), 'omitnan'); deltaL_MIR = L_MIRhot - L_MIRbk;`. Con `fillmissing2` sin extrapolar fuera de la envolvente, el fondo NaN se omite de `L_MIRbk` y el alertado aporta su radiancia entera. El port es igual en esto (`mirova_v750_codigo.py` l. 83-84 del port, comentarios «l. 83», «l. 84»). Y D36 (`docs/MIROVA_DIVERGENCES.md` l. 3770-3792, texto leído) documenta que el OSF publica fondo 0 en 501 detecciones de 375 y 464 de 750 (cifra citada, no re-medida por mí). Es fidelidad, no defecto de la vía; la gravedad cae de 3 a 2 por esto y por el aviso.
- MODIS es otro caso, ya decidido: si ningún alertado tiene fondo la escena es no medida (l. 919-926, 940-946; decisión de Nicolás 2026-11-20, opción a). En el campo: 6 records MODIS con `motivo_vacio = fondo_no_estimado`, 0 MW (control positivo del campo). El parcial en MODIS no tiene tratamiento propio: ver G-902.
- Coherencia con MIROVA en los casos observables (`g901_vs_mirova.py`): de los 13 de los Tier A, sólo 2 caen dentro de la ventana del consolidado (Isluga V375 2026-04-13 05:54, 0,299 MW; Tupungatito V750 2026-05-15 06:18, 2,314 MW) y en ambos MIROVA no tiene ninguna fila a ±120 s; los otros 11 son SIN DATO (anteriores a 2026-01-10). n = 2: no concluyo nada, queda como seguimiento.

Arreglo que propondría (no implementado): ninguno al detector (fidelidad con el `.m`). (1) Si Nicolás quiere acotar el sesgo, mostrar en el aviso del tablero el orden de magnitud (≈1,6 MW por píxel en V750, mediana de `g901_magnitud_salida.txt`). (2) Reprocesar los 13 records con la marca para que el tablero deje de depender de la inferencia por `L_bk = 0`. Decisión: de Nicolás sólo si quiere cambiar la opción a de 2026-11-20 o reprocesar historia publicada (A45).

### G-902 «0 casos de fondo perdido en parte en MODIS» cubre 44 de 511 records (`docs/ACTA_CIERRE_AUDITORIA_CODEX_2026-11-24.md:47`)

**Veredicto: CONFIRMADO. Gravedad mía 1.**

- La fila del acta (l. 47, TEXTO leído en la instantánea del loop): «Fondo perdido sólo en parte en MODIS (resto del grupo del fondo nulo) ... hoy 0 casos | Aceptar mientras siga en 0; vigilar con la marca que ya existe». 
- Medición (`g901_censo.py` y `g902_multipixel.py`; salidas `g901_salida_mirova_equivalent.txt`, `g902_multipixel_salida.txt`): denominador 511 records MODIS publicados con alertados en los 11 Tier A (ventana 2025-02-15 a 2026-12-03). 44 traen la clave `alertados_sin_fondo` (valor 0 en los 44; 0 parciales), 467 no. Primera pasada con clave: 2026-11-02 21:05 (datetime de la pasada; los records viejos reprocesados después de S192 la ganaron). Cuenta exacta del auditor: 44 y 511 reproducidos.
- De los 467 sin clave, 118 tienen un solo alertado (ahí «parcial» no existe: `L_bk > 0` prueba que hay fondo), pero 349 tienen 2 o más y son inobservables para el caso parcial: el record viejo guarda sólo `L_bk` agregado. Medido igual en los otros sensores (V375: 6.063 de 7.827 sin clave con 2 o más; V750: 1.234 de 2.029).
- Lo observable: en los 44 con clave y en V375 y V750 (202 y 57 con clave) hay 0 parciales; 0 totales en MODIS con `L_bk = 0`. Cota: 0 de 240 records multipíxel con clave (35 MODIS + 159 V375 + 46 V750), o sea el parcial no aparece en un 0 a 1,2 % aproximado (regla de tres, 95 %); es una cota burda, no una tasa.
- «La historia no tiene el campo»: CONFIRMADO para 467 de 511 en MODIS, 7.827 de 8.029 en V375 y 2.029 de 2.086 en V750.
- Un matiz al texto del acta: dice «la potencia puede inflarse sin aviso». Desde v1.99 el tablero avisa el caso total; el parcial en records sin clave sigue sin poder avisarse.

Arreglo que propondría: corregir la frase del acta y de D36 a «0 de 44 con marca; 349 con 2 o más alertados sin marca: SIN DATO». Si importa cerrarlo, reprocesar sólo los 349 MODIS multipíxel (necesita L1B y toca historia publicada, A45). Decisión de Nicolás: sólo el reproceso.

### G-903 La regla D-9 apaga a MIROVA y no a nosotros: 414 «Muy Bajo» de VIIRS 375 (`scripts/clase_mirova.py:107-109`, `frontend/index.html:1354-1379,1773-1792`)

**Veredicto: CONFIRMADO EN PARTE. Gravedad mía 1.**

- El 414 se reproduce exacto (`g903_minimas.py`, `g903_salida.txt`): 414 records V375 de los 11 Tier A con `primary_cluster` y `0 < vrp_mw <= 0,05`, sobre 8.029 con alertados (5,2 %), ventana 2025-02-15 a 2026-12-06; 231 con `<= 0,04`. Todos son «summit». Cuidado con el nombre: «Muy Bajo» en el tablero es `< 1 MW` (`index.html` l. 918), que en V375 son 6.652; el 414 es el subconjunto `<= 0,05 MW`.
- Contra la referencia (CONS de la base, V375 desde 2026-01-10; pareo ±120 s): de las 193 de esas 414 que caen en la ventana, 104 tienen una fila de MIROVA con VRP de 0,04 a 0,05 («ALERTA_TERMICA», clasificación «Muy Bajo») que D-9 deja como «MIROVA no vio nada», 14 tienen RUTINA, 3 una alerta mayor y 72 no tienen fila. Es decir, 190 de 193 (98 %) no tienen alerta de MIROVA leída con D-9 SN (72 de ellas por no tener fila: ahí es sin información más que sin alerta), aunque en 104 la tabla de MIROVA sí las lista. Control positivo del instrumento: 1.434 de las 3.477 alertas nuestras mayores a 0,05 MW parean con alerta de MIROVA mayor a 0,05.
- Es por diseño, no un descuido: `clase_mirova.py` l. 85-109 (TEXTO): decisión D-9 de Nicolás del 2026-10-15 (issue #811), con tres modos SN, SE y original, el banner de MIROVA dice NONE en las pasadas de 0,04 MW o menos y VERY LOW en las de 0,06 o más, y 0,05 sale de los dos lados (5 y 5). El tablero aplica lo mismo a la referencia en `enrichWithMirovaConfirmation` (`index.html` l. 1773-1792, constantes `MIROVA_MINIMA_MW = 0.05`) y no pone piso a lo nuestro: nuestras alertas de 0,05 MW o menos siguen publicadas como «Muy Bajo». La ficha v1.93 y v1.95 ya informan las cinco lecturas de D-9, y el acta (F7-318) lo cierra como corregido.
- Efecto práctico: en el banco, la precisión V375 se calcula con esas 190 como no confirmadas; en el tablero, esas tarjetas no llevan el sello «MIROVA también lo vio». Ninguna decisión de alerta se tuerce (0,05 MW es una centésima de píxel).

Arreglo que propondría: ninguno al detector. Dejar reportado el estrato «mínima» (modo SE) junto a la precisión V375, que ya existe; y, si se quiere simetría, un rótulo de display «≤0,05 MW, bajo el piso de visibilidad de MIROVA» en las tarjetas V375. Decisión de Nicolás: sí, D-9 es suya.

### G-904 MODIS reproduce la magnitud sólo dentro de ±20 % por pasada; de día 1,21 (`pipeline/mirova_v750_codigo.py:169-185,1264-1294`)

**Veredicto: CONFIRMADO EN PARTE. Gravedad mía 2.**

Las líneas citadas contienen la tabla `FAMILIAS` (l. 169-181) y el lector MODIS (l. 1264-1294); ni ±20 % ni 1,21 están ahí ni en D36 (`grep` en MIROVA_DIVERGENCES y la ficha: sin resultado), así que es una medición del auditor, que repetí por otros estratos (`g904_magnitud.py`, `g904_estratos.py`; salidas `g904_salida.txt`, `g904_estratos_salida.txt`). Pareo ±120 s del record con alerta (vrp > 0) contra fila CONS «ALERTA_TERMICA» con VRP > 0, misma banda.

| Celda | Pares | Mediana nuestra/MIROVA | p10 | p90 | Fracción en [0,8; 1,2] |
|---|---|---|---|---|---|
| MODIS noche (2026-01-13 a 12-03) | 169 | 1,026 | 0,775 | 1,411 | 0,675 |
| MODIS día (2026-11-02 a 12-03) | 13 | 1,206 | 0,667 | 1,974 | 0,231 |
| V750 noche (control) | 430 | 1,000 | 0,894 | 1,097 | 0,895 |
| V375 noche (control) | 1.575 | 1,000 | 0,893 | 1,110 | 0,881 |

- El «1,21 de día» se reproduce (1,206) pero con n = 13 pares, todos de Nevados de Chillán, y bootstrap de 2.000 remuestreos: IC95 % de la mediana 0,81 a 1,34. No es distinguible de 1. Los 13 pares van de 0,66 a 5,88 (listado crudo en `g904_estratos_salida.txt`).
- «Sólo dentro de ±20 %»: la mediana de MODIS de noche no tiene sesgo (1,03), pero sólo el 67,5 % de los pares cae dentro de ±20 % (V750 y V375: 88 a 90 %); el p10 y el p90 son -22 % y +41 %. La dispersión no depende de la potencia de MIROVA (≥1 MW: 0,70; <1 MW: 0,62), ni del satélite (Terra 0,68; Aqua 0,67).
- Lo que sí depende: el cenit del sensor (VG-01 abajo). Atribuir el patrón al área de píxel fija (`COEF_VRP_MODIS`, l. 104) o a las constantes heredadas queda como SOSPECHA: no medí el mecanismo.
- Límite del instrumento: la referencia es el consolidado CONS redondeado a 2 decimales; no hay control de que NRT y Standard coincidan (S208).

Arreglo que propondría: (1) acumular pares diurnos hasta tener n ≥ 50 y más de un volcán antes de dar un número; (2) agregar al banco el estrato de cenit de MODIS; (3) un probe de área de píxel contra el cenit (A_pix nadir fijo, regla de CLAUDE.md, contra lo que ve MIROVA fuera del nadir). Decisión de Nicolás: sí para cualquier cambio de área o constantes MODIS (A45).

### G-905 El corte de 5 km se mide desde el centro de la grilla, no desde el cráter (`pipeline/mirova_v750_codigo.py:1135-1142`)

**Veredicto: CONFIRMADO. Gravedad mía 1.**

- Leído: l. 1135-1140: `dist = _haversine(lat, lon, g["centro_lat"], g["centro_lon"])`, `i0 = np.unravel_index(np.nanargmin(...))`, `if cfg["dist_max_centro_km"] is not None and dist[i0] > cfg["dist_max_centro_km"]: return None`. El umbral 5,0 está en MODIS y V375 (l. 175, 180); V750 no tiene corte (l. 172). El comentario l. 165-168 dice que es «como el probe del censo».
- Medido (`g905_offsets.py`, `g905_offsets_salida.txt`, volcanoes.yaml y grillas de la base): distancia del centro de la grilla al `vent_lat/lon`: Cordón Caulle 7,63 km (el auditor dice 7,6: reproducido), Tupungatito 4,86 km, Planchón-Peteroa 2,0, el resto bajo 0,9 km. Sólo Cordón Caulle supera los 5 km del corte, con una franja de 2,63 km en el borde del gránulo donde el cráter estaría cubierto y el centro no (se pierde el record) o al revés (el record se arma con el cráter sin posición).
- Impacto empírico (`g905_cobertura.py`, `g905_cobertura_salida.txt`): sólo 2.346 de 76.078 records tienen la clave `crater_sin_posicion`; en ellos, Cordón Caulle MODIS tiene 0 de 113 y V375 0 de 58 (V750, sin corte, 2 de 60), frente a 1 a 6 en otros volcanes. El caso opuesto (cráter cubierto, centro fuera, record ausente) no deja huella en los records: SIN DATO; geométricamente es una franja de 2,6 km contra gránulos de ~2.000 km a lo largo de la traza, y el volcán siempre aparece también en el gránulo vecino.
- No sé si el MODIS y el V375 de MIROVA miden su corte desde el centro: el `.m` de V750 no lo tiene. SIN DATO sobre qué sería «fiel».

Arreglo que propondría: ninguno por ahora; si se quiere, medir el corte desde el cráter (`pos_crater`) o exigir ambos, con A/B sobre 30 días. Decisión de Nicolás: no es urgente; el cambio toca `pipeline/` (A45).

### G-906 MODIS publica alertas diurnas con las constantes diurnas del .m de V750 y la vara no las evalúa (`pipeline/mirova_v750_codigo.py:564,1160`)

**Veredicto: CONFIRMADO EN PARTE. Gravedad mía 2.**

- Cierto: l. 561-565 fijan las constantes de día `u_abs, s1, s2, n1, n2, e1, e2 = -0.5, 15, 15, 0.02, 0.02, 0.02, 0.02` para las tres familias (la tabla `FAMILIAS` no las diferencia), y l. 1160 decide `dayflag` con `solar_zenith > 90`. `profiles/mirova_equivalent.yaml` l. 539: `enable_daytime_modis: true`.
- «Ya documentado» (no es hallazgo nuevo): `docs/MIROVA_DIVERGENCES.md` l. 3743-3752 (D36, S208, R8FV-109 y R8FV-V201): «de día MODIS usa el K1 del `.m` de VIIRS 750 (-0,5) y no el -0,6 de la Tabla 1 de Coppola et al. 2016a». Dice también que C1 = 0,02 y C2 = 15 coinciden con la Tabla 1 (l. 3106-3107), que el test absoluto no dispara nunca en las pasadas de hoy (S206) y que cambiarlo es A45 y pide A/B. Sólo K1 difiere.
- «La vara no las evalúa»: REFUTADO en lo grueso. `es_pasada_diurna_descartada` (`scripts/auto_audit_weekly.py` l. 434-446) deja de descartar el día de MODIS desde el primer record diurno de la serie (`inicio_dia_modis`), así que el banco las incluye. Mi medición (`g906_modis_dia.py`, `g906_salida.txt`) sobre 776 pasadas MODIS diurnas (2026-06-09 a 12-05): TP 13, FP 6, FN 3 y 754 negativos; los 3 FN son alertas de MIROVA de 10,26, 3,46 y 8,17 MW (13-nov, 29-nov y 30-nov, todas Chillán), que son exactamente las pasadas diagnosticadas a mano en #1158, #1162 y #1166 (`auto_audit_weekly.py` l. 1526-1541: «la vía al 97 %, 88 % y 77 % de su umbral de contraste diurno»). Lo que sí falta es un estrato diurno propio en el banco: el recall diurno no aparece separado del nocturno (ver VG-02).
- Matiz al auditor: las 3 pérdidas no se explican por las constantes heredadas, porque C1 y C2 coinciden con la Tabla 1; tampoco por K1 (el test absoluto no dispara). El mecanismo es el contraste NTI/ETI diurno con la σ de la escena.

Arreglo que propondría: agregar el estrato día/noche al banco de paridad y a la auditoría semanal; correr el A/B ya pedido en D36 (K1 -0,6 contra -0,5 y corte de reflejo) cuando haya más pares. Decisión de Nicolás: sí (A45 y A/B).

### G-910 Un record guarda potencia de cúmulo negativa y el tablero la devuelve sin recorte (`frontend/index.html:1374-1379`)

**Veredicto: CONFIRMADO. Gravedad mía 1.**

- Leído: `mirovaEqVrp` (l. 1374-1379) hace `const vmw = pc.vrp_mw ?? 0; return vmw > 50000 && r.vrp_exceeds_sanity_cap !== true ? 0 : vmw;`, sin recorte inferior.
- Medido (`g910_negativo.py`, `g910_salida.txt`), predicado ejecutado con node (mismo `_JS` de `banco_paridad.py`, `index.html` de la base): control sintético con `primary_cluster.vrp_mw = -0,5` devuelve `disp = -0,5, pub = 0`; con +0,5, `disp = 0,5, pub = 1` (el instrumento distingue). Records reales con `primary_cluster.vrp_mw < 0` entre 10.626 con cúmulo en los 11 Tier A: 1 (Nevados de Chillán MODIS_TERRA 2025-11-18 03:00, -0,032 MW; `vrp_mw` del record 0; `disp` -0,032; `pub` 0). En `historia_34` 2 de 4.013 (Laguna del Maule V375 2025-05-28 05:30, -0,021; Parinacota V750 2025-04-07 06:48, -0,01); en `sombra_34` 0 de 125. D36 ya lo documenta (l. 3753-3758: «1 VRP negativo»).
- Consumidores: la mayoría protege con `> 0` o `<= 0` (l. 1925, 2163, 3326, 3366, 3452, 4820, 5526). Dos reciben el valor sin filtro: `toDailyMax` (l. 1210-1222, sólo si ese día no hay otro record del sensor con 0) y la VRE acumulada (l. 4502, `cumulative += vrp * DT_HOURS * 3.6`, un -0,03 MW de pasada es ~-0,3 GJ). Efecto invisible.

Arreglo que propondría: `Math.max(0, vmw)` en las copias de `mirovaEqVrp` (index, diario, mosaico: A102) con su guard; o dejar el signo y documentarlo (el negativo es información de que el cúmulo no tiene exceso). Decisión de Nicolás: no.

## Hallazgos propios

### VG-01 MODIS de noche: con el sensor a 50° de cenit o más la razón nuestra/MIROVA se desvía (mediana 1,21, sólo 39 % dentro de ±20 %)
- ARCHIVO:LÍNEA: `experiments/_s213_audit/vg/g904_estratos.py` salida `g904_estratos_salida.txt` (líneas «MODIS noche cenit»); código afectado: `pipeline/mirova_v750_codigo.py:104` (`COEF_VRP_MODIS`, A_pix nadir fijo).
- QUÉ PASA: lejos del nadir el píxel MODIS cubre más suelo y mezcla más; nuestra potencia por pasada se separa de la de MIROVA. Pares de noche, mediana 0,987 con cenit menor a 30° (n 93, 76 % en ±20 %), 1,043 entre 30 y 50° (n 48, 67 %) y 1,212 con cenit de 50° o más (n 28, p10 0,75, p90 1,75, 39 %).
- CÓMO SE VE EN EL DASHBOARD: la barra de MODIS de un volcán de borde de franja puede ser hasta ~1,2 veces la de MIROVA (en una pasada sola, hasta 1,75). Invisible si el operador no compara contra MIROVA pasada a pasada.
- CÓMO REPRODUCIRLO: `python g904_estratos.py` en CARPETA (base e956bd923, ref CONS, ±120 s).
- CONFIANZA: CONFIRMADO la medición; SOSPECHA la causa (área de píxel o remuestreo, no medida).
- GRAVEDAD: 2 (es un sesgo de magnitud en MODIS con cenit alto, no de detección; la decisión de nivel puede torcerse sólo cerca de un umbral).

### VG-02 MODIS de día: 3 de 16 alertas de MIROVA perdidas, las tres protegidas, contra 5 de 93 de noche en la misma ventana
- ARCHIVO:LÍNEA: `g906_modis_dia.py` salida `g906_salida.txt`; código: `pipeline/mirova_v750_codigo.py:561-565`.
- QUÉ PASA: de día el contraste térmico del píxel es menor y las constantes son las diurnas del `.m` de V750. Pares con alerta de MIROVA en MODIS de día: 16 (13 TP, 3 FN, todos Nevados de Chillán, 10,26, 3,46 y 8,17 MW); de noche, misma ventana: 93 (88 TP, 5 FN, 1 de ellos de 1 MW o más). Recall diurno de alertas de MIROVA 81 % (IC amplio, n 16) contra 95 % de noche. Además 6 FP diurnos contra 15 FP nocturnos con 5 veces más pasadas.
- CÓMO SE VE EN EL DASHBOARD: una alerta diurna de MIROVA en Chillán de 3 a 10 MW no aparece en el tablero; el operador sólo ve las nocturnas.
- CÓMO REPRODUCIRLO: `python g906_modis_dia.py` en CARPETA; pasadas 2026-11-13 12:55 (Terra), 2026-11-29 21:50 y 2026-11-30 20:50 (Aqua).
- CONFIANZA: CONFIRMADO el conteo; el n es pequeño y de un solo volcán.
- GRAVEDAD: 2 (puede torcer una lectura de actividad de Chillán de día; ya diagnosticado caso a caso en #1158, #1162 y #1166, pero sin estrato en el banco).

## SEGUIMIENTOS (fuera de mi eje o sin cerrar)

- S-1: de los 13 records con fondo 0 de los Tier A, los 2 comprobables contra la tabla (Isluga V375 2026-04-13 05:54 con 0,299 MW; Tupungatito V750 2026-05-15 06:18 con 2,314 MW) no tienen fila de MIROVA a ±120 s. Confianza SOSPECHA (n 2; puede ser hueco de la referencia). Script `g901_vs_mirova.py`.
- S-2: `docs/FICHA_SDA_VRP_CHILE.md` v1.99 dice «Hoy lo llevan 14 pasadas»; mi censo da 13 en los Tier A más 1 en la sombra (MacaCay), consistente, pero excluye las 11 de `historia_34` con `L_bk = 0` (V375 9, V750 2), que tampoco tienen marca y son visibles a pedido. Confianza CONFIRMADO el conteo, SOSPECHA que el aviso las cubra (el módulo infiere por `L_bk = 0` si la página las carga; no lo probé en navegador).
- S-3: `docs/MIROVA_DIVERGENCES.md` l. 3743-3752 (D36) ya cita K1 diurno; el tablero y la ficha no dicen que MODIS de día tiene recall menor (VG-02).
- S-4: en el cálculo de la `n_anomalous_pixels` de los records MODIS con alertados sin fondo (`mirova_v750_codigo.py` l. 923) el campo queda 0 aunque `L_hot` exista; no es un defecto (los pone en no medida) pero el campo `alertados_sin_fondo` queda en el diag con el valor del bruto: cualquier censo por `n_anomalous_pixels` los pierde (visto en `g902_fondo.py`, 6 casos).

## VERIFICADO LIMPIO

- La instantánea de código es idéntica al commit base: `git show e956bd923:pipeline/mirova_v750_codigo.py | diff - D:/.../main/pipeline/mirova_v750_codigo.py` sin diferencias (vara: el commit, no el checkout).
- El `.m` de MIROVA en el repo está completo y es el de V750 (92 líneas, `experiments/_s158_d17_diseno/osf_codigo_mirova/MIROVA_VIIRS750_VRP.m`): vara correcta para V750; para MODIS y V375 no hay `.m` (D36), así que esa comparación sólo puede ser contra la tabla.
- El aviso de fondo del tablero funciona sobre los datos reales: `g901_tablero_real.js` marca los 13 records con `L_bk = 0` (control positivo) y 0 falsos positivos.
- El predicado de publicación respeta el signo: `pub = 0` para los 3 negativos reales.
- caminos.md sin editar tras su sha.

## SIN DATO

- Fondo perdido sólo en parte en MODIS, V375 y V750 en los records anteriores a la marca (349 MODIS multipíxel, 6.063 V375, 1.234 V750): el record no guarda el desglose; sólo L1B lo diría.
- Qué hace el MODIS y el V375 de MIROVA con un alertado sin fondo y con el corte desde el centro o el cráter: no hay `.m`.
- Las 11 pasadas con fondo 0 de 2025 contra la tabla de MIROVA: el consolidado no cubre antes de 2026-01-10 (A119).
- Re-medición del OSF v2.5 (501, 464 y 262.455): no la hice.
- Atribución causal de VG-01 y de G-904 (área de píxel, remuestreo, NRT contra Standard): no medida.

## FUERA DE ALCANCE

- No audité el detector, el remuestreo ni el catálogo de volcanes; no abrí el informe del auditor del frente G ni otros frentes.
- No toqué ningún archivo fuera de CARPETA y mi temporal; no hice commit ni push, no llamé a NASA, usé 1 llamada a la API de GitHub (sólo la cabecera Date), no corrí pytest, ningún proceso mío pasó de ~1 GB.
