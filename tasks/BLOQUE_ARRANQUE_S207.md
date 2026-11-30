# Bloque de arranque S207 (escrito por S206, 2026-11-30 ~16:00 UTC)

> El bloque anterior (S206, escrito por S205) queda como histórico en `tasks/BLOQUE_ARRANQUE_S206.md`. Detalle de S206
> en la bitácora `tasks/LOOP_OBJETIVOS.md` §6 (entrada S206, arriba) y en la nota viva
> `D:\vrp-trabajo\temporales\s206\s206_nota_viva.md`. S206 cerró por contexto.
> **Estado fijado sin trabajo en curso:** ninguna cadena de merge, agente, vigilante ni corrida de Codex quedó viva
> (los dos `codex.exe` vivos son la aplicación de escritorio, `app-server`). Hora del servidor al cerrar: 15:58 UTC.

## a. Todo en una pantalla

| Qué | Estado | Evidencia |
|---|---|---|
| `main` | ficha **v1.133** | `git show origin/main:docs/FICHA_SDA_VRP_CHILE.md` |
| #1152 acta ronda 6 | mergeado v1.131 (02:13 UTC); cabecera con la aprobación textual de Nicolás | `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA6_2026-11-28.md` |
| #1157 R6C-105 plazo de red CMR | mergeado v1.132 (03:24 UTC); en producción desde la NRT 46351556610 (04:10 UTC), sin `SEARCH_SIN_PLAZO` | `pipeline/fetch.py` (`_PlazoCMR`, `CMRSinPlazo`, `CMR_PLAZO_S`), `scripts/run_pipeline.py` (reinicio por volcán), 14 pruebas `tests/test_cmr_plazo_r6c105_s206.py`, `experiments/_s206_cmr_plazo/` (medición 176 procesos, simulador R6 81,7 a 35,6 min, mutaciones 14/14), suite 5.138/0, verificador limpio `D:\vrp-trabajo\temporales\s206\r6c105\verif\INFORME_VERIFICADOR.md` |
| #1159 (issue #1158) | mergeado v1.133 (15:00 UTC); dos pasadas MODIS diurnas de Chillán en `experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json`; vigilancia de MODIS VERDE | `experiments/_s206_modis_dia_1158/` |
| #1146 | **cerrado** (02:00 UTC): pasada Terra 13:10 del 26-nov publicada (21,9 MW); tapadas de 12 a 4, las 4 son descarte de borde | comentario de cierre en el issue; `D:\vrp-trabajo\temporales\s206\i1146\` |
| #1158 | **cerrado** (15:01 UTC) | comentario de diagnóstico en el issue |
| **Ronda 7 de Codex** | frentes S y T hechos (ciego y confrontación) y **verificados por Claude limpio**; **falta** cierre informado de Codex, consolidar el registro y el acta | maquinaria `D:\vrp-trabajo\temporales\s206_r7\` (`preparar_r7.py`, `cadena_r7.sh`, `cupo.py`, encargos, `hacer_verificador_r7.py`, `corridas\cadena.log`); salidas `D:\codex-vrp\_salida\ronda7\` (`fs_r7`, `ft_r7`, `fs_r7_verificacion\VEREDICTO.md`, `ft_r7_verificacion\VEREDICTO.md`) |
| Copia de Codex | `D:\codex-vrp` en `cc67660c5` (v1.132) | `D:\codex-vrp\BASE.txt`; refresco `D:\vrp-trabajo\temporales\s206_r7\refresco_r7.json` |
| Cupo de Codex | semana 94 %, ventana 68 % (15:34 UTC); la semana se repone ~17:43 UTC del 2026-11-30 (`resets_at` 1796099023) | `python D:\vrp-trabajo\temporales\s206_r7\cupo.py` |
| #1106 audit fuera de banda | sigue abierto: el audit semanal del 30-nov **no había corrido** a las 15:58 UTC (los anteriores salieron entre 19 y 21 UTC) | `gh run list --workflow audit-weekly.yml` |
| Pages | verificado en navegador (~02:15 UTC): Chillán, Guallatiri 2 años, vista diaria, comparación | nota viva |
| Disco | C: 24 GB, D: 13 GB | `df -h` |
| Sin commitear en `loop/activo` | sólo lo ajeno de siempre: `experiments/_s140/`, `_s160_espacial/_censo_s159/` y `data/`, `experiments/_s176_codex/` (nunca tocar) | `git status --porcelain` |
| Worktrees | sólo el canónico (s206-acta, s206-cmr-plazo, s206-juzgadas y el viejo s204-acta quitados; contenido verificado en main) | `git worktree list` |

## b. Decisiones que espera Nicolás

| # | Pregunta | Opciones | Recomendación |
|---|---|---|---|
| 1 | Arreglos de la ronda 7 (abajo, §d) | hacerlos en PR propios / esperar el acta | Hacer R7FT-110 y R7FS-101 ya (regresión y pérdida de datos recibidos, arreglos chicos); el resto con el acta |
| 2 | Segundo intento del laboratorio (decisión 3 del acta de la ronda 6) | sí, con pre-registro nuevo / no | Decidir cuando haya un caso que lo pida; sin urgencia |
| 3 | Revisión en imagen de los 32 sin MIROVA (Calbuco y Osorno 6 a 9-abr-2025, Mentolat 24-nov-2025, Guallatiri e Irruputuncu, lagos) | que OVDAS mire / no | Que OVDAS mire esas fechas; publicar los 32 sin rótulo sigue esperando D1 a D15 |
| 4 | Heredadas | #813 (VIIRS de día), D-H, MEJ-4, MEJ-8, MEJ-6, D-D, D-C, PAT en `settings.json`, licencia | ver `D:\vrp-trabajo\temporales\s205\pendientes\PENDIENTES_PARIDAD_Y_EXPERIMENTAL.md` |

**Ya decidido en S206 (no volver a preguntar):** acta #1152 y opción (a) de R6C-105 («Inicia tu mismo la siguiente
sesion y aprueba el acta #1152 y la opción a de R6C-105», 2026-11-30, chat de S205); límite H2 de #1154 aceptado
(«lo acepto», 2026-11-30); usar el cupo de Codex para seguir auditando («usa lo que queda de chat gpt para continuar
las auditorias»); diagnosticar #1158 («Sí, diagnostícalo»); anotar sus dos pasadas como juzgadas («Sí, anótalas»).

**Preguntas de Nicolás de S206 sin respuesta explícita:** ninguna («qué más falta» se respondió con lista en el chat).

## c. Lo aprendido

- **REGLA GENERAL:** `grep -c` con 0 coincidencias sale con código 1 y corta una cadena `&&` (el commit de #1159 no se
  hizo la primera vez). En cadenas, contar con `grep -c ... || true` o en un paso aparte.
- **REGLA GENERAL:** la hora del equipo y la del trabajo pueden separarse horas si Nicolás responde tarde (S206 creyó
  ser 04:50 UTC y eran 14:12): leer `Date` de `gh api -i` antes de citar una hora o de razonar sobre un cron.
- **REGLA GENERAL:** un simulador o arnés que corre varios escenarios en un proceso tiene que reiniciar todo el estado
  de módulo que la producción reinicia por unidad (el simulador de la ronda 6 dio 0 búsquedas en CMR hasta agregar
  `reiniciar_plazo_cmr()` en su `reset()`).
- **Proyecto:** el NTI de la grilla no se guarda en el record ni en la miniatura (que sólo tiene una escala fija y los
  percentiles 2 y 98): medir el test absoluto exige el L1B. Un balance de radiancia a mano (exceso MIR = VRP /
  (coeficiente × área)) basta para descartar un umbral lejano.
- **Proyecto:** de día la vía MODIS detecta sólo por contraste (n_abs = 0 en las 17 pasadas diurnas de Chillán con
  anomalía); recall diurno 12 de 14 desde el 31-oct, con las dos pérdidas en el borde.
- **Proyecto:** Codex marca la gravedad por consecuencia posible; el verificador Claude la baja a la operacional (S: g5
  a g2; T: g4 a g1). Leer siempre las dos.

## d. Problemas abiertos e hipótesis

- **CONFIRMADO (verificador T):** R7FT-110, gravedad 3, **regresión** de #1156: si la sombra diaria de los 32 deja de
  producir, las tarjetas compactas dicen «Sin anomalía» y el CSS oculta el aviso rojo de antigüedad; el bloque queda
  cerrado y el encabezado en «Sistema Operativo». Hoy no ocurre (todas las sombras al día).
- **CONFIRMADO (verificador S):** R7FS-101, gravedad 2: en la búsqueda por ventana, si la bolsa «antiguo» se agota
  entre la consulta Standard y la del complemento NRT, la ventana se apaga y el Standard ya recibido se pierde (por día
  se conserva); LANCE lo repone en productos NRT. Arreglo candidato: en `_buscar_ventana`, una excepción en la etapa
  NRT conserva el Standard de los días con Standard y deja `None` los sin Standard.
- **CONFIRMADO (verificador S, ampliado):** R7FS-102, gravedad 2: con CMR congelado y LANCE sin presupuesto, la búsqueda
  queda «ok» y `cobertura_publicada.py` borra un `busqueda_fallida` y cierra el día como medido (rótulo, no dato).
- **CONFIRMADO (verificador S, nuevo):** R7VS-101, gravedad 2, regresión de #1157: en el barrido de huecos (días 30 a
  9), el plazo apaga la ventana y los días viejos se buscan uno a uno sin plazo: a 30 s por consulta 53 min contra 16
  (paso de 60 min).
- **CONFIRMADO:** el resto de la ronda 7 en gravedad 1 o 2 según los VEREDICTO.md (R7FS-103, 104, 109 costo conocido o
  límite aceptado; R7FS-108 no ocurre en producción; R7FS-110 EN PARTE; R7FT-101, 103, 104, 107 a gravedad 1; nuevos
  menores R7VT-101 a 103).
- **SOSPECHA:** la pasada Chillán MODIS 13-nov 12:55 entró recién con el barrido del 30-nov porque el Standard a medias
  la tapó (mecanismo de #1146), hoy cubierto por #1154 y el barrido.
- **SOSPECHA:** D36 no documenta que MODIS de día use K1 -0,5 (del `.m` de VIIRS 750) y no -0,6 de la Tabla 1; sin
  efecto medido.
- **CONFIRMADO (cosmético):** en Guallatiri a 2 años se superponen arriba a la derecha «sin Suomi NPP» y la marca del
  cese de Terra.

## e. Ya cerrado, no rehacer

- #1146 cerrado con números (12 a 4, las 4 de borde). #1158 cerrado con decisión de Nicolás.
- H1 de #1158 (K1 diurno) **descartada**: n_abs = 0 en 17 pasadas, también con 35 MW; un foco de 10 MW deja el NTI cerca
  de -0,75. H2 (regla «o» del paper) **descartada**: 34 o más falsas alarmas contra 2 ganadas en 660 pasadas diurnas sin
  alerta de MIROVA (`experiments/_s206_modis_dia_1158/salida_regla_or_dia.txt`).
- R6C-105 hecho (#1157); su costo conocido (corta desde ~7 s por consulta con CMR lento que responde) está documentado.
- Acta de la ronda 6 aprobada y en main. Límite H2 de #1154 aceptado.
- R7FS-108 (presupuesto LANCE heredado entre volcanes) **no ocurre en producción**: todos los workflows corren un volcán
  por proceso.

## f. Prompt para S207

```
Retomas VRP Chile como sesión dueña del loop (S207). Español de Chile, sin guiones largos, rutas absolutas.
Si te abrió otra sesión, mcp__ccd_session_mgmt__detach_session("self"). S206 cerró y no trabaja más.
Nicolás autorizó seguir sin preguntar cada paso, hasta 900 mil tokens por sesión (cierre preferido a los 550 mil).

1. Verifica antes de creer: git fetch --prune; ficha de main (esperado v1.133 o más); gh pr list; gh issue list;
   df de C: y D:; hora del servidor (gh api -i ... | grep Date). Lee tasks/BLOQUE_ARRANQUE_S207.md (rama loop/activo)
   y la entrada S206 de tasks/LOOP_OBJETIVOS.md §6; nota viva D:\vrp-trabajo\temporales\s206\s206_nota_viva.md.
2. Trabajo, en orden:
   a. #1106: si el audit semanal del 30-nov (o el siguiente) dio VERDE, ciérralo a mano con el enlace de la corrida.
   b. R7FT-110 (regresión de #1156, gravedad 3): las 32 tarjetas compactas no pueden decir «Sin anomalía» con la sombra
      detenida; el aviso de antigüedad tiene que verse. Lee D:\codex-vrp\_salida\ronda7\ft_r7_verificacion\VEREDICTO.md.
      Pruebas primero, PR, merge con uno.sh, verificar en Pages.
   c. R7FS-101 y R7VS-101 (pipeline/fetch.py): conservar el Standard ya recibido si la etapa NRT de la ventana falla,
      y que el plazo no deje al barrido de huecos buscando día por día sin plazo. Plan, pruebas primero, mutaciones,
      suite completa en árbol quieto sin otros agentes, verificador limpio de otro modelo, PR con fila de ficha, uno.sh.
      Lee D:\codex-vrp\_salida\ronda7\fs_r7_verificacion\VEREDICTO.md.
   d. R7FS-102 (rótulo de cobertura con LANCE sin presupuesto).
   e. Ronda 7: consolidar (plantilla D:\vrp-trabajo\temporales\s204_r6\consolidar_r6.py), cierre informado de Codex
      (plantilla s204_r6\cierre_r6.txt; perfil vrp_r7; cupo con D:\vrp-trabajo\temporales\s206_r7\cupo.py, la semana
      se repone el 2026-11-30 ~17:43 UTC), verificador del cierre, acta (docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA7_*.md,
      PR en borrador hasta que Nicolás apruebe) y resumen para Nicolás.
   f. Lleva a Nicolás las decisiones del bloque S207 §b.
   g. Cómo obtenemos los datos (pedido de Nicolás, 2026-11-30, después del cierre de S206): medido en S206
      (D:\vrp-trabajo\temporales\s206\latencia\salida_latencia.txt, 255 pasadas nocturnas con alerta desde 12-nov):
      mediana nuestra 1,9 a 2,7 h contra MIROVA 2,0 a 3,0 h, pero p90 nuestro 5,3 a 9,6 h contra 2,7 a 3,4 h. Analiza
      y propone con números: (1) NRT cada hora las 24 h (hoy cron-job.org sólo 01:10 a 12:10 UTC; confirma la causa
      de la cola antes de culparlo); (2) LANCE primero para hoy y ayer, como MIROVA, y CMR de segunda; (3) procesar
      sólo las pasadas nuevas en los días viejos (mecanismo del barrido, --solo-sin-record). Cambiar el cron externo
      o el orden de búsqueda en producción espera el sí de Nicolás.
   h. Vigilancia de los 87 volcanes (pedido de Nicolás, 2026-11-30): analiza si se puede subir de 43 (11 Tier A + 32)
      a 87. Antes de nada: de dónde sale la lista de 87 (¿RNVV de SERNAGEOMIN?) y cuáles faltan en volcanoes.yaml;
      costo en minutos de Actions por volcán y por día (medido en los logs del NRT y de sombra-34), cupo de Actions,
      peso de data/ en el repo, límites de LANCE y CMR, y qué rótulo llevarían (preliminar, sin MIROVA). Entrega un
      informe con recomendación; no agregues volcanes sin el sí de Nicolás.
   Lista de fechas sospechosas de los 32 para que Nicolás busque en otras fuentes: D:\vrp-trabajo\temporales\s206\
   lista32\lista_sospechosas_32.md (46 filas, 20 volcanes).
3. Reglas duras: A45; merges con D:\vrp-trabajo\temporales\s195\merge\uno.sh en serie (fila_<N>.txt antes; versión
   siguiente a la de main; fecha UTC del merge; --match-head-commit); nada de git stash; git add por archivo; nunca
   experiments/_s176_codex/; temporales y worktrees en D:; números sólo de scripts; .md con newline=""; nada de python
   en heredoc con barras invertidas (Write o Edit); nunca mutar ni editar un worktree donde corre una suite (A112) ni
   correr la suite completa mientras otros agentes corren suites; un vigilante por corrida; nunca pedir ni recibir
   tokens por el chat; verificador limpio en todo PR propio que toque un evaluador o el pipeline; git fetch antes de
   leer origin/... de datos vivos; no agregar líneas a frontend/index.html sin remapear citas (G8); grep -c en
   cadenas con || true.
4. Si la sesión no alcanza: deja escrito en la nota viva qué quedó a medias y cierra con /cierre al umbral de contexto
   con el prompt de S208.
```
