# caminos.md (VA, verificador del frente A, S213)

Escrito ANTES de abrir cualquier archivo citado por los hallazgos. Sólo conozco título, archivo:línea y gravedad
de cada uno. Cada camino es una forma en que la afirmación podría estar mal.

## 301: un sensor puede dejar de llegar (Aqua de noche desde 2026-12-03) y el tablero sigue en «Sistema Operativo»
(frontend/index.html:2469-2483; 2799-2808; frontend/cobertura.js:1-21)
- C301-1 La premisa de datos es falsa: Aqua de noche NO dejó de llegar el 2026-12-03 (ya hay un aviso de pasada no
  medida, #1194, que cubre justo esto; el tablero puede avisar por otra vía distinta del semáforo).
- C301-2 El «Sistema Operativo» no es un semáforo de llegada de sensores sino otra cosa (p. ej. frescura global por
  volcán o del último run), y que no mire sensores por separado es diseño, no defecto.
- C301-3 cobertura.js SÍ marca el sensor ausente en otro elemento visible (banner), y el auditor lo juzga solo por el
  semáforo; el operador sí lo ve.
- C301-4 El código citado en la base e956bd923 difiere del publicado hoy en Pages (el sitio pudo cambiar después);
  el sitio puede mostrar un estado distinto al del código de la base.
- C301-5 La copia local del checkout (rama loop/activo) está atrasada o adelantada respecto de main e956bd92: leer
  sólo desde la instantánea D:\vrp-trabajo\temporales\s213-audit\main.
- C301-6 La ventana de datos: Aqua de noche en diciembre puede no tener pasada nocturna sobre Chile por geometría
  (hora local), así que «ausente» no sería anómalo; comprobar contra pasadas de otros días/estaciones.
- C301-7 La gravedad 2 está mal: si el aviso existe en otro lugar, baja a 1; si el semáforo se usa para decisión de
  alerta, sube.
- C301-8 El mismo patrón vale para otros sensores y el hallazgo es más amplio (segundo camino no cubierto).

## 302: sin publicación de MIROVA en esta pasada se afirma sobre pasadas posteriores al corte de la referencia
(frontend/index.html:3209-3218; 5762-5770; 1774-1815)
- C302-1 «Corte de la referencia» es otra cosa: el corte que usa el código es una constante/fecha que viene del
  CSV vivo en el navegador (remota viva), no de la copia del repo; la vara del auditor es la copia en e956bd923.
- C302-2 El texto no «afirma» nada sobre pasadas posteriores al corte: dice «sin publicación» y el matiz ya está en
  el tooltip o en una nota que el auditor no leyó.
- C302-3 Las líneas citadas son de otra función (la que genera la tarjeta) y el caller transforma el argumento antes
  (p. ej. filtra por corte antes de llamar), de modo que el caso no ocurre.
- C302-4 El caso sólo ocurre cuando la pasada es posterior al último dato de la referencia, y entonces el texto
  correcto sería «aún sin referencia»; hay que ver si el código ya distingue esos dos estados con otra bandera.
- C302-5 El auditor no ejecutó el predicado con node; reconstruyó a mano (regla A97).
- C302-6 El hallazgo es real pero sólo en el borde de la ventana (últimas horas) y por eso invisible al operador.

## 303: el detalle y el mapa general dicen SIN DATOS de un volcán vigilado y tranquilo (Copahue, 295 pasadas)
(frontend/index.html:3326-3338; 5611; 5641)
- C303-1 «295 pasadas» es el conteo de otra ventana/denominador (histórico completo, no la ventana visible); en la
  ventana que muestra el tablero no hay pasadas y «SIN DATOS» es correcto.
- C303-2 «SIN DATOS» se muestra por una razón distinta: p. ej. el volcán no está en el NRT de 11 Tier A (Copahue es
  Tier A, ok) pero el registro del día está vacío; o el rótulo significa «sin detección», lo que es normal y no
  contradice «tranquilo».
- C303-3 El texto lee distinto en el detalle que en el mapa (dos caminos de código distintos) y el hallazgo funde
  dos defectos; uno puede ser cierto y otro no.
- C303-4 Depende de un estado del navegador (filtro de sensor, rango de fechas por defecto) que el auditor fijó de
  una manera particular; con el estado por defecto no aparece.
- C303-5 En el sitio publicado hoy el comportamiento difiere del código de la base (despliegue posterior).
- C303-6 Es intencional: SIN DATOS vs «sin anomalía» es una distinción documentada, y el texto se explica en el
  panel.
- C303-7 Copahue tiene 295 pasadas pero con todas NaN/cloud-masked: «SIN DATOS» sería correcto en sentido de que no
  hubo medición útil.

## 304: el aviso no medido puede desaparecer toda la sesión si la red no responde
(frontend/cobertura.js:52-59; 192-195; frontend/miniaturas.js:64; frontend/agua.js:183; frontend/historia_34.js:98)
- C304-1 fetch sí tiene plazo por otro mecanismo (AbortController, timeout global, service worker) en un archivo
  que el auditor no leyó; «sin plazo» es falso.
- C304-2 «Lectura en curso en caché»: la variable de promesa en caché se resetea en catch/finally, de modo que un
  rechazo no deja el aviso colgado; sólo un fetch que NUNCA resuelve ni rechaza lo dejaría, y los navegadores
  imponen timeout de red eventualmente (minutos).
- C304-3 Que desaparezca «toda la sesión» exige que la promesa jamás se resuelva; en la práctica un TCP muerto
  rechaza en ~minutos. La gravedad puede ser menor, o el efecto no es «toda la sesión».
- C304-4 Las líneas citadas de miniaturas.js, agua.js, historia_34.js no corresponden al mismo patrón (otro
  fetch, con plazo, o es un componente secundario cuya falta no importa).
- C304-5 El hallazgo es SOSPECHA (no probado): hay que simular red colgada (JS en el navegador, interceptar fetch)
  para confirmarlo; si no se puede, SIN DATO.
- C304-6 El aviso tiene un respaldo estático (p. ej. el JSON está inline o precargado), así que su pérdida no deja
  al operador ciego.
- C304-7 Cambios posteriores a la base (PR #1194/#1195/#1196) alteraron cobertura.js.

## 309: la copia de diario.html del predicado no tiene isSummitDetection ni el tope en el camino sin cúmulo
(latente, 0 de 76.078 records difieren)
(frontend/diario.html:279-298; 474-478)
- C309-1 diario.html no es un consumidor del predicado de publicación: sólo muestra otra vista y no necesita
  isSummitDetection (la regla A... del CLAUDE.md dice que las 3 páginas llevan su copia de mirovaEqVrp, así que
  sí lo es; verificar).
- C309-2 La copia de diario.html sí tiene el tope pero con otro nombre/estructura, y el auditor buscó por nombre;
  grep por subcadena (A92).
- C309-3 «0 de 76.078 records difieren»: el instrumento (comparación de predicados con node) no podía ver la
  diferencia si el campo que dispara la divergencia no está en los records (denominador sin el caso); control
  positivo ausente. Que sea 0 puede ser porque ningún record entra en el camino sin cúmulo, no porque las copias
  coincidan.
- C309-4 Los 76.078 son de una ventana/perfil (p. ej. mirova_equivalent ya vía) y no incluyen records de la sombra
  de 34/42 volcanes o de las guardias K, donde el camino sin cúmulo sí ocurre.
- C309-5 Las líneas 474-478 son otra cosa (p. ej. gráfico) y no el camino sin cúmulo.
- C309-6 index.html tiene versiones distintas del predicado que mosaico.html, y diario es la «correcta»: la vara
  de comparación es otra.
- C309-7 Gravedad 1 puede ser alta si diario.html es la que usa el operador cada día; baja si es sólo archivo.

## Caminos generales (aplican a todos)
- G1 Instrumento: verificar con control positivo (mutar una entrada y ver que la medición cambia).
- G2 Aplicar la misma vara que el auditor (base e956bd923) y además el sitio publicado hoy (puede haber avanzado).
- G3 Disco: C: 12 GB libres, D: 15 GB libres; límite 3 GB. Tope temporal 500 MB.

---
sha256 del contenido anterior a esta linea: b8ca51c09e5b37f80faa4dac149671ed4ba2c63d76bfde977030a6d597377903 (7637 bytes)
Hora del servidor: 2026-12-06 12:11:00 UTC. No se vuelve a editar.
