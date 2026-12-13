# Veredicto del verificador independiente (S221, anticipación)

Carpeta de trabajo: `D:\vrp-trabajo\temporales\s221\anticipacion\verificador\` (scripts `v1` a `v10`; no se tocó nada fuera de ella). No leí `INFORME.md` del autor.

## Resumen

La regla sellada da **SÍ** (2 CREÍBLE de 4 evaluables). Ese SÍ **no se sostiene**: los dos episodios CREÍBLE dependen de artefactos de borde de ventana y de un costo estimado en cero con pocas noches. Mi lectura: **no hay anticipación demostrable; a lo más 1 noche en 1 de 4 episodios**. El código implementa el preregistro sin errores que cambien una cifra; el defecto está en la regla (§5 y §6), no en el código. Hay que declararlo como hallazgo de la regla, no corregirlo en silencio (el sello obliga a enmienda fechada).

## 1. Sellos (§10)

`sha256sum` de `anticipacion.py`, `test_anticipacion.py`, `episodios.csv` y `figura.py` coincide con §10 en los cuatro. `PREREGISTRO.md` coincide con `PREREGISTRO.sha256` (3b781ace...6bee8). Volví a correr el comando sellado: `resultado.json` y `series_figura.json` salen idénticos byte a byte (`cmp`). La prueba sintética pasa.

## 2. Código contra preregistro (§3 a §6)

Sin discrepancias de gravedad 3 en el código. Lista:

| Gravedad | Hallazgo | Evidencia |
|---|---|---|
| 2 | **Línea base inexistente cuenta como OK.** Con 0 noches de base (E5 Láscar, C1, C2) el detector queda `estado OK` con `frac_base null` y su «primera noche» es el inicio de la referencia (2026-01-10). Hoy no cambia nada (producción salió YA_ENCENDIDO), pero con otro dato E5 habría sido evaluable con una primera noche falsa. | anticipacion.py:267-273; salida_anticipacion.txt E5 MIROVA `noches_base 0, primera 2026-01-10` |
| 2 | **Anticipación sostenida se mide contra la primera noche simple de MIROVA** (`tm`), no contra la sostenida de MIROVA. El preregistro §4 es ambiguo. Es conservador (no cambia E1 ni E2). | anticipacion.py:280-287 |
| 2 | **Controles C1 y C2 no informan sobre el detector primario**: Tupungatito y Cordón Caulle tienen 0 noches tranquilas, así que no existe q95/q99 para ellos. 6 de 11 volcanes no tienen umbral calibrable. | salida_anticipacion.txt «0 noches tranquilas» |
| 1 | El conteo de cúmulos sostenidos mira `sig` completo, no sólo las noches tranquilas (puede contar una noche vecina excluida). Efecto menor. | anticipacion.py:249-250 |
| 1 | T0 de E2 (09-25) no sigue la regla de §7 («primer indicio de manifestación en superficie, columna, explosión»): `EPISODIOS_FUENTES.md` trae un pulso eruptivo con columna de 380 m el 09-18 (CH3). Importa por la sensibilidad de abajo. | EPISODIOS_FUENTES.md fila CH3 |

Recalculo independiente (script propio `v1_recalculo.py`, otra fórmula solar, sin importar el analizador): primera noche de MIROVA y de producción coinciden en E1 a E4 (E1 06-15 y 05-18; E2 09-04 y 09-04; E3 05-10 y 05-10; E4 07-19 y 07-19). Primera sostenida de `margen>=q99` con el umbral de la corrida (0.7298 Chillán, 0.7288 Villarrica): E1 05-18, E2 08-30, E3 05-10; E4 queda YA_ENCENDIDO (25 % de base). Los umbrales q95 y q99 y las 55 y 5 noches tranquilas también se reproducen exactos (`v2`). La clasificación día/noche difiere en 1 de 4950 pasadas (Villarrica).

## 3. Lectura de la regla (§6) y por qué no se sostiene

Evaluables: E1 a E4. CREÍBLE (q99): E1 y E2. SÍ exige 2 y la mitad: se cumple justo en el borde. Si cualquiera de las dos cae, la respuesta pasa a DEPENDE.

**(a) E1 (28 días): no es efecto de umbral.**
- La «anticipación» de 28 días es la misma de producción con margen 1,0 (control: 05-18). La causa es una detección VIIRS 375 de 0,06 MW (0,01 sobre el piso D-9) en una pasada NOAA-21 (2026-05-19 05:54 UTC) para la cual **la tabla de MIROVA no tiene fila VIIRS 375** (sí 750). Es «sin dato», no «MIROVA no vio» (`v6`, `v7`).
- **Borde de ventana:** MIROVA ya alertó el 2026-05-13 (0,06 MW, a 0,4 km), 2 noches antes de que parta la ventana (T0-30 = 05-16). Con T0 = 06-12, tres días antes, la primera de MIROVA es 05-13 y la anticipación de q99 es 0 (`v10`).
- **Umbral al filo:** la racha sostenida se arma con 05-18 (1,011), 05-19 (0,770) y 05-23 (0,737) contra el umbral 0,7298. El máximo de las 55 noches tranquilas es 0,7433; un q99 por «vecino superior» o cualquier umbral ≥ 0,75 da anticipación −12 días; a 0,74 da 4 (`v2`). Con 55 noches el «cuantil 99» no tiene resolución (es casi el máximo).
- Contando sólo pasadas que MIROVA también lista, el control de producción da 0 en E1 y q99 da 10 días (06-05), no 28 (`v9`).

**(b) E2 (5 días): una noche aislada.**
- La racha sostenida arranca el 08-30 con **una** noche de MODIS Terra (margen 0,80, barrido 50°). Siguen 4 noches sin señal; la subida real es 09-03 (0,9985, a 0,15 % del umbral de alerta), 09-04 (1,33, primera de MIROVA) y 09-05. Con umbral 0,85 o más la anticipación es 1 noche (`v2`). El «5» sale de que 3 noches caigan dentro de 7 días contando la aislada.
- **Borde de ventana:** MIROVA ya había alertado el 08-17 y el 08-19. Con T0 = 09-18 (fecha del primer pulso eruptivo en las fuentes), la primera de MIROVA es 08-19 y q99 ya no anticipa (`v10`).

**(c) p_azar = 0,000 es degenerado.** λ sale de 0 cúmulos en 55 noches (Chillán) y el test sintético fija «CREÍBLE con λ 0» como esperado (test_anticipacion.py, penúltimo `chk`). Cota superior de Poisson al 95 % con 0 eventos en 55 noches: λ ≤ 0,055/noche, p(30 noches) ≈ 0,81. Villarrica: 5 noches tranquilas, 4 de ellas con margen ≤ 0,36 y una con 0,744; su «q99» (0,7288) es una interpolación hacia un solo valor.

**(d) El q99 no tiene tasa de falsas de 1 %.** Las 55 noches son todas de enero a marzo 2026 (el tramo más calmo: 0 de 59 noches sobre u99 en ene-feb). En noches sin alerta de producción a ±15, q99 dispara 10 a 13 % en abril, agosto y septiembre de 2025 (`v8`); en la línea base de E1 dispara 15 % y en la de E4 25 %. i2 lo mide en 17 de 354 noches (4,8 %), no 1 %.

**(e) Placebo (no preregistrado, `v5`).** Un inicio sostenido de q99 en las 30 noches previas aparece antes de 3 de 5 inicios de MIROVA en Chillán (60 %) y 3 de 6 en Villarrica (50 %); en noches calmas cualquiera aparece en 49 % y 57 %. Sin elevación sobre el azar. La probabilidad de que un día cualquiera preceda a una alerta de MIROVA en 30 días es 68 % en Chillán y 82 % en Villarrica (`v4`): «anticipar la próxima alerta» es fácil de acertar por azar en volcanes que parpadean.

**(f) i2 (posterior).** Corrige el λ=0 a 1 cúmulo en 354 noches (p30 = 0,08), pero con un solo evento el intervalo es enorme (Poisson 95 %: λ hasta 0,0134, p30 ≈ 0,33) y ese tiempo tranquilo se define por ausencia de alerta ±15 noches, o sea excluye justo la zona previa a una alerta donde se evalúa. Útil como señal de que λ=0 era falso, no como prueba de lo contrario.

**(g) Control del instrumento.** Producción da 0 en 3 de 4 (pasa formalmente) y 28 en E1 por la pasada sin fila 375. Margen ≥ 1,0 se parece a producción, excepto E1 (por lo mismo).

## 4. Frases para el público

**Honesta:** «En cuatro episodios con fecha independiente de terreno o cámaras, el detector de producción vio la primera noche el mismo día que MIROVA en tres, y en el cuarto la diferencia viene de una pasada que MIROVA no tiene en su tabla. Un umbral más bajo adelantó como máximo 1 noche en un episodio (Chillán, septiembre), a costo de cerca de 1 noche de falsa alarma por mes en Chillán (0,85 por 30 noches con margen ≥ 0,8; q99 mide 1,4 por 30 en las noches de i2). Con 4 episodios no podemos afirmar anticipación; sí que el umbral bajo no la contradice y que la prospectiva (episodios nuevos, umbral fijado de antemano) es el camino.»

**Exagerada:** «Podemos detectar un episodio hasta 28 días (o 5 días) antes que MIROVA», o «el resultado preregistrado es SÍ». Los 28 y 5 días son bordes de ventana y una noche aislada; el SÍ depende de λ=0.

Número honesto: **0 a 1 día, en 1 de 4 episodios**, a ~1 noche falsa por mes. Si se quiere citar el SÍ de la regla, hay que decir a la vez que cae con T0 desplazado 3 a 7 días, con un umbral ≥ 0,74 o con una cota razonable de λ.

## 5. Lo que haría antes de presentar

1. Declarar enmienda fechada: (i) p_azar con cota superior de λ o con mínimo de noches tranquilas (por ejemplo ≥ 100), (ii) anticipación medida contra la primera noche de MIROVA en toda la línea base (no sólo desde T0-30), o ventana que arranque antes de la primera alerta de MIROVA, (iii) la noche que abre una racha debe ser contigua a otra (aislada no cuenta), (iv) sólo pasadas que MIROVA también lista.
2. Fijar T0 de E2 por la regla de §7 (09-18 según las fuentes) y rehacer.
3. Tratar la corrida sellada como resultado «SÍ por la regla» y explicar su fragilidad, no esconderla.
