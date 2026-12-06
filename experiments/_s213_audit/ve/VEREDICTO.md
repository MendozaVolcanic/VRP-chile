# VEREDICTO del verificador del frente E (S213)

## Encabezado

- Fecha y hora del servidor: 2026-12-06, 12:45 UTC (`date -u`; la hora de caminos.md quedó en 2026-12-06T11:42:35Z).
- Base medida: código en main e956bd92364a2f460b7097304c1cad1003b9fc8d (ficha v1.160); documentos del loop en fcca5106e906655bef75194ce1f3429c4a8586dd. Todo `git show` de este informe nombra el commit; lo que digo del checkout de hoy lo rotulo.
- Modelo y esfuerzo: Claude Sonnet 5.5 (`claude-sonnet-5-5`); esfuerzo de razonamiento 5 según el arnés de la sesión (no pude confirmar su escala).
- CARPETA: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\experiments\_s213_audit\ve\ (temporal: D:\vrp-trabajo\temporales\s213-audit\ve\).
- caminos.md escrito ANTES de abrir ningún archivo citado, sha256 `0c487b20f8ea8a3412e42c87cca4f9699bcf79a25448fa4ba59daedd4ee85027` (texto anterior a la línea de sello), servidor 2026-12-06T11:42:35Z. No lo volví a editar salvo agregar esa línea de sello al final.
- No abrí: `experiments\_s213_audit\e\`, `docs/PLAN_AUDITORIA_S213.md`, otras carpetas `experiments\_s213_*`. Sí abrí, por ser la fuente original del hallazgo R8FU-111 (no del auditor S213), `D:\codex-vrp\_salida\ronda8\fu_r8\` y `cierre\INFORME.md` para saber cuáles eran las "dos mutaciones".
- Qué NO miré (para que mi silencio no se lea como "todo bien"): los demás hallazgos del frente E que no están en mi lista de 8; el cuerpo completo de las 19 divergencias abiertas (sólo encabezados y marcas); los logs de Actions salvo 2 corridas (ver 707); el efecto físico de la saturación sobre un gránulo L1B real (no hay gránulo, regla de no llamar a NASA); la suite completa de pruebas (la instantánea `main` no trae `data/`, 44 archivos de prueba no colectan).
- Presupuesto: 3 llamadas a la API de GitHub (1 listado de corridas y 2 `gh run view --log`), no llamé a NASA, no escribí fuera de CARPETA y mi temporal, no hice commit.

## En una pantalla

1. Los 8 hallazgos tienen base real: ninguno refutado entero. Confirmados 3 (701, 704, 706), confirmados en parte 5 (702, 703, 705, 707, 708). Una sub-afirmación refutada (708: AUDIT_S179 sí registra «Deja el plazo», en la línea 53 y en LOOP_OBJETIVOS.md:1522).
2. El más serio sigue siendo 702 pero **rebajado a 2**: el código descarta el píxel doblemente saturado de MODIS también en la vía (lector compartido) y la ficha dice lo contrario, pero el tablero ya marca «cráter no medido» y en 1.146 records MODIS de la vía (2026-10-31 a 2026-12-05) hay 0 con MIR perdida en el cráter. Es defecto de documentación, no efecto medido.
3. 703: el mutante «NRT sobre NRT» de `store.py` **sigue vivo** en 20 archivos de prueba (lo corrí yo); el otro (clave sin sensor) murió con #1177. R8FU-111 no se puede cerrar con #1177.
4. 701: las cifras 14, 13 y 10 archivos reproducen con `git merge-tree`; el choque es sólo en docs, pruebas y `nrt.yml`; la bandera queda apagada. La regla está sellada, suspendida (S192) y el mismo choque ya lo había anotado AUDIT_S179 (6 y 11 archivos). Gravedad 1.
5. Decisión de Nicolás sólo en 2 de 8: 702 (si se conserva el píxel 65533 como hace el paper, toca `pipeline/`, A45) y 707 (R8FU-105 se aceptó como límite por decisión suya).

## Veredictos por afirmación

Cada uno: veredicto, mi gravedad (la del auditor entre paréntesis), evidencia, arreglo que propondría y si decide Nicolás.

### 702: Saturación, ficha vs. vía MODIS (auditor 3) -> CONFIRMADO EN PARTE, gravedad 2

Instrumento: lectura de código en e956bd923, más `m702_hueco_modis.py` (salida `m702_salida.txt`).
- Q1 (¿vería la medición si todo estuviera roto?): sí sólo si el campo `diag_codigo_mirova.px_mir_hueco_crater` existe; por eso declaro el denominador: 1.146 de 16.482 records MODIS de `data/mirova_equivalent/` (45 volcanes) traen el campo, ventana de esos 1.146: 2026-10-31 12:35 a 2026-12-05 20:45 UTC. Q2 (¿instrumento muerto se vería distinto?): el primer intento dio `con_campo=0` porque el campo vive anidado en `diag_codigo_mirova`; eso se vio como 0 distinto de «0 hallazgos» y lo corregí. Control positivo: no existe (no hay un solo record con `px_mir_invalido_crater>0`), así que el 0 de abajo es «no ocurrió en la ventana», no «la medición detecta saturación».
- Parte CONFIRMADA (leída): `pipeline/process_modis.py:257` define `INVALID_SI_THRESHOLD = 32767` y l. 263 `rad[dn > INVALID_SI_THRESHOLD] = np.nan` (dentro de `read_modis_l1b`, l. 226). La vía lo usa: `pipeline/process_modis.py:647` llama `_MV.leer_radiancia_modis`, y `pipeline/mirova_v750_codigo.py:1264-1270` llama `read_modis_l1b` y `merge_mir_bands(b21, b22, True)`; con B22 primaria, donde B22 satura (NaN) cae a B21 y donde las dos son NaN queda NaN (`process_modis.py:330-345`). La vía interpola sólo píxeles con radiancia finita (`mirova_v750_codigo.py:1164-1173`) y el propio docstring de `dato_faltante_crater` (l. 1060-1067, 1084-1086) dice que la doble saturación «se pierde antes de interpolar» y la interpolación la rellena con vecinos más fríos. La ficha, `docs/FICHA_SDA_VRP_CHILE.md:36`, límite (ii), dice: «Hoy K es sólo la guardia, así que no cambia lo publicado». Para MODIS eso es falso: el lector es el mismo. D24 (`docs/MIROVA_DIVERGENCES.md:2982`) tiene marca S157 sobre el orden de bandas, pero ninguna marca de que la vía comparte el descarte; la marca global S186 del catálogo (líneas 17-26) dice que toda divergencia que describa K describe la guardia, y para D24 eso es incorrecto (ver VE-01).
- Parte NO sostenida: (a) en VIIRS la vía no descarta el píxel saturado: `mirova_v750_codigo.py:131` «la vía no enmascara el píxel saturado» y l. 1000-1009 sólo diagnostican el bit; la ficha (ii) acierta para VIIRS. (b) «Pierde el píxel» no es «pierde alertas»: B21 satura sobre unos 500 K, o sea un foco de lava de escala 1 km; la vía lo marca: `px_mir_hueco_crater > 0` activa «cráter no medido: MIR sin dato en N píxeles» (`frontend/crater_no_medido.js:48`, cargado en index.html, diario.html y mosaico.html de la base). (c) Medido: de 1.146 records MODIS con el campo, 0 traen `px_mir_invalido_crater>0` ni `px_mir_hueco_crater>0`. (d) Qué hace MIROVA con dos bandas saturadas no está en el paper (`docs/audit_s150/VERIFICADOR_AUDITORIA.md:200`: «El paper no dice qué hace MIROVA si las dos bandas saturan»), así que «divergencia de fidelidad» es SIN DATO: el paper sí conserva el 65533 marcado (cita de D24, en TEXTO del catálogo, no del PDF).
- Arreglo propuesto (sin implementar): (1) corregir la ficha (ii) y la marca de D24 para decir que MODIS de la vía descarta el píxel doblemente saturado y que el tablero lo marca como cráter no medido; (2) medir con un gránulo L1B con saturación real sobre un volcán (F1V-115) antes de afirmar «no pierde alertas». (3) Sólo si se quiere conservar el píxel 65533 como cota inferior, como el paper, es cambio de `pipeline/`. Decisión de Nicolás: (1) y (2) no; (3) sí (A45 y es fidelidad vs. MIROVA).

### 701: Regla de reversión «limpia» (auditor 2) -> CONFIRMADO, gravedad 1

Instrumento: `m701_*` con `git merge-tree --write-tree --merge-base=<merge del PR> e956bd923 <merge>^1`, que equivale a `git revert -m 1` sin tocar árbol ni índice (objetos nuevos a D:\vrp-trabajo\temporales\s213-audit\ve\objs, que quedó vacío porque no hubo objetos nuevos que escribir fuera del alterno).
- Q1: si el revert fuera limpio, `merge-tree` saldría con 0 y sin `CONFLICT`; salió 1 con conflictos. Q2: instrumento muerto daría 0 conflictos siempre; el control positivo es que el árbol resultante sí cambió (la clave `enable_*_codigo_mirova` desaparece del YAML).
- Resultado en e956bd923: MODIS #934 (merge 499935c37): 14 archivos con conflicto; VIIRS 375 #974 (e23054dcb): 13; VIIRS 750 #983 (9a6cf976d): 10. Idénticas a las del auditor. Listas en `m701_MODIS_934_archivos.txt`, `m701_V375_974_archivos.txt`, `m701_V750_983_archivos.txt`. Son conflictos de contenido en CLAUDE.md, ficha, catálogo, MISSION.md, `.github/workflows/nrt.yml` (sólo MODIS) y 8 a 10 archivos de `tests/` más 3 modify/delete; `pipeline/` y el perfil se fusionan solos.
- Cita: `experiments/_s171_modd_adopcion/REGLA_REVERSION_MODD_BORRADOR.md:244` (TEXTO, e956bd923): «hoy es limpio (simulado el 2026-11-02 sobre `47cdc446f` por dos caminos, 0 conflictos». Es una medición fechada de un texto SELLADO, y la misma viñeta sigue con la «Ronda 4 (VB3-02)» que dice que el revert «puede chocar en cualquier hunk de B» y se resuelve a mano. Además la reversión está suspendida (`CLAUDE.md:38-39`, ficha, MISSION.md) y AUDIT_S179 (decisión 5, línea 37) ya había anotado «ya choca en 6 archivos... y en 11 con VIIRS adentro, y la regla de MODIS todavía dice "hoy es limpio"».
- Por eso gravedad 1: nadie revierte hoy sin Nicolás; el riesgo real es que, al levantar la suspensión, se confíe en una frase de hace 5 semanas.
- Arreglo: marca A113 en la línea 244 con las cifras 14/13/10 y la fecha, apuntando a la ronda 4; la comprobación A89 (bandera en `False`) ya cubre el resultado. Decisión de Nicolás: no (marca documental); sí al levantar la suspensión.

### 703: R8FU-111 «se cierra con las pruebas de #1177» (auditor 2) -> CONFIRMADO EN PARTE, gravedad 2

Instrumento: `m703_mutantes.py` (inyecta `pipeline.store` mutado en `sys.modules` y corre pytest sobre la instantánea `main` de solo lectura; cada archivo corrido solo, `-p no:cacheprovider`, `--basetemp` en mi temporal, sin copiar el árbol). Salidas: `m703_salida.txt`, `m703_extra_salida.txt`.
- Q1/Q2: BASE da exit 0 (13 archivos de store: 103 pruebas); el control positivo `M_CTRL` (apagar `_baja_de_via`) falla 5 pruebas. O sea el instrumento ve mutantes.
- Las «dos mutaciones» son las de Codex: M1 clave sin sensor (`store.py:690`) y M4 `product_version == "standard"` en `store.py:724` (reemplazo NRT por NRT). (`D:\codex-vrp\_salida\ronda8\fu_r8\confrontacion.csv`, fila R8FU-111.)
- Resultado en e956bd923: **M1 muere** (falla `test_identidad_conserva_otro_sensor` y otras, `tests/test_store_reemplazo_r8fu101_s209.py:88-92`, agregada por #1177). **M4 sigue vivo**: exit 0 en los 13 archivos de store y exit 0 en 7 archivos más que usan `append_record` y mencionan nrt (20 archivos en total; 2 más, `test_mirova_v375_codigo_s165` y `test_saturacion_chillan_s151`, no colectan ni en BASE por falta de `data/` en la instantánea: SIN DATO). M5 (Standard sobre Standard) muere.
- Cita: `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA8_2026-12-02.md:84` (TEXTO): R8FU-111 «ABIERTA, se cierra con las pruebas del arreglo»; l. 106: «111 se cierra con las pruebas de la decisión 1» (la decisión 1 es #1177, línea 102). Falso a medias: #1177 mató una de las dos.
- Por qué importa como geólogo: M4 convertiría cada reproceso NRT en reescritura de lo que MIROVA ya vio; hoy el invariante «un record sólo cambia cuando llega el definitivo» (`tests/test_nrt_omitir_repetidos_s211.py:7-8`) no lo guarda ninguna prueba de `store`. No es un defecto instalado (el código actual está bien); es un hueco de pruebas, de ahí 2.
- Arreglo: una prueba `NRT sobre NRT con otro valor no reemplaza sin overwrite` y su gemela `Standard sobre Standard`; cerrar R8FU-111 sólo cuando M4 muera. Decisión de Nicolás: no (sólo pruebas; no toca `store.py`).

### 704: MEMORY.md con estado viejo (auditor 2) -> CONFIRMADO, gravedad 2

Instrumento: lectura de la memoria de hoy y conteo de encabezados (`m705_abiertas.py`). Las líneas se corrieron una hacia abajo desde que el auditor midió (el archivo se editó hoy 09:03 hora local); hoy son 58, 78 y 84.
- `MEMORY.md:84` (TEXTO): «`MIROVA_DIVERGENCES.md` (guion largo omitido) catálogo vivo (abiertas D2, D3, cara-posición D11, D12 congelada)». El catálogo en e956bd923 tiene 39 encabezados D y 19 con la palabra ABIERTA (`m705_abiertas_salida.txt`). Matiz: 19 también sobreestima, porque 14 de esos 19 llevan una marca de superación (adoptada, resuelta, o vara que cambió); pero el «4» no se sostiene con ninguna lectura (p. ej. D13, D23, D28, D31 y D36 no tienen marca y están abiertas).
- `MEMORY.md:78` (TEXTO): «[Plan para que GPT Codex audite el código (S175; plan y prueba ciega armados en S176)]... pedido de Nicolás; aún no hay plan». La misma línea se contradice (título: plan armado; descripción: no hay plan) y el archivo enlazado, `project_plan_gpt_codex_auditoria.md` (modificado 2026-11-10), dice «todavía no hay plan», cuando hay 11 rondas de Codex con actas aprobadas.
- `MEMORY.md:58` (TEXTO): «cerrar al 50 % del contexto». El archivo enlazado `feedback_s154_duracion_sesion.md` (modificado 2026-10-29) lo dice igual. La regla vigente es la del CLAUDE.md global (base + 250 mil, piso 550 mil en VRP Chile, sin autocompactar; 2026-11-19, 2026-11-24 y 2026-12-02). La línea dice «(S154, cambiada S167)» y no cuenta lo posterior.
- `CLAUDE.md:295` (TEXTO, e956bd923): el CLAUDE.md del proyecto tiene 297 líneas y la cita cae en el puntero «Estado»: «el estado de cada D en su encabezado (D9 no está cerrada; D11 y D12 los decide Nicolás)». Eso es verdad por diseño A113 sólo si el encabezado trae la marca; remite al problema de 705.
- Arreglo: reescribir esas 3 líneas con fecha («al 2026-12-06: 19 encabezados con ABIERTA, 14 con marca de superación») o quitar el número y apuntar al comando; actualizar los dos archivos enlazados. Decisión de Nicolás: no. Lo hace la sesión que cierre (es memoria fuera del repo, nadie la puede revisar con git).

### 705: Encabezados que contradicen el cuerpo (auditor 1) -> CONFIRMADO EN PARTE, gravedad 1

Instrumento: `m705_abiertas.py`. Q1: control positivo es D13 (ABIERTA documental, sin marca) que sale en la lista.
- La contradicción es la convención A113 («texto viejo conservado, marca nueva al inicio»), y en cada caso citado la marca está a una distancia que verifiqué: D11 (l. 1677) lleva la marca dentro del propio encabezado; D21 (l. 2885) y D30 (l. 3196) también («ADOPTADA en producción», «RESUELTA en producción»); D32 (l. 3430) tiene dos marcas en l. 3432-3436 («RESUELTA en producción en los tres sensores»); D34 (l. 3563) en l. 3564-3569; D33 (l. 3523) en l. 3525-3527. Además el catálogo tiene una marca global S186 (l. 17-26). La nota S105 (l. 1898) usa tachado y «OFF desde S118» en el cuerpo, no en el título.
- Lo que sí es cierto: quien lea sólo el encabezado (como instruye `CLAUDE.md:295`) lee ABIERTA en D21, D30 y D32, que están adoptadas o resueltas.
- D33 «sin verificar para la vía»: se puede cerrar por lectura. La vía no invierte Planck para el VRP: suma radiancias (`pipeline/mirova_v750_codigo.py:19` y la cabecera, «(L - L_fondo) x 1,89e7...») con una sola λ por banda corregida, `LAMBDA_MODIS_B22 = 3.959` (l. 102), que es justo el valor que D33 dice que corrige B21 y B22 (centradas ambas en 3,959 µm). Conclusión mía: D33 no aplica a la vía; el SIN VERIFICAR del catálogo se puede cambiar por NO APLICA, con esa cita. (Lectura de código, no corrida: CONFIRMADO por lectura.)
- Arreglo: agregar a cada título el estado vigente entre paréntesis, o que `CLAUDE.md:295` diga «estado vigente = marca A113 más reciente». Decisión de Nicolás: no.

### 706: A119, «son 5 hoy» (auditor 1) -> CONFIRMADO, gravedad 1

- `CLAUDE.md:214` (TEXTO, e956bd923): «S151: ... «0 alertas MODIS dependen del OCR» es falso, son 5 hoy». «Hoy» es S151, sin fecha ni ventana ni definición de «depende».
- Medición mía (`m706_ocr_modis.py`, salida `m706_salida.txt`) con la referencia de la base (latest_consolidado.csv sha a7e85fe45570a43e..., registro_vrp_ocr.csv sha eed993688159e88a..., coinciden con las del preámbulo), alerta = `Tipo_Registro` que empieza por ALERTA, sin `ALERTA_SIN_GEOMETRIA_OCR`, VRP>0, pareo ±120 s por volcán: alertas MODIS del OCR 69, del consolidado 201; **las que existen sólo en el OCR: 2** (Láscar 2026-05-05 19:30, 15 MW, de día; Nevados de Chillán 2026-10-30 07:15, 1 MW). Control: CONS contra sí mismo da 0. Con `ALERTA_SIN_GEOMETRIA_OCR` incluida da lo mismo (`m706b_salida.txt`). No reproduce el 5; la propia `docs/CLAUDE_HISTORIA.md:1699-1701` dice que «el número sube cada vez que el consolidado remoto pierde filas, así que no es una propiedad de MIROVA». Sigue siendo cierto el punto de fondo (no es 0).
- Arreglo: reemplazar «son 5 hoy» por «5 en S151, 2 con la copia de e956bd923; varía con el consolidado». Decisión de Nicolás: no.

### 707: Revisiones condicionadas con disparador ya ocurrido (auditor 1) -> CONFIRMADO EN PARTE, gravedad 1

- R8FU-105: confirmado. Acta r8, línea 105 (TEXTO): «aceptar como límite: la historia de git conserva cada versión | revisar si se decide la opción conservadora de la decisión 3». La opción conservadora se decidió el 2026-12-03 («Conservadora», comentario en `pipeline/store.py:739-741`, #1185 mergeado el 2026-12-03). No hay registro de la revisión: `git grep R8FU-105` en la base y en el loop sólo da la acta r8 (l. 44, 81, 105) y BLOQUE_ARRANQUE_S209:106. Y la revisión no es trivial: con la opción conservadora el JSON guarda `standard_alternativo` sólo cuando el Standard da vuelta la alerta (`store.py:744-768`); una corrección de valor que no la da vuelta sigue reemplazando y la versión sustituida sigue sin quedar guardada, así que el límite de R8FU-105 sigue vigente en ese caso.
- R6 decisión 2: SIN DATO. Acta r6, línea 58: revisar «si un log muestra `LANCE_RESPALDO_SIN_RESPUESTA` por presupuesto agotado en una caída real». Hubo caída real de CMR (26 a 29 de noviembre según la memoria S202/S207), pero el disparador es una línea de log. Miré 2 de las 73 corridas de `nrt.yml` entre 2026-11-28 y 2026-12-02 (las dos únicas con falla, run 46241338271 y 46246082254, ambas por exit 100): 0 apariciones. No miré las 71 verdes. El auditor citó `store.py:744-768` para esta parte, que es del otro caso.
- Arreglo: nota en acta r8 («revisada el 2026-12-06: ...»); para R6, un barrido de los logs del 26-nov al 1-dic con `gh run view --log` (supera mi presupuesto de 8 llamadas). Decisión de Nicolás: R8FU-105 sí (el límite lo aceptó él en el acta aprobada); R6 no.

### 708: Acta r9 y AUDIT_S179 (auditor 1) -> CONFIRMADO EN PARTE, gravedad 1

- Acta r9 CONFIRMADO: `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md:61` (TEXTO): «R9FW-103 | ... | ABIERTA, arreglo propuesto». Arreglado en #1180 (v1.147, 2026-12-03, `tasks/BLOQUE_ARRANQUE_S211.md:15`), y el arreglo está en la base: `scripts/cobertura_publicada.py:158-168` (comentario S210 R9FW-103 con su prueba). El acta no se tocó desde S209 (`git log`: 75c39ebef). Las dos filas vecinas están igual de viejas (ver VE-02). Precedente: el acta r8 sí se actualizó en el lugar con «#1177 hecho».
- AUDIT_S179 REFUTADO: en el commit del loop, `docs/AUDIT_S179.md:37` es la fila de la tabla (sin decisión) pero el mismo documento, l. 53, dice «Decidido por Nicolás: «Deja el plazo» (2026-11-11 06:09 UTC)», y está en `tasks/LOOP_OBJETIVOS.md:1522` y `tasks/BLOQUE_ARRANQUE_S180.md:20`. (El archivo no existe en e956bd923; sólo en el loop.) Lo registrado es completo; lo único que falta es que la fila 2 de la tabla remita a la línea 53.
- Arreglo: nota «Corregida #1180 (2026-12-03)» en la fila de la acta r9, como se hizo en la r8. Decisión de Nicolás: no.

## Hallazgos propios

### VE-01
- TÍTULO: La marca global S186 del catálogo («toda divergencia que describa K describe la guardia») es falsa para las divergencias cuyo código la vía comparte (D20, D24)
- ARCHIVO:LÍNEA: docs/MIROVA_DIVERGENCES.md:17-26 (e956bd923, marca S186) frente a pipeline/mirova_v750_codigo.py:100-102 y 1264-1270
- QUÉ PASA: la vía lee el L1B de MODIS con el mismo lector que K (`read_modis_l1b`, que manda a NaN todo DN > 32767) y hereda el NTI con la banda 31 (D20); `mirova_v750_codigo.py:101-102` lo dice de D20 («divergencia D20 que la vía hereda»). La marca global dice lo contrario para todo lo que describa K, así que D24 se lee como cosa de la guardia.
- CÓMO SE VE EN EL DASHBOARD: invisible (documental); el operador ve «cráter no medido» si ocurre la doble saturación.
- CÓMO REPRODUCIRLO: `git show e956bd92364a2f460b7097304c1cad1003b9fc8d:pipeline/mirova_v750_codigo.py | sed -n '1264,1270p'` y `git show ...:docs/MIROVA_DIVERGENCES.md | sed -n '17,26p'`; volcán cualquiera, MODIS.
- CONFIANZA: CONFIRMADO para D24 y D20; SOSPECHA para otras (D28 bow tie, D29, D35) hasta revisar cuál código comparte la vía.
- GRAVEDAD: 2 (afecta la ficha SDA pública, no una alerta).

### VE-02
- TÍTULO: En el acta r9 también están viejas R9FW-102 y R9FW-113, no sólo R9FW-103
- ARCHIVO:LÍNEA: docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA9_2026-12-02.md:59-60 (e956bd923)
- QUÉ PASA: ambas dicen ABIERTA («arreglo de una línea que espera a Nicolás», «documental») y `tasks/BLOQUE_ARRANQUE_S211.md:84` las da por mergeadas junto con R9FW-103 y R10FX-110 (#1179, nota en acta r7); #1179 está en la primera línea de la historia de e956bd923 (merge 946b6307f).
- CÓMO SE VE EN EL DASHBOARD: invisible.
- CÓMO REPRODUCIRLO: `git log e956bd92364a2f460b7097304c1cad1003b9fc8d --first-parent --oneline | grep "#1179"`.
- CONFIANZA: CONFIRMADO para R9FW-102 (merge verificado en el historial); SOSPECHA para R9FW-113 (sólo lo afirma el bloque S211, no abrí la nota de la acta r7).
- GRAVEDAD: 1.

## SEGUIMIENTOS (fuera de mi eje)

- La instantánea `D:\vrp-trabajo\temporales\s213-audit\main\` no trae `data/`: 44 archivos de prueba no colectan (FileNotFoundError). Cualquier medición que dependa de correr la suite desde ella da SIN DATO; no es un defecto del repo.
- `docs/MIROVA_DIVERGENCES.md` tiene 19 encabezados D con ABIERTA y el CLAUDE.md pide leer «el estado en el encabezado»: conviene un campo de estado vigente por divergencia (confianza media).

## VERIFICADO LIMPIO

- Mi instrumento de mutación distingue: BASE exit 0 en 13 archivos, `M_CTRL` y `M1` y `M5` fallan, M4 pasa (`m703_salida.txt`). Vara: pruebas del repo en e956bd923, no una reconstrucción.
- La reproducción de 14/13/10 de 701 la hice por un camino distinto al del auditor (merge-tree sobre el merge commit con base propia), y coincidió.
- La ficha (ii) es correcta para VIIRS (la vía no enmascara el saturado, `mirova_v750_codigo.py:131`).
- Las cuatro marcas que cité en 705 (D11, D21, D30, D32, D33, D34) existen en la distancia indicada: `git show e956bd923:docs/MIROVA_DIVERGENCES.md` y las líneas citadas.

## SIN DATO

- Qué hace MIROVA con un píxel MODIS doblemente saturado (702): el paper no lo dice.
- Efecto real de la doble saturación sobre una alerta: no hay gránulo con saturación; 0 casos en 1.146 records no prueba que el instrumento los vería (no hay control positivo).
- Disparador de R6 decisión 2 (707): faltan 71 logs.
- Si M4 muere en alguno de los 35 archivos de prueba restantes que importan `store` (no los corrí por memoria; los 7 más relevantes sí, y los grep de `nrt` sólo dieron esos).

## FUERA DE ALCANCE

Arreglos de cualquier tipo, modificación de actas selladas, cambio de `pipeline/` (A45), llamadas a NASA, y el informe del auditor del frente E (no lo abrí a propósito).

## Instrumentos de esta carpeta

`m701_salida.txt`, `m701_*_archivos.txt` (ver los comandos en el encabezado del archivo); `m702_hueco_modis.py` y `m702_salida.txt`; `m703_mutantes.py`, `m703_salida.txt`, `m703_extra_salida.txt` (`m703_M4_todos_salida.txt` es un intento fallido que dejé: 44 errores de colección por falta de `data/`); `m705_abiertas.py` y `m705_abiertas_salida.txt`; `m706_ocr_modis.py`, `m706b_con_sin_geometria.py` y sus salidas; `m707_logs_salida.txt` (los logs crudos quedaron en D:\vrp-trabajo\temporales\s213-audit\ve\run_46241338271.log y run_46246082254.log).
