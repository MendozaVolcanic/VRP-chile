# Enmienda 1 (PROPUESTA, 2026-12-13): no aplicada, no cambia la corrida sellada

Estado: propuesta. La corrida sellada (`PREREGISTRO.md` §10, `salida/`, `salida_anticipacion.txt`) se conserva tal
cual y su resultado por la regla sigue siendo «SÍ por la regla». Esta enmienda la pide el verificador limpio
(`verificador/VEREDICTO.md`) para un segundo análisis, que tendría que sellarse aparte antes de correr.

## Por qué

La corrida sellada mostró cuatro defectos de la regla, no del código (verificador, gravedad 2 y 1):

1. **p de azar degenerado.** λ se estimó como un punto sobre pocas noches tranquilas (55 en Nevados de Chillán, 5 en
   Villarrica); cero cúmulos dio p = 0. Con 0 cúmulos en 55 noches, la cota superior de Poisson al 95 % da p ≈ 0,81 en
   30 noches.
2. **Borde de ventana.** La «primera noche» depende de dónde empieza la ventana de 30 noches: en E1 MIROVA ya había
   alertado el 2026-05-13, tres noches antes del inicio.
3. **Noche aislada que abre una racha.** En E2 la racha «sostenida» la abre una pasada MODIS aislada (2026-08-30)
   seguida de tres noches frías.
4. **Pasadas sin par.** En E1 la primera noche de producción es una pasada VIIRS 375 que la tabla de MIROVA no lista:
   sin dato, no «MIROVA no vio».
5. (Gravedad 1) El T0 de E2 no sigue al pie de la letra la regla del §7: las fuentes traen una columna de 380 m el
   2026-09-18.

## Qué cambiaría (propuesta)

- **Costo**: usar la cota superior de Poisson al 95 % de λ (no el punto) y medirlo en un tiempo tranquilo de al
  menos 300 noches por volcán (producción sin publicación a ±15 noches como sustituto de MIROVA antes del 2026-01-10,
  como en `investigacion/i2_costo_ampliado.py`). Sin ese mínimo, el episodio es SIN_COSTO y no vota.
- **Ventana**: empezar la búsqueda en la noche siguiente a la última alerta de MIROVA anterior a T0 − 30 (o en
  T0 − 30 si no hay), para que la «primera noche» no sea una elección del borde.
- **Racha**: la noche que abre la racha tiene que tener al menos otra noche con señal en las dos siguientes.
- **Pareo**: contar sólo pasadas que la tabla de MIROVA también lista (rutina o alerta) al minuto.
- **E2**: correr también con T0 = 2026-09-18 y dar los dos.
- **Placebo preregistrado**: misma regla en inicios sorteados de tiempo tranquilo; CREÍBLE exige que la fracción de
  episodios con anticipación supere a la del placebo con p < 0,05.

## Qué se espera (dicho antes de correr)

Por la investigación posterior (`investigacion/`) y el placebo del verificador (rachas antes de un inicio de MIROVA en
50 a 60 % de los casos, contra 49 a 57 % en noches tranquilas cualquiera), lo esperable es NO o NO_SE_PUEDE_SABER. Si
se corre, el resultado se informa sea cual sea.
