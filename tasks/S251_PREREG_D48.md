# Regla sellada: recorte al cuadro de la grilla (D48), media escena en MODIS (D49) y límite de S192

Escrita 2026-12-29T14:42Z, antes de calcular nada con las reglas nuevas en los trozos 7 a 21 del recálculo (run 52479162580).

**Qué se prueba.** Dos brazos sobre los mismos recortes: A, el perfil _s172_retro_s250; B, A más los tres cambios juntos (recorte al cuadro de latitud y longitud de los centros de celda, sin margen, en los tres sensores; MODIS sin descartar la escena con más de la mitad vacía; S192 limitada en MODIS).
**Cohorte.** Todas las pasadas de los 11 volcanes del 2026-10-07 al 2026-12-28 con recorte. Se marcan aparte las que la lateral constantes o S250 ya miraron (sus listas de casos); el veredicto se lee en las NO vistas.
**Ya vistas:** el trozo 8 completo (13 al 16-oct) lo bajó la lateral constantes: sale del veredicto, se informa aparte.
**Referencia.** registro_vrp_consolidado.csv, a 2 minutos o menos. «Da la cifra»: 1 % o 0,01 MW. Suomi NPP y Aqua definitiva van en fila aparte: se informan y no deciden, salvo la condición 3.
**CUMPLE, por familia de sensor (Terra, VIIRS 375, VIIRS 750), si:**
1. Entre las alertas y focos lejanos de MIROVA no vistos, gana más cifras de las que pierde. Con 6 o más cambios, prueba de signos p menor a 0,05. Con menos de 6 cambios y ninguna pérdida, el veredicto es SIN DAÑO (se puede llevar junto a las que cumplen, no por mérito propio).
2. No enciende ninguna pasada con MIROVA en 0 que A tenga en 0.
3. No deja en 0 ninguna pasada en que MIROVA publica 1 MW o más y A la ve, en ningún satélite, Aqua y Suomi incluidos.
**Controles.** A tiene que repetir lo que entregó el recálculo en GitHub, record por record. Un brazo con el cuadro agrandado 0,002 grados tiene que ganar menos que B: si gana lo mismo, no se está midiendo el borde exacto.
**Si no cumple en un sensor,** ese sensor queda sin la regla y se busca la causa antes de cualquier ajuste. No se cambia esta regla después de ver los datos.

**Adenda 2026-12-29T15:13Z, todavía sin medir nada.** La lateral constantes miró 2.399 pasadas sueltas del 7-oct al 28-dic, de muestras anteriores (en 1.452 ya midió el recorte). Todas salen del veredicto y se informan aparte: lista `ya_miradas.json`, sha256 216a974e5224a99be576b2fffaa8b135f3933259e2914414d21cb7c69cb7c83b. El trozo 8 no lo bajó esa lateral sino la de Suomi NPP; sigue fuera del veredicto, que es lo más estricto.
