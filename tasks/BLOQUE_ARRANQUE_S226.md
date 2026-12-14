# Bloque de arranque S226 (escrito por S225, 2026-12-14 ~19:05 UTC)

S225 coordinó el loop como única dueña desde las 11:37 UTC del 14-dic hasta este cierre (umbral de contexto, 650 mil
tokens). Trabajó para la charla AT8.7 (martes 15-12, 10:00 de Chile) con la sesión del congreso, mergeó #1356 (v1.312)
y cerró ocho frentes del laboratorio, todos con verificador limpio. La sesión fue manejada por control remoto: desde
ahí no se pueden abrir sesiones nuevas, así que muchas pruebas corrieron como subagentes.

**ESTADO FIJADO CON TRABAJO EN CURSO** (verificar antes de creerlo):

1. **audit-weekly.yml** del lunes 14-dic corre por cron entre las 19 y las 22 UTC y abre el issue «Auto-audit semanal».
   No se revisó: hacerlo como #1232 (A8, A54).
2. **limite-deteccion** (`local_7cbe901a-4455-4fd7-9847-39ec89ccea11`, hija de S224) rehace sola su parte C (conteo
   global de pruebas) a las 00:40 UTC del 15-12, con una espera liviana en PowerShell. Leer
   `D:\vrp-trabajo\temporales\s224\limite_deteccion\INFORME.md` después.
3. **Sesión del congreso**: S219 (`local_90de2085-8815-4f04-9ce3-14c38de9e02a`) estaba por cerrar por contexto; la que
   siga lee las respuestas de S225 desde `C:\vrp-trabajo\temporales\s225\` (rutas en §a). Si pide algo, viene por
   SendMessage.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.312** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeado S225 | #1356 v1.312 (14:15:55Z): barra «Últimas detecciones (noche, 48 h)» en vez de «Estado actual», tarjetas simples (sin línea de día, máximo de día, nubes ni próxima pasada), gráfico de 30 días con fechas y tope en MW, «Vista diaria» pasa a «Revisión por fecha», encabezados sin «11 con MIROVA y 42 preliminares». Aprobado por Nicolás el 2026-12-14 | `C:\vrp-trabajo\temporales\s225\merge\uno_1356b.log` |
| Despliegue de #1356 | Pages 49306687322 success; 13 de 13 archivos clave con 200 y tamaño > 0 | nota viva 14:25 UTC |
| PR abiertos | sólo #913 (borrador) | `gh pr list` |
| Worktrees | sólo la raíz (s225-tablero-simple quitado, 48 MB) | `git worktree list` |
| Disco | C: 29 GB, D: 5,1 GB (19:00 UTC) | `df -h` |
| Memoria | el archivo de paginación llegó a 34 GB y C: a 0,6 GB a las ~12:30 UTC (ver §c); resuelto | nota viva |
| Sin seguimiento en la raíz | los 12 de siempre | `git status --porcelain` |

Entregas para la charla (todas fuera del repo, en `C:\vrp-trabajo\temporales\s225\` salvo que se diga):

| Tema | Resultado | Dónde | Verificador |
|---|---|---|---|
| Revisión de la r19 | 6 correcciones aplicadas en la r20 (palabra retirada, sectores en la Q&A, 517/493 contra L8, 0,3 MW de L14, 30,1 contra 31,1 TJ, Chillán de día) | mensajes a la sesión del congreso | sí (contra fuentes) |
| Alertas de MIROVA que no son calor | destellos de la Anomalía del Atlántico Sur: 36 de 657 alertas nocturnas VIIRS 375 (5,5 %, techo 7,6 %), 24 a 33 % de las lejanas; lagos: 5 de 2.315 nocturnas tocan agua, ningún lago tibio confirmado; bosque de Chillán 11 al 19-ene candidato a incendio; ventana 90 días, no 91 | `falsos_positivos\` (figura `cuatro_firmas_v3_lamina.png`) | Sonnet |
| Radios desde imagen térmica | Chillán 0,9 km sobre Nicanor 58 de 91 noches contra 2 de 91; también en VIIRS 750 (24/30) y MODIS (16/24 con 1,55 km); Cordón Caulle no validado | `D:\vrp-trabajo\temporales\s224\radios_termicos\`, `chillan_tres_sensores\` | Sonnet |
| ¿El laboratorio ve lo que la réplica no? | **NO** en ningún caso: Chillán 57 de 58 noches sobre el ruido ya tenían alerta de MIROVA; Lastarria (borde W de la cumbre) la vía alerta 17 de 24; Villarrica 0 de 78 noches sin MIROVA; Chillán desde marzo 0 de 114 antes del episodio; toda la escena de Chillán con umbral bajo 0 noches sostenidas antes del 13-may | `chequeos\`, `villarrica\`, `chillan_anticipa\`, `chillan_escena_umbral\` | Sonnet en todos |
| Aguas Calientes (único candidato) | **descartado**: el exceso sigue al sol (×6 verano/invierno, rho 0,74 con la elevación solar), se extiende ≥1,5 km al N, Landsat noche y nieve sin calor | `aguas_calientes\` (`verificador\VEREDICTO.md`) | Sonnet |
| Límite de detección | Las Sopas 9 de cada 10 noches despejadas: 0,16 MW lava 800 °C, 0,28 MW fumarola 300 °C, 2 MW suelo 95 °C (~2.600 m²); tope por nubes 57 % | `D:\vrp-trabajo\temporales\s224\limite_deteccion\A\tabla_A.md` | Sonnet |
| L7 «con k» | K daba 0,49 (MODIS) y 0,50 (VIIRS 750) de MIROVA; no era fiel al artículo; ninguna validada en terreno | `l7_l9\RESPUESTA.md` | no (fuentes citadas) |
| Grises de L9/L10 (pasadas nuestras sin fila en la tabla de MIROVA) | 1.155 de 3.005 en los 11 (mar a nov); 477 (41 %) sí están en la imagen Latest10NTI (OCR); 121 NOAA-21 de marzo sin canal; de 87 decidibles desde el 16-sep, 62 MIROVA no las mostró, 23 el raspador las leyó y descartó (hasta el 7-oct), 2 sin calor | `l7_l9\RESPUESTA_OCR.md`, `RESPUESTA_557.md` | no |
| Permanencia en latest.php | mediana 115 min (VIIRS 375), retraso de primera vista 3,9 h; las pasadas tapadas tienen mediana 24 min hasta la siguiente; TIF y KMZ también «última pasada» | `l7_l9\RESPUESTA_PERMANENCIA.md` | no |
| Capturas del tablero | 15:23 y 17:15 UTC (L12 con interfaz; cuadros amarillos = 7 píxeles MODIS de 1 km de 07:50 UTC, todos bajo 27 °C) | `capturas_tablero\`, `capturas_l12\RESPUESTA.md` | revisadas |
| Sensores y misiones | Suomi NPP cesó el 2-nov-2026 15:40 UTC (NOAA); Terra el 1-dic; Aqua en deriva; JPSS-4 sep-2027; TRISHNA y LSTM 2028 sin canal de 4 µm; SBG-TIR detenido | `sensores_misiones\RESPUESTA.md` | Sonnet (abrió cada enlace) |
| Validación con alta resolución | diseño y borrador de preregistro SIN sellar; ~8 pares piloto de Chillán, hacen falta ≥15 | `validacion_alta_resolucion\DISENO.md` | no aplica |

Ramas de corrida nuevas (conservar, no van a main): `s225-villarrica-nodd` (3411e371e), `s224-areas-tanda`,
`s224-radios-termicos`.

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Validación con alta resolución (6 decisiones en `DISENO.md`: fuente de escenas, VIIRS 750 primaria y cota 0,77 a 1,30, estimador combinado o sólo SWIR, reprocesar para ≥30 pares, pedir noches Landsat a USGS, fondo y emisividad) | sellar y empezar / esperar | **sellar tras su revisión**, con VIIRS 750 primaria y estimador combinado (SWIR más B10 con la Ec. 9) |
| 2 | Rumbo del laboratorio tras los negativos del 14-dic | herramienta para descartar (sectores al tablero) / seguir buscando calor que la réplica no ve | **descartar**: sacar los sectores (agua, bosque, destellos) al tablero operacional como ayuda al turno |
| 3 | Círculos medidos en imagen térmica | pasar a `config/areas_laboratorio.yaml` | **sólo Chillán 0,9 km** (validado); Cordón Caulle no |
| 4 | Rótulo «SIN ANOMALÍA» en las tarjetas (sigue tras #1356) | cambiar / dejar | **cambiar** por «sin detección nocturna en 48 h», mismo criterio que la barra |
| 5 | Copahue por área; correo a LAADS; heredadas de S224 §b | igual que S225 | después del congreso |

## c. Lo aprendido (memoria `feedback_s225_lecciones.md`)

- REGLA GENERAL: con unas 25 sesiones de Claude vivas, la RAM se llena y el archivo de paginación de Windows crece
  hasta llenar C: (34 GB). Antes de abrir sesiones nuevas, mirar la memoria virtual libre; archivar las terminadas;
  limitar los trabajadores de multiprocessing (un verificador con 20 trabajadores de 375 MB la agotó).
- REGLA GENERAL: una sesión hija manejada por control remoto no puede abrir sesiones nuevas; usar subagentes o pedir
  al dueño que la abra desde el escritorio.
- REGLA GENERAL: `date -u` antes de escribir horas en una bitácora (S225 anotó horas adelantadas ~2 h y lo corrigió).
- Proyecto: un resultado del laboratorio sólo aporta si la réplica no lo ve ya; medirlo siempre (noches sobre el
  ruido con alerta de la vía o de MIROVA). En cráteres es control positivo.
- Proyecto: un foco de un solo píxel lo ve mejor la alerta por píxel de MIROVA que cualquier suma por área.
- Proyecto: una señal «replicada en el tiempo» puede ser estacional (sol); separar por mes antes de llamarla calor.
- Proyecto: contar «lo que MIROVA no publica» exige tabla + OCR + logs; la tabla sola miente por tapado.
- Proyecto: un worktree de merge en C: con basetemp en D: rompe dos pruebas (relpath entre unidades; ya en S207).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** `documentacion/` (gitignorada) tiene 1 solo PDF; los demás (Coppola 2016a `sp426.5.pdf`, tesis de
  Massimetti, Coppola 2024, Campus 2024, `BIBLIOGRAPHY_SYNTHESIS.md`) no están. La carpeta se rehízo el 14-dic 03:39
  UTC. El texto sobrevive en `C:\Users\nmend\OneDrive\Escritorio\claude\Biblioteca\texto\` (383 documentos); los PDF no.
- **SOSPECHA:** la pérdida la causó el incidente de sparse de S223 (03:44 UTC); no comprobado.
- **CONFIRMADO:** el raspador Mirova-v1 leía y descartaba pasadas con VRP > 0 de la imagen Latest10NTI hasta el 7-oct
  (23 de 87 decidibles). Causa SIN DATO.
- **CONFIRMADO:** el README del archivador de TIF de Mirova-v1 dice que la tabla pierde «~80 %»; medido: trae 88 %
  (NOAA-20), 82 % (NOAA-21), 27,5 % (Suomi NPP).
- **CONFIRMADO:** `frontend/cese_plataformas.js` y `scripts/ceses_esperados.json` tienen el cese de Suomi NPP a las
  13:00 UTC; NOAA lo da a las 15:40 UTC del 2-nov.
- **CONFIRMADO:** el «91 días» del censo SAA (`experiments/_s223_saa/INFORME.md` l. 11, 53, 95 y fila v1.309) es la
  retención de NODD; la ventana de alertas es de 90 días.
- **CONFIRMADO:** la copia local de Mirova-v1 está atrasada (marzo).
- **SOSPECHA:** MIROVA publica pasadas de la misma noche juntas (por eso se tapan en latest.php): inferencia por el
  patrón, no observada.
- **SOSPECHA:** las 470 grises de marzo a mediados de septiembre: sin registro para decidir (logs vencidos).

## e. Ya cerrado, no rehacer

- Laboratorio buscando calor que la réplica no ve: negativo en cráteres (Chillán, Lastarria, Villarrica), en la
  anticipación de Chillán desde marzo (0 de 114) y en toda la escena con umbral bajo (0 noches sostenidas antes del
  13-may). Aguas Calientes descartado (rho 0,74 con el sol). Las Sopas y Termas no se sostienen. El Azufral
  indeterminado (5,04 contra 4,3 %, decide un control).
- La regla binomial noche a noche no decide nada: rige la prueba calibrada con controles.
- La emisividad a 8-11 µm no explica los campos (ASTER AST_05).
- «La suma por área gana cuando el calor se reparte (Chillán)»: falso.
- Leyenda de los grises «sin valor publicado de MIROVA»: falso para el 41 %; no usar.
- #1356 mergeado y desplegado.

## f. Prompt para S226

```
Eres S226, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la
palabra retirada (memoria feedback_s222_no_decir_pico.md), nunca citas ni paráfrasis de Nicolás en git o GitHub
(repo público; «aprobado por Nicolás el FECHA»). Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550
mil tokens). Antes de abrir sesiones, mira la memoria virtual libre (lección S225). date -u antes de anotar horas.

1. Verifica antes de creer: git fetch --prune; ficha de main (v1.312 al cierre de S225); gh pr list; git worktree
   list; df -h de C: y D: (parar bajo 3 GB); memoria virtual libre; hora del servidor. Lee
   tasks/BLOQUE_ARRANQUE_S226.md (rama loop/activo), D:\vrp-trabajo\temporales\s223\s223_nota_viva.md (nota viva) y
   el CLAUDE.md del proyecto.
2. Hoy: revisa el issue «Auto-audit semanal» del 14-dic como #1232 (A8, A54); ciérralo o coméntalo. Después de las
   00:40 UTC, lee la parte C de D:\vrp-trabajo\temporales\s224\limite_deteccion\INFORME.md. Si la sesión del congreso
   (la sucesora de S219) escribe, atiéndela con prioridad hasta la charla (martes 15-12 10:00 de Chile).
3. Prioridad 1 después de la charla: recuperar los PDF de documentacion/ (ver §d): bajarlos por DOI usando el
   índice de C:\Users\nmend\OneDrive\Escritorio\claude\Biblioteca y el BIBLIOGRAPHY_SYNTHESIS de otra fuente;
   nunca reconstruir citas sólo desde texto (A95). Averiguar la causa (incidente de sparse de S223).
4. PR chico de documentación: «91 días» a 90 en experiments/_s223_saa/INFORME.md (y nota en la ficha); cese de Suomi
   NPP a 15:40 UTC en frontend/cese_plataformas.js y scripts/ceses_esperados.json (es tablero: verificador limpio);
   cifras del lacolito sin sustento («707 km²», -40,582, -72,131) en docs/AUDIT_S103 y otros; REGISTRO_CREDENCIALES
   filas 7 y 7b (uso del token USGS por swir-diario).
5. Mirova-v1 (repo aparte; consultar el remoto, la copia local está atrasada): issue o PR por el descarte de pasadas
   del OCR antes del 7-oct y por el «~80 %» del README del archivador de TIF.
6. Decisiones de Nicolás en §b: plantéalas con recomendación cuando escriba.
7. Con fecha: desde el 19-dic p3_cajas_registradas.py y p5_aviso_publicado.py (D:\vrp-trabajo\temporales\s220\swir_pcc_b10\);
   desde el 25-dic tanda 2 de la prospectiva de umbrales (sin mirar antes; ventana desde el 27-nov intocable); el
   30-dic lectura del preregistro de MODIS de día (#1339).
8. Limpieza: archivar sesiones terminadas (villarrica-circulo, chillan-tres-sensores, chillan-anticipa,
   radios-termicos-2, tablero-simple; S224 y sus hijas cuando limite-deteccion termine); borrar pix_*.npz de
   D:\vrp-trabajo\temporales\s224\limite_deteccion\ (367 MB) tras la charla. No borrar ramas de corrida ni tags.
9. Reglas duras: A45; merges con C:\vrp-trabajo\temporales\s225\merge\uno_c.sh (worktree en C:, basetemp en C:) en
   serie como tarea de la sesión (nunca nohup ni &); git add por archivo; nunca experiments/_s176_codex/; worktrees
   SPARSE con MSYS_NO_PATHCONV=1 y git -C; números sólo de scripts; verificador limpio en otro modelo en todo PR de
   pipeline, evaluador, tablero o workflows; antes de explicar un valor físico, leer su D en MIROVA_DIVERGENCES; el
   token EARTHDATA_TOKEN_LAB sólo en ramas de corrida; tras un despliegue que importa, medir que los .js no lleguen en
   0 bytes; un resultado del laboratorio se mide contra lo que la réplica ya ve.
10. Si la sesión no alcanza: bloque S227 y entrada en tasks/LOOP_OBJETIVOS.md §6 en loop/activo, memoria y prompt.
```
