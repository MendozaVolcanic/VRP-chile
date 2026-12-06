# Caminos por los que cada afirmación del frente G podría estar mal

Escrito antes de abrir ningún archivo citado (solo conozco título, archivo:línea y gravedad de cada hallazgo).
Verificador del frente G, auditoría S213. Base: main e956bd92364a2f460b7097304c1cad1003b9fc8d; loop fcca5106e906655bef75194ce1f3429c4a8586dd.

## G-901: «Un alertado sin fondo se publica como calor: su radiancia entera entra a la potencia y nadie lo avisa» (mirova_v750_codigo.py:731-735,919-929; grav. 3)

1. El instrumento mide otra cosa: «sin fondo» podría ser un caso que el código ya descarta aguas abajo (p. ej. vrp por píxel con fondo NaN que se filtra antes de la suma), de modo que la radiancia entera nunca llega a `vrp_mw`.
2. La rama citada (l. 731-735) podría ser inalcanzable: una condición previa (conteo mínimo de vecinos válidos, `isnan` del fondo) impide que un píxel alertado tenga fondo vacío.
3. El `.m` operacional de MIROVA hace lo mismo (resta fondo NaN = 0, o suma radiancia total): entonces es fidelidad, no defecto, y la gravedad cambia. El port podría diferir del `.m` en la dirección contraria (el `.m` lo descarta y nosotros no), lo que empeora el caso.
4. El «nadie lo avisa» podría ser falso: un contador, flag de record (`fondo_perdido`, `bg_missing`) o aviso en el log/ficha ya lo registra y el tablero lo muestra.
5. La frecuencia: el caso puede ocurrir 0 veces en los datos reales (sólo teórico) o sólo en bordes de gránulo; sin medir sobre records reales, la gravedad 3 es especulativa.
6. Un segundo camino que el arreglo no cubre: MODIS (banda 21/22), V375 y V750 tienen ramas distintas; el hallazgo podría valer sólo para un sensor.
7. La copia local atrasada: las instantáneas en D:\...\main\ podrían no ser e956bd923 exacto.
8. La vara: «se publica como calor» depende de lo que el predicado del tablero publica (A97), no del campo del record.

## G-902: «El 0 casos de fondo perdido en parte en MODIS cubre 44 de 511 records; la historia no tiene el campo» (ACTA_CIERRE_AUDITORIA_CODEX_2026-11-24.md:47; grav. 2)

1. El conteo 44 de 511 puede salir de otro universo (ventana, sensor, perfil) que el de «0 casos» del acta; comparar manzanas con peras.
2. La ventana del acta puede no ser la de los datos actuales; los records podrían haber crecido o rotado.
3. «La historia no tiene el campo» puede ser falso: el campo existe en otra ruta (`data/historia_*`, `data/sombra_*`) o bajo otro nombre.
4. El 0 del acta puede haberse medido con un instrumento que sí cubría todos los records (por ejemplo, recomputando desde el gránulo) y el campo sólo es un atajo.
5. El instrumento muerto: un conteo de un campo ausente da 0 igual que «no hay»; se debe distinguir campo ausente de campo en cero (pregunta 2 del instrumento).
6. La cita de la línea 47 puede estar desplazada (documento reeditado en loop/activo); revisar en el commit fcca5106e.
7. La definición de «perdido en parte» podría ser distinta en el acta y en el código.

## G-903: «La regla D-9 (0,05 MW) apaga a MIROVA y no a nosotros: 414 Muy Bajo de VIIRS 375» (clase_mirova.py:107-109; index.html:1354-1379,1773-1792; grav. 2)

1. D-9 es decisión de Nicolás sellada (regla del glosario): la asimetría es a propósito, no un defecto; el hallazgo se convierte en observación de diseño.
2. El 414 puede depender de la ventana, del sensor y del umbral «Muy Bajo» (qué rango); podría contarse con otra vara (`etiquetar` vs. predicado del tablero) y dar otro número.
3. El tablero podría ya mostrar esas alertas como «Muy Bajo» a propósito y rotularlas; entonces no es publicar sin aviso.
4. «Apaga a MIROVA y no a nosotros» confunde dos cosas: D-9 se aplica a la referencia en la evaluación, no al publicar; la asimetría es el propósito (precision honesta).
5. Las líneas de index.html podrían ser de otra función (copia de `mirovaEqVrp` en otras 3 páginas: diario, mosaico) y la afirmación valer sólo en una.
6. El 414 podría duplicar píxeles/pasadas del mismo evento (denominador: pasadas vs. alertas vs. filas).
7. Nulo: ¿cuántos «Muy Bajo» de V375 hay cuando MIROVA sí ve algo? Sin ese estrato no se sabe si el 414 es exceso.

## G-904: «MODIS reproduce la magnitud de MIROVA sólo dentro de ±20 % por pasada; de día 1,21» (mirova_v750_codigo.py:169-185,1264-1294; grav. 2)

1. El ±20 % y el 1,21 vienen de un comentario/constante del código, no de una medición; podrían ser cifras de un documento antiguo (A113: texto viejo) no recomputadas hoy.
2. El 1,21 puede ser una mediana de cociente ours/mirova sobre una muestra pequeña o contaminada por NRT vs Standard (S208), o por referencia OCR (A105, A119).
3. El cociente de día puede deberse a otra causa (A_pix nadir fijo, coeficiente 18,9) y no a «MODIS reproduce con sesgo»; la atribución puede estar mal.
4. Un sesgo de mediana de 1,21 es consistente con la tolerancia prometida, o la promesa nunca fue más estrecha que 20 %.
5. La ventana: antes y después de #535 (A104) o de la vía (2025-02-15) cambian el cociente.
6. El pareo (TOL_S 120 s) puede mezclar pasadas distintas (A109).
7. Un control positivo: ¿la medición vería un sesgo de 2x si existiera?

## G-905: «El corte de 5 km volcán fuera del gránulo se mide desde el centro de la grilla, no desde el cráter (Cordón Caulle a 7,6 km)» (mirova_v750_codigo.py:1135-1142; grav. 2)

1. El `.m` de MIROVA mide el corte desde el centro de la grilla a propósito (fidelidad); entonces es lo correcto para el clon.
2. La distancia 7,6 km puede ser calculada con otra proyección (UTM vs. esfera) o entre otros dos puntos (centro de grilla vs. `crater` vs. catálogo `volcanoes.yaml`).
3. Que el volcán esté «fuera del gránulo» puede no ocurrir nunca con los datos reales (el corte sólo actúa si el centro de la grilla cae en el gránulo y el cráter no).
4. El caso puede estar cubierto por otro camino (la ROI `crater` de Cordón Caulle en `grillas_mirova.yaml` mueve la referencia).
5. El corte de 5 km aplica a MODIS y V375 (D36), no a V750; el hallazgo podría estar citando el sensor equivocado.
6. La copia de la línea en otro archivo (copias en línea, A102) podría medir desde el cráter.

## G-906: «MODIS publica alertas diurnas con las constantes diurnas del .m de VIIRS 750 y la vara no las evalúa» (mirova_v750_codigo.py:564,1160; grav. 2)

1. D36 declara explícitamente esta herencia («heredan de 750 el resto sin medirlo aparte»): ya está documentada; no es hallazgo nuevo, y la gravedad depende de si hay medida.
2. «La vara no las evalúa» puede ser falso: `banco_paridad.py` o la guardia diurna sí estratifican por día/noche y miden MODIS de día.
3. MODIS de día puede estar apagada (MIR sólo nocturno; qué se publica de día) y las constantes diurnas sólo sirven para el NTI.
4. Las líneas 564 y 1160 pueden ser constantes distintas de las que usa MODIS (sensor-específicas por diccionario), de modo que MODIS no hereda.
5. Relación con G-904 (1,21 de día): fusión posible; la causa podría ser ésta o no.
6. El `.m` de VIIRS 750 podría traer constantes diurnas idénticas a las de MODIS en MIROVA real (MIROVA-MODIS usa las mismas).

## G-910: «Un record guarda potencia de cúmulo negativa y el tablero la devuelve sin recorte» (index.html:1374-1379; grav. 1)

1. La regla A10/D36 dice: si la suma es negativa, `vrp_mw` = 0; el record podría estar guardado negativo pero otra capa (`mirovaEqVrpDisplay`) recorta antes de graficar.
2. El record citado puede ser de un perfil `experimental` o de la guardia K, fuera de la vía.
3. «Sin recorte» podría ser el diseño: potencia de cúmulo negativa = ausencia de calor, y devolverla es información (no se pinta).
4. La línea 1374-1379 en index.html puede no ser la copia que usan diario.html y mosaico.html.
5. El record puede no existir en main (fuera de main, o posterior a la base).
6. Se podría tratar de un valor negativo diminuto (redondeo), sin consecuencia.

## Caminos transversales

- Vara: «publica» = predicado del tablero con node vía `scripts/banco_paridad.py::correr_node` (A97), no reconstrucción a mano.
- Memoria: ningún proceso mío > 1,5 GB; nada de pytest salvo un archivo suelto; C: y D: con ~12-14 GB libres (parada en 3 GB).
- Instantáneas D:\vrp-trabajo\temporales\s213-audit\main\ pueden diferir del commit; verificar con `git` (`git show e956bd923:<ruta>`) cuando algo sorprenda.
- El auditor pudo haber leído `data/` de una copia local atrasada (regla 5 de frescura): contrastar con `git show` del commit base.

---
sha256 del contenido anterior a esta línea: 3b3ac93d032efa4351cb8cdaf19d51d907699dad9eaa72633fe4622443cb1afd
Hora del servidor (date -u de este computador, fin de escritura): Sun Dec  6 12:49:41 UTC 2026
No se vuelve a editar.
