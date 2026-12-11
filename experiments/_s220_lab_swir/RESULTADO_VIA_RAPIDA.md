# Resultado de la vía rápida (anexo A): NO CUMPLE, evidencia secundaria en contra

> ⚠️ **Lectura corregida en el anexo B** (`ANEXO_B_LECTURA_CORREGIDA.md`, posterior, segunda verificación de #1304):
> el veredicto por regla sigue siendo NO CUMPLE, pero la vía rápida **no es informativa para decidir**. En Villarrica
> 6 de las 10 noches juzgadas tienen q = 0 (el SWIR no veía fuente): quedan 4 informativas con 1 confirmada y CUMPLE
> era inalcanzable; señal débil en contra. Chillán no es evaluable antes de octubre. La recomendación «no gastar la
> prospectiva» queda retirada: la prospectiva sigue siendo la prueba válida. El texto de abajo se conserva como se
> escribió.

Anexo commiteado en `ec1fd5687` (2026-12-11 17:48:43 UTC); `via_rapida.py evaluar` corrido una sola vez a las 18:34
UTC del mismo día, desde ese commit. Vía rápida aprobada por Nicolás el 2026-12-11. Todos los números salen de
`salida_via_rapida.txt`, `resumen_via_rapida.txt`, `salida_armar_via_rapida.txt` y `salida_swir_s2_historia.txt`.

## 1. Fenómeno y pregunta

En las noches en que MIROVA (y producción) no publicaron nada, el laboratorio, con un umbral más permisivo sólo en el
cráter, vio calor en Nevados de Chillán y Villarrica. ¿Había ahí una fuente de alta temperatura visible en el
infrarrojo de onda corta de Sentinel 2 de la tarde siguiente o anterior?

## 2. Insumos

- Brazos armados sin problemas: p250 y sin zona con las mismas pasadas, 2.972 en Chillán y 3.110 en Villarrica, y el
  p250 igual, clave por clave, al que juzgó NHI.
- Historia de Sentinel 2 del 2026-02-14 al 11-27 con el lector y el piso A de la capa: 141 escenas en Chillán y 139 en
  Villarrica, 0 fallas. Landsat: SIN DATO (credenciales sólo en Actions).
- Noches (2026-02-15 a 11-26): Chillán 47 S, 65 A, 173 N; Villarrica 31 S, 43 A, 211 N. Cobertura igual en las 285
  noches de los dos.

## 3. Controles

| control | resultado |
|---|---|
| cobertura | 0 noches desiguales en los dos volcanes: pasa |
| volcanes con fuente (escenas con píxel caliente en la región nula) | Chillán 17, Villarrica 24: los dos |
| C1, código (200 réplicas en noches N) | 2,5 % con p < 0,05 (límite 10 %): pasa |
| C2, sensibilidad sobre lo que publica producción | Chillán 4 de 12 (0,33): insensible, no vota. Villarrica 11 de 20 (0,55): vota |
| C2 positivo (Villarrica) | 11 de 20 confirmadas contra q medio 0,076, p 4,0e-9: la vara se separa del nulo |
| nulo temporal (informativo, Villarrica) | 13 de 48 noches N con la fuente visible en el lugar de lo que publicó producción (0,27): la fuente no es fija en el SWIR |

## 4. Resultado

| volcán | unidades S | juzgadas | CONFIRMADAS | FALSAS | SIN DATO | p | vota |
|---|---|---|---|---|---|---|---|
| Villarrica | 31 | 10 | 1 | 9 | 21 | 0,765 | sí |
| Nevados de Chillán | 47 | 9 | 0 | 9 | 38 | 1,0 | no (vara insensible) |

Conjunto que vota (Villarrica): J 10 (al menos 8: con poder), C 1, q medio 0,110, p 0,765. Para p < 0,05 hacían falta
3 confirmadas y para CUMPLE 5. **Regla 8: NO CUMPLE.** Lectura fijada antes (anexo A §A.6): **evidencia secundaria en
contra**; recomendación, no gastar la prospectiva en estos dos volcanes salvo que se quiera la confirmación limpia.

## 5. Lectura geológica

- En Villarrica, la vara ve el lago de lava en 11 de 20 noches en que producción publica (0,55). Si todo lo que agrega
  el laboratorio fuera calor de la misma clase, se esperarían del orden de la mitad confirmadas; se confirmó 1 de 10.
  Cuatro de las nueve FALSAS están a menos de 1 km del cráter (0,23 a 0,83 km), en escenas limpias sin píxel caliente:
  el laboratorio vio algo en el cráter que el SWIR de esa fecha no muestra como fuente de alta temperatura. Puede ser
  un calor más frío o más chico que el umbral del piso A (lago bajo, desgasificación), o un artefacto; esta vara no los
  separa.
- En Chillán la vara sólo confirma 4 de 12 noches de producción: el domo no siempre se ve en el SWIR a la hora de la
  pasada, y la vara no sirve para juzgar ahí. Las 9 S juzgadas quedan FALSAS, descriptivas, sin voto.
- Secundaria: estas noches ya se miraron con NHI (S203), que tampoco vio exceso en estos dos volcanes.

## 6. SIN DATO

Landsat; calor de baja temperatura; causa física de cada FALSA; los otros ocho volcanes y Planchón-Peteroa (fuera del
anexo); la elegibilidad fue 10 de 31 (Villarrica) y 9 de 47 (Chillán), con 59 unidades S sin escena limpia.
