# caminos.md: caminos por los que cada afirmación podría estar mal

Escrito ANTES de abrir ningún archivo citado, sólo a partir de los títulos, rutas y gravedades del encargo.
Verificador del frente E, S213. Base: main e956bd92364a2f460b7097304c1cad1003b9fc8d, loop fcca5106e906655bef75194ce1f3429c4a8586dd.

## 702 Saturación (ficha dice que sólo afecta a K; la vía MODIS pierde el píxel doblemente saturado)
- La ficha dice «no cambia lo publicado» en un sentido acotado (p. ej. sólo para el publicado vigente tras alguna adopción) y el auditor leyó la frase sin su calificativo.
- El flag de saturación se lee de otro lado (perfil YAML, no la constante), y en la vía el flag está apagado o el píxel doblemente saturado se recupera por la banda 21 (D21 «donde la 22 satura»).
- Las líneas citadas de mirova_v750_codigo.py describen otra cosa (p. ej. un valor NaN que luego se rellena) y el caller transforma el argumento antes de llegar ahí.
- process_modis.py:257 es camino de la guardia K y no de la vía; la vía no pasa por ahí.
- Que «pierde el píxel» sea cierto pero MIROVA también lo pierda (la vara es el código de MIROVA: perder el píxel sería fiel), así que no sería defecto sino paridad.
- D24 puede tener marca de la vía en otra línea que el auditor no vio (encabezado vs. cuerpo).
- Las líneas cambiaron entre commits (la copia local está en loop/activo, no en la base).
- «Pierde» sin medir: hay que ver si en datos reales hay píxeles doblemente saturados y qué pasa; sin eso es SOSPECHA.

## 701 Regla de reversión choca en 14 archivos
- «Revertir» se mide con git revert del PR de cada sensor contra la base, pero el conflicto depende de a qué commit se aplica (e956bd923 vs. main de hoy); la cifra 14/13/10 puede ser de otro commit.
- El conflicto de `git revert` con rerere o con -X no es el mismo que sin opciones; el instrumento puede contar archivos en conflicto de otra manera (archivos tocados vs. archivos en conflicto).
- La regla dice «limpio» refiriéndose a otra operación (revertir el flag en perfil, no el commit) y no choca.
- La reversión está SUSPENDIDA desde S192 (CLAUDE.md), así que la regla ya está degradada y el hallazgo sería irrelevante o ya anotado.
- El PR citado (#N) puede tener varios commits (merge vs. squash) y el revert correcto es -m 1 o el squash; con la forma equivocada choca de más.
- La línea 244 del borrador puede estar en un sitio distinto en e956bd923 (el rótulo dice que se midió en e956bd923).
- Medir con git en el checkout compartido altera índice/árbol: debe hacerse sin tocarlo (git merge-tree / worktree temporal prohibido): riesgo de que mi propia medición sea inválida.

## 703 R8FU-111 «se cierra con pruebas de #1177»: mutante NRT sobre NRT vivo
- El mutante puede no existir ya (arreglo posterior #1195/#1194 o R11FY-102 en paralelo cambió store.py).
- Las líneas 722-725 de store.py pueden ser otra cosa en la base (el auditor pudo mirar loop/activo o una copia distinta).
- NRT sobre NRT: reemplazar un NRT por otro NRT puede ser el comportamiento deseado (más nuevo gana) y la prueba lo cubre por otro test (nombre distinto).
- El acta cierra R8FU-111 con una condición distinta a la que el auditor leyó (líneas 84 vs. 106 se contradicen o son dos hallazgos).
- «Mutante vivo» exige correr la mutación; sin pytest permitido, el instrumento del auditor puede ser una lectura, no una medición: SIN DATO posible.
- Las pruebas pueden estar en otro archivo (test_store_*) y grep no encuentra todas (lección S212).

## 704 MEMORY.md da un estado viejo
- MEMORY.md ya se actualizó desde la medición (el archivo cambia cada sesión); mido el de hoy y el auditor medía el de ayer.
- «4 divergencias abiertas» puede referirse a otra cosa (abiertas = sin decisión, no total del catálogo de 19); catálogo con 19 incluye cerradas.
- «Aún no hay plan» de Codex: la línea está en MEMORY.md pero el enlace a project_plan_gpt_codex_auditoria.md puede decir que sí hay plan (S176); la línea sería un título desactualizado, no el estado.
- El 50 % de cierre: MEMORY.md línea citada puede ser un archivo de feedback fechado (histórico, rotulado «cambiada S167»), y CLAUDE.md global ya dice otro umbral; no es contradicción sino historia rotulada.
- CLAUDE.md:295 del proyecto: el CLAUDE.md del proyecto no llega a 295 líneas en mi copia; la cita puede ser a otro archivo (docs/MIROVA_DIVERGENCES.md u otro CLAUDE.md).
- El MEMORY.md está fuera del repo: no es verificable por un tercero con git; la vara es la copia en disco hoy.

## 705 Encabezados del catálogo contradicen su cuerpo
- Encabezado = estado a la fecha, cuerpo = historia con marcas «(historia)»; la regla A113 dice que se conserva el texto viejo con marca al inicio: el cuerpo contradice a propósito y está marcado, así que no es defecto.
- Cada línea citada (3430, 3436, 3563, 2885, 3196, 1677, 1898, 3523) puede haber corrido de lugar; son ocho citas, algunas pueden ser ciertas y otras no (CONFIRMADO EN PARTE).
- D33 «sin verificar para la vía»: puede haberse verificado en un documento aparte (D36).
- Líneas 102 y 173 de mirova_v750_codigo.py: pueden ser comentarios que ya dicen lo correcto.
- Gravedad 1: aun si es cierto, no tuerce una decisión.

## 706 A119 «son 5 hoy»
- La frase tiene fecha en su contexto inmediato («S151») y el auditor la leyó cortada: dice «S151: ... son 5 hoy» y «hoy» es S151, atribuido.
- El número puede haber sido rotulado ya en otra línea de CLAUDE.md o en CLAUDE_HISTORIA.
- El script scripts/calidad_referencia_mirova.py puede dar hoy otro número; si da 5, el hallazgo se debilita; si da otro, se fortalece.
- Línea 214 del CLAUDE.md puede no ser A119 en esta copia.

## 707 Revisiones condicionadas con disparador ya ocurrido y sin registro
- El registro existe en otro documento (bitácora tasks/LOOP_OBJETIVOS.md, un PR, un comentario) y el auditor no lo buscó; mi vara de «decisión de Nicolás» exige frase con hora.
- R8FU-105 tras #1185: #1185 puede no ser el disparador acordado (otro número de PR) o no estar mergeado en la base.
- R6 decisión 2: la condición puede aún no cumplirse (plazo no vencido).
- store.py:744-768 puede ser código que ya implementa la revisión (revisión hecha sin anotarla es otro hallazgo: menor).
- Hay que mirar el remoto (gh) y no el checkout local (regla 5): atrasado.

## 708 Acta ronda 9 dice ABIERTA R9FW-103, arreglado en #1180; AUDIT_S179 sin decisión 2
- El acta tiene una nota posterior en otra sección (addendum) que cierra R9FW-103, y el auditor leyó sólo la tabla.
- #1180 puede arreglar sólo parte de R9FW-103 (CONFIRMADO EN PARTE).
- scripts/cobertura_publicada.py:168 puede ser la evidencia de que se arregló; verificar que el arreglo está en la base e956bd923 y no es posterior.
- AUDIT_S179 línea 37: «Deja el plazo» puede estar anotado en otra parte (otra tabla o apéndice).
- Gravedad 1: documental.

## Caminos transversales
- Rama distinta: lo leído en el checkout (loop/activo) no es la base e956bd923 de main; usar git show <commit>:<ruta> o las instantáneas en D:\vrp-trabajo\temporales\s213-audit\main\ y \loop\.
- Instantáneas atrasadas o incompletas: verificar su hash contra el commit.
- Cita file:line desplazada por CRLF/LF o por edición posterior.
- Mi propia medición sin control positivo: cada recuento con grep necesita un patrón que sepa que existe.
- Disco C: con 5,5 GB libres: no crear nada grande.

---
sha256 del texto anterior a esta línea: 0c487b20f8ea8a3412e42c87cca4f9699bcf79a25448fa4ba59daedd4ee85027
Hora del servidor (UTC): 2026-12-06T11:42:35Z
