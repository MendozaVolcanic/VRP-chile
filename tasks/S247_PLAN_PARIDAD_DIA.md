# Plan S247: por qué de día no coincidimos del todo con MIROVA (2026-12-28)

Pedido y aprobado por Nicolás el 2026-12-28: investigar en paralelo. Cambiar el detector sigue necesitando su sí (A45).

## Qué hay que explicar (1-sep a 27-dic, 11 volcanes, tabla de MIROVA, 1 MW o más)

| Sensor | Mostramos | MIROVA en 0 y publicamos | Razón mediana |
|---|---|---|---|
| MODIS | 23 de 27 | 7 de 2.321 | 1,16 (9 % dentro de 10 %) |
| VIIRS 375 | 67 de 69 | 11 de 3.069 | 1,00 (70 %) |
| VIIRS 750 | 58 de 60 | 3 de 3.188 | 1,00 (74 %) |

Son dos problemas distintos. MODIS está corrido en potencia y falla más. VIIRS calza en la mediana y falla sólo junto al umbral.

## Ya descartado, no repetir

Bajar el umbral de día (recupera 3 y enciende 8 o más); reflejo del Sol; grilla y geolocalización de VIIRS (calza a menos de 10 m con la imagen
de MIROVA); interpolación distinta de la lineal; versión rápida de NASA en VIIRS 750; caja; código de hoy. Detalle: D39 y los informes de S231, S232 y S234.

## Pista nueva

VIIRS calza en todo ángulo; MODIS se corre a 1,22 sobre 50 grados, también de noche. MODIS ve dos veces parte del suelo cuando mira de lado y MIROVA dice que
quita esas filas; nosotros no (D28). S234 concluyó que a nuestro modelo de la cadena MODIS de MIROVA «le falta una pieza», y nunca probó ésta.

## Frentes

| Frente | Pregunta | Prueba que decide | Quién |
|---|---|---|---|
| 1. Filas repetidas, potencia | ¿Quitarlas acerca MODIS a MIROVA? | Preregistro sellado, 216 pasadas, elige en una mitad y juzga en la otra (`experiments/_s247_bowtie_modis/`) | coordinadora |
| 2. Filas repetidas, imagen | ¿La imagen que publica MIROVA muestra las filas quitadas, y qué copia conserva? | Comparar celda por celda sus miniaturas NTI con nuestra grilla armada de cuatro formas | agente Opus |
| 3. VIIRS de día | ¿Los fallos son azar junto al umbral o hay una regla distinta? ¿Por qué 3 de cada 10 potencias se alejan más de 10 %? | Con los records: píxeles de más o de menos, segundo pase, versión rápida contra definitiva, ángulo | agente Opus |
| 4. Mirada nueva | ¿Qué causa no ha probado nadie? | Lista de causas con la prueba que las distingue, sin conocer la pista | agente Fable |

## Cómo se cierra

- Una causa se da por encontrada sólo si predice la dirección del error, funciona en datos que no se usaron para elegirla y no pierde alertas de 1 MW o más.
- Verificador limpio, en otro modelo, antes de pedir el sí para cambiar el detector.
- Si los fallos de VIIRS resultan ser azar junto al umbral, se dice con su número esperado y se deja de buscar.
