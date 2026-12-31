# Mejora: experimental sigue mostrando lo que la réplica de MIROVA no marca

Aprobado por Nicolás el 2026-12-31. Estado: **registros de enero a agosto guardados; la vista en experimental está pendiente.**

## La regla

La vista principal replica a MIROVA: si las reglas de MIROVA no marcan un píxel, ahí no se publica. Lo que el
detector propio alcanzaba a ver y la réplica deja de marcar no se pierde: se conserva y se muestra en experimental,
rotulado como algo que MIROVA no publica. Ver más es útil, sobre todo con calor débil en el cráter.

## Por qué hay diferencia

Son anomalías de uno o pocos píxeles apenas más tibios que su entorno. El método anterior y las reglas de MIROVA
ponen la vara en lugares distintos. No hay forma de asegurar que todas sean calor real, ni de que sean falsas: algunas
pueden ser calor fumarólico débil y otras ruido del fondo. Por eso van aparte y con rótulo.

## Qué hay guardado

`experiments/_s255_ver_mas/alertas_que_la_replica_no_marca_2026_ene_ago.json.gz`: los 77 registros completos, como
estaban publicados antes del reemplazo (todos en el cráter, 63 bajo 0,3 MW). En 71 la réplica no mide calor; en 6 lo
mide, pero el grupo más intenso queda entre 7 y 24 km y pasa a calor lejano. Se regenera con `extraer.py`.

## Lo que falta

1. **Mostrarlas** en la pestaña Laboratorio (`frontend/experimental/index.html`), como capa aparte.
2. **Seguir viéndolas en las noches nuevas.** Guardar las pasadas viejas no basta: hace falta que un detector más
   sensible corra a diario en experimental. La serie `data/experimental_v2/` está congelada desde el 2026-11-23 porque
   costaba unos 186 minutos de trabajo al día; antes de encender algo hay que medir el costo y elegir el detector.
3. **Septiembre en adelante.** Ese tramo ya se había reemplazado: falta sacar de sus etiquetas de respaldo lo que dejó
   de marcarse.
4. Ninguna de estas capas entra a la vista principal ni cambia una cifra publicada.
