# Cordón Caulle, VIIRS 375, medido de nuevo con la caja corregida (S255). ENSAYADO, SIN APLICAR

**Por qué.** El borde norte de la caja sensible del cráter de 2011 estaba una fila de grilla más afuera de lo que calza con MIROVA (D43). Con el borde en 8375 m hay que volver a medir
lo publicado en 2026, para que toda la serie diga que se midió con la misma caja.

**Qué hay.** `union/`: 3.070 pasadas de VIIRS 375 del 1-ene al 29-dic-2026 (NOAA-20, NOAA-21 y Suomi, de día y de noche), medidas en GitHub desde los recortes guardados, sin pedir nada a NASA
(run 53153330266, código 653f53f97). `aplicar_caulle.sh`: lo que corre `aplicar-reemplazo.yml`. `ensayo/`: resumen, cambios, comparación con MIROVA e inventario de alertas.

**Resultado del ensayo** (sobre main en 16ad49099)

- Cambia una sola cifra visible: 2026-11-29 04:36 NOAA-20, de 0,891 a 0,775 MW (MIROVA: 0,78). Sigue siendo alerta del cráter.
- Ninguna alerta deja de verse y ninguna aparece. No se agregan pasadas.
- Sólo cambia el archivo de Cordón Caulle, y en él sólo VIIRS 375.
- Tres pasadas diurnas de Aqua en 0 MW ya estaban con el método anterior y siguen como estaban.
- La vuelta atrás repone los mismos records.

**Qué no cubre.** Lo publicado desde el 30-dic hasta que se active la caja nueva queda con la marca anterior. Hasta el ensayo, ninguna de esas pasadas tiene alerta en la fila que sale, así que su cifra
no cambiaría.

**Antes de aplicar.** El cambio de la caja tiene que estar en main. Etiquetar el commit 653f53f97, que es el que queda escrito en los records, antes de borrar la rama `s255-caulle-recalculo`.

**Vuelta atrás.** `aplicar_historia.py --volcanes PuyehueCordonCaulle --restaurar-desde` con la serie del tag previo. No sirve `git revert`: borraría las noches nuevas.
