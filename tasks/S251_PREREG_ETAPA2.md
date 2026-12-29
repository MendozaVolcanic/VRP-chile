# Reglas selladas para leer enero a agosto de 2026 (etapa 2 del recálculo)

Escrita 2026-12-29T18:43Z, antes de lanzar la corrida que baja esas imágenes. Perfil _s172_retro_s250, los 11 volcanes, 2026-01-01 a 2026-08-31, día y noche.
**Común.** Referencia: registro_vrp_consolidado.csv a 2 minutos o menos; «da la cifra» es 1 % o 0,01 MW. Salen del veredicto, y se informan aparte, todas las pasadas que alguna prueba o sesión ya miró (S249, S250 y las laterales de S251): la lista se arma con sus archivos ANTES de abrir los recortes nuevos y se guarda con su sha256.

**A. Suomi NPP con la posición de NOAA, sólo con ángulo cenital bajo 50 grados.** Modelo fijo: modelo_v5.npz, sha256 13a4b05b346aad2c89703af22f3126c16b6dd96c245b3ea931b49f6821e0c414.
CUMPLE si gana al menos el triple de lo que pierde, con 6 cambios o más y p menor a 0,05; no enciende ninguna quieta de noche; no apaga ninguna de 1 MW o más; y supera al mismo modelo con el corrimiento de otro día. Con menos de 6 cambios, SIN DATO.

**B. Recorte al cuadro (D48) en VIIRS 750.** Hoy NO CUMPLE (S251_PREREG_D48.md). Sólo se vuelve a juzgar si hay una causa escrita de Láscar 2026-12-14 17:18, y con la misma regla de entonces.

**C. Todas las alertadas sin fondo.** Hipótesis: cuando ninguna alertada tiene fondo que restar, MIROVA en vivo da 0 (3 de 3 del 7-oct al 28-dic). CUMPLE si en las pasadas nuevas MIROVA da 0 en 90 % o más de los casos, con al menos 8 casos, en VIIRS 375 y 750 por separado o juntos si uno no llega. Se informa por turno y número de celdas.

**D. Reemplazo de lo publicado de enero a agosto.** Las cinco condiciones de experiments/_s249_historia/REGLA_ETAPA1.md, con esta ventana. Suomi NPP va además en fila aparte. Reemplazar pide el sí expreso de Nicolás.
