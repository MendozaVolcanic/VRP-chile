# Bloque de arranque S225 (escrito por S224, 2026-12-14 ~11:40 UTC)

S224 coordinó el loop como única dueña desde las 08:42 UTC del 14-dic hasta este cierre (umbral de contexto, 550 mil
tokens). Mergeó #1355 (v1.311), cerró las cinco líneas del laboratorio que S223 dejó para la charla AT8.7 (martes
15-12, 10:00 de Chile), atendió los pedidos de la sesión del congreso (L8, L9, L10, figuras «Lacolito 2011-2012» y
mapas) y abrió tres sesiones de laboratorio que siguen corriendo.

**ESTADO FIJADO CON TRABAJO EN CURSO** (verificar con `list_sessions`, las carpetas y `gh` antes de creerlo):

1. **areas-mas-meses** (`local_9227d182-8fe8-479b-a3f6-43e08d6fa759`). VRP por área en VIIRS 375 con más meses.
   - Entregó verificado: Chillán 13-sep a 12-dic y la réplica de Cordón Caulle en el verano 2025-26.
   - Corre ENMIENDA_2 (radios reducidos ×0,75 y ×0,5, exploratoria).
   - Después ENMIENDA_3: Chillán verano 2025-26 y mar-sep 2026; Cordón Caulle réplica hasta 12-mar y mar-sep 2026; tasa nula empírica; token del laboratorio en Actions.
   - Carpeta `D:\vrp-trabajo\temporales\s224\areas_mas_meses\` (y `C:\vrp-trabajo\temporales\s224\`).
2. **radios-termicos** (`local_3abe81b4-27c6-43fd-b9ec-269aab528ad3`). Radios de las áreas desde ASTER nocturno, Landsat B10 y Sentinel-2 SWIR.
   - Preregistro sellado 10:56:59 UTC; midiendo VIIRS.
   - Después: tres áreas fuera del cráter (colada 2011-2012 de Cordón Caulle sin el núcleo, coladas 2019-2023 de Chillán sin el foco, campo 1 de Lastarria con ASTER) y emisividad de Las Sopas.
   - Carpeta `D:\vrp-trabajo\temporales\s224\radios_termicos\`; rama de corrida `s224-radios-termicos` (no va a main; conservar).
3. **limite-deteccion** (`local_7cbe901a-4455-4fd7-9847-39ec89ccea11`). Límite de detección por inyección de focos sintéticos (A), persistencia (B) y conteo global de pruebas (C).
   - Preregistro sellado 11:20 UTC; A con primer resultado, sin verificador.
   - Carpeta `D:\vrp-trabajo\temporales\s224\limite_deteccion\`.
4. **Sesión del congreso AT8.7 r18** (`local_88930349-f5fd-4750-9bb3-6a7fa417636e`, carpeta del proyecto del congreso). Recibió L8, L9, L10, mapas y figuras `_lacolito`; pide más a la coordinadora.
5. **audit-weekly.yml** del lunes 14-dic: corre por cron entre las 19 y las 22 UTC y abre el issue «Auto-audit semanal». Revisarlo como #1232 (A8, A54).

Las tres sesiones tienen plazo 02:00 UTC del 15-12 y reportan a la coordinadora con SendMessage. Su `parentSessionId` es S224: S225 las sigue por id (no aparecen en su `list_sessions` linked).

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.311** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeado S224 | #1355 v1.311: D3 con la Ec. 9 de Aveni et al. 2025 (la VRP TIR no se publica: 0 de 77.802 registros traen `vrp_tir_mw`; la Ec. 5 está apagada por `enable_vrp_tir_output: false`); D38 con v1.241 y v1.294 | `D:\vrp-trabajo\temporales\s223\uno_1355.log` |
| PR abiertos | sólo #913 (borrador) | `gh pr list` |
| Worktrees | sólo la raíz | `git worktree list` |
| `?volcano=` al cargar | FALSO POSITIVO de S223: 5 de 5 cargas llegan al detalle en Chrome sin interfaz (celular) | `D:\vrp-trabajo\temporales\s223\medir_salto_s224.py`; memoria `feedback_s224_lecciones.md` |
| Vigilancias | vigilancia-pages corre tras cada despliegue (08:18 UTC: 0 de 199 mal); sectores-laboratorio corrió tras la sombra (06:29 UTC, 11 volcanes hasta 12-12) | runs 49242818966, 49227384623 |
| Carpeta suelta s223-pcc-areas | borrada (la tomaban dos procesos multiprocessing huérfanos del entorno vrp, terminados) | nota viva |
| Token del laboratorio | `EARTHDATA_TOKEN_LAB` (cuenta Earthdata separada de la de producción), secreto creado 2026-12-14 10:14:14 UTC; `exp` 2027-02-12 10:13:10 UTC; rotar antes del 2027-02-02 | `REGISTRO_CREDENCIALES.md` fila 1c y §5 |
| Disco | C: 16 GB, D: 5,3 GB (11:34 UTC) | `df -h` |
| Sin seguimiento en la raíz (anteriores, no tocar) | los 12 de siempre (`experiments/_s140/`, `_s160_espacial/...`, `_s176_codex/...`) | `git status --porcelain` |

Resultados del laboratorio (fuera del repo, verificados salvo donde se dice):

| Tema | Resultado | Dónde |
|---|---|---|
| Lastarria y Chillán, tres sensores, último mes | cráter de Chillán sobre el ruido con los tres; campo 1 de Lastarria pista; cráter de Lastarria, Termas y Aguas Calientes en el ruido; leyenda de saturadas corregida a «tope de escala, D38» | `D:\vrp-trabajo\temporales\s223\vrp_areas_otros\INFORME.md` |
| Más meses, VIIRS 375 | cráter de Chillán 43 de 91 noches; lacolito de Cordón Caulle 19 de 91 (2026) y 19 de 62 en el verano 2025-26 (réplica); Las Sopas NO replicada; Aguas Calientes pista débil; nubes no explican nada | `D:\vrp-trabajo\temporales\s224\areas_mas_meses\INFORME.md` |
| Calibración (verificador H1) | la prueba binomial noche a noche está mal calibrada en áreas chicas: discos sin calor salen «resultado» 8 a 23 %; usar tasa nula empírica | `...\areas_mas_meses\verificador\VEREDICTO.md` |
| Lacolito 2011-2012 | Castro et al. 2016 (Nat. Commun. 7, 13585): radio del cuerpo modelado 0,8 a 2 km, deformación ~12 km²; núcleo con alzamiento > 180 m de ~1,2 × 1,2 km leído en la Fig. 3b (UTM 18 S, datum supuesto WGS84), centro -40,5243, -72,1427; ASTER nocturno pone el núcleo tibio ahí | `D:\vrp-trabajo\temporales\s224\radios_termicos\biblio\FUENTES.md` |
| Radios (SIN verificador) | cráter de Chillán: piso 14,8 MW con 4 km contra 1,1 MW con 0,9 km; señal típica 1,5 contra 5,2 MW | `...\radios_termicos\figuras\piso_contra_senal.png` |
| Límite de detección (SIN verificador) | 90 % de noches despejadas: Las Sopas lava 800 °C ~0,16 MW, suelo 95 °C ~2,0 MW; El Azufral 0,44 y 5,4 MW; cráter de Cordón Caulle 2,6 y 40 MW; cráter de Chillán con 4 km ~30 MW; tope por nubes 57 a 64 % | `D:\vrp-trabajo\temporales\s224\limite_deteccion\` |
| L8 (sólo tabla de MIROVA) | MODIS 104/3, VIIRS 375 1.042/25, VIIRS 750 293/18; 0 no publicadas de 1 MW o más; medianas 1,00 | `D:\vrp-trabajo\temporales\s223\congreso_at87\s224\L8\RESPUESTA_L8.md` |
| L9 (Láscar) | razón paso a paso 1,00 todos los meses (n 277); la diferencia de mar-abr era comparar máximos de noche de pasos distintos (la tabla capturada no trae NOAA-21 en marzo; paso oblicuo 0,22 del vertical); mismas imágenes 14,49 contra 14,70 TJ | `...\s224\L9\RESPUESTA_L9.md` |
| L10 (Chillán) | razón 1,00; 31 de 38 máximos de la misma imagen; 5 noches «sólo nuestras» con MIROVA bajo 0,05 MW (D-9); en noches comunes 31,1 contra 31,5 TJ | `...\s224\L10\RESPUESTA_L10.md` |
| Mapas y figuras «Lacolito» | `...\s224\mapas\` (Cordón Caulle, Chillán, Lastarria); `D:\vrp-trabajo\temporales\s223\pcc_vrp_areas\*_lacolito.png` | `MAPAS.md` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Copahue por área (Termas de Copahue, Las Máquinas, Las Maquinitas, Anfiteatro y el lago) | primera tarea después del congreso / más adelante | **después del congreso**, con el método que quede validado (radios desde imagen térmica, tasa nula empírica) |
| 2 | Correo a LAADS (soporte) pidiendo acceso o ritmo mayor para reprocesos de un uso institucional | redactarlo / no | **redactarlo** después del congreso; confirmar la dirección en su página de contacto |
| 3 | Los círculos medidos en imagen térmica, cuando pasen el verificador | pasarlos a `config/areas_laboratorio.yaml` (laboratorio y tablero) / dejarlos sólo como experimento | **pasarlos** con su fuente, en PR propio, tras verificar |
| 4 | Heredadas de S224 §b (K en comparacion.html, gráfico de comparación, rótulo saturada, paleta, carga del tablero, regla de 3 fallas, nrt-retry, ficha SDA, color de L18, heredadas de S222) | ver `tasks/BLOQUE_ARRANQUE_S224.md` §b | igual que S224 |

## c. Lo aprendido (memoria `feedback_s224_lecciones.md`)

- REGLA GENERAL: con el panel del navegador de la app oculto, `requestAnimationFrame` da 0 cuadros y el scroll suave
  nunca avanza (falso «?volcano= no baja»); medir con Playwright sin interfaz y esperar el evento, no un reloj.
- REGLA GENERAL: una prueba binomial noche a noche supone noches independientes; el ruido satelital se correlaciona
  entre noches y en áreas chicas da 8 a 23 % de falsos «resultados». Calibrar contra la tasa nula de controles.
- REGLA GENERAL: comparar dos sistemas por el máximo de la noche mezcla pasos distintos (ángulo de vista, satélites
  que una referencia no trae); comparar paso con paso.
- Proyecto: una sesión que no inició el dueño no puede abrir sesiones; delegar en subagentes en ese turno.
- Proyecto: una cuenta Earthdata separada para el laboratorio evita arriesgar el token del NRT; generar un token en
  la cuenta de producción puede revocar el del NRT (pasó el 2026-11-23).
- Proyecto: cifras del repo sin sustento sobre el lacolito («707 km²» = π·15²; la coordenada -40,582, -72,131) no se
  usan; corregirlas en los documentos que las citan (`docs/AUDIT_S103_OVERDETECTION_PCC_VILLARRICA.md` y otros).

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** `REGISTRO_CREDENCIALES.md` filas 7 y 7b no listan el uso del token USGS M2M por `swir-diario` de
  VRP Chile (lo comparten Landsat-v1, Chillan-Landsat-Termico y swir-diario).
- **CONFIRMADO:** el «lacolito 707 km²» de una auditoría vieja es π·15², no una medición.
- **SOSPECHA:** la posición del lacolito leída en la Fig. 3b de Castro et al. 2016 supone WGS84; con otro datum se
  corre unos cientos de metros (ASTER la respalda).
- **SOSPECHA:** Aguas Calientes «pista nueva» es del tamaño del azar (H1); la decide el conteo global de limite-deteccion.
- **SOSPECHA:** la señal de Las Sopas podría ser emisividad del suelo alterado y no calor (prueba con ASTER en curso).

## e. Ya cerrado, no rehacer

- `?volcano=` al cargar: funciona (5 de 5); no hay arreglo que hacer.
- D3 y D38 actualizados (#1355).
- Las Sopas como campo visible con VIIRS 375: no replicado en el verano 2025-26 con el criterio sellado.
- Hipótesis de las nubes para Las Sopas: no se sostiene.
- L9 y L10: el código y los datos coinciden con MIROVA paso a paso; la diferencia de las figuras viejas era del armado.
- VIIRS 750 y MODIS no resuelven los campos geotermales chicos (1 a 2 píxeles): no bajarlos para campos.

## f. Prompt para S225

```
Eres S225, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la
palabra retirada (memoria feedback_s222_no_decir_pico.md), nunca citas ni paráfrasis de Nicolás en git o GitHub
(repo público; «aprobado por Nicolás el FECHA»). Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550
mil tokens) y abrir sesiones paralelas cuando hagan falta. Pide request_keep_awake(session_idle) antes de procesos
largos. Antes de anunciar una cifra al congreso, revísala tú (figura y fuente) y exige verificador limpio.

1. Verifica antes de creer: git fetch --prune; ficha de main (v1.311 al cierre de S224); gh pr list; git worktree
   list; df -h de C: y D: (parar bajo 3 GB); hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S225.md (rama loop/activo),
   D:\vrp-trabajo\temporales\s223\s223_nota_viva.md (sigue siendo la nota viva) y el CLAUDE.md del proyecto.
2. En curso (plazo 02:00 UTC del 15-12; reportan por SendMessage a la coordinadora; síguelas por id con get_session):
   areas-mas-meses local_9227d182-8fe8-479b-a3f6-43e08d6fa759, radios-termicos
   local_3abe81b4-27c6-43fd-b9ec-269aab528ad3, limite-deteccion local_7cbe901a-4455-4fd7-9847-39ec89ccea11. Avísales
   en una línea que ahora reportan a S225 (tu id). Revisa cada entrega (figura y cifra) antes de pasarla a la sesión
   del congreso AT8.7 r18 (local_88930349-f5fd-4750-9bb3-6a7fa417636e); si esa sesión cambia de id, te avisará.
3. Trabajo para la charla (martes 15-12, 10:00 de Chile), con prioridad:
   (a) Falsos positivos que separamos: ejemplos concretos y verificados de pasos donde MIROVA publicó una alerta que
       no es del volcán (lago, incendio o bosque, destello de la Anomalía del Atlántico Sur, nube, foco lejano) y que
       los sectores del laboratorio (agua JRC, vegetación WorldCover, destellos #1353) aíslan con facilidad. Comprueba
       también si las cajas de MIROVA (grillas de pipeline/grillas_mirova.yaml) contienen lagos o lagunas y si MIROVA
       publica señal en ellos: no lo afirmes sin medirlo. Ojo: Laguna del Maule y Carrán-Los Venados (avisos de lago
       del tablero, v1.294) son volcanes preliminares SIN MIROVA, así que no sirven como ejemplo de MIROVA. Propón una
       figura de cuatro paneles (destello, lago, bosque, calor real del domo de Chillán) con la firma física de cada
       uno. Hazlo con una sesión o subagentes y verificador limpio.
   (b) Revisa tú la presentación AT8.7 completa (pídele a la sesión del congreso la ruta del guion y de las láminas)
       en sus dos partes, la réplica de MIROVA y el laboratorio experimental: qué afirma, si cada cifra tiene fuente
       verificada, qué falta o sobra, y cómo decir verídicamente cómo aporta VRP Chile al monitoreo. Manda a la sesión
       del congreso las láminas nuevas de (a) y tus correcciones, con prioridad.
4. A las 19 a 22 UTC del lunes 14-dic corre audit-weekly.yml y abre el issue «Auto-audit semanal»: revísalo como
   #1232 (A8, A54) y ciérralo o coméntalo.
5. Con fecha: desde el 19-dic p3_cajas_registradas.py y p5_aviso_publicado.py (D:\vrp-trabajo\temporales\s220\swir_pcc_b10\);
   desde el 25-dic tanda 2 de la prospectiva de umbrales (sin mirar antes); el 30-dic lectura del preregistro de MODIS
   de día (#1339, experiments/_s223_prereg_modis_dia/, sello en el comentario SELLO S223 del PR).
6. Decisiones de Nicolás en §b: plantéalas con recomendación cuando escriba.
7. Reglas duras: A45; merges con D:/vrp-trabajo/temporales/s223/cadena.sh y uno.sh en serie como tarea de la sesión
   (nunca nohup ni &); git add por archivo; nunca experiments/_s176_codex/; worktrees SPARSE en D: con
   MSYS_NO_PATHCONV=1 y git -C en cada comando; números sólo de scripts; verificador limpio en otro modelo en todo PR
   de pipeline, evaluador, tablero o workflows; antes de explicar un valor físico, leer su D en MIROVA_DIVERGENCES;
   no borrar ramas de corrida ni tags (s224-radios-termicos, s223-pcc-tanda, s221-*, s222-*, pre-s222-*); el token
   del laboratorio EARTHDATA_TOKEN_LAB es sólo para ramas de corrida de experimentos, nunca para producción; tras un
   despliegue que importa, medir que los .js clave no lleguen en 0 bytes.
8. Al cierre: bloque S226 y entrada en tasks/LOOP_OBJETIVOS.md §6 en loop/activo, memoria y prompt de S226, que también
   nazca como única coordinadora de primer nivel.
```
