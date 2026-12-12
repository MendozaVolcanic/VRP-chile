# Anexo A al preregistro S220: vía rápida, retrospectiva, evidencia SECUNDARIA

Escrito el 2026-12-11, **antes de mirar ningún resultado**: antes de cruzar ninguna noche del laboratorio con ninguna
escena SWIR de la ventana del anexo. Vía rápida aprobada por Nicolás el 2026-12-11; la prospectiva del preregistro
queda para después y no se despacha. La descarga de la historia de Sentinel 2 (sólo descarga y piso A, sin cruce)
empezó a las 17:35 UTC del 2026-12-11, antes de este commit. Su registro de consola escribe, por escena, cuántos
píxeles del piso A marcó; al revisar el avance se vieron las primeras líneas (Chillán, escenas del 16 al 26 de febrero,
todas con 0). Es un dato sólo del SWIR, sin cruce con el laboratorio, y no cambia ninguna regla. Nada más de la
descarga se miró antes del commit.

## A.1 Por qué es secundaria

Las noches que juzga ya se miraron con NHI en el primer intento (S203: Chillán 2 alertas NHI tras 13 noches S contra
7 tras 62 N; Villarrica 3 tras 9 contra 14 tras 67; ninguno con exceso significativo). NHI y el piso A salen de las
mismas imágenes Sentinel 2 y Landsat, así que el resultado no es independiente de lo ya visto. Lo que aporta: mira en
el lugar (disco en torno a la detección) y no un índice de escena, con una vara de alta temperatura cuyo nulo se mide.
Por eso no decide encender nada por sí sola (§A.6).

## A.2 Qué se juzga

- **Volcanes**: Nevados de Chillán y Villarrica, los dos únicos con fuente SWIR en el mes de capa (§4.3 y §5 del
  preregistro). Planchón-Peteroa y los otros siete quedan fuera del anexo.
- **Ventana**: noches del **2026-02-15 al 2026-11-26** (la del primer intento).
- **Laboratorio**: el brazo `_s196_lab_p250` (s 3, piso 0,0025), el que juzgó NHI. **Producción**: el brazo
  `_s196_lab_sinzona` del mismo trabajo y los mismos gránulos. Se arman con `via_rapida.py armar` desde la unión de las
  tandas t1 a t10 (2026-03-01 al 11-23) y las ramas de t11 (run 46013914740, 2026-02-15 al 28) y t12 (run 46013941632,
  2026-11-24 al 26). El armado exige que el p250 resultante sea, clave por clave, el que juzgó NHI, y que los dos
  brazos tengan las mismas pasadas; si no, no se evalúa.
- **SWIR**: historia de **Sentinel 2 L1C** del 2026-02-14 al 2026-11-27 corrida con el lector y el piso A de la capa
  sin cambios (`python -m swir.correr --sensor s2 --desde 2026-02-14 --hasta 2026-11-27 --volcan <V> --base <carpeta
  fuera del repo>`), caja de 5 km de semilado como la capa diaria. **Landsat queda fuera**: su lector exige las
  credenciales USGS, que viven sólo en los secretos de Actions; no se agregan credenciales nuevas. SIN DATO Landsat.

## A.3 Vara, nulo y prueba

Las del preregistro, con el evaluador sellado corregido (sha256 en §11), sin cambiar ninguna pieza: pasada nocturna
con la regla del almacén en los dos brazos; una unidad por noche S en la pasada publicada del laboratorio de mayor
VRP; escenas de una fecha (la misma, la anterior, la siguiente; cada fecha una vez por volcán); radio por sensor y
cenit más 0,5 km; **juzgada sólo si una escena limpia de esa fecha contiene el disco**; CONFIRMADA si hay un píxel
caliente del piso A en el disco en alguna escena de la fecha, si no FALSA; SIN DATO lo demás. Nulo q por unidad con
2.000 posiciones sorteadas en la región nula; prueba Poisson binomial de una cola.

## A.4 Controles

- **Cobertura**: más de 5 % de noches desiguales entre los brazos en un volcán: INVALIDO.
- **C1** (control del código, 200 réplicas en noches N): más de 10 % con p < 0,05: INVALIDO.
- **Volcanes con fuente** (ciego): al menos 2 escenas Sentinel 2 de la ventana con píxel caliente en la región nula.
- **C2, sensibilidad** (lo que producción publica en esos volcanes en las mismas fechas): unidades en las noches A, en
  la pasada publicada del brazo sin zona de mayor VRP; un volcán vota con al menos 5 juzgadas y al menos la mitad
  confirmadas; el conjunto de los que votan se separa de su nulo (p < 0,05).
- **Nulo temporal** (informativo): la vara en las noches N, en las posiciones de lo que publicó producción en otras
  noches. Dice si la fuente es fija.
- **C3 no se aplica**: la producción publicada de febrero a noviembre se reprocesó después (día abierto, I04 saturadas
  al techo), así que no es la de esas fechas; el brazo sin zona es la producción de noche de ese código y sus
  controles de identidad pasaron en cada tanda (salidas `identidad_control` y `no_actua_*` de cada corrida).

## A.5 Reglas de decisión

Las del preregistro §7 (1 a 8), con los volcanes del anexo como primarios y sin C3 ni Planchón-Peteroa, aplicadas por
`via_rapida.py evaluar` (`evaluar_ventana`, probado contra `veredicto` en cuatro casos sintéticos). J_MIN 8, CUMPLE
con p < 0,05 y al menos la mitad confirmada. Poder esperado (§5): unas 15,6 unidades; con 15, potencia de CUMPLE 0,37,
0,58, 0,77 y 0,97 si la fracción de lo agregado que la vara puede ver es 0,4, 0,5, 0,6 y 0,8; la elegibilidad se
midió en noviembre y diciembre y en invierno se espera menor (sin medir).

## A.6 Regla de lectura, fijada antes (evidencia secundaria)

| veredicto del anexo | lectura |
|---|---|
| CUMPLE | evidencia secundaria a favor: no enciende nada por sí sola; se presenta a Nicolás con la prospectiva como confirmación limpia |
| SEÑAL PARCIAL | evidencia secundaria mixta: no encender; decide la prospectiva |
| NO CUMPLE | evidencia secundaria en contra: recomendar no gastar la prospectiva en estos dos volcanes, salvo que Nicolás quiera la confirmación limpia |
| SIN PODER, SIN DATO (vara insensible), INVALIDO | no contesta; queda la prospectiva |

Si el nulo temporal muestra que la fuente aparece en la mayoría de las noches N, el informe dice que la prueba fue
sobre todo espacial (las extras caen donde está la fuente fija) y que no muestra más calor esa noche en particular.
Ninguna regla se ajusta después de mirar.
