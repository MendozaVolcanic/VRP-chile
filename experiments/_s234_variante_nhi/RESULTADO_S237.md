# Resultado: variante NHI sin restricción (corrida única, 2026-12-25)

**No concluyente.** En los controles no se equivocó ni una vez: 0 marcadas en 681 tomas nubladas y en 149 despejadas. El contraste con
VRP no alcanza a decidir: sólo 4 tomas nuevas marcadas (las 4 con VRP), y el criterio pedía 10. Según lo acordado, la variante **queda fuera**
del visor.

Criterio: `ENMIENDA_S237.md`, subido en 8d9714b6e antes de correr. Se leyeron las 1.871 tomas de la lista, ninguna quedó sin leer y
todas reprodujeron v1.5 en 0. Detalle en `resultado.json` y `resultado_tomas.csv`.

| Prueba | Marcadas | Límite | Resultado |
|---|---|---|---|
| Nubladas, total | 0 de 681 | 6 | pasa |
| Nubladas con sol alto | 0 de 131 | 2 | pasa |
| Despejadas | 0 de 149 | 1 | pasa |
| Chaitén, nubladas | 0 de 203 | 6 | pasa |
| Tupungatito, nubladas | 0 de 287 | 8 | pasa |
| Isluga, nubladas | 0 de 127 | 3 | pasa |
| Cordón Caulle, cráter, nubladas | 0 de 64 | 1 | pasa |
| Contraste con VRP | 4 marcadas: Láscar 4 de 432, Nevados de Chillán 0 de 311 | 10 como mínimo | no concluyente |

Planchón-Peteroa, que no decide: 0 de 298.

## Las cuatro tomas marcadas (Láscar)

| Toma | VRP máximo en un día | 0,7 um | 1,6 um | 2,2 um | Distancia al centro |
|---|---|---|---|---|---|
| 2019-01-24 | 5,2 MW | 87 | 97 | 28 | 38 m |
| 2019-11-30 | 5,8 MW | 104 | 71 | 31 | 20 m |
| 2019-12-05 | 5,2 MW | 124 | 78 | 31 | 20 m |
| 2022-10-30 | 5,8 MW | 140 | 70,0 | 30 | 20 m |

Radiancias en W m-2 sr-1 um-1, un píxel por toma. **Juicio visual, que no cambia el conteo:** en las cuatro hay un foco compacto y caliente
dentro del cráter, en el mismo lugar, sobre un entorno brillante. Ninguna parece borde de nube. v1.5 da 0 ahí porque el píxel supera
70 en 0,7 um y lo toma por nube o nieve. Las cuatro entraron por ese filtro; ninguna por el de superficies oscuras. Imágenes en `imagenes/`
(izquierda, sin pintar; derecha, el píxel en verde y el borde del área).

## Qué se puede decir y qué no

- **Falsos positivos:** con 0 en 681, la tasa real queda bajo 0,6 % (límite superior de 95 %); con sol alto, 0 en 131, bajo 2,8 %.
- **Por qué no se encendió:** la nube más brillante de los controles llegó a 59 en 1,6 um (Isluga, 2025-12-05; `s04_mirar.py`), bajo el corte de 70.
- **Qué prueba el cero, y qué no:** ninguna toma de control llegó a la zona donde actúan los filtros quitados: ni un píxel con 1,6 um de 70 o
  más, ni uno oscuro (0,86 um de 10 o menos) con 2,2 um sobre 2 (el máximo fue 1,16). Dice que en estos volcanes y fechas la nube no alcanza
  el corte; no dice qué pasaría si lo alcanza. La prueba de superficies oscuras, en particular, casi no exigió a la variante.
- **Lo que gana es poco:** 4 tomas de 743 en Láscar y Chillán, un píxel cada una. En esas 4 tomas v1.5 daba 0.
- **El acuerdo de 4 en 4 no prueba nada por sí solo:** en Láscar, 35 % de las tomas en cero también tiene VRP mayor que 1 MW en un día.
- **No se cambia el criterio después de ver esto.** Para concluir harían falta tomas que nadie haya visto, con un criterio escrito antes.
- Tomas de días seguidos no son independientes. En 2025 la calma de los controles descansa sólo en VRP Chile.

## Verificación independiente

Otro modelo, con código propio, repitió las 1.871 tomas: cero diferencias en píxeles, marcadas y resultado de cada prueba. Volvió a bajar
de la fuente las 4 marcadas y 16 de control, y las radiancias coinciden. Sembró píxeles sobre el corte en tomas reales y se marcan: el cero no es un
instrumento muerto. También ve foco caliente compacto en las cuatro. No comprobó las otras 1.851 lecturas ni las fuentes de VRP contra
su origen.
