# Enmienda al criterio de la variante NHI sin restricción (S237)

Escrita el 2026-12-25 y subida **antes de correr**. Umbrales aprobados por Nicolás el 2026-12-25. Reemplaza las secciones 1 a 3 de
`CRITERIO_SIN_RESTRICCION.md`, que se conserva sin cambios. La sección 4 de ese texto sigue vigente: aunque pase, se propone aparte y
nunca reemplaza a v1.5.

## Por qué se enmienda

- **El criterio anterior no se podía cumplir.** La variante marca todo píxel con 1,6 um de 70 o más. Pedía 30 tomas con ese brillo para
  que la prueba valiera y a la vez admitía 3 tomas marcadas de 300: cumplir lo primero era fallar lo segundo.
- **La calma que pedía casi no existe.** Con VRP 0 en 15 días antes y después quedaban 28 tomas nubladas de 300.
- **El contraste acertaba por azar.** Con VRP mayor que 0 en 3 días, las tomas en cero acertaban 72 % en Villarrica (2022 a 2024) y 97 a
  100 % en Láscar.

El fenómeno: una nube sólo refleja 70 en 1,6 um si es casi perfectamente brillante y el sol está alto. Sobre 30 grados de cenit no
alcanza, salvo reflejos muy dirigidos. Por eso las tomas con sol alto llevan su propio límite.

## Tomas

Lista cerrada: `lista_tomas.csv`, sha256 en `LISTA.sha256`. La hizo `s01_lista.py` sin leer radiancias; las entradas van en
`ENTRADAS.sha256` (VRP y tabla de MIROVA del commit 21ec16bd2). Sólo Sentinel-2 con v1.5 en 0.

- **Control:** Chaitén, Tupungatito, Isluga y el cráter de Cordón Caulle, desde 2025-02-18, sin VRP nocturno mayor que 0,5 MW a 5 km o
  menos (MIROVA ni VRP Chile) en 3 días antes o después. 681 nubladas (705 nm de 70 o más en la mitad del área o más), de ellas 131 con
  el sol a menos de 30 grados del cenit, y 149 despejadas.
- **Aparte, no decide:** Planchón-Peteroa, ya corrida en S234 con 0.
- **Contraste:** Láscar desde 2017 y Nevados de Chillán desde 2025-02-18. Villarrica no entra: ya se corrió entera en S234 y las 7
  tomas de ahí se conocían al fijar el piso de VRP.

Una toma está **marcada** si la variante marca uno o más píxeles dentro del área del laboratorio.

## Umbrales

| Prueba | Pasa si |
|---|---|
| Nubladas, total | 6 marcadas o menos de 681 |
| Nubladas con sol alto | 2 o menos de 131 |
| Nubladas, por volcán | 3 % o menos; una sola toma no reprueba |
| Despejadas (superficies oscuras) | 1 o menos de 149 |
| Contraste con VRP | 80 % o más de las marcadas tiene VRP mayor que 1 MW en un día antes o después, y supera en 40 puntos a las tomas en cero del mismo volcán (ponderadas por marcadas) |
| Mínimo del contraste | 10 marcadas; con menos, no concluyente |

El veredicto es «no pasa» si falla una prueba, «no concluyente» si ninguna falla y alguna no concluye, y «pasa» sólo si pasan todas.

## Reglas de la corrida

- `s02_bajar.py` baja las radiancias y no clasifica. `s03_evaluar.py` clasifica todo de una vez y se niega a correr de nuevo.
- Una toma que no se pueda leer, o que al releer no dé v1.5 en 0 con el área completa, queda sin leer. En los controles cuenta como si
  pudiera estar marcada: si eso cambia el resultado, la prueba es no concluyente.
- Cada toma marcada se mira en imagen. El juicio se anota y no la saca del conteo.
- Un verificador en otro modelo repite todo con código propio.
- Antes de subir esto, `s03_evaluar.py --ensayo` reprodujo en las 950 tomas de S234 los 471 píxeles agregados en 99 tomas.

## Límites conocidos

- Tomas de días seguidos no son independientes: las probabilidades son optimistas. Isluga aporta 68 de las 131 con sol alto.
- La tabla de MIROVA parte el 2026-01-10: en 2025 la calma de los controles descansa sólo en VRP Chile, que parte el 2025-02-15. Por eso
  la lista empieza el 2025-02-18.
- Si menos de 10 tomas nuevas quedan marcadas en Láscar y Chillán, el contraste no concluye.
- El archivo histórico de MIROVA de la serie no trae distancia: en Láscar entra completo, no sólo a 5 km.
