# Criterio para evaluar la variante NHI sin restricción (propuesta, NO corrida)

Escrito el 2026-12-23, antes de correr nada. Los umbrales son una propuesta: los fija el dueño antes de la corrida y después no
se cambian. Hasta entonces el visor muestra el NHI Tool v1.5 y ofrece, apagada, la variante «junto a calor».

## Qué se evalúa y por qué

La variante sin restricción es el NHI Tool v1.5 sin `b800 > 10` en la clase alta ni `b703 < 70` en la extrema, en todo píxel y no
sólo junto a uno de v1.5. En 7 tomas de Villarrica (2022 a 2024) marcó 150 píxeles de un foco compacto en el cráter, compatible con
lava, donde v1.5 da 0. El riesgo: esos dos filtros sacan nube, nieve y errores de corregistro, y falta saber cuánto de eso
encendería. Peteroa y Villarrica 2025-2026 dieron 0 píxeles agregados en 617 tomas, pero no se contó cuántas tenían nube
brillante sobre el cráter, que es la condición que importa.

## 1. Control de nubes sin calor

- **Áreas y meses sin foco**, elegidos por el VRP nocturno y no por el NHI: ningún VRP mayor que 0 de MIROVA ni de VRP Chile a
  menos de 5 km del cráter en los 15 días antes y después de la toma. Candidatas: Chaitén, Tupungatito, Isluga, Planchón-Peteroa y
  Cordón Caulle.
- **Condición exigente**: `b703 >= 70` en la mitad o más del área. Al menos 300 tomas así, de 3 o más volcanes, y 60 o más en verano
  (cenit solar menor que 35 grados), cuando la nube refleja más en 1,6 um.
- Se informa cuántas tomas tienen `b1600 >= 70` en el área. Con menos de 30, el control no ejercita el filtro que se quita y el
  resultado es «no concluyente», no «pasa».

## 2. Umbral de falsos positivos, fijado antes

- **Pasa** si las tomas del control con algún píxel agregado son el 1 % o menos y el límite superior del intervalo de 95 %
  (Clopper-Pearson) es de 3 % o menos. Con 300 tomas eso admite hasta 3.
- **No pasa** si lo supera, o si algún volcán por sí solo pasa del 3 %.
- Cada toma con píxeles agregados se mira en imagen; el juicio visual se anota, pero no la saca del conteo.

## 3. Contraste con el VRP nocturno de la misma semana

- Tomas con píxeles agregados donde v1.5 da 0 (Villarrica, Láscar, Nevados de Chillán): se busca VRP mayor que 0, de MIROVA y de
  VRP Chile, dentro de 3 días antes o después.
- **Pasa** si el 80 % o más tiene VRP en esa ventana y la proporción supera la de las tomas donde ninguna de las dos marca nada, en
  el mismo volcán y período. Sin esa comparación, un volcán activo casi todo el año daría un acuerdo alto por azar.

## 4. Qué decide

Si pasan 2 y 3, se propone al dueño ofrecerla como opción apagada, con su tasa de falsos positivos a la vista. Si alguno falla o es
no concluyente, queda fuera. En ningún caso reemplaza a v1.5 por defecto. La corrida lleva un verificador con código propio.
