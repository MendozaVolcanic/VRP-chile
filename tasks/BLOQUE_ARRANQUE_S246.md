# Bloque de arranque S246 (escrito por S245, 2026-12-28)

S245 coordinó del 2026-12-27 19:25 al 2026-12-28 02:40 UTC y cerró por contexto (unos 560 mil). Bitácora con horas: `C:\vrp-trabajo\temporales\s245\NOTA_VIVA.md`.
**Verificar todo antes de creerlo.** Las rutas cortas son de `C:\vrp-trabajo\temporales\`.

## a. Todo en una pantalla

| Qué | Estado (02:35 UTC del 28-dic; disco, 02:55) | Evidencia |
|---|---|---|
| main | ficha v1.437, NRT verde 02:10 | `601ddaa13` |
| Nubes: el mapa dice que es un modelo, la tarjeta avisa si falta el dato | **hecho**, visto en el sitio | PR 1502, v1.429 |
| Tupungatito 2024 | **publicado** y visto (4.171 pasadas); los 11 llegan a enero de 2024 | PR 1503, v1.430 |
| Defectos menores: portada con almacenamiento bloqueado, noches sin datos con nombre, comparación en celular | **hecho** | PR 1504, v1.431 |
| Landsat de noche desde sept-2022 (laboratorio) | **en main**: la subida lenta de Chillán no se repitió en 2023 ni en 2025 (2025 por poco); 2024 no comparable | PR 1501 y 1505, v1.432 |
| Codex, ronda 19 | **cerrada**: 29 hallazgos y 7 de verificadores, ninguna alerta protegida perdida; acta y estado al día | PR 1506, v1.433; `docs/ESTADO_HALLAZGOS_CODEX.md` |
| Las 8 recomendaciones de la ronda 19 | **aplicadas**: «No se pudo actualizar», visor NHI en gris, sombra desde la punta de main, aviso de preliminares | PR 1507 a 1511, v1.434 a v1.437 |
| Estreno del barrido de huecos | **en cola** en GitHub, run 52210141418 | ver b.2 |
| Preliminares 2024, grupo a (12 volcanes) | corriendo: 80 de 252 tramos, 0 rojos; termina hacia las 17 UTC del 28-dic | run 52168601576 |
| Disco | C: 14 GB (bajó 11 en 7 horas, no es de VRP), D: 26 GB | la cadena se detiene bajo 3 |

**Al cerrar, S245 detuvo la cadena de la historia en el PC**; el run del grupo a sigue solo en GitHub.

## b. Cola, en orden

1. **Relanzar la cadena**, una sola y en segundo plano: `bash /c/vrp-trabajo/temporales/s242/cadena_atras.sh >> /c/vrp-trabajo/temporales/s242/cadena_atras.log 2>&1`. Ya se salta el 31-jul y el 1-ago de 2024 en los cuatro
   grupos (S245 cambió la ventana): **no hace falta un run aparte**. Cada grupo grande toma cerca de 20 horas.
2. **Barrido de huecos, run 52210141418:** al terminar, en `data/cobertura/Michinmahuida.json` la pasada de Aqua del 2026-12-16 09:10 debe pasar de «otro» a «borde». Si sigue en «otro», se abre un aviso el 29-dic a las 23:27 UTC:
   mirar el log de ese volcán. Si el run falló, relanzarlo antes de esa hora.
3. **Vigilancia del sitio:** ver una corrida de `vigilancia-pages.yml` posterior a las 02:31 UTC en verde y con «del laboratorio» en el log. No se alcanzó a leer.
4. **Al completar el grupo a:** armar con `scripts/armar_historia_atras.py` (worktree con `/data/historia_atras/`, `/experiments/_s180_reemplazo_via/` y `/experiments/_s231_clase/`), comparar con la serie publicada de 2025 como
   `s245\tup_cmp.py` (los preliminares no están en el archivo de MIROVA), verificador, ficha, merge y ver en el sitio con `s245\vivo_tup.py`. Lo mismo con b, c y d.
5. **Vuelta 2023**, al terminar toda la de 2024: `bash s243/cadena_anio.sh 2023`. Nunca dos cadenas a la vez.
6. **30-dic: lectura sellada de la demora de MODIS de día.** No abrir antes `latencia_14dic_salida.txt` ni `latencia_salida.txt`; la hace alguien que no los vio. S245 no los abrió.
7. Próximo control semanal: abrirá un issue por 4 defectos reales en `historia_34` (ángulo de Aqua el 28-may 05:45 en Lautaro, MonteBurney y Reclus; día y noche en MonteBurney el 4-ago 21:25). Son anteriores a S245.
8. Menores nuevos: `diario.html` usa `sessionStorage` sin `try` (817, 1186, 1197 y 1202); el visor NHI dibuja la tabla de MIROVA sin separar lo lejano (1.143 filas); una pasada ya «borde» puede volver a «otro» si falla bajar un archivo
   vecino (aviso de más, no de menos); esa descarga no tiene plazo propio; `cobertura-sombra-34.yml` no fija la rama.
9. **Aviso diario desde 0,5 MW** y **propuesta medida del Nicanor** (sección c), en paralelo con la espera del grupo a.
10. De arrastre, abiertos: día histórico del 16-ene al 31-ago sin publicar (única copia en `s231\diahist_antes_sep`, **no borrar**); plantilla para otro observatorio y titular del código; correos a USGS y GitHub, que manda el
   dueño; NRT con un merge en medio, sin ver en vivo; no se marcan los días de 2024 en que faltó un solo satélite; `archivo.html` usa su propia paleta; el aviso de 1 MW calla hasta 7 días si la tabla de MIROVA se detiene.

## c. Aprobado por Nicolás

- **2026-12-28: las recomendaciones de la sección d de este bloque.** (1) Nevados de Chillán desde el Nicanor: preparar la propuesta **medida** (cuántas distancias y clases publicadas cambian) y mostrársela antes de publicar nada. (2) Construir
  el aviso diario cuando publicamos 0,5 MW o más donde MIROVA miró y calló; base: `s245\sobrepub.py` y `scripts/aviso_protegidas.py`. (3) Espacio: **hecho por S245**.
- 2026-12-28: hace falta liberar espacio. S245 quitó 15 worktrees (1,5 GB en C:) y borró 3.683 archivos intermedios del congreso (4,3 GB en D:; inventario en `D:\claude\vrp-chile\vrp-trabajo\temporales\CONGRESO_BORRADO_2026-12-28.csv`).
  Quedan las finales y las 15 que editó el dueño. Para seguir: tabla con ruta, tamaño y copia de los temporales de VRP, y pedir su sí.
- 2026-12-27: las ocho recomendaciones del acta de la ronda 19.
- 2026-12-27: publicar la historia de 2024 cuando esté revisada (vale para los preliminares de esa vuelta); retroceder un año por vuelta en los 53.
- 2026-12-27: los cambios del mosaico no van a Mirova-v1; su PR 35 no se mergea (no volver a ofrecerlo).
- 2026-12-27: la coordinadora responde a las sesiones laterales, decide según su recomendación y archiva las de VRP Chile que cierren.
- A45 sigue rigiendo. No borrar fuera de la lista de «S1 Workspace» (`local_b3b2ea9c-970e-4615-a494-0d16b0a395c7`).

## d. Decisiones que espera el dueño

| # | Pregunta | Recomendación | Desde |
|---|---|---|---|
| 1 | Si la presentación traía otros gráficos además de la lámina de Villarrica | Pedirle la imagen | 25-dic |

Sólo él puede: revocar el token de GitHub de `settings.json` (sigue ahí, medido el 28-dic), borrar en cron-job.org el despacho de la sombra de los 11 e iniciar sesión en Google Earth Engine.

## e. Hipótesis y hallazgos

- CONFIRMADO: sobrepublicación en los 11, noches del 28-sep al 26-dic de 2026: 24 de 5.073 pasadas en que MIROVA miró y calló, en 21 días de 90, máximo 0,31 MW (`s245\sobrepub.py`).
- CONFIRMADO: Nevados de Chillán sí está en el archivo público de MIROVA (como «Chillán, Nevados de»): 35 de 36 alertas nocturnas de 2024 a feb-2025 y 7 de 7 de 1 MW o más. Tupungatito no está.
- CONFIRMADO: Tupungatito tuvo menos detecciones de feb a dic de 2024 que en 2025 (35 % contra 48 % de las pasadas de VIIRS 375). La causa no está averiguada.
- SOSPECHA: que la pasada de Michinmahuida haya quedado en la juntura de dos archivos. La contesta b.2.
- SOSPECHA: Hudson, octubre de 2011, sin detección con MODIS durante su erupción. Sin comprobar.

## f. Ya cerrado, no rehacer

- «La subida de Chillán es sólo estacional»: debilitada, 0,0 °C en 2023 y 1,4 en 2025 contra 7,6 en 2026; no prueba causa volcánica ni sirve para anticipar.
- Reintentar los L1B del 31-jul y 1-ago de 2024: 9 de 9 trozos fallan igual. Variante NHI sin restricción: fuera (PR 1458). Columna del detector anterior: 0 de 29.063 pasadas cambian. `C:\vrp-trabajo` no se mueve.

## g. Lecciones (memoria: `feedback_s245_lecciones.md`)

1. Con ramas apiladas se mergea **sólo la de arriba**; mergear también las de abajo dejó un PR en conflicto en GitHub y costó otra CI.
2. Antes de encender un aviso, medir cuántos abriría y si alguien puede hacer algo con ellos.
3. Un comparador que no encuentra un volcán no prueba que falte en la fuente: listar los nombres primero.
4. La fila de la ficha lleva cuatro columnas; correr `tests/test_ficha*.py` antes de subir (`s236\ficha.py` ya lo exige).

Qué trabó: cortes de DNS del PC (20:53 y 21:41 UTC) y unos 20 minutos de CI por PR.

## h. Reglas para S246

Primer nivel, no anidada (`detach_session("self")`). Única que mergea, con `s241\subir_y_mergear.sh PR RAMA WORKTREE` y el sha en `s238\headN`. Ficha con `s236\ficha.py` y su fila en `s238\fila_X.txt`. Agentes con
`s241\REGLAS_AGENTES.md` y `s241\wt.sh NOMBRE`; verificador limpio en otro modelo. A45, A47, `git add` por archivo, horas con `date -u`, parar bajo 3 GB en C: o D:. Repo público: sin citas del dueño ni de contactos. Español de
Chile con tú, sin guiones largos ni medios, sin la palabra vetada p-i-c-o. Quedan los worktrees `s228-diahist`, `s242-historia-atras` y `mirova-v1-etiquetas`. No tocar: `s228-diahist` ni los 12 archivos sin seguimiento de la raíz.

## i. Prompt para retomar

```
Título: S246 VRP Chile: coordinadora del loop
Eres S246, coordinadora del loop de VRP Chile y única que mergea. Carpeta: C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile.
Comprueba con get_session("self") que estás en el primer nivel; si no, sepárate con detach_session("self").
Lee C:\Users\nmend\OneDrive\Escritorio\claude\Volcanologia\VRP Chile\tasks\BLOQUE_ARRANQUE_S246.md (rama loop/activo) y contrástalo con el remoto: ficha, PR, NRT, disco.
Sigue la cola de la sección b, en orden. No preguntes cada paso y responde tú a las sesiones laterales; lo que no esté en la sección c y sea científico, legal o de publicación es del dueño.
Listo cuando: la cadena ande con una sola copia, el barrido de Michinmahuida esté leído y el grupo a de los preliminares publicado y visto en el sitio.
Reglas: sección h. Bitácora C:\vrp-trabajo\temporales\s246\NOTA_VIVA.md. Cierra hacia 550 mil tokens; si no alcanza, deja el bloque S247.
```
