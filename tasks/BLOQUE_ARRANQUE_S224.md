# Bloque de arranque S224 (escrito por S223, 2026-12-14 ~07:10 UTC)

S223 coordinó el loop como única dueña desde las 17:44 UTC del 13-dic hasta este cierre (umbral de contexto, 550 mil
tokens). Mergeó 18 PR (main v1.293 a v1.310), resolvió el incidente de Pages del 13-dic y abrió en paralelo 12
sesiones de trabajo (auditorías, estudios y el laboratorio por áreas para la charla AT8.7 del congreso).

**ESTADO FIJADO CON TRABAJO EN CURSO** (verificar con `gh` y la carpeta antes de creerlo):
1. Sesión **vrp-areas-otros** (`local_74a11858-7927-491d-b99f-b7d6d6f13513`): VRP continua por áreas en Lastarria y
   Nevados de Chillán, último mes, tres sensores. VIIRS 375 y 750 bajados y medidos; MODIS bajando (unos 40 min a las
   07:00 UTC); después verificador limpio Sonnet. Sin PR al cierre. Estado y estimación en
   `D:\vrp-trabajo\temporales\s223\vrp_areas_otros\ESTADO.md`. Sus figuras van a la charla AT8.7.
2. Sesión del congreso (`local_0bb7567d-e2ba-46a4-a986-8e2786864fee`, «Congreso 2026 S217: AT8.7 para el martes»):
   arma la charla del martes 15-12 a las 10:00 (hora de Chile) con lo de `D:\vrp-trabajo\temporales\s223\congreso_at87\`
   y `D:\vrp-trabajo\temporales\s223\pcc_vrp_areas\`. Puede pedir más cifras o figuras a S224.
3. La revisión automática de Pages (`vigilancia-pages.yml`) y el workflow diario de sectores (`sectores-laboratorio.yml`)
   ya corren solos; la primera corrida real de cada uno vale mirarla.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.310** (2026-12-14) | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| Mergeados S223 | #1338 v1.293 (barrido de la palabra retirada fuera de frontend), #1337 v1.294 (tarjetas + parte 7: cifra de saturadas como tope de escala, mínimo seguro en el globo, topes en «Acerca de»), #1339 v1.295 (preregistro MODIS de día), #1340 v1.296 (Callaqui), #1341 v1.297 (estudio de métodos), #1343 v1.298 (latencia.py sin truncar), #1342 v1.299 (textos desactualizados del tablero), #1344 v1.300 (vigilancia de Pages), #1345 v1.301 (caché de K), #1348 v1.302 (ficha al día), #1346 v1.303 (vigilantes de los vigilantes), #1351 v1.304 (sectores por campo y diario), #1347 v1.305 (versión de recursos), #1349 v1.306 (recent sin s1), #1352 v1.307 (contraste, ?volcano=, caché del mosaico), #1350 v1.308 (VRP por área PCC V375), #1353 v1.309 (destellos SAA), #1354 v1.310 (VRP por área PCC con V750 y MODIS) | filas de la ficha; logs `D:\vrp-trabajo\temporales\s223\uno_<N>.log` |
| Copahue V750 caja círculo | reproceso aplicado y publicado: 2026-08-10 05:54 NOAA-20 con 0,422 MW; chequeo de caja 2.965 pasadas, 2.913 círculo, 52 def de día 0 MW | captura `D:\vrp-trabajo\temporales\s223\copahue\` |
| Incidente Pages 13-dic | 19:23 a ~20:06 UTC el sitio sirvió archivos vacíos (0 bytes, ETag `-0`) aunque el artefacto venía completo; lo resolvió el tercer despliegue | nota viva; memoria `feedback_s223_lecciones.md` |
| tasks/ de loop/activo | barrido de la palabra retirada (09de941ee) | `git log origin/loop/activo -1 -- tasks/` |
| PR abiertos | sólo #913 (borrador) | `gh pr list` |
| Worktrees | sólo la raíz; queda la carpeta suelta `D:\vrp-trabajo\worktrees\s223-pcc-areas` (19 MB, ya desregistrada, no se pudo borrar porque la sesión pcc-vrp-areas la tiene tomada) | `git worktree list` |
| Disco | C: 15 GB, D: 8,4 GB | `df -h` |
| Sin seguimiento en la raíz (anteriores, no tocar) | `experiments/_s140/`, `_s160_espacial/_censo_s159/`, `_s160_espacial/data/`, archivos de `_s176_codex/` | `git status --porcelain` |

Resultados de las sesiones (informes fuera del repo, en `D:\vrp-trabajo\temporales\s223\<tema>\`):

| Tema | Resultado | Dónde |
|---|---|---|
| Atraso de MIROVA | CONFIRMADO: MIROVA se atrasó en VIIRS de noche desde el 2026-12-08 (2,8 a 3,8 h); no es el scraper ni NASA; la ventaja nuestra de noche es circunstancial | `atraso_mirova\INFORME.md` |
| Callaqui | SOSPECHA: calor débil en la cumbre junto a la única fumarola con posición (Moreno y Lahsen 1986), p 0,066 por sitio; 5 de 8 noches son un episodio de enero de 2026 | #1340 |
| Estudio de métodos | mantener MIROVA; probar VRP TIR I5, capa SWIR y ruido SAA en experimental | #1341 |
| Ruido SAA | 5 de 739 alertas publicadas en la cumbre son destellos (0,7 %), 1 de 177 de 1 MW o más; M13 tal cual quita calor real | #1353 |
| PCC por área, tres sensores | cráter 2011-2012 sobre el ruido (V375 9/30, V750 7/30, MODIS 4/23 noches del último mes; con MODIS, 10 de 83 en tres meses sin ninguna alerta de la vía ni de MIROVA); El Azufral nada; Las Sopas pista en ambos VIIRS | #1350, #1354; `pcc_vrp_areas\INFORME.md` |
| VRP TIR I5 | negativo: el TIR nunca vio algo que el MIR no; el MIR ve El Azufral 5 noches, campo 1 de Lastarria 6, domo de Chillán 13; verificador sólo en PCC; sin commit | `vrp_tir_i5\INFORME.md` |
| Auditoría del tablero | 6 textos corregidos (#1342); K desde la adopción: 1 alerta que la vía calló contra 40 falsas; 4 maquetas de comparación | `auditoria_tablero\INFORME.md` |
| Rendimiento gráfico | portada en celular 4G lento 21,8 s; rango viejo 73 s; arreglos #1347, #1349, #1352 | `tablero_grafico\INFORME.md` |
| Vigilantes | la revisión de Pages no corría tras los despliegues del bot (arreglado en #1346) | `vigilantes_nrt\INFORME.md` |
| Congreso AT8.7 | L8 rehecha (V750 95,8 %), no publicadas explicadas, 4 capturas, frase de latencia por tramo, figuras sin jerga | `congreso_at87\RESPUESTA.md` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | K en comparacion.html | moverlo a una pestaña de laboratorio / quitarlo / dejarlo | **moverlo a laboratorio**: su historia explica la adopción de la vía; quitarlo va junto con retirar la guardia |
| 2 | Gráfico de comparación con MIROVA para el turno (4 maquetas en `auditoria_tablero\maquetas\`) | dispersión log-log 1:1 / Bland-Altman / matriz volcán × mes / serie al estilo MIROVA | **dispersión + matriz** |
| 3 | Rótulo de pasada saturada en la tarjeta (7 líneas) | dejar / ícono con el texto aprobado en el globo (maqueta baja la tarjeta de 340 a 283 px) | **globo**, conservando la redacción aprobada |
| 4 | Paleta de niveles con daltonismo (Alto y Moderado se confunden en deuteranopía) | nueva paleta / dejar | **nueva paleta validada** |
| 5 | Carga del tablero (P1 a P3: historia completa a pedido, historia por mes, diferir los 42) | hacerlo / no | **hacerlo**, con medición antes y después |
| 6 | Regla de «3 fallas seguidas» del NRT (casi no ve apagones cortos con NRT horario) | contar fallas en ventana / dejar | **ventana**, con nulo medido antes |
| 7 | `nrt-retry.yml` (sólo cron de GitHub, 74 de ~360 disparos) | retirar / despachar desde cron-job.org | **retirar** si el NRT horario ya cubre |
| 8 | Ficha SDA: canal de reclamo, titularidad, enlace y acto «completar»; sección de funcionamiento de 25 mil caracteres; Open-Meteo en `NOTICE` | pedir a SERNAGEOMIN / anexo / agregar | **las tres** |
| 9 | Color naranja rojizo (#CC654A) de las barras bajo 95 % en la lámina L18 | dejar / cambiar | decidir antes de proyectar |
| 10 | Heredadas de S222: ventana del inventario de foco nuevo (N 30), búsqueda ciega v3 (cerrar), piso B (enviar resumen a Layana), radios D-H, #813, fecha de rotación del token del cron externo (~2027-01-14, 90 días desde el 2026-10-16) | ver `tasks/BLOQUE_ARRANQUE_S223.md` §b | igual que S222 |

## c. Lo aprendido (memoria `feedback_s223_lecciones.md`)

- REGLA GENERAL: un despliegue de Pages en verde no prueba que el sitio sirva bien (13-dic: archivos de 0 bytes con
  ETag `-0`; redesplegar cambia cuáles). Fastly ignora el query string en la clave de caché y guarda 600 s.
- REGLA GENERAL: un `workflow_run` no se dispara cuando el workflow anterior lo lanzó el `GITHUB_TOKEN`; una vigilancia
  colgada de `workflow_run` puede no correr nunca sobre lo que de verdad queda publicado.
- REGLA GENERAL: al reemplazar texto con Python en archivos con CRLF, un `assert` fallido corta el script pero un `&&`
  posterior puede igual commitear lo demás (S223 subió una prueba sin su arreglo); leer el fin de línea antes.
- REGLA GENERAL (recurrencia): un verificador sin `git -C` aplicó sparse al checkout principal tras un `cd` fallido.
- Proyecto: un barrido masivo de texto rompe pruebas que fijan sha256 (excluir los archivos con huella).
- Proyecto: la app abre a lo más 10 sesiones sin tarjeta por mensaje del usuario (5 trabajando a la vez); el resto
  va como tarjeta.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO:** con `?volcano=NevadosDeChillan` en vista de celular el sitio publicado queda arriba al cargar
  (`volcanPedidoEnUrl` true; `irAlDetalle()` llamado a mano sí baja): el salto de #1352 no funciona al cargar.
  SOSPECHA de causa: se llama antes de que termine el render. Primer arreglo de S224.
- **CONFIRMADO:** la divergencia D3 cita la Ec. 5 de Aveni 2024, que el mismo grupo dejó en 2025 por subestimar
  (Ec. 9 de Aveni et al. 2025, GRL p. 4): actualizar la cita en `docs/MIROVA_DIVERGENCES.md` y el CLAUDE.md.
- **CONFIRMADO:** D38 del catálogo no registra el reproceso de la historia (v1.241) ni el rótulo del tablero (v1.294).
- **SOSPECHA:** la causa de los archivos vacíos de Pages es del lado de GitHub (artefactos completos, githubstatus
  «operational»); sin atribuir.
- **SOSPECHA:** Las Sopas tiene un exceso a 4 µm en los dos VIIRS no explicado por altura ni por la banda de 11 µm; no
  se descartó emisividad del suelo alterado.
- **CONFIRMADO:** la auto-auditoría semanal del lunes 14-dic no se corrió en S223.

## e. Ya cerrado, no rehacer

- VRP TIR I5 como detector de campos geotermales: negativo en 7 áreas (el MIR ve más; el ruido pesa igual en kelvin).
- El Azufral con la medida continua: no sale del ruido con ningún sensor en el último mes.
- Filtro M13 de NASA tal cual para volcanes: quita 123 alertas publicadas, casi todas calor débil real.
- K en la comparación: el caché reconstruido no cambia ninguna de 29.063 pasadas (#1345).
- latencia.py: las mediciones de S196 a S222 no cambian con el arreglo del truncado (#1343).
- Copahue V750: reproceso aplicado, 1 pasada cambia, 0 alertas perdidas.
- Barrido de la palabra retirada: hecho en repo y memoria; lo que queda son sellados, huellas, claves y nombres de brazo.

## f. Prompt para S224

```
Eres S224, la coordinadora del loop de VRP Chile y la ÚNICA dueña, sesión de primer nivel (si naciste anidada:
mcp__ccd_session_mgmt__detach_session("self")). Español de Chile, sin guiones largos, rutas absolutas, nunca la
palabra retirada (memoria feedback_s222_no_decir_pico.md), nunca citas ni paráfrasis de Nicolás en git o GitHub
(repo público; «aprobado por Nicolás el FECHA»). Nicolás autoriza seguir sin preguntar cada paso (cierre a los 550
mil tokens) y abrir sesiones paralelas cuando hagan falta. Pide request_keep_awake(session_idle) antes de procesos
largos.

1. Verifica antes de creer: git fetch --prune; ficha de main (v1.310 al cierre de S223); gh pr list; git worktree
   list; df -h de C: y D: (parar bajo 3 GB); hora del servidor. Lee tasks/BLOQUE_ARRANQUE_S224.md (rama loop/activo),
   D:\vrp-trabajo\temporales\s223\s223_nota_viva.md y el CLAUDE.md del proyecto.
2. En curso al cierre de S223: la sesión vrp-areas-otros (local_74a11858-7927-491d-b99f-b7d6d6f13513, Lastarria y
   Chillán, tres sensores) y la sesión del congreso (local_0bb7567d-e2ba-46a4-a986-8e2786864fee, charla AT8.7 del
   martes 15-12 a las 10:00 de Chile). Cuando vrp-areas-otros termine con verificador, pasa sus figuras a la del
   congreso y mergea su PR si lo abre (uno.sh, fila y traz en D:/vrp-trabajo/temporales/s195/merge/ y s222/cola/).
   Atiende lo que pida la del congreso con prioridad hasta el martes.
3. Trabajo en orden: (a) arreglar el salto al detalle con ?volcano= al cargar (#1352 no funciona al cargar; probar en
   el sitio publicado en vista de celular); (b) actualizar D3 a la Ec. 9 de Aveni 2025 y D38 con v1.241 y v1.294;
   (c) auto-audit semanal (tocaba el lunes 14-dic); (d) mirar la primera corrida real de vigilancia-pages.yml tras un
   despliegue del bot y la de sectores-laboratorio.yml tras la sombra diaria; (e) borrar la carpeta suelta
   D:\vrp-trabajo\worktrees\s223-pcc-areas cuando la sesión pcc-vrp-areas esté archivada.
4. Con fecha: desde el 19-dic p3_cajas_registradas.py y p5_aviso_publicado.py (D:\vrp-trabajo\temporales\s220\swir_pcc_b10\);
   desde el 25-dic tanda 2 de la prospectiva de umbrales (sin mirar antes); el 30-dic lectura del preregistro de MODIS
   de día (#1339, experiments/_s223_prereg_modis_dia/, sello en el comentario SELLO S223 del PR).
5. Decisiones de Nicolás en §b del bloque: plantéalas con recomendación cuando escriba.
6. Reglas duras: A45; merges con uno.sh en serie como tarea de la sesión (nunca nohup ni &), versión calculada con
   git -C "C:/..."; git add por archivo; nunca experiments/_s176_codex/; worktrees SPARSE en D: con
   MSYS_NO_PATHCONV=1 y git -C en cada comando (nunca depender de un cd); números sólo de scripts; verificador limpio
   en otro modelo en todo PR de pipeline, evaluador, tablero o workflows; antes de cambiar una cita archivo:línea,
   grep en tests/; antes de explicar un valor físico, leer su D en MIROVA_DIVERGENCES; no borrar ramas de corrida ni
   tags (s223-pcc-tanda, s221-*, s222-*, pre-s222-*); tras un despliegue que importa, medir que los .js clave no
   lleguen en 0 bytes.
7. Al cierre: bloque S225 y entrada en tasks/LOOP_OBJETIVOS.md §6 en loop/activo, memoria y prompt de S225.
```
