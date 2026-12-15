# Criterio de publicación del día histórico (2026-09-01 al encendido), 11 Tier A

Escrito el 2026-12-15, antes de despachar el reproceso. Las cotas no se cambian después de ver resultados; si una resulta
mal puesta, se anota como desviación y decide Nicolás. Lo aplica `despues/veredicto.py`, que da el peor de los puntos.

**No es un criterio a ciegas.** El A/B diurno de S190 (`experiments/_s190_diurno/INFORME_VEREDICTO.md`) ya midió de día
parte de este tramo (1 al 20 de septiembre y 1 de octubre al 15 de noviembre), y sus resultados agregados se usaron para
poner las cotas junto con los de #1278 (S217).

## Qué se agregaría y qué no

Sólo records diurnos (elevación solar sobre 0 con la función de `pipeline/store.py`), de la vía, con el perfil
`_s172_retro_s228dia`, cuya pasada y sensor no existan ya: MODIS desde el 2026-09-01 hasta antes del 2026-10-31 12:35 UTC;
VIIRS 375 y 750 hasta antes del 2026-11-26 17:48 UTC (primer record diurno publicado de cada uno). Las noches y el día
MODIS ya publicado del reproceso son control: nunca entran.

## La regla

| Punto | PUBLICA | VA A NICOLÁS | DETIENE |
|---|---|---|---|
| C1 Corrida | todos los trozos, vía en 100 %, 0 búsquedas o descargas fallidas; records de día sobre pasadas de CMR: MODIS 87 %, VIIRS 375 90 %, VIIRS 750 97 % o más en cada satélite | | cualquier falta (se relanza el trozo) |
| C2 Igualdad con lo ya publicado (mismo producto, 5.000 pasadas o más) | hasta 0,5 % distintas y ninguna cambia lo que el tablero publica | hasta 2 % distintas, y hasta 5 cambian de publicación | más que eso |
| C3 Integración | 0 records previos cambiados, 0 alertas perdidas (`inventario_alertas_reemplazo.py`) | | cualquiera |
| C4 Alertas diurnas de la tabla de MIROVA de 1 MW o más con VRP nuestro, por sensor | 80 % o más | 50 a 80 % | menos de 50 % |
| C5 Razón nuestro sobre MIROVA, mediana (5 pares o más) | 0,80 a 1,25 | 0,67 a 1,50 | fuera de eso |
| C6 Publicadas en pasadas que la tabla da RUTINA, fuera de Chillán, por sensor | hasta 0,6 % | hasta 1,5 % | más |
| C7 Publicadas de 1 MW o más fuera de Chillán sin alerta de MIROVA, en total | hasta 8, ninguna de 10 MW o más | 9 a 20, o alguna de 10 MW o más | más de 20 |

De dónde salen: C1, la tasa de producción de día desde el encendido (MODIS 92 a 94 %, VIIRS 375 95 %, VIIRS 750 100 %) menos
unos puntos. C4 y C5, #1278 recuperó 19 de 21 con mediana 1,000. C6, el A/B de S190 publicó 8 de 2.620 negativos en VIIRS
375 (0,3 %), 1 de 2.223 en MODIS y 0 de 2.910 en VIIRS 750; la cota es el doble. C7, ese A/B dio 6 en 115 días; aquí son 86.

Denominador de C4 en el tramo: MODIS 6, VIIRS 375 37 y VIIRS 750 30 alertas de 1 MW o más, todas de Chillán salvo una de
Láscar. Fuera de Chillán la tabla casi no tiene alertas diurnas: ahí el riesgo es publicar de más, y lo miden C6 y C7.

## Cómo se lee

- **Tabla y OCR van separados.** Decide la tabla (latest.php). El OCR se informa: de día su distancia no es confiable (la
  regla de la estrella verde toma la última pasada).
- **«Sin fila» no es «MIROVA no la vio».** La tabla tapa pasadas. C7 cuenta también las sin fila, pero para decir que
  MIROVA no alertó hay que mirar su imagen Latest10NTI.
- **Las lejanas** (`far`) no las publica el tablero como alerta: se listan aparte, con magnitud y distancia, y no detienen.
- Chillán queda fuera de C6 y C7 porque está en erupción y una alerta nuestra de más puede ser calor real.
- Con PUBLICA, el PR lleva igual la lista de las de C7 y la de las lejanas, y se fusiona con la ficha al día.
- Con VA A NICOLÁS, se lleva cada caso con su imagen. No se publica una parte de los sensores por cuenta propia.

## Vigilancias y auditorías: qué ajustar en el PR que publique

1. **Auditoría semanal, MODIS.** Su frontera es el primer record diurno MODIS publicado, sin piso: pasa sola del
   2026-10-31 al 2026-09-01 y entran a la ventana de 60 días las alertas diurnas de MIROVA posteriores a su inicio. Como
   el tramo queda completo, contarlas es correcto. Una que no publiquemos será un aviso nuevo y verdadero. Hay que
   decirlo en la ficha: la fila v1.216 dejó el cambio de la semanal MODIS a decisión de Nicolás.
2. **Auditoría semanal, VIIRS.** El piso de R13FAA-102 (2026-12-02) la deja sin mirar este tramo: no inventa pérdidas.
   Pero `nuestros_por_noche` no aplica esa frontera a los records NUESTROS: un record diurno anterior al piso entra en la
   «noche» de su fecha UTC, puede tapar una alerta nocturna perdida y mueve la razón de magnitud. **Ajuste necesario
   antes de publicar**: saltar ahí los records que `es_pasada_diurna_descartada` descarta (`parche_auditoria.diff`, con
   su prueba). Ya ocurre hoy con los 366 records de #1278.
3. **Contar VIIRS de día desde septiembre** (bajar el piso) es otra decisión, aparte: cambia el denominador de la
   semanal. No hace falta para publicar.
4. **No tocar** `DIA_DESDE` de `scripts/corte_dia_barrido.py`: es la fecha de encendido y la usan el barrido y el piso.
5. **comparacion.html**: su sección de día (MODIS) pasa a empezar el 2026-09-01. Es lo correcto.
6. Correr la auditoría, las tres vigilancias de guardia K y el banco antes y después, y pegar el diff en el PR.
