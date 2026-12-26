# Bloque de arranque S241 (escrito por S240, 2026-12-26)

S240 coordinó desde el 2026-12-25 18:46 UTC hasta el 2026-12-26 17:45 UTC y cerró por contexto (unos 605 mil).
Bitácora: `C:\vrp-trabajo\temporales\s240\NOTA_VIVA.md`. **Verificar todo antes de creerlo.**

## a. Todo en una pantalla

| Qué | Estado al escribir (17:40 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.397; #1460, #1461, #1462 y #1463 mergeados, publicados y vistos en el sitio o en los datos | `83a6b190b` |
| Textos repetidos y botón TIF | hechos, en el sitio | v1.394 y v1.395; un TIF bajado desde la página de Láscar |
| Suma opcional de `store.py` (R17-03) | retirada y confirmada con datos reales | v1.396; NRT 07:15 UTC, 0 pasadas perdidas, 0 cambiadas; tag `pre-s240-suma-por-pixel` |
| Historia, tanda 8 | publicada: Socompa, Maipo, Fui, Puntiagudo y Hornopirén, 626 días cada uno | run 51910779720, commit `78849b3db`, 0 alertas perdidas; tag `pre-historia-34-tanda8` |
| Historia, tanda 9 | **corriendo en GitHub**, 128 de 166 trabajos, 0 fallas | run 51823334139 (Apagado-Hualaihué, Yanteles, Lautaro, Reclus, Monte Burney) |
| Relleno del 3 al 13-nov | completo, los 10 con 53 días de 53 | `data/sombra_34/` en main |
| Limpieza de disco | hecha: 8,7 GB en C: y 3,7 en D: | `s240\borrado_C_real.csv` y `borrado_D_real.csv` |
| Codex, ronda 19 | preparada, sin lanzar | `local_b234ab14-7613-42dd-a240-4d7241a892db`; alarma 26-dic 23:07 UTC |
| Revisión de todo el proyecto | terminada, **plan aprobado**, sin empezar | `tasks/REVISION_TOTAL_S240_PLAN.md` |
| NRT | verde a las 17:10 UTC | |
| Disco | C: 29 GB, D: 17 GB | |

**Nada mío queda corriendo en el PC.** Al detener la sesión se cortó el vigilante que bajaba la tanda 9: rearmarlo.

## b. Cola, en orden

1. **Tanda 9.** Al terminar el run: bajar con `D:\claude\vrp-chile\vrp-trabajo\temporales\s187_tanda2\bajar_trozos.sh 51823334139 D:/claude/vrp-chile/vrp-trabajo/temporales/historia_34/tanda9`.
   Seguir los pasos de la tanda 8 en el worktree `s239-historia` (rama ya mergeada: partir una rama nueva desde `origin/main`): `unir_trozos.py`,
   exigir 626 días y 0 huecos, revisar con `s240\ver8.py`, ensayo con `data/historia_34/` presente (si no está, todo sale «nuevo» y el ensayo no vale),
   PR, `aplicar-reemplazo.yml` con tag `pre-historia-34-tanda9`. En `TANDAS.md`, anotar también que la 8 se aplicó. Al final, medir de nuevo
   los tamaños que dice `frontend/descarga_todo.js:86` (35 y 55 MB). Aprobado por Nicolás el 2026-12-25.
2. **Paso 0 del plan: Nevados de Chillán, 2026-12-26 06:06 UTC.** V750 dio 101,755 MW y V375, del mismo satélite y minuto, 10,431. Leer el nativo
   `VJ102MOD.A2026360.0606` (M13, M14, M15, M16 y sus banderas) contra `VJ102IMG` (I4, I5). Reproducir a MIROVA es la misión: no cambiar el valor
   publicado; decide cómo se rotula en A2.
3. **Plan de la revisión, grupos A, B y C.** Primero A1 (CSV «toda la serie», `frontend/index.html:3749` usa `d.records`, que trae sólo lo cargado) y B3 (batería
   V750). Orden, evidencia y cómo comprobar cada paso: informes en `C:\vrp-trabajo\temporales\s240\revision\{tecnicas,claridad,sobrante}\INFORME.md`.
   - B1: reconectar antes NHI, sectores y todo lo que cuelga de `sombra-codigo-mirova.yml`; `scripts/revisar_sombra.py` lee su carpeta.
   - B2: conservar el aviso diario de alerta protegida sin publicar.
   - B y C tocan controles y borran del repo: inventario, tag con push y un PR por paso (A38).
4. **Codex 19:** si la alarma no suena, escribir «sigue» a su sesión. Si un señuelo se lee, no se lanza y decide el dueño. Relevo: ya sabe de S240, falta avisarle de S241.
5. **30-dic: lectura sellada de la demora de MODIS de día.** No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`; un revisor de S240 ya los vio, así que quien
   lea debe ser otro.
6. **NRT con un merge en medio:** S240 no lo vio en vivo. Hasta entonces `s238\mergear.sh` sigue esperando.
7. De arrastre (S237): día histórico del 16-ene al 31-ago, sin publicar todavía; plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que manda el dueño.

## c. Aprobado por Nicolás

- 2026-12-26: paso 0 y grupos A, B y C del plan, incluido apagar la guardia de MODIS antes del 2027-03-02. El grupo D no.
- 2026-12-25: historia de los 10 preliminares.
- A45 sigue rigiendo: nada en `process_*.py`, `store.py` ni `mirova_equivalent.yaml` sin un sí específico.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Tanda 2 del umbral más sensible, abierta desde el 25-dic | Cerrarla sin mirar resultados: no alcanza el poder | 26-dic |
| 2 | Cuatro alertas diurnas de septiembre sólo por OCR | Dejarlas sin aceptar | 25-dic |
| 3 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí, medido el 25-dic), iniciar sesión en Google Earth Engine, borrar `D:\codex-vrp-0ac5b898c`,
borrar en cron-job.org el despacho de la sombra cuando se apague, y reiniciar el PC (recupera unos 20 GB).

## e. Hipótesis y hallazgos

- CONFIRMADO: réplica en 90 días, de noche: MODIS 87 de 89, V375 530 de 539, V750 200 de 205, contra la tabla de MIROVA (`tecnicas\INFORME.md`; guion propio del revisor, S240 no lo repitió).
- SOSPECHA: los 101,8 MW de Chillán son una lectura falsa de M13. A favor: M13 346,6 K contra I4 323,1 K como máximo, y patrón de un píxel repartido por la interpolación. MIROVA dio 101,81, pero usa el
  mismo gránulo: no es confirmación. Las otras pasadas de esa noche, 12 a 21 MW.
- CONFIRMADO: la unión de la tanda 2 le devolvía a San Pedro 2 pasadas del centro anterior a S190. El aplicador ahora la salta (`REPROCESADOS`).
- CONFIRMADO: los rojos del 25-dic fueron `nrt3.modaps` sin responder (20:00 a 00:15 UTC) y un 503 de GitHub. No fue el token.

## f. Ya cerrado, no rehacer

- Térmico diurno de Landsat para seguir cambios en Cordón Caulle: no sirve. El control del cráter no se enfrió y sólo se verían cambios de 5,6 a 10,8 °C por década.
  Un revisor lo recomienda para mostrar dónde están los focos; para vigilar cambios, no.
- La subida de Los Venados (+5,1 °C por década) no es señal.

## g. Lecciones (memoria: `feedback_s240_lecciones.md`)

1. Un ensayo sin los datos publicados presentes da todo «nuevo»: exigir 0 nuevos en los antiguos.
2. `git sparse-checkout add '/ruta'` en Git Bash pide `MSYS_NO_PATHCONV=1`.
3. Al mover líneas de `store.py`, `remapear_citas.py` no mira `docs/MISSION.md`: correr `test_citas_corridas_b408_s215.py`.
4. Que MIROVA publique lo mismo no confirma un valor: usa el mismo gránulo. Mirar la otra banda.
5. Borrar por nombre de carpeta cuela respaldos: leer la lista entera antes.
6. Todo control o experimento nuevo nace con fecha de término.

Qué trabó: esperas largas en primer plano y recorridos de disco archivo por archivo. Con `os.scandir` y tareas en segundo plano se evitó.

## h. Reglas para S241

Primer nivel, no anidada (`detach_session("self")` si hace falta). Única que mergea. A45, A47, `git add` por archivo, ficha al mergear (`s236\ficha.py`; fila en `s238\fila_N.txt`, sha en `s238\headN`;
`s238\subir_y_mergear.sh PR RAMA WORKTREE`), verificador limpio en otro modelo, medir el sitio. Agentes: `s236\REGLAS_AGENTES.md`. Las rutas cortas `sNNN\` son de `C:\vrp-trabajo\temporales\`. Lo pesado
del PC, de a uno con `python C:/dev/turno_cpu/turno.py "VRP: que es" -- comando` (la fila puede demorar más de una hora). Repo público: nada de citas del dueño ni de contactos con MIROVA. Español de Chile
con tú, sin guiones largos ni medios, sin la palabra vetada p-i-c-o, rutas absolutas en los mensajes al dueño. No tocar los 12 archivos sin seguimiento de la raíz ni `s228-diahist`.

## i. Prompt para retomar

```
Título: S241 VRP Chile: coordinadora del loop
Eres S241, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Comprueba con get_session("self") que estás en el primer nivel; si no, sepárate.
Lee tasks/BLOQUE_ARRANQUE_S241.md y tasks/REVISION_TOTAL_S240_PLAN.md (rama loop/activo) y contrástalos con el remoto: ficha, PR, run 51823334139, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso; lo científico, legal y de publicación fuera de la sección c es del dueño.
Listo cuando: los 10 preliminares tengan historia en el sitio, Chillán esté comprobado y los grupos A, B y C estén hechos o con su motivo escrito.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s241\NOTA_VIVA.md. Cierra hacia 550 mil tokens.
```
