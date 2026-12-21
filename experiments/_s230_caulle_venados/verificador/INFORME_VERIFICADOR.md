# Informe del verificador: S230 Los Venados (Cordón Caulle, VIIRS 375 nocturno)

Hora del servidor al iniciar: 2026-12-20 10:55:48 UTC (`date -u`). Modelo: Claude Sonnet 5.5.
Código propio en `D:\vrp-trabajo\temporales\s230\caulle\verificador\` (mio.py, mio2.py, mio3.py, geom.py), sin importar los scripts del estudio.
Caminos de error escritos antes de ver resultados: `...\verificador\caminos.md` (sha256 en `caminos.sha256.txt`).

**Qué NO miré:** los recortes de rec_nodd (solo rec_corr, y solo geometría de 4 áreas); la figura PNG; el lector NODD ni la corrección de geolocalización (no recalculé SDR ni identidad con S223); la elevación de los sitios (no hay DEM); `comparar_salida.txt` línea por línea; la rama completa del repo (solo el commit c0d67f8bf); el control "vía/MIROVA" del cráter.

## En una pantalla
1. Reproduje todas las cifras clave de Los Venados (media -0,037 MW, 17 % de controles bajo él; Azufral 52 %, Sopas 5 %, Trahuilco 83 %; inyección +0,5000 exacto; preregistro anterior a la medida, hash igual con y sin CR).
2. La conclusión central («Los Venados no se ve; no se puede sostener que sea la zona más caliente») se sostiene, pero «ninguno de los cuatro campos sale del ruido» es demasiado fuerte: en `vrp_corr_mw` Las Sopas queda sobre el 98 % de sus controles (99 % en noches despejadas, igual que El Azufral) y Los Venados es el más bajo de los tres campos medidos (no significativo).
3. La «cota» de 0,13 MW (0,007 en corr) es el punto donde el promedio llegaría justo al P95 de los controles (poder ≈50 %), no una cota que «lo marcaría» con certeza; para ~80 % de poder serían ≈0,17 y ≈0,014 MW.
4. Hay una afirmación de cobertura equivocada: en Trahuilco 25 de las 33 pasadas perdidas son por disco sin píxel, no por «recorte que no alcanza al anillo» (solo 8).
5. El control positivo (+0,5 MW) es una prueba de tubería (suma lineal exacta), no de sensibilidad real; la comparación calibrada es un cambio post hoc declarado; ambos se informan con honestidad.

## Hallazgos

**H1. «Ninguno de los cuatro campos sale con claridad del ruido» omite que Las Sopas sí sale en `vrp_corr_mw`.** Gravedad 2, confianza alta. `INFORME.md:14-16` (también 83 de la tabla, que sí lo dice). Reproduce (mio.py/mio2.py): vrp_corr_mw Sopas media +0,0106 MW, 98,4 % de controles bajo él; en pasadas despejadas según imagen (109) Sopas 99 % y Azufral 99 % (Venados 76 %). En vrp_mw, en cambio, Sopas queda en 4,7 % (más frío: -0,87 K). El signo depende de la medida; el informe lo muestra en la tabla pero la conclusión 2 y la pantalla no lo dicen. Para Los Venados no cambia nada: su mejor posición es 76 a 77 %.

**H2. La «cota» no es una cota de detección.** Gravedad 2, confianza alta. `INFORME.md:17-19, 112-115`. De mi cálculo: P95 de las medias de los 119 controles 0,0893 (vrp_mw), sd 0,0532; faltan 0,126 MW para llegar a ese P95; allí el poder es ≈50 %; para ≈80 % (+0,84 sd) ≈0,171 MW. En corr: faltan 0,0069, sd 0,0082, ≈0,0138 MW para 80 %. «El promedio lo marcaría» debe decir «lo dejaría justo en el umbral del 95 %».

**H3. El control positivo es tautológico para la sensibilidad.** Gravedad 2, confianza alta. `INFORME.md:112-115`. La diferencia inyección menos original es 0,5000 en las 272 pasadas (min = max = 0,5), las otras cuatro áreas no cambian (diferencia máxima 0). Solo prueba que la suma lineal y la tubería funcionan; no que un foco subpíxel real se vea contra el fondo ni contra saturación. No es un error, pero se vende como «certeza de la cota». La preregistración esperaba ±0,02; salió exacto.

**H4. Error de cobertura de Trahuilco.** Gravedad 1, confianza alta. `INFORME.md:55-56`. «En 33 pasadas el recorte no alcanza a su anillo». Mis cifras: 33 NaN; 8 con cubierto < 12,66 km; 25 con cubierto suficiente (disco de 0,3 km sin ningún píxel; geom.py cuenta 31 pasadas con 0 píxeles). Además el apilado de Trahuilco se promedia solo sobre pasadas con ≥1 píxel (1,3 píxeles de media): conviene decirlo.

**H5. Cambio post hoc.** Gravedad 1 (declarado). `comparar_calibrado.py` (mtime 07:52:46) no está en el commit c0d67f8bf ni en la preregistración; se escribió después de ver el placebo. El informe lo declara como «Cambio declarado 1». Mi reproducción coincide: nulo V-Azufral P5/P95 -0,211/+0,205 (dif en percentil 27), V-Sopas -0,107/+0,111 (percentil 67); en corr -0,029/+0,027 y -0,017/+0,016. Sin embargo, regla 3 del preregistro, aplicada tal cual, daba «Azufral supera a Venados» (SIN CALIBRAR): el informe lo cita; no hay inconsistencia, pero la respuesta final descansa en la regla nueva. «NO SE DISTINGUEN» no es «iguales». Además los controles del flanco no están emparejados en altura con los campos (SIN DATO: no hay DEM).

**H6. Detalle menor.** Placebo con 400 réplicas de bootstrap (regla 2 usa 2.000): no está en el preregistro. Sin efecto en la conclusión.

**H7. Señal temporal débil.** Gravedad 1, sospecha. Por mitades de la serie, Los Venados vrp_mw: 1.ª mitad -0,012 (29 % de controles bajo él), 2.ª mitad -0,062 (9 %). No lo discute el informe; no cambia el veredicto con el nulo calibrado, pero es un sitio más frío que su entorno de forma persistente (consistente con la explicación de diferencia de superficie, SOSPECHA).

## VERIFICADO LIMPIO
- Medias y fracciones de controles (vrp_mw/vrp_corr_mw), recomputadas de pasadas.csv: crater 1,550/0,277 (100 %), Azufral 0,052/0,019 (52 %/89 %), Sopas -0,068/0,011 (5 %/98 %), Venados -0,037/0,005 (17 %/74 %), Trahuilco 0,017/0,002 (83 %/76 %). Vara: `cifras_salida.txt`, coincide a la cifra impresa.
- Diferencias Venados menos Azufral -0,089 y menos Sopas +0,032 (vrp_mw); -0,013 y -0,005 (corr), en 270 y 272 pasadas comunes; IC95 de noches propio [-0,128,-0,053] y [+0,013,+0,051] (informe: [-0,124,-0,053], [+0,015,+0,051]; difieren por semilla). Posición entre pares: 27 % y 68 % (vrp_mw), 25 % y 30 % (corr). Vara: `comparar_calibrado_salida.txt`.
- Inyección: +0,5000 en vrp_mw y vrp_corr_mw (272 pasadas, min = max). Vara: preregistro regla 5 (±0,02).
- Geometría (rec_corr, 276 recortes): Venados tiene ≥1 píxel en las 276 pasadas (media 5,38, máx 13) y anillo 0,75 a 3,0 km con ≥71 píxeles; Trahuilco queda cubierto (anillo ≥58) pero con 0 píxeles en el disco en 31 pasadas. El anillo excluye calor conocido y agua (`medir.py:219-222`), también Las Sopas a 3,87 km.
- Preregistro: commit c0d67f8bf, 2026-12-20T07:46:58-03:00; sha256 del archivo actual e0cd7a0f... = el del commit, con y sin `\r`; mtimes de medir_corr 07:51 a 07:55, rec_nodd 07:47:32, es decir posteriores. `comparar.py`, `apilado.py`, `linea_base.py` idénticos al commit; `comun.py` y `medir.py` difieren solo en fin de línea. (Limitación: el commit es local, fecha autodeclarada.)
- Sin corrección de geolocalización (medir_sin): Venados -0,033 (18 %), corr 0,006 (76 %); Sopas -0,073 (3 %)/0,010 (97 %); veredictos iguales.
- Contraste de temperatura apilado: Venados -0,40 K (I4) y -0,46 K (I5); Sopas -0,87 y -1,06; cráter +1,09 y +0,97, igual que el informe.
- 92 noches con dato en las cinco áreas; cubierto P5 = 16,59 km, mín. 4,3; Venados pierde 4 pasadas por cobertura.
- Venados 0 noches sobre el piso P95 en ambas medidas (`medir_salida.txt`).
- Lenguaje del informe: no confunde «no se detecta» con «no hay calor» ni potencia con temperatura de fumarola (`INFORME.md:20-22, 117-120`).

## SIN DATO
- Identidad NODD vs L1B para Venados y Trahuilco (S223 no los midió; solo se infiere de cráter, Azufral y Sopas).
- Elevación y cubierta de los sitios frente a los controles (SOSPECHA de sesgo por altura, no verificable sin DEM).
- Valores de «43 noches con alerta / 17 y 18» del control del cráter (solo leí `medir_salida.txt`, no los recalculé).
- Si el commit c0d67f8bf existía antes en otro reloj fuera de la máquina (no hay sello externo).
