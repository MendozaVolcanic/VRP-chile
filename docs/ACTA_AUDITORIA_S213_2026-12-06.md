# Acta de la auditoría integral S213 (2026-12-06): decisiones para Nicolás

> Síntesis y evidencia: `docs/AUDIT_S213.md`. Cada decisión cita el hallazgo confirmado por su verificador. Las que no
> están aquí van a la cola de arreglos (`docs/AUDIT_S213.md` §6) y no necesitan tu sí. Estado: **APROBADA por Nicolás el 2026-12-07** (S214, ~01:05 UTC), con todas las recomendaciones: «Sí, apruébala», en respuesta a «¿Apruebo el acta S213 completa con mis recomendaciones?». Antes había dicho «continúa con todo lo que recomiendes». Lo que toca `pipeline/process_*.py`, `store.py` o `mirova_equivalent.yaml` igual pasa por A45 (tag defensivo) y por el paso de medir primero que la recomendación pide (decisiones 6 y 14).

| # | decisión | hallazgo | opciones | recomendación |
|---|---|---|---|---|
| 1 | Las 350 pasadas MODIS diurnas que el barrido publicó del 31-oct al 14-nov (11 alertas: 10 de Chillán, 1 de Planchón-Peteroa) | B-402, VB-03 | conservarlas / retirarlas; y poner o no un corte de fecha al barrido para el día | **Conservarlas** (son pasadas reales medidas con la vía), declararlo en la ficha, y **sí poner el corte**: si un día se enciende el día en VIIRS, el barrido rellenaría 22 días sin avisar |
| 2 | MODIS de día pierde 3 alertas protegidas de Chillán (10,26, 3,46 y 8,00 MW; recall diurno 11 de 14) | VD-01, VG-02 | investigar ahora / dejarlo con #813 | **Investigar en una sesión propia** (diagnóstico pasada por pasada antes de tocar `pipeline/`, que es A45). Es la única pérdida de detección que dejó la auditoría |
| 3 | Aviso por sensor cuando falta una plataforma de noche (Aqua no dio noche el 4 y 5-dic y todo siguió verde) | A-301, C-501 | aviso chico por sensor / nada | **Aviso chico por sensor** («MODIS: sin pasadas nocturnas desde X»). No es el aviso de cese que pediste quitar en S178: se apaga solo cuando vuelve la pasada |
| 4 | Texto cuando la referencia de MIROVA todavía no llega a una pasada | A-302 | mantener «sin publicación de MIROVA» / cambiarlo | **Cambiarlo** a «la referencia de MIROVA aún no llega a esta pasada» cuando la pasada es posterior a la última copia |
| 5 | Inventario de alertas perdidas antes de cada reemplazo de historia | D-601 | sí / no | **Sí**: un script que compare alertas antes y después y bloquee el reemplazo si pierde alguna sin explicar. El caso de Cordón Caulle del 7-nov lo borró el reemplazo K a vía, no el Standard |
| 6 | Desde dónde se mide el lado del cráter (MIROVA: centro de la grilla, 7 de 7 casos; nosotros: el vent) | D-603 | centro de la grilla / vent | **Medir primero** cuántas pasadas publicadas cambian (14 en 30 días según el verificador) con un A/B, y decidir con ese número; toca `pipeline/` (A45) |
| 7 | Disparo de la sombra en cron-job.org entre las 10 y 11 UTC (hoy arranca hacia las 20:30) | F-803 | sí / no | **Sí**, junto con los tres disparos de tarde del NRT (decisión 1 del bloque S213, pendiente) |
| 8 | Barrido de huecos para los 42 de la sombra (hoy sólo los 11; un día perdido no vuelve) | F-806, VF-02 | sí / no | **Sí** |
| 9 | Texto nuevo de la regla «MIR sólo nocturno» de CLAUDE.md (MODIS procesa de día desde el 21-nov) | B-401 | aprobar el texto / dejarlo | **Aprobar**: «MIR nocturno en VIIRS; MODIS también de día desde el 2026-11-21 (D27), con las constantes diurnas del .m» |
| 10 | Borrar los secretos del usuario y clave de Earthdata vencidos (21 workflows manuales los usan sin guarda) | C-505 | borrar / dejar | **Borrar**, después de quitarlos de los 21 workflows en un PR (A71: los reintentos bloquean la cuenta) |
| 11 | Repo de 14,1 GB que crece 16 a 38 MB al día | C-509, C-504 | reescribir historia / podar Pages y medir | **No reescribir ahora**: sacar de Pages los 520 MB de experimentos y volver a medir en 3 meses |
| 12 | Conservar el píxel saturado (65533) como el paper, en vez de descartarlo | E-702 | sí / no | **No por ahora** (0 casos en 1.146 records); sí **corregir la ficha** para que no diga que sólo afecta a K |
| 13 | Revisión de R8FU-105 (su disparador, tu «Conservadora» del 3-dic, ya ocurrió) | E-707 | revisarlo / cerrarlo | **Revisarlo** en la próxima sesión del loop y registrar el resultado |
| 14 | Magnitud MODIS: ±20 % por pasada y mediana 1,21 con cenit de 50° o más | G-904, VG-01 | experimento de área de píxel con cenit / nada | **Experimento A/B** en `experimental` primero (A45 si llega a producción) |
| 15 | Historia de San Pedro con la grilla anterior a S190 | F-804, VF-01 | reprocesar / declararlo en la ficha | **Reprocesar** en este computador (3 de 278 records cambian de clase) |
| 16 | Nombres que chocan con los volcanes nuevos (lo confirmaron A y F) | A-306, F-802 | «Yate» y «Corcovado» / dejar | **«Yate» y «Corcovado»** (decisión 4 del bloque S213) |

Sin decisión nueva: la regla D-9 aplicada sólo a MIROVA (G-903, D-604) es tal como la decidiste; la ficha sin canal ni
acto (B-409) espera a SERNAGEOMIN.
