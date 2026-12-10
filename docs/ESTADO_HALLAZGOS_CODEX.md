# Estado de los hallazgos de Codex que siguen sin cerrar (rondas 2 a 11)

Escrito por S215 el 2026-12-08 sobre `origin/main` bedc49569. Es un documento de estado, no un acta: no decide nada,
ordena lo que las nueve actas de Codex ya decidieron y dice qué cambió después. [2026-12-08, S215: se agregaron
los 13 hallazgos de la ronda 12, cuya acta estaba propuesta, en una tabla aparte al final de «Lo que no
está cerrado»; los conteos siguen siendo de las rondas 2 a 11.] [2026-12-09, S216: Nicolás aprobó el acta de la
ronda 12 con todas las recomendaciones; los aceptados como límite pasan a LÍMITE.] [2026-12-09, S216: se cerraron con PR mergeados 11 hallazgos que esta tabla daba VIGENTES (R5FCD-107, R7FT-102, R8FV-110, R8FV-113 y R9FW-107 de las rondas 2 a 11; R12FZ-101, 112, 109, V201, 110 y 107 de la ronda 12): su estado empieza con «[2026-12-09, S216: CERRADO» y conserva el texto viejo, y tienen fila en «Cerrados después de su acta». Se agregaron los 8 hallazgos de la ronda 13, cuya acta está propuesta, en una tabla aparte. Conteos recalculados con `D:\vrp-trabajo\temporales\s216\acta13\contar_estado.py`.] [2026-12-10, S217: R13FAA-102, 106, 107 y 108 figuraban VIGENTES aunque sus arreglos ya estaban en `main` (#1257, #1256, #1258 y #1259; hallazgo R14FAB-112): su estado empieza ahora con «[2026-12-10, S217: CERRADO», conserva el texto viejo y tienen fila en «Cerrados después de su acta». Se agregaron los 12 hallazgos de la ronda 14, cuya acta está propuesta, en una tabla aparte: 4 cerrados por #1273, R14FAB-112 cerrado por el PR de esa acta y 7 VIGENTES (8 al verificar).] [2026-12-10, S217: Nicolás aprobó el acta de la ronda 14 con todas las recomendaciones; R14FAB-107 pasa a LÍMITE y la parte MODIS de R13FAA-102 (sin piso en la frontera del día) queda como LÍMITE (decisión 8); los que se arreglan con prueba siguen VIGENTES hasta su PR.]

## Por qué existe este documento

Entre el 17-nov y el 6-dic, 11 rondas de auditoría externa con Codex dejaron nueve actas aprobadas por Nicolás
(`docs/ACTA_CIERRE_AUDITORIA_CODEX_*.md`). Cada acta escribió el estado de sus hallazgos el día que se aprobó. Después
varios se arreglaron en PR posteriores y la fila siguió diciendo «ABIERTA»; otros quedaron «sin dueño». Quien lee una
sola acta no sabe qué sigue vivo. Este documento junta en una tabla lo que hoy NO está cerrado, con el archivo y la
línea de hoy, y en otra lo que se cerró después de su acta (esas filas llevan ahora, en su acta, una nota fechada
«[2026-12-08, S215: ...]» al inicio, con el texto viejo conservado: regla A113).

## Cómo se midió

Un script lee las nueve actas desde `origin/main`, saca cada fila de tabla que nombra un ID de hallazgo (y los párrafos
«Gravedad 1, sin acción»), anota el estado que la fila escribe, busca en `git log origin/main` los commits que nombran
el ID y en el código de hoy las líneas que lo citan. Para cada hallazgo no cerrado en su acta, la verificación manual
(leer el archivo que cita el auditor en el código de hoy, o buscar el commit que lo cerró) queda en un JSON con un
patrón de texto; el script busca ese patrón en `origin/main` y da la línea de hoy, así que ninguna línea se copió a
mano. Script, verificación y salidas (fuera del repo, como la evidencia de las actas):
`D:\vrp-trabajo\temporales\s215\s215-codex\inventario_hallazgos.py`, `verificacion_manual.json`,
`inventario_salida.txt`, `inventario_por_id.json` y `generar_estado.py` (arma las dos tablas de abajo).

**Conteo** (118 filas de tabla con ID en las 9 actas; 184 IDs distintos, algunos son el mismo hallazgo
con dos nombres, como `R8FU-106 = R8C-115`): ya cerrados en su propia acta, 52 IDs (contando los dos
nombres); **cerrados después del acta, 18**; y, contando una vez cada hallazgo, **13 VIGENTES**, **3
SIN DATO** y **69 LÍMITES** aceptados por Nicolás en el acta (límite declarado, deuda declarada o gravedad 1 sin
acción). [2026-12-09, S216: con los cierres de hoy, en las rondas 2 a 11: **cerrados después del acta, 23** (18 + 5); **8 VIGENTES**, **3 SIN DATO** y **69 LÍMITES**. Ronda 12 (13 hallazgos): 6 cerrados, 1 VIGENTE (R12FZ-105, latente) y 6 LÍMITES. Ronda 13 (8 hallazgos, acta propuesta): 8 VIGENTES. Salida del script: `D:\vrp-trabajo\temporales\s216\acta13\contar_estado_salida.txt`; el mismo script sobre el documento de `origin/main` `50ad8b8ea` da los conteos viejos (13, 3, 69 y 18; `control_origin_main.txt`).] [2026-12-10, S217: rondas 2 a 11 sin cambio. Ronda 13 (8 hallazgos, acta aprobada): 4 cerrados después del acta (102 sólo en VIIRS, ver su fila), 4 LÍMITES y 0 VIGENTES. Ronda 14 (12 hallazgos, acta propuesta): 4 cerrados por #1273 antes del acta, 1 (R14FAB-112) cerrado por el PR del acta y 7 VIGENTES. Conteos de la ronda 14 en `D:\vrp-trabajo\temporales\s217\acta14\contar_r14_salida.txt`.] [2026-12-10, S217: con el acta de la ronda 14 aprobada: 4 cerrados por #1273, 1 (R14FAB-112) cerrado por el PR del acta, 1 LÍMITE (R14FAB-107) y 6 VIGENTES hasta su PR (101, 103, 104, 105, 106 y 111).]

Clases: **CERRADO**, con PR y commit; **VIGENTE**, el mecanismo sigue en el código de hoy (se cita archivo:línea);
**LÍMITE**, aceptado por Nicolás en su acta, no se toca; **SIN DATO**, ni el código ni los datos a mano dicen si sigue.

## Lo que no está cerrado

[2026-12-09, S216: las filas cuyo estado empieza con «[2026-12-09, S216: CERRADO» se cerraron hoy; siguen aquí con su texto viejo y están también en «Cerrados después de su acta».] Primero los VIGENTES, después SIN DATO y LÍMITE. «Gravedad» es la del verificador limpio en el registro de cada ronda (1 a 3); en las que el acta
deja como gravedad 1 sin acción, la del acta. **A45** marca lo que para arreglarse pide tocar `pipeline/process_*.py`, `pipeline/store.py` o
`pipeline/profiles/mirova_equivalent.yaml` (tag defensivo y sí explícito de Nicolás). En los LÍMITES no se re-verificó
el código línea por línea salvo que la fila dé una línea de hoy: el acta ya los aceptó.

| ID | Ronda | Qué es, para el operador | Gravedad | Estado | Archivo:línea de hoy | Propuesta |
|---|---|---|---|---|---|---|
| R5FB-105 | 5 | El botón CSV de un volcán no trae por qué una escena quedó vacía ni la marca de preliminar. | 2 | VIGENTE | `frontend/index.html:6250` | arreglar con prueba (sólo display; agregar motivo_vacio y preliminar al final de las columnas) |
| R5FB-106 | 5 | En el mapa general, el globo de un volcán preliminar no dice que es preliminar. | 2 | VIGENTE | `frontend/index.html:5737` | arreglar antes de publicar los 42 sin rótulo (decisión ya tomada en el acta) |
| R5FCD-107 | 5 | La auditoría semanal no avisa si Láscar, Isluga o Lastarria caen bajo la banda de magnitud, por una excepción de 2026-09 que ya no hace falta. | 2 | [2026-12-09, S216: CERRADO en #1240 (3d91f3e92, cab4d0e76): la semanal ya no exceptúa a Láscar, Isluga y Lastarria de la banda de magnitud] VIGENTE | `scripts/auto_audit_weekly.py:145` | arreglar con prueba: el acta pedía quitarla al tocar la semanal, y el archivo cambió 5 veces desde entonces (entre ellas #1184 y #1186) sin quitarla |
| R7FT-102 (= R7C-103) | 7 | Si falla la historia de un preliminar, la página dice «se reintenta en un minuto», pero nada lo reintenta hasta que cambien los datos o el operador toque la vista. | 2 | [2026-12-09, S216: CERRADO en #1239 (87330639f, 4099b4878): el aviso de historia fallida ya no promete un reintento que no ocurre] VIGENTE | `frontend/historia_34.js:60` | arreglar con prueba (sólo display) o cambiar el texto |
| R7FT-105 (= R7C-104) | 7 | Tres módulos del tablero (descargas, grilla de preliminares, historia) pueden alterar datos visibles sin que sus pruebas lo noten. | 2 | VIGENTE | `frontend/descargas.js:42` | arreglar con prueba (sólo pruebas); evidencia: ningún commit toca esos módulos ni sus pruebas desde el cierre de la ronda 7 (1d4cb57a4); mutantes no re-corridos |
| R7VT-101 (= R7C-106) | 7 | Si el operador pide un período viejo, el gráfico inicial muestra la ventana corta y la anomalía queda a un clic (la tabla sí la muestra). | 2 | VIGENTE | `frontend/vista_grafico.js:8` | aceptar como límite (cosmético, decisión 4 del acta r7) |
| R8FU-118 (= R8C-120) | 8 | Una lección vieja (S12) dice que pasar de NRT a Standard cambia menos de 1 %, y puede dar vuelta una alerta. | 2 | VIGENTE | `tasks/lessons.md:428` | arreglar en un PR de documentos (nota fechada en tasks/lessons.md, como pedía la decisión 5 del acta r8); sin código |
| R8FV-104 (= R8C-102) | 8 | El record MODIS no dice qué píxeles tenían la banda 22 saturada, así que no se puede medir cuánto pesa la fusión con la 21. | 2 | VIGENTE | `pipeline/mirova_v750_codigo.py:1085` | arreglar con prueba (diagnóstico, sin efecto en la detección); el lector process_modis.py deja la saturación en NaN, así que guardar la máscara lo toca **A45** |
| R8FV-108 (= R8C-103) | 8 | Donde la banda 22 satura se usa la 21; un salto entre las dos bandas pasa al contraste y al VRP (es la L21ok de MIROVA, D21). | 2 | VIGENTE | `pipeline/process_modis.py:345` | aceptar como límite (es el método de MIROVA); medir con R8FV-104 **A45** |
| R8FV-110 (= R8C-105) | 8 | Si el píxel del foco pierde las dos bandas MIR (lava muy caliente) pero el cráter sigue evaluable, la escena puede salir 0 MW como si fuera tranquila; queda sólo la marca px_mir_hueco_crater. | 2 | [2026-12-09, S216: CERRADO en #1250 (32078b03b, d736c1830, 0b6a7c026, dfbfd30f0): el tablero rotula «Cráter no medido» cuando falta una banda MIR sobre el cráter, también en el nivel del volcán; la vía no cambia] VIGENTE | `pipeline/mirova_v750_codigo.py:938` | pedir decisión a Nicolás: marcar como no medida (cambia la vía; MIROVA perdería igual el píxel) |
| R8FV-113 (= R8C-107) | 8 | Ninguna prueba fija los números del detector de día: cambiar K1 diurno de -0,5 a -0,6 no hace fallar ninguna. | 2 | [2026-12-09, S216: CERRADO en #1238 (ecbdda706, 71e8c1640): una prueba fija los números del detector de día y de noche; el corte de reflejo de 12° quedó sin fijar y es R13FAA-106] VIGENTE | `pipeline/mirova_v750_codigo.py:564` | arreglar con prueba (sólo pruebas) |
| R9FW-107 | 9 | Si LANCE cambia el formato de sus ítems, el respaldo se vacía sin dejar falla de cobertura (sólo un mensaje en el log). | 2 | [2026-12-09, S216: CERRADO en #1241 (b4d107884, c291292d0) y su seguimiento #1249 (f833f404c): si LANCE responde y no se lee ningún ítem, o responde con una forma rara, queda falla de cobertura; un ítem roto suelto entre legibles sigue saltándose y es R13FAA-101] VIGENTE | `pipeline/fetch.py:1457` | arreglar con prueba (registrar falla cuando todos los ítems son ilegibles); toca fetch.py, no A45 |
| R9FW-111 | 9 | Si el paso del NRT falla o se corta por tiempo, lo ya procesado en esa corrida no se publica (el paso Commit corre sólo si todo salió bien); la corrida siguiente (2 h) lo rehace. | 2 | VIGENTE | `.github/workflows/nrt.yml:403` | aceptar como límite (deuda declarada, decisión 5 del acta r9) |
| R4FD-110 | 4 | Al relanzar una corrida del laboratorio, la resubida de artefactos podría fallar (depende de GitHub). | 2 | SIN DATO | `.github/workflows/reproc-s196-lab-piso.yml:198` | aceptar como límite: es del laboratorio, no de producción |
| R8FV-112 (= R8C-106) | 8 | Tres publicaciones diurnas de Chillán tienen 0 MW en la referencia de MIROVA; desacuerdo parejo en el borde del umbral. | 2 | SIN DATO | no re-verificado | aceptar como límite (no hay defecto de código demostrado; decisión 6 del acta r8) |
| R8FV-115 (= R8C-108) | 8 | En una pasada diurna compartida, nuestra potencia fue 5,88 veces la de MIROVA; causa sin medir. | 2 | SIN DATO | no re-verificado | aceptar como límite (decisión 6 del acta r8) |
| F1V-115 | 2 y 3 | Que descartar píxeles saturados no pierde alertas está afirmado sin prueba citable (método K, hoy la guardia). | 3 | LÍMITE | no re-verificado | aceptar como límite (ya en la ficha, #1117); medir cuando haya L1B saturados |
| R3F3-104 (= C2-V201) | 2 y 3 | 23 noches viejas se ven tranquilas aunque el cráter no se pudo mirar; ninguna es protegida. | 3 | LÍMITE | no re-verificado; el auditor citó `pipeline/mirova_v750_codigo.py` | aceptar como límite (ficha y D36, #1117); reprocesar sólo si Nicolás lo pide **A45** |
| R10FX-102 | 10 | La vigilancia de los 42 mide frescura (48 h por familia de sensor), no un censo de días. | 2 | LÍMITE | `scripts/vigilar_sombra_34.py:107` | aceptar: en parte cerrado por #1204 (por familia) y #1215 (barrido de huecos de la sombra) |
| R10FX-106 | 10 | Una sobrepublicación que comparten la vía y K no la alarma ninguna capa (regla diferencial). | 2 | LÍMITE | `scripts/vigilancia_guardia_modis.py:631` | aceptar (deuda declarada, decisión 4 del acta r10) |
| R10FX-107 | 10 | La guardia podría quedar verde sin un solo par posterior al encendido (latente: hay pares en los tres sensores). | 2 | LÍMITE | `scripts/vigilancia_guardia_modis.py:631` | aceptar (deuda declarada, decisión 4 del acta r10) |
| R10FX-103 | 10 | El aviso preventivo del token ausente sale verde y no abre issue. | 1 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/nrt-healthcheck.yml`, `.github/workflows/sombra-34.yml`, `scripts/token_edad.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R10FX-104 | 10 | OSF con los proyectos presentes pero sin logs se interpreta sin novedades. | 1 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/vigilar-osf-mirova.yml`, `scripts/vigilar_osf_mirova.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R10FX-109 | 10 | Guardia y semanal resuelven distinto una contradicción entre tabla y OCR. | 1 | LÍMITE | no re-verificado; el auditor citó `scripts/auto_audit_weekly.py`, `scripts/clase_mirova.py`, `scripts/vigilancia_sombra.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R10FX-111 | 10 | Las dos publicaciones compartidas con K en negativo limpio son alertas mínimas de MIROVA, no RUTINA. | 1 | LÍMITE | no re-verificado; el auditor citó `scripts/banco_paridad.py`, `scripts/vigilancia_guardia_viirs.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R10FX-V201 | 10 | Las dos sobrepublicaciones que la guardia VIIRS 375 sí cuenta también son alertas mínimas de MIROVA. | 1 | LÍMITE | sin cita de código | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-101 | 11 | La caché avala un 401 sin transferencia buena en la corrida. | 1 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-104 | 11 | Un record inválido resuelve la deuda de cobertura aunque no sea una medición. | 1 | LÍMITE | no re-verificado; el auditor citó `scripts/auto_audit_weekly.py`, `scripts/cobertura_publicada.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-105 | 11 | standard_alternativo queda guardado sin un consumidor de revisión propio. | 1 | LÍMITE | no re-verificado; el auditor citó `frontend/kmz_pixeles.js`, `pipeline/store.py`, `scripts/banco_paridad.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-106 | 11 | LANCE deduplica por minuto pero confía la fecha de cada ítem al servidor. | 1 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py`, `pipeline/lance_respaldo.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-107 | 11 | Fuera de la ventana NRT el barrido no reconsidera un Standard compatible. | 1 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/barrido-huecos.yml`, `pipeline/fetch.py`, `scripts/run_pipeline.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-108 | 11 | Las pruebas dejan cambiar la clave diagnóstica de magnitud del alternativo. | 1 | LÍMITE | no re-verificado; el auditor citó `pipeline/store.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-109 | 11 | El insumo histórico no conserva la posición que decide la publicación. | 1 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R11FY-V202 | 11 | Un NRT medido sin alerta que llega a reemplazarse por un Standard no medido pasa de «medida, sin anomalía» a «escena sin datos»; ocurrencia SIN DATO. | 1 | LÍMITE | sin cita de código | aceptar como límite (gravedad 1, sin acción en el acta) |
| R4FA-101 | 4 | La falta de geolocalización y los errores de lectura desaparecen del resumen del reintento. | 2 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/nrt-retry.yml`, `.github/workflows/nrt.yml`, `pipeline/fetch.py`, `scripts/reintento_cobertura_nrt.py`, `scripts/run_pipeline.py` | aceptar como límite (aceptado en el acta) |
| R4FA-102 | 4 | Un artefacto parcial sano se interpreta como cobertura sin fallas. | 2 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/nrt-retry.yml`, `.github/workflows/nrt.yml`, `scripts/reintento_cobertura_nrt.py` | aceptar como límite (aceptado en el acta) |
| R4FA-104 | 4 | Un corte antes del final deja las fallas sólo en memoria y ningún JSON de cobertura. | 2 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/nrt-retry.yml`, `.github/workflows/nrt.yml`, `pipeline/fetch.py`, `scripts/run_pipeline.py` | aceptar como límite (aceptado en el acta) |
| R4FA-107 | 4 | Un producto estándar parcial corta la búsqueda de otras pasadas NRT del día. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py` | aceptar como límite (aceptado en el acta) |
| R4FA-V201 | 4 | Un corte del paso del NRT bota también los records ya procesados en ese trabajo. | 2 | LÍMITE | sin cita de código | aceptar como límite (aceptado en el acta) |
| R4FB-101 | 4 | Una excepción al calcular la miniatura deja la pasada sin record. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/mirova_v750_codigo.py`, `scripts/run_pipeline.py` | aceptar como límite (aceptado en el acta) |
| R4FB-102 | 4 | El mismo gránulo no garantiza que imagen y record sean la misma versión de procesamiento. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/miniaturas.py`, `pipeline/store.py`, `scripts/run_pipeline.py` | aceptar como límite (aceptado en el acta) |
| R4FB-107 | 4 | Un record borrado puede seguir publicándose desde un índice anterior. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html`, `frontend/miniaturas.js` | aceptar como límite (aceptado en el acta) |
| R4FC-101 | 4 | Una falla del anexo temprano D-9 cambia el veredicto y retira el flag de una protegida. | 2 | LÍMITE | no re-verificado; el auditor citó `scripts/auto_audit_weekly.py` | aceptar como límite (aceptado en el acta) |
| R4FC-102 | 4 | La comparación no persiste la lectura decidida si falla su sección alternativa. | 2 | LÍMITE | no re-verificado; el auditor citó `scripts/comparacion_via_k.py` | aceptar como límite (aceptado en el acta) |
| R4FEF-102 | 4 | La saturación se avisa en tabla y evolución, pero desaparece del panel y del minigráfico principal. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html`, `frontend/miniaturas.js` | aceptar como límite (aceptado en el acta) |
| R4FEF-103 | 4 | El minigráfico de index pierde el cráter no medido y lo resume como sin detecciones. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html` | aceptar como límite (aceptado en el acta) |
| R4FEF-104 | 4 | Una potencia sin fondo se presenta como potencia normal en tarjeta y evolución. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html` | aceptar como límite (aceptado en el acta) |
| R4FEF-105 | 4 | Comparación convierte una falla de carga en una comparación vacía e inventa n=1. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/comparacion.html` | aceptar como límite (aceptado en el acta) |
| R4FEF-108 | 4 | Index interpreta la referencia MIROVA que no cargó como un falso positivo nuestro. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html` | aceptar como límite (aceptado en el acta) |
| R4FEF-111 | 4 | Si falta el record, la miniatura salta el filtro de distancia y cambia la potencia publicada. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html`, `frontend/miniaturas.js` | aceptar como límite (aceptado en el acta) |
| R4FEF-112 | 4 | El refresco carga MIROVA nuevo, pero no redibuja si no cambió updated de nuestros datos. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html` | aceptar como límite (aceptado en el acta) |
| R4FEF-114 | 4 | El título Sin anomalía permanece después de una semana sin observaciones. | 2 | LÍMITE | no re-verificado; el auditor citó `frontend/index.html` | aceptar como límite (aceptado en el acta) |
| R4FD-104 | 4 | La recolección borra incidencias y el punto hasta donde llegó el reproceso. | 2 | LÍMITE | no re-verificado; el auditor citó `scripts/reproc_brazos.py`, `scripts/unir_trozos_ab.py` | aceptar como límite (aceptado en el acta) |
| R4FD-V202 | 4 | Un brazo caído un día no deja rastro durable. | 2 | LÍMITE | sin cita de código | aceptar como límite (aceptado en el acta) |
| R4FD-108 | 4 | Cero unidades NHI pareadas provoca una excepción en vez de SIN PODER. | 2 | LÍMITE | no re-verificado; el auditor citó `experiments/_s194_lab_zona_a/evaluar.py`, `experiments/_s196_lab_piso/evaluar.py` | aceptar como límite (aceptado en el acta) |
| R4FD-111 | 4 | La calibración exige el JSON de Cordón Caulle aunque el preregistro permite excluirlo. | 2 | LÍMITE | no re-verificado; el auditor citó `experiments/_s194_lab_zona_a/evaluar.py`, `experiments/_s196_lab_piso/PREREGISTRO.md`, `experiments/_s196_lab_piso/evaluar.py`, `scripts/banco_paridad.py` | aceptar como límite (aceptado en el acta) |
| R4C-V201 | 4 | La copia no es una exportación completa: la suite no puede certificar main. | 2 | LÍMITE | sin cita de código | aceptar como límite (aceptado en el acta) |
| R5C-106 | 5 | La unión no liga los trabajos del último intento al commit de la rama leída. | 2 | LÍMITE | no re-verificado; el auditor citó `.github/workflows/reproc-s196-lab-piso.yml` | aceptar como límite (aceptado en el acta) |
| R5FA-106 | 5 | Las cuentas agregadas no detectan que producción alerta en otra noche. | 2 | LÍMITE | no re-verificado; el auditor citó `experiments/_s196_lab_piso/evaluar.py` | aceptar como límite (aceptado en el acta) |
| R5FA-107 | 5 | El fin sellado y los hashes identifican una muestra, pero no la fijan. | 2 | LÍMITE | no re-verificado; el auditor citó `experiments/_s196_lab_piso/evaluar.py` | aceptar como límite (aceptado en el acta) |
| R5FA-109 | 5 | Sobreviven mutaciones de coordenadas y de dos clases de fuga. | 2 | LÍMITE | no re-verificado | aceptar como límite (aceptado en el acta) |
| R5FB-102 | 5 | San Pedro tiene historia con la grilla anterior a S190; sólo un record cambia de lado de los 5 km. | 2 | LÍMITE | no re-verificado; el auditor citó `experiments/_s190_coordenadas/INFORME.md`, `frontend/index.html`, `pipeline/grillas_mirova.yaml` | aceptar; reprocesar San Pedro si se publican los 34 (en S215 corre un reproceso de San Pedro: SIN DATO de su efecto) |
| R5FCD-101 | 5 | Pareo muchos a muchos oculta una protegida o fabrica candidata a reversión. | 2 | LÍMITE | no re-verificado; el auditor citó `scripts/auto_audit_weekly.py`, `scripts/vigilancia_guardia_modis.py`, `scripts/vigilancia_sombra.py` | aceptar como límite (aceptado en el acta) |
| R5FCD-102 | 5 | La frescura tolera tres días sin guardia y no verifica ejecución diaria. | 2 | LÍMITE | no re-verificado; el auditor citó `scripts/vigilancia_guardia_modis.py`, `scripts/vigilancia_sombra.py` | aceptar como límite (aceptado en el acta) |
| R5FCD-104 | 5 | MODIS mezcla día y noche y confunde muestreo incompleto con razón de magnitud. | 2 | LÍMITE | no re-verificado; el auditor citó `scripts/auto_audit_weekly.py` | aceptar como límite (aceptado en el acta) |
| R5FCD-V202 | 5 | La protegida callada el día del revert no llega a la lista semanal. | 2 | LÍMITE | sin cita de código | aceptar como límite (aceptado en el acta) |
| R6C-102 | 6 | El presupuesto reciente puede cortar consultas de hoy y separar L1B de geolocalización. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py`, `pipeline/lance_respaldo.py` | aceptar como límite (aceptado en el acta) |
| R6C-103 | 6 | Quince minutos de presupuesto no son un plazo total de red. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/lance_respaldo.py` | aceptar como límite (aceptado en el acta) |
| R6C-109 | 6 | Un doble fallo transitorio sigue apagando también el respaldo de hoy. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py`, `pipeline/lance_respaldo.py` | aceptar como límite (aceptado en el acta) |
| R6C-101 (= R6FN-102) | 6 | La vara sellada del laboratorio contra NHI todavía carga MODIS de día; no afecta producción. | 2 | LÍMITE | no re-verificado; el auditor citó `experiments/_s194_lab_zona_a/evaluar.py`, `experiments/_s196_lab_piso/RESULTADO_NHI_S203.md`, `scripts/auto_audit_weekly.py` | pedir decisión a Nicolás: ¿hay segundo intento del laboratorio? (decisión 3 del acta r6, abierta) |
| R7FS-103 (= R7C-110) | 7 | El plazo de red puede cortar un CMR sano pero lento; queda falla de cobertura y la corrida siguiente recupera. | 2 | LÍMITE | `pipeline/fetch.py:1263` | aceptar (decisión 2 del acta r7) |
| R7FS-109 (= R7C-108) | 7 | El plazo no interrumpe una consulta en curso ni cubre autenticación y descarga. | 2 | LÍMITE | `pipeline/fetch.py:1263` | aceptar (decisión 2 del acta r7) |
| R8FU-105 (= R8C-114) | 8 | El JSON no guarda la potencia NRT que el Standard corrigió; git la conserva (5.211 de 5.211). | 3 | LÍMITE | `pipeline/store.py:780` | ya revisado (#1221): aceptado como límite; se reabre si se reescribe la historia del repo |
| R8FU-109 (= R8C-116) | 8 | La «primera aparición» de una pasada puede ser días anterior a su primera alerta (semántica declarada). | 2 | LÍMITE | `pipeline/store.py:711` | aceptar |
| R8FU-117 (= R8C-119) | 8 | La alerta de 16,45 MW nacida con el Standard no cuenta como publicación falsa en el banco (métrica por noche). | 2 | LÍMITE | `scripts/banco_paridad.py:350` | aceptar (métrica declarada) |
| R8FV-109 (= R8FV-V201, R8C-104, R8C-109) | 8 | K1 diurno -0,5 del .m de VIIRS 750 contra -0,6 de la Tabla 1 de MODIS. | 2 | LÍMITE | no re-verificado; el auditor citó `pipeline/mirova_v750_codigo.py`, `pipeline/process_modis.py`, `pipeline/profile.py` | aceptar (D36, #1168) |
| R8FV-V202 (= R8C-110) | 8 | MIROVA publica calor que la vía anula por reflejo bajo 12°. | 2 | LÍMITE | sin cita de código | aceptar (D36) |
| R8C-122 | 8 | Una alerta NRT (aunque fuera falsa) seguida sólo de un Standard no medido queda publicada hasta un Standard medido o un overwrite. | 1 | LÍMITE | `pipeline/store.py:734` | aceptar (decisión 2 del acta r8) |
| R8C-V202 | 8 | 20 NRT MODIS Aqua del 2026-11-23 quedaron sin su Standard. | 1 | LÍMITE | sin cita de código | aceptar (decisión 7 del acta r8) |
| R9FW-108 | 9 | La vigilancia por plataforma no ve una pérdida parcial de un solo volcán. | 2 | LÍMITE | `scripts/vigilar_plataformas.py:342` | aceptar (límite de alcance) |
| R9FW-104 | 9 | L1B y GEO se parean por texto ISO exacto, no por instante. | 1 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R9FW-105 | 9 | Una version parcial impide buscar pasadas exclusivas de versiones inferiores. | 1 | LÍMITE | no re-verificado; el auditor citó `pipeline/fetch.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R9FW-106 | 9 | Rango invertido termina verde sin buscar nada y declara cobertura completa. | 1 | LÍMITE | no re-verificado; el auditor citó `scripts/run_pipeline.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R9FW-112 | 9 | El monitor dice que Terra sigue entregando usando records anteriores al cese. | 1 | LÍMITE | no re-verificado; el auditor citó `scripts/vigilar_plataformas.py` | aceptar como límite (gravedad 1, sin acción en el acta) |
| R9FW-V201 | 9 | La no medida por geolocalización de fetch se publica sin minuto y el record no la borra. | 1 | LÍMITE | sin cita de código | aceptar como límite (gravedad 1, sin acción en el acta) |

### Ronda 12 (acta aprobada el 2026-12-09)

Agregada por S215 el 2026-12-08 desde `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA12_2026-12-08.md`, que Nicolás aprobó el
2026-12-09 [S216; antes decía que ninguna fila era LÍMITE porque faltaba su sí]: los aceptados como límite (decisión 6)
son LÍMITE y los que se arreglan siguen VIGENTES hasta su PR. No
entran en los conteos de arriba, que son de las rondas 2 a 11. Gravedad del verificador limpio
(`D:\vrp-trabajo\temporales\s215\verif_r12\VEREDICTO.md`); las líneas son las que citó el auditor sobre `af8fd6368`, y
el código no cambió hasta `a1d095530` (`D:\vrp-trabajo\temporales\s215\s215-acta-r12\contar_r12_salida.txt`).

| ID | Ronda | Qué es, para el operador | Gravedad | Estado | Archivo:línea de hoy | Propuesta |
|---|---|---|---|---|---|---|
| R12FZ-101 | 12 | Si alguien corre el inventario de alertas perdidas con una carpeta del antes mal escrita, dice «0 pérdidas» sin mirar (los workflows usan una referencia de git y no pasan por ahí). | 2 | [2026-12-09, S216: CERRADO en #1244 (2c64f2cfc, 1961efa06): el inventario sale con 2 si no puede leer el antes; antes y después idénticos e inválidos todavía dan 0 y es R13FAA-107] VIGENTE | `scripts/inventario_alertas_reemplazo.py:268` | arreglar con prueba: salir con 2 si no puede leer el antes (decisión 1 del acta r12, aprobada) |
| R12FZ-112 | 12 | Un JSON del antes con esquema inválido se cuenta como archivo nuevo: 0 pérdidas (hoy los 119 archivos de `main` son válidos). | 2 | [2026-12-09, S216: CERRADO en #1244 (2c64f2cfc): un JSON del antes o del después con esquema inválido da código 2] VIGENTE | `scripts/inventario_alertas_reemplazo.py:253` | arreglar con prueba junto al 101 (decisión 1 del acta r12, aprobada) |
| R12FZ-V201 | 12 | `reproc-chunked.yml` deja reescribir la carpeta publicada de los 42 y empujar a `main` sin el inventario (sólo por despacho manual). | 2 | [2026-12-09, S216: CERRADO en #1245 (07a5dc7ec): `reproc-chunked.yml` rehúsa toda carpeta publicada que vigila el inventario; un `data_subdir` absoluto es R13FAA-104] VIGENTE | `.github/workflows/reproc-chunked.yml:96` | arreglar con prueba: rehusar toda carpeta publicada (decisión 2 del acta r12, aprobada) |
| R12FZ-110 | 12 | Un cambio sólo del OCR de MIROVA tarda en verse en el tablero hasta el siguiente cambio del consolidado (3 de 72 commits desde el 1-nov, 0,84 h de mediana). | 2 | [2026-12-09, S216: CERRADO en #1246 (7be6229ce, 2a18e5d3b): el sync regenera los JSON del tablero también cuando cambia sólo el OCR; #1252 (eeba9114b) deja al sync como único escritor del OCR; un rebuild fallido es R13FAA-108] VIGENTE | `scripts/sync_mirova_csv.sh:95` | arreglar con prueba: regenerar también con `ocr_changed` (decisión 3 del acta r12, aprobada) |
| R12FZ-105 | 12 | Un Standard con la potencia del cúmulo en 0 podría apagar una alerta NRT en el tablero; latente, 0 casos, xfail estricta V1197-02. | 2 | VIGENTE | `pipeline/store.py:758` | dejar latente (decisión 7 del acta r12, aprobada); cerrarlo es **A45** |
| R12FZ-102 | 12 | Un volcán sin filas de un sensor en la copia de MIROVA dice «sin publicación», no «aún no llega» (los 11 Tier A tienen filas de los tres). | 2 | LÍMITE | `frontend/index.html:1868` | aceptar como límite, ya declarado en #1224 (decisión 6 del acta r12, aprobada) |
| R12FZ-103 | 12 | Con LAADS callado, cada fecha del NRT gasta de nuevo los 4 intentos de descarga; cuesta tiempo, no alertas. | 2 | LÍMITE | `pipeline/fetch.py:440` | aceptar como límite: el reinicio por fecha es a propósito (decisión 6 del acta r12, aprobada) |
| R12FZ-104 | 12 | La poda del sitio toma un comentario como uso de una carpeta y no ve rutas armadas por código; hoy retiene 0,44 MB y no hay rutas armadas. | 2 | LÍMITE | `scripts/podar_sitio_pages.py:29` | aceptar como límite (decisión 6 del acta r12, aprobada) |
| R12FZ-106 | 12 | Si falla el commit de la sombra de un volcán, su cobertura no se publica esa vez; la sombra reintenta 8 días. | 2 | LÍMITE | `scripts/cobertura_sombra_34.py:70` | aceptar como límite, declarado en #1207 (decisión 6 del acta r12, aprobada) |
| R12FZ-107 | 12 | El aviso de pasadas no medidas de los preliminares dice que no tienen barrido de huecos, y desde #1215 lo tienen. | 1 | [2026-12-09, S216: CERRADO en #1247 (9d39a299f, 343abf83a, 67e676333): el aviso de los preliminares dice que tienen barrido de huecos de 9 a 30 días atrás] VIGENTE | `frontend/cobertura.js:145` | arreglar el texto con prueba (decisión 4 del acta r12, aprobada) |
| R12FZ-109 | 12 | Ninguna prueba nota si el inventario deja de mirar la potencia del cúmulo que publica el tablero (mutante M13 vivo). | 1 | [2026-12-09, S216: CERRADO en #1244 (2c64f2cfc): el prefiltro del inventario ve la misma potencia que el tablero y una prueba mata el mutante M13] VIGENTE | `tests/test_inventario_alertas_reemplazo_s214.py:68` | agregar la prueba que mata M13 (decisión 5 del acta r12, aprobada) |
| R12FZ-108 | 12 | El aviso de noches faltantes calla si una plataforma no trae ángulo cenital; hoy todos los records lo traen. | 1 | LÍMITE | `scripts/cobertura_publicada.py:258` | aceptar como límite (decisión 6 del acta r12, aprobada) |
| R12FZ-111 | 12 | Un despacho manual en la franja del disparador externo cierra la alerta del vigía hasta el chequeo siguiente. | 1 | LÍMITE | `scripts/nrt_monitor_decision.js:164` | aceptar como límite y declarar la excepción en la ficha (decisión 6 del acta r12, aprobada) |

### Ronda 13 (acta aprobada el 2026-12-09)

Agregada por S216 el 2026-12-09 desde `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA13_2026-12-09.md`, que Nicolás aprobó el 2026-12-09 con todas las recomendaciones [antes decía que esperaba su sí y que todas las filas eran VIGENTES]: 101, 103, 104 y 105 son LÍMITE; 102, 106, 107 y 108 siguen VIGENTES hasta su PR. [2026-12-10, S217: los cuatro ya tienen su PR mergeado (#1257, #1256, #1258 y #1259) y están CERRADOS; 102 sólo en VIIRS.] No entran en los conteos de las rondas 2 a 11. Gravedad del verificador limpio (`D:\vrp-trabajo\temporales\s216\verif_r13\VEREDICTO.md`); ninguna llega a 3. Las líneas son las de `origin/main` `50ad8b8ea`, dadas por `contar_estado.py` a partir de un patrón del código; el código no cambió desde la copia auditada `4accd1870` (`contar_r13_salida.txt`). Ninguna pide A45.

| ID | Ronda | Qué es, para el operador | Gravedad | Estado | Archivo:línea de hoy | Propuesta |
|---|---|---|---|---|---|---|
| R13FAA-102 | 13 | Un record VIIRS diurno antiguo de cualquier volcán (por ejemplo, de un reproceso con el día encendido) adelanta para todos la frontera del día en la semanal: las alertas diurnas de MIROVA de ese tramo contarían como pérdidas. Hoy no pasa (los 11 Tier A empiezan el 2-dic). | 2 | [2026-12-10, S217: CERRADO en VIIRS en #1257 (7f3e4e6ad, ee3eee9b1, 826027c07): la frontera del día de VIIRS de la semanal no baja del piso (`DIA_DESDE` menos 7 días); MODIS queda sin piso a propósito, pregunta a Nicolás en la decisión 8 del acta r14; aprobada el 2026-12-10: MODIS sin piso es LÍMITE] VIGENTE | `scripts/auto_audit_weekly.py:465` | decisión 4 del acta r13 (propuesta): frontera global con piso en la fecha de encendido menos 7 días |
| R13FAA-103 | 13 | La razón de magnitud «por noche» de VIIRS junta día y noche de la misma fecha UTC; con 60 días reales ninguna mediana se mueve más de 0,005. | 2 | LÍMITE | `scripts/auto_audit_weekly.py:1135` | aceptar como límite (decisión 6 del acta r13, propuesta; igual que R5FCD-104 en MODIS) |
| R13FAA-101 | 13 | Con CMR congelado o incompleto, un ítem roto suelto de LANCE entre ítems legibles se salta sin falla de cobertura; límite declarado en el código y en una prueba de #1241. | 2 | LÍMITE | `pipeline/fetch.py:1501` | aceptar como límite (decisión 5 del acta r13, propuesta; la decide Nicolás) |
| R13FAA-108 | 13 | Si falla el rebuild de un volcán en un sync que sólo trajo OCR, el tablero queda con la referencia de MIROVA vieja, sin aviso, hasta el siguiente cambio del consolidado. | 2 | [2026-12-10, S217: CERRADO en #1259 (5b33e3306, ce0c751dd, 9d033a4bf): un rebuild fallido deja `rebuild_fallo=true`, la corrida en rojo y se reintenta en el sync siguiente aunque el CSV no cambie] VIGENTE | `scripts/sync_mirova_csv.sh:121` | arreglar con prueba: corrida en rojo con `rebuild_fallo` (decisión 3 del acta r13, propuesta) |
| R13FAA-106 | 13 | Ninguna prueba fija el corte de reflejo solar de 12° del detector de día: con 11° pasan todas, y dos pasadas reales de 11,5° entrarían a detección. | 2 | [2026-12-10, S217: CERRADO en #1256 (f69531a99, 7f5d6735c, 5b702e39d): una prueba fija el corte de reflejo en 12° leyendo el `.m` de MIROVA; 8 de 8 mutantes mueren] VIGENTE | `pipeline/mirova_v750_codigo.py:568` | arreglar con prueba, sólo pruebas (decisión 1 del acta r13, propuesta) |
| R13FAA-107 | 13 | El inventario de alertas perdidas da 0 si el antes y el después son idénticos e inválidos (el 0 es verdadero; los 119 JSON publicados son válidos). | 1 | [2026-12-10, S217: CERRADO en #1258 (7865e6add, afed77c46, edcf3f525): con el antes y el después idénticos e inválidos el inventario sale con 2] VIGENTE | `scripts/inventario_alertas_reemplazo.py:322` | arreglar con prueba: código 2 también en ese caso (decisión 2 del acta r13, propuesta) |
| R13FAA-104 | 13 | Un `data_subdir` absoluto a una carpeta publicada pasa el plan de `reproc-chunked.yml`; sale de un perfil versionado y la subida lee por el nombre del perfil, así que nada se publica. | 1 | LÍMITE | `.github/workflows/reproc-chunked.yml:108` | aceptar como límite (decisión 6 del acta r13, propuesta) |
| R13FAA-105 | 13 | 6 de 28 píxeles de la sombra de San Pedro (2 a 14 de noviembre) guardan `fila,col` de la grilla anterior; nadie los lee (ya conocido como R5FB-102). | 1 | LÍMITE | `pipeline/grillas_mirova.yaml:76` | aceptar como límite (decisión 6 del acta r13, propuesta) |

### Ronda 14 (acta aprobada el 2026-12-10)

Agregada por S217 el 2026-12-10 desde `docs/ACTA_CIERRE_AUDITORIA_CODEX_RONDA14_2026-12-10.md`, que Nicolás aprobó el 2026-12-10 con todas las recomendaciones [antes decía «propuesta (salvo la decisión 4, sobre el cirro, que Nicolás tomó el 2026-12-10)»]: R14FAB-107 es LÍMITE; 101, 103, 104, 105, 106 y 111 siguen VIGENTES hasta su PR. Frente AB sobre la base `1abad50c9` (#1255 a #1272). No entran en los conteos de las rondas 2 a 11. Gravedad del verificador limpio (`D:\vrp-trabajo\temporales\s217\verif_r14\VEREDICTO.md`); la de R14FAB-105 sube a 3 porque Nicolás decidió que el cirro cuenta como nube. Los cuatro cerrados ya lo estaban en `main` cuando se escribió el acta (#1273). Líneas de `origin/main` `1600b3b43` por `grep -n`. Ninguna pide A45.

| ID | Ronda | Qué es, para el operador | Gravedad | Estado | Archivo:línea de hoy | Propuesta |
|---|---|---|---|---|---|---|
| R14FAB-105 | 14 | Una caja Landsat con cirro (bit 2 de QA_PIXEL) se rotula «cero» y «caja despejada» en la capa SWIR; en Sentinel-2 el cirro sí cuenta. | 3 | VIGENTE | `swir/lector_landsat.py:48` | arreglar con prueba el rótulo: el cirro también marca «con nube, no descarta calor» (decisión 4 del acta r14, tomada por Nicolás el 2026-12-10); el efecto en el piso B se mide y se decide aparte |
| R14FAB-106 | 14 | Si falla el `git commit` de la auditoría semanal, el paso termina en verde sin publicar nada (antes de #1270 salía en rojo). | 2 | VIGENTE | `.github/workflows/audit-weekly.yml:114` | arreglar con prueba: `git commit ... \|\| exit 1` (decisión 1 del acta r14, aprobada) |
| R14FAB-101 | 14 | Una pérdida aceptada anotada dos veces con 1 y 50 MW queda con 1 en la semanal y con 50 en la vigilancia: si MIROVA la relee a 10 MW, sólo la semanal avisa. Hoy no hay duplicados. | 2 | VIGENTE | `scripts/vigilancia_sombra.py:240` | arreglar con prueba: el lector estricto cae ante una pasada repetida con VRP o motivo distintos (decisión 2 del acta r14, aprobada) |
| R14FAB-104 | 14 | Con 1 a 12 píxeles nublados de 251.001 la fracción de nube se redondea a 0 y el cero del piso A sale limpio en vez de dudoso. | 2 | VIGENTE | `swir/correr.py:52` | arreglar con prueba: decidir con el conteo de píxeles nublados (decisión 3 del acta r14, aprobada) |
| R14FAB-102 | 14 | Un entero JSON enorme en las pérdidas aceptadas hacía caer la importación de la semanal y las vigilancias. | 2 | CERRADO en #1273 (1600b3b43) | `scripts/perdidas_aceptadas.py` (`vrp_valido`) | ninguna |
| R14FAB-108 | 14 | Un VRP `Infinity` o `NaN` en una pasada juzgada la dejaba cubierta para siempre. | 2 | CERRADO en #1273 (1600b3b43) | `scripts/perdidas_aceptadas.py` (`vrp_valido`) | ninguna |
| R14FAB-103 | 14 | La validación de fecha de las pérdidas aceptadas acepta `2026-99-99 88:77`; nunca calza con una pasada y la alerta sigue como flag. | 1 | VIGENTE | `scripts/perdidas_aceptadas.py:83` | arreglar en un PR de detalles: validar el calendario (decisión 5 del acta r14, aprobada) |
| R14FAB-111 | 14 | El esquema SWIR no dice que `n_pix_dudosos_planck` en `null` es «no medido» y 0 es «medido sin dudosos». | 1 | VIGENTE | `docs/SWIR_ESQUEMA.md:70` | arreglar en un PR de detalles: una línea (decisión 5 del acta r14, aprobada) |
| R14FAB-107 | 14 | La página SWIR no encuentra sus datos si se sirve el repo desde su raíz en local; en Pages resuelve bien. | 1 | LÍMITE | `frontend/swir.js:508` | aceptar como límite (decisión 6 del acta r14, aprobada) |
| R14FAB-112 | 14 | Este documento daba VIGENTES R13FAA-102, 106, 107 y 108, ya arreglados en `main`. | 1 | CERRADO en el PR del acta r14: filas de la ronda 13 corregidas con nota fechada | `docs/ESTADO_HALLAZGOS_CODEX.md` | arreglar (decisión 7 del acta r14) |
| R14FAB-109 | 14 | Repetir la semanal abría otro aviso FUERA_DE_BANDA. | 1 | CERRADO en #1273 (1600b3b43) | `.github/workflows/audit-weekly.yml` | ninguna |
| R14FAB-110 | 14 | El aviso semanal no distinguía el resultado del runner del publicado en `main`. | 1 | CERRADO en #1273 (1600b3b43) | `.github/workflows/audit-weekly.yml` | ninguna |

## Cerrados después de su acta

Cada uno tiene ahora en su acta una nota fechada al inicio de la celda de estado.

| ID | PR | Commit | Evidencia |
|---|---|---|---|
| F6-112 | #1119 | 58c8e93da | ya marcado corregido en el acta; la fila decía que faltaba F6-112 como PR siguiente: lo hizo #1119 (data/cobertura/ y el tablero) |
| F8-107 (= F3-102) | #1122 | 97527dd8a | la vía guarda la escena sin ángulo como no medida (motivo_vacio angulo_ausente); prueba tests/test_via_angulo_ausente_s199.py |
| R8FU-106 (= R8C-115, R10FX-101, R10FX-105) | #1184 | ff857622e, c51aece3a | cada juzgada y pérdida aceptada guarda el VRP y el tipo de MIROVA juzgados y vuelve a avisar si la referencia los supera |
| R10FX-108 | #1186 | b30e86329, f593ba129 | frescura de la referencia de MIROVA por volcán y sensor en las vigilancias y la semanal |
| R10FX-110 | #1182 | afad65f32 | prueba que fija en 48 h la ventana de frescura (el acta ya lo dice en su encabezado) |
| R11FY-102 | #1197 | 5c6d0fd7f | append_record compara también _publica_en_crater; prueba tests/test_store_r11fy102_foco_crater_s213.py |
| R8FU-103 (= R8C-113) | #1185 | f45a779db | decisión «Conservadora» de Nicolás (2026-12-03): el Standard no da vuelta la alerta del NRT y queda en standard_alternativo; los 2 casos anteriores quedan publicados y declarados (acta r11, decisión 3); R11FY-102 (#1197) extendió la regla al cráter |
| R4FD-107 | #1132 | a41496d3a | fin del barrido sellado en 2026-11-23 en el pre-registro antes de calibrar |
| R4FA-109 | #1177, 1185 | bb0517770, f45a779db | la medición pedida la hizo la ronda 8, frente U (1.391 transiciones de noviembre: 0 alertas borradas, 2 nacidas con el Standard); #1177 y #1185 impiden que el Standard borre o dé vuelta la alerta; lo que queda (la versión sustituida no se guarda) es el límite R8FU-105 |
| R4FEF-V201 | #1207 | 726fb245e | data/cobertura/ tiene hoy 53 archivos (los 11 y los 42 de la sombra) y el tablero muestra las pasadas no medidas de los preliminares (cobertura-sombra-34.yml, F-805) |
| R5C-103 (= R5FA-V201, R5FA-108) | #1142 | dc413b0c9 | chequeo externo experiments/_s196_lab_piso/chequeo_perfil_r5c103.py corrido antes de calibrar; su salida (salida_chequeo_r5c103_s203.txt) da OK en los 9 brazos |
| R5FA-110 | #1136 | 0809bee6e | el acta ya lo dice corregido para el re-sello S202 |
| R5FB-101 | #1156 | b9e3b9f4a | el tablero baja la historia de los 32 a pedido (frontend/historia_34.js, pedirHistoria34 en index.html) |
| R5FB-110 | #1207 | 726fb245e | mismo arreglo que R4FEF-V201: la sombra tiene su aviso persistido de pasadas no medidas |
| R6C-105 | #1157 | fe2114518 | plazo de red por proceso para las búsquedas de CMR (opción a), con bolsas |
| R8FU-102 (= R8C-112) | #1177, 1185 | bb0517770, f45a779db | un Standard ya no puede anular una alerta NRT medida: el no medido lo rehúsa #1177 (_borra_alerta_medida) y el medido que la da vuelta lo rehúsa #1185 (_voltea_alerta); sólo overwrite lo hace. Lo que queda pegado ahora es al revés (la alerta NRT), aceptado como R8C-122 |
| R9FW-110 | #1178 | b6be32625 | prueba que falla con -6° y -12° (decisión 3 del acta r9, ya marcada hecha) |
| R9FW-109 | #1215 | d29744baf, 44b36851f | el barrido semanal de huecos corre también para los 42 de la sombra (job sombra, días 9 a 30) y publica sus no medidas |
| R5FCD-107 | #1240 | 3d91f3e92, cab4d0e76 | [2026-12-09, S216: la auditoría semanal ya no exceptúa a Láscar, Isluga y Lastarria de la banda de magnitud; el docstring del módulo tampoco (verificador limpio)] |
| R7FT-102 | #1239 | 87330639f, 4099b4878 | [2026-12-09, S216: el aviso de historia fallida dice «(pasado un minuto)» y la prueba fija que no reintenta a medio minuto] |
| R8FV-110 | #1250 | 32078b03b, d736c1830, 0b6a7c026, dfbfd30f0 | [2026-12-09, S216: rótulo «Cráter no medido» cuando falta una banda MIR sobre el cráter, de día y de noche y en el nivel del volcán; sólo display, la vía no cambia] |
| R8FV-113 | #1238 | ecbdda706, 71e8c1640 | [2026-12-09, S216: prueba que fija los números del detector de día y de noche (K1, sigma, pisos, celdas a ±0,005 del corte del NTI absoluto); el corte de reflejo de 12° no, y es R13FAA-106] |
| R9FW-107 | #1241, 1249 | b4d107884, c291292d0, f833f404c | [2026-12-09, S216: un respaldo LANCE sin ningún ítem legible, o con una respuesta de forma rara, deja falla de cobertura; lo que queda (un ítem roto suelto entre legibles) es R13FAA-101] |
| R12FZ-101 | #1244 | 2c64f2cfc, 1961efa06 | [2026-12-09, S216: el inventario sale con 2 si la carpeta del antes no existe o no puede leer el antes o el después (decisión 1 del acta r12); lo que queda es R13FAA-107] |
| R12FZ-112 | #1244 | 2c64f2cfc | [2026-12-09, S216: mismo arreglo que R12FZ-101 (decisión 1 del acta r12)] |
| R12FZ-109 | #1244 | 2c64f2cfc | [2026-12-09, S216: el prefiltro del inventario mira `primary_cluster.vrp_mw`, como el tablero; prueba que mata M13 (decisión 5 del acta r12)] |
| R12FZ-V201 | #1245 | 07a5dc7ec, 9ca0e917b | [2026-12-09, S216: la guarda rehúsa `mirova_equivalent`, `sombra_34` y `historia_34` (decisión 2 del acta r12); lo que queda es R13FAA-104] |
| R12FZ-110 | #1246, 1252 | 7be6229ce, 2a18e5d3b, eeba9114b | [2026-12-09, S216: el sync regenera los JSON por volcán con `ocr_changed` (decisión 3 del acta r12) y #1252 deja al sync como único escritor del OCR; lo que queda es R13FAA-108] |
| R12FZ-107 | #1247 | 9d39a299f, 343abf83a, 67e676333 | [2026-12-09, S216: el aviso de pasadas no medidas de los preliminares dice que tienen barrido de huecos (decisión 4 del acta r12); la fila v1.173 de la ficha quedó marcada] |
| R13FAA-106 | #1256 | f69531a99, 7f5d6735c, 5b702e39d | [2026-12-10, S217: prueba que fija el corte de reflejo en 12° leyendo el `.m` de MIROVA (decisión 1 del acta r13); no fija el cableado del ángulo en quien llama] |
| R13FAA-102 | #1257 | 7f3e4e6ad, ee3eee9b1, 826027c07 | [2026-12-10, S217: piso de la frontera del día de VIIRS en la semanal (decisión 4 del acta r13); MODIS sin piso a propósito, pregunta a Nicolás en la decisión 8 del acta r14, aprobada el 2026-12-10: MODIS sin piso es LÍMITE] |
| R13FAA-107 | #1258 | 7865e6add, afed77c46, edcf3f525 | [2026-12-10, S217: el inventario sale con 2 si el antes y el después son idénticos e inválidos (decisión 2 del acta r13)] |
| R13FAA-108 | #1259 | 5b33e3306, ce0c751dd, 9d033a4bf | [2026-12-10, S217: `rebuild_fallo` deja la corrida en rojo y el sync siguiente reintenta (decisión 3 del acta r13)] |

Además, R10FX-102 (frescura de los 42) quedó **en parte** cerrado: #1204 mide por familia de sensor y #1215 barre los
huecos de la sombra; sigue en la tabla de arriba como LÍMITE y su acta lleva la nota.

## Qué arreglar primero

Los VIGENTES que pueden hacer perder o inventar una alerta, o decirle al operador algo falso:

[2026-12-09, S216: los cinco de esta lista se cerraron: R9FW-107 en #1241 y #1249, R8FV-110 en #1250 (rótulo en el tablero, la vía no cambia), R5FCD-107 en #1240, R8FV-113 en #1238 y R7FT-102 en #1239. De las rondas 2 a 11 quedan 8 VIGENTES y ninguno toca una alerta (los del párrafo final). Lo que hoy puede callarle algo al operador está en la ronda 13: R13FAA-108 (referencia de MIROVA atrasada sin aviso) y R13FAA-106 (el corte de reflejo de día sin prueba), con arreglo propuesto en su acta.] [2026-12-10, S217: R13FAA-108 y 106 se cerraron en #1259 y #1256. Lo que hoy puede callarle algo al operador está en la ronda 14: R14FAB-106 (la semanal en verde sin publicar si falla su commit), R14FAB-101 (la vigilancia más callada que la semanal ante una pasada repetida) y R14FAB-104 y 105 (un cero de la capa SWIR rotulado limpio con nube o cirro en la caja), con arreglo en su acta.]

1. **R9FW-107** (puede perder una alerta sin aviso). Si LANCE cambia el formato de sus ítems, cada ítem cae en
   `LANCE_RESPALDO_ITEM_ILEGIBLE`, el respaldo queda vacío y la búsqueda sale «ok»: con CMR congelado, las pasadas que
   sólo están en LANCE no se buscan y el día se cierra como medido. Arreglo: registrar falla de cobertura cuando los
   ítems ilegibles son todos. `pipeline/fetch.py`, **sin A45**.
2. **R8FV-110** (puede mostrar calma donde hay lava). Si el píxel del foco pierde las dos bandas MIR y el cráter sigue
   evaluable con los vecinos, la escena sale 0 MW y sin `motivo_vacio`; sólo queda la marca `px_mir_hueco_crater`.
   MIROVA, con la misma L21ok, perdería igual el píxel: por eso pide **decisión de Nicolás** (marcarla como no medida
   cambia la vía). `pipeline/mirova_v750_codigo.py`, **sin A45**.
3. **R5FCD-107** (le calla al operador una caída). La auditoría semanal no abre aviso si Láscar, Isluga o Lastarria
   caen bajo la banda de magnitud, por una excepción de 2026-09 que la vía ya no necesita. El acta pedía quitarla al
   tocar la semanal; el archivo cambió 5 veces desde entonces sin quitarla. `scripts/auto_audit_weekly.py`, **sin A45**.
4. **R8FV-113** (una regresión de día pasaría sin aviso). Cambiar el K1 diurno de -0,5 a -0,6 no hace fallar ninguna
   prueba (los 922 casos de los 34 archivos de prueba que importan `pipeline/mirova_v750_codigo.py` pasan con el mutante; salida en `D:\vrp-trabajo\temporales\s215\s215-codex\r8fv113_mutacion_salida.txt`). Una prueba que fije los números diurnos (K1, sigma, pisos, corte de reflejo de 12°) protege las
   alertas de día de Chillán. Sólo pruebas, **sin A45**.
5. **R7FT-102** (texto falso en pantalla). Si falla la historia de un preliminar, la página promete «se reintenta en un
   minuto» y nada lo reintenta. Arreglar el reintento o el texto. `frontend/historia_34.js`, **sin A45**.

Los demás VIGENTES no tocan una alerta: R5FB-105 y R5FB-106 son de display (CSV y mapa), R7FT-105 y R7VT-101 del
tablero, R8FU-118 es una lección vieja en `tasks/lessons.md` (se arregla con una nota, sin código), R8FV-104 es un
diagnóstico (la máscara de saturación de B22, **A45** porque la deja en NaN `pipeline/process_modis.py`), R8FV-108 es
el método de MIROVA (D21; **A45** si se tocara) y R9FW-111 lo recupera la corrida siguiente del NRT.

## Qué no se verificó

- Los LÍMITES sin línea de hoy no se re-leyeron en el código: el acta los aceptó y su texto de «qué es» es el
  título del registro del auditor (`D:\codex-vrp\_salida\ronda10\hallazgos_verificados.csv` y
  `ronda11\fy_r11\hallazgos.csv`, fuera del repo).
- R7FT-105: no se re-corrieron los mutantes del frente T; la evidencia es que ningún commit tocó esos módulos ni sus
  pruebas desde el cierre de la ronda 7 (`1d4cb57a4`).
- R8FV-112 y R8FV-115 son observaciones sobre datos de Chillán sin defecto de código demostrado: SIN DATO.
- R4FD-110 depende del servicio de artefactos de GitHub en un relanzamiento: SIN DATO.
- R9FW-111: que el paso «Commit» no corra cuando el paso del pipeline falla sale de la condición del workflow (sin
  `always()` ni `continue-on-error`); no se forzó un corte real en Actions.
- R5FB-102 (San Pedro con la grilla anterior a S190): en S215 corre un reproceso de San Pedro; su efecto no se midió. [2026-12-09, S216: #1248 empalmó la historia de San Pedro; 6 de 28 píxeles de la sombra del 2 al 14 de noviembre siguen con `fila,col` de la grilla anterior y nadie los lee (R13FAA-105).]
