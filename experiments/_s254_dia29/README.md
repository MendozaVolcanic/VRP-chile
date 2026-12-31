# Reemplazo del 29 de diciembre de 2026 en los 11 volcanes (S254)

**Por qué.** El reemplazo de septiembre a diciembre llega al 28; el 29 quedó con pasadas medidas de dos formas.

**Qué hay.** `union/`: lo recalculado (run 52863309577) y las rápidas de Aqua (run 52869674895). `aplicar_dia29.sh`: lo que corre el flujo de reemplazo. `ensayo/`: comparación con MIROVA e inventario de alertas sobre main en 4400ef3c3.

**Resultado del ensayo**

- Control: 11 de 11 pasadas de Aqua medidas desde recorte dan los mismos resultados que el reproceso (dos difieren por redondeo en el diagnóstico).
- Cambia una cifra visible: Nevados de Chillán 2026-12-29 05:54 VIIRS NOAA-21 750, de 33,12 a 33,26 MW (MIROVA: 33,26). En esa misma pasada la temperatura de fondo pasa de 267,53 a 267,26 K.
- Las 11 alertas de MIROVA de ese día dan su cifra, antes y después. Ninguna alerta se pierde ni se agrega.
- Un verificador independiente repitió el ensayo: 70 records cambian, ninguno fuera del 29, y la vuelta atrás repone los archivos exactos.
