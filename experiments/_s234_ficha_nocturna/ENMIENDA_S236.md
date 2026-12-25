# Enmienda a la regla sellada de la ficha nocturna de Villarrica (2026-12-24, S236)

Aprobada por Nicolás el 2026-12-24. La regla se escribió en S232 antes de leer ninguna imagen (preregistro, versión 3); su
copia en el repo son los umbrales y la función `medir` de `swir/noche_landsat.py`. Aquí no se borra nada de ella.

**Texto anterior.** Una toma es válida si el 90 % o más de B10 a 6 km del centro tiene dato y el cráter está completo en B7.

**Texto que se agrega.** Además tienen que estar completos la corona de la cumbre (350 a 1000 m, B10) y los 21 discos de
control (250 m de radio, B7). «Completo» es que no falte ningún píxel, la misma vara que ya regía para el cráter: así no
se inventa un porcentaje nuevo. Si falta algo, la toma dice «sin datos», guarda qué faltó (`faltan`) y cuántos controles
estaban completos (`n_controles`), y se vuelve a leer en cada corrida mientras siga en la ventana de búsqueda (30 días).

**Por qué.** Un control vacío es terreno que no se miró, no terreno oscuro. Con el primer disco vacío, un cráter brillante
salía «despejado, sin luz»; con otro vacío, la luz se comparaba con menos de 21 controles. Sin corona no se sabe si había
nube posada en la cumbre. El valor NaN que resultaba rompía además el archivo que lee la página, y ese error tapaba la
falsa calma: por eso el arreglo está en la validez y no en cómo se escribe el número.

**Qué no cambia.** Umbrales, radios, regla de nube, controles y el veredicto de la prueba (no pasó).

**Tomas ya publicadas.** `comprobar_s236.py` (salida en `salida_s236.txt`): de las 320, 157 tienen sus bandas originales
en disco; están completas y dan el mismo estado y los mismos valores. En las otras 163 no quedó guardado cuántos controles
tenían dato y no se puede saber desde lo publicado. Sólo se sabe que el primer control y la corona tenían algún dato,
porque sus valores son números. Conservan su estado, sin marcarlas como inválidas, y la página lo dice en los datos técnicos.
