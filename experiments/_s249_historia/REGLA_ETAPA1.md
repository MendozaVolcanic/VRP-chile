# Etapa 1: rehacer septiembre a diciembre de 2026 en los 11 volcanes. Regla escrita antes de calcular

S249, 2026-12-28. Reproceso aprobado por Nicolás el 2026-12-28; el reemplazo de lo publicado pide su aprobación aparte.

**Por qué.** Desde el 28 de diciembre la serie viva reparte el calor entre celdas y resta el fondo como MIROVA. Lo anterior quedó con el método viejo y el gráfico muestra un
escalón que no es del volcán. Aquí no se prueba el método: ya se probó, y parte de estas mismas pasadas se usaron para elegirlo. Se comprueba que el recálculo quedó completo y
que reemplazar no empeora nada de lo publicado.

**Cohorte.** Los 11, del 2026-09-01 al 2026-12-27, día y noche, perfil `_s172_retro_s248`. En Aqua, del 21 al 27 de diciembre, la versión rápida rescatada. El 28 se rehace aparte, cuando el día termine.

**Referencia.** La tabla viva de MIROVA (`registro_vrp_consolidado.csv`), pareada a 2 minutos o menos por volcán y familia de sensor. Se informa aparte con las lecturas de imagen (OCR).
«Da la cifra» es a 1 % o 0,01 MW. Los grupos son familia de sensor (Terra y Aqua separados) por noche o día.

**CUMPLE sólo si se dan las cinco:**
1. **Completo.** Ningún trozo en rojo; toda pasada publicada en la ventana tiene su par, o está listada con su causa. Los agregados se listan.
2. **No pierde alertas.** Ninguna alerta que hoy publica el tablero y que MIROVA también publicó con 1 MW o más deja de publicarse. Las menores que se pierdan se listan una por una.
3. **Se acerca a la cifra.** Entre las alertas de MIROVA, las que dan su cifra no bajan en ningún grupo de 10 o más, y de noche llegan al menos a 80 % en Terra y VIIRS 375 y a 85 % en VIIRS 750.
4. **No inventa.** Las pasadas que publicamos con MIROVA en 0 no aumentan en ningún grupo; las nuevas se listan.
5. **El resto no se mueve.** Fuera de la ventana, y en lo que ya traía el método nuevo, los archivos quedan idénticos.

Si falla la 2 o la 4, no se propone el reemplazo hasta entender cada caso. Si falla la 1, se relanza lo que falta. Si falla sólo la 3, se informa y decide Nicolás.
Aqua antes del 21 de diciembre sale con la versión definitiva, que calza menos: no tiene mínimo, sólo la exigencia de no bajar.
