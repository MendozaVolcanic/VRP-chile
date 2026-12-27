# Bloque de arranque S244 (escrito por S243, 2026-12-27)

S243 coordinó el 2026-12-27 de 05:23 a 17:00 UTC y cerró por contexto (unos 580 mil). Bitácora con horas:
`C:\vrp-trabajo\temporales\s243\NOTA_VIVA.md`. **Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado (16:53 UTC) | Evidencia |
|---|---|---|
| main | ficha v1.423, CI verde | merge `d3c89cccb` (PR 1495) |
| Gráficos 1 a 7 | **hechos**, vistos en el sitio | PR 1489 a 1491, `79cec0dc0`, ficha v1.417 a v1.419 |
| Auditoría con dos agentes sin contexto | hecha; cifras publicadas correctas; hallazgos arreglados y vistos en el sitio | `s243\auditoria\A_SITIO.md` y `B_FLUJOS.md`; PR 1492 a 1494, ficha v1.420 a v1.422 |
| Flujos del 27-dic | **comprobados**: la sombra terminó 43 de 43 con la copia chica y los cinco que cuelgan de ella partieron a las 11:55 UTC, verdes | run 52098597495 |
| Respaldo de los preliminares | repite también los verdes incompletos; **falta ver el estreno** | PR 1495; cron de hoy, entre 17 y 23 UTC |
| Historia de 2024, primer grupo | 212 de 231 trozos, 9 rojos (todos el mismo tramo), 11 por terminar | run 52039973071 |
| Botón «Ver un año antes» | PR 1487 en borrador, unido con main, el rótulo dice el año | rama `s242-historia-atras`, `69b2c6574` |
| Codex, ronda 19 | confrontación corriendo desde las 16:47 UTC | `s238\codex_r19\corridas\a_conf_r6*`; sesión `local_b234ab14-7613-42dd-a240-4d7241a892db` |
| Alerta del sitio | issue 1496, un tiempo de espera en 1 de 4 pasadas; el archivo se sirve completo (3 de 3) | se cierra sola con una revisión buena |
| Disco | C: 19 GB, D: 7,9 GB (la cadena se detiene bajo 3) | |

**S243 no deja nada corriendo en el PC.** El computador se reinició a las 16:40 UTC; no se perdió nada.

## b. Cola, en orden

1. **Relanzar la cadena**, en segundo plano y una sola: `bash /c/vrp-trabajo/temporales/s242/cadena_atras.sh >> /c/vrp-trabajo/temporales/s242/cadena_atras.log 2>&1`. Aparte, una espera del archivo
   `D:\claude\vrp-chile\vrp-trabajo\temporales\historia_atras\2024_11\.completa`, porque la cadena sigue con los otros grupos y no avisa.
2. **Tramo 2024-07-19 a 08-07:** los archivos L1B del 31-jul y 1-ago no abren en ningún volcán, y al fallar se pierde el trozo entero. La cadena los reintenta una vez. Si siguen mal, reprocesar las ventanas sin
   esos dos días y dejarlos «sin datos». No se sabe si están dañados en NASA o si llega una página de error: CMR los lista con tamaño normal.
3. **Publicar 2024 de los 10** (aprobado, sección c): `python s243\pareo2024.py CARPETA` contra el archivo de MIROVA; armar con `scripts/armar_historia_atras.py` del PR 1487 (`--aplicar`, a `data/historia_atras/`);
   verificador limpio en otro modelo; ficha; merge; ver en el sitio. Si algo difiere de la muestra, avisar antes al dueño. Tupungatito sale después, en su propio paso de la cadena.
4. **Mapa en el mosaico** (sección c): primero una maqueta de cuatro volcanes, para mostrarla. Botón «Tarjetas / Mapa»; última y más alta marcadas; color y forma por sensor; plano liviano en vez de 53 mapas satelitales;
   decir desde dónde se mide y que un píxel cubre de 375 m a 1 km o más. Leer antes `frontend/mosaico.html`, `tarjeta_grafico.js` y `cumbre.js`.
5. **Estreno del respaldo:** en la corrida `schedule` de hoy de `sombra-34.yml`, el trabajo `plan` debe decir «verdes pero incompletos: DescabezadoGrande, Fui, Hornopiren, Melimoyu» y medir sólo esos cuatro.
6. **Codex 19:** cuando termine, acta o motivo escrito. Su sesión informa a la coordinadora: escribirle que ahora es S244.
7. **Vuelta 2023**, al terminar toda la de 2024: `bash s243/cadena_anio.sh 2023`. Nunca dos cadenas a la vez.
8. **30-dic: lectura sellada de la demora de MODIS de día.** No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`; la hace alguien que no los vio. S243 no los abrió.
9. De arrastre, abiertos: día histórico del 16-ene al 31-ago sin publicar (única copia en `s231\diahist_antes_sep`, **no borrar**); plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que manda
   el dueño; NRT con un merge en medio, sin ver en vivo.
10. Menores, sin apuro: `archivo.html` usa su propia paleta por potencia; `comparacion.html` se desborda a 375 px; la portada no carga con el almacenamiento del navegador bloqueado; el aviso de 1 MW calla hasta 7 días si la
    tabla de MIROVA se detiene (lo cubre el vigilante de Mirova-v1).

## c. Aprobado por Nicolás

- 2026-12-27: publicar la historia de 2024 cuando termine y esté revisada.
- 2026-12-27: seguir con el mapa del mosaico, partiendo por la maqueta.
- 2026-12-27: retroceder la historia un año por vuelta en los 53. Borrar restos de sesiones antiguas que no se vuelvan a usar: hecho en parte; la lista final la junta la sesión «S1 Workspace»
  (`local_b3b2ea9c-970e-4615-a494-0d16b0a395c7`) y la aprueba él: no borrar por fuera de esa lista.
- A45 sigue rigiendo.

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Mirova-v1, PR 35: MÁX y ÚLTIMA del período que se mira | Sí; capturas en `s242\mirova_v1\ventana\` | 27-dic |
| 2 | Borrar capturas y versiones intermedias del congreso en D: (cerca de 5,6 GB) | Sí, guardando finales y las editadas por él | 27-dic |
| 3 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí, medido el 27-dic), borrar en cron-job.org el despacho de la sombra de los 11 (hoy partió otra vez, sin efecto) e iniciar sesión en Google Earth Engine.

## e. Hipótesis y hallazgos

- CONFIRMADO (parcial, 98 trozos): en 2024, de noche, publicamos 1.239 de 1.257 alertas del archivo de MIROVA y 466 de 467 de 1 MW o más, en Láscar, Villarrica y Cordón Caulle; razón mediana 1,003; potencia en 119 de 4.321
  pasadas sin alerta suya. Máximo de Villarrica, 2024-02-02: 611,5 MW contra 601,6. Nevados de Chillán y Tupungatito no están en ese archivo.
- CONFIRMADO: las pasadas que faltan en 2024 (NOAA-20 4 y 5-feb; Terra 15-abr; Suomi NPP 30-may a 3-jun y 10 a 16-jul) no están en el catálogo de NASA; son los mismos días en los volcanes revisados.
- CONFIRMADO: Cordón Caulle, 2026-12-23 05:24: 0,398 km del cráter de 2011 y 7,916 del centro de MIROVA. El dato estaba bien; faltaba el rótulo.
- SOSPECHA: Hudson, octubre de 2011, sin detección con MODIS durante su erupción. Sin comprobar.

## f. Ya cerrado, no rehacer

- Columna del detector anterior en la comparación: recalculada, 0 de 29.063 pasadas cambian.
- Los 42 tienen completa la noche del 27-dic: 299 pasadas, mínimo 5 (cuatro volcanes repetidos a mano).
- `C:\vrp-trabajo` no se mueve: 789 archivos del repo la citan.

## g. Lecciones (memoria: `feedback_s243_lecciones.md`)

1. Un flujo verde no dice que bajó todo: contar pasadas por volcán. Así aparecieron cuatro volcanes sin su noche.
2. La CI usa Python 3.11 y el PC 3.12: comillas anidadas en un f-string pasan acá y fallan allá.
3. Un inventario de limpieza hecho por un agente traía como borrable la única copia de un trabajo sin publicar: leer la lista contra los pendientes, y borrar sólo lo que esté byte a byte en el remoto.
4. Un auditor sin contexto que mira el sitio en vivo halló lo que las pruebas no ven (mapa en cero por el orden de llegada de los datos).
5. En Git Bash, `git show origin/main:.github/...` falla por la conversión de rutas: `MSYS_NO_PATHCONV=1`.

Qué trabó: la memoria del PC con unas 50 sesiones abiertas (el archivo de paginación mueve C: más de 10 GB en minutos) y las pruebas que leen `data/`, que no corren en copia parcial.

## h. Reglas para S244

Primer nivel, no anidada (`detach_session("self")`). Única que mergea, con `s241\subir_y_mergear.sh PR RAMA WORKTREE` y el sha en `s238\headN`; esperar un minuto tras subir. Ficha con `s236\ficha.py` y su fila en `s238\fila_X.txt`.
Agentes con `s241\REGLAS_AGENTES.md` y `s241\wt.sh NOMBRE`; verificador limpio en otro modelo. A45, A47, `git add` por archivo, horas con `date -u`, parar bajo 3 GB en C: o D:. Repo público: sin citas del dueño ni de contactos.
Español de Chile con tú, sin guiones largos ni medios, sin la palabra vetada p-i-c-o. Worktrees: `s242-historia-atras` (PR 1487), `s242-graficos` (ya en main, se puede quitar), `s228-diahist` (no tocar). No tocar los 12 archivos
sin seguimiento de la raíz.

## i. Prompt para retomar

```
Título: S244 VRP Chile: coordinadora del loop
Eres S244, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Comprueba con get_session("self") que estás en el primer nivel; si no, sepárate con detach_session("self").
Lee tasks/BLOQUE_ARRANQUE_S244.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso; lo que no esté en la sección c y sea científico, legal o de publicación es del dueño.
Listo cuando: 2024 de los 11 esté en el sitio, la maqueta del mapa mostrada, el estreno del respaldo visto y Codex 19 con acta o motivo.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s244\NOTA_VIVA.md. Cierra hacia 550 mil tokens.
```
