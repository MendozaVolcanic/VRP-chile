# Caminos por los que el cambio podría estar mal (escritos antes de abrir INFORME.md y salidas/)

Vistos antes: sólo el diff del worktree (scripts, tests, docs).

1. Otros consumidores de `_piso_dia`, `_INICIO_DIA_VIIRS`, `inicio_dia_viirs`, `DIA_DESDE`: el piso nuevo podría llegar a código que
   decide otra cosa (MODIS, barrido, frontend, workflows, sombra). Prueba: grep en scripts/, pipeline/, frontend/, .github/ y lectura de cada uso.
2. La clave `("mirova_equivalent","VIIRS")` es por perfil y sensor: ¿`sensor` llega como "VIIRS" siempre, o también "VIIRS375"/"VIIRS750"?
   ¿El perfil `experimental` o la sombra de los 34 usan PROFILE_NAME distinto y caen a la regla derivada? Prueba: leer el call site y correr con distintos nombres.
3. Cobertura diurna desde 1-sep no pareja: por sensor (375 vs 750) y por volcán puede haber huecos (días sin record, un sensor que sólo
   existe desde otra fecha, día con 0 records diurnos). Prueba: contar records VIIRS diurnos por volcán x sensor x día desde 1-sep en los 11 JSON.
4. La definición de "diurno" y de la frontera (primer record VIIRS diurno desde el piso): ¿un record suelto de día entre 1-sep y el verdadero
   inicio mueve la frontera? Prueba: calcular frontera con la función real sobre los datos reales.
5. La prueba nueva podría pasar con el cambio roto (aserción débil o monkeypatch que ya fija el resultado). Prueba: mutaciones (borrar el `if fijo`,
   cambiar la fecha, clave equivocada) y ver que falle por aserción, no por error de importación.
6. El ajuste de fixture (`PISO_DIA_AUDITORIA = {}`) podría ocultar que, en producción, la regla derivada ya no se ejercita y la prueba de
   integración de la frontera real (con datos) ya no cubre el camino vivo. Prueba: leer qué pruebas ejercen el camino con el piso nuevo.
7. Efecto en veredicto: las alertas VIIRS diurnas de MIROVA 1-sep a 2-dic pasan a contar; si nuestra pasada existe pero con la distance_class
   "far" (regla radiante D8') o distinta hora (>7 min) se vuelven falsas pérdidas protegidas. Prueba: recalcular el emparejamiento con la tabla.
8. Fuga de zona horaria / fecha: datetime(2026,9,1,tzinfo=UTC) frente a comparación con timestamps naive o con strings; frontera exacta de 1-sep 00:00.
9. Destellos: mediciones dT4/dT5 contra la definición de S223 (vecindad, resta de mediana, umbral conservador) podrían estar con vecindad distinta.
sha256 a49c1135232fe18f7157778176514a9afcfb37f42ee37730b9b6f421ed612f04 ; 2026-12-21 03:36:13 UTC (antes de abrir INFORME.md y salidas/; el sha es del archivo sin esta línea)
