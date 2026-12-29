# La posición rápida de Aqua se reconstruye con los incendios (S251)

**Qué pasa.** NASA entrega Aqua dos veces. La versión rápida ubica al satélite con la órbita que lleva a bordo; la definitiva, con la
recalculada, y la primera se borra. MIROVA mide con la rápida. La imagen es la misma, corrida entera a lo largo de la trayectoria.

**Cómo se recupera.** INPE (Brasil) archiva los focos de incendio de la versión rápida y FIRMS (NASA) publica los de la definitiva. Es el
mismo píxel con la misma potencia: la resta es el corrimiento de la pasada. Se suma a la posición definitiva y se apoya el rayo en el
relieve. No entra nada de MIROVA. Módulo: `scripts/posicion_aqua.py`.

## Resultado (`medir_108.json`, con el módulo tal como quedó)

| Alertas de Aqua con recorte, 2024 a febrero de 2025 | Definitiva | Reconstruida |
|---|---|---|
| Noche (95) | 26 | 88 |
| Día (13) | 2 | 12 |

Gana 72 y no pierde ninguna. «Da la cifra»: a 1 % o 0,01 MW. Perfil `_s172_retro_s250`.

**Las 8 que faltan** no son falta de corrimiento: todas lo tienen, con dispersión de 5 m o menos. Dos quedan a 1,1 % y una a 1,3 %. Las otras
cinco difieren entre 2,5 y 10,9 %, sin explicar; una de ellas mira muy de lado (62 grados).

**Cuánto se corre** (`terra.json`, mediana mensual y máximo de la pasada más corrida, 2024 y 2025):
- Aqua: mediana de 82 a 725 m. El máximo es 14,4 km (13-feb-2025). Por eso la pareja se busca hasta 20 km.
- **Terra: mediana de 1 m, máximo de 6 m en 24 meses. No necesita corrección.**

## Límites

- Quietas: no hay recortes guardados de 2024 ni 2025. SIN DATO hasta recalcular esos meses.
- Que el sentido del barrido pese menos con pocos focos se decidió después de ver un caso (Copahue, 27-dic-2024). No cambia ninguna otra cuenta.
- El suavizado del relieve se eligió con 12 pares del 21 al 27-dic-2026.
- **Sobre 1,2 km la posición es aproximada** y el record lo dice (`rapida_aproximada`). La alerta más corrida que se comprobó tenía 1.174 m.
  Con más, el corrimiento cambia dentro de la misma pasada y el rumbo varía hacia los lados: quedan de 20 a 200 m de error. Pasa de 1 km el
  12 % de los gránulos de 2024, y de 3 km el 1,2 %. Sigue siendo mejor que la definitiva, que ahí está a kilómetros.
- Mirando muy de lado (más de 57 grados) y con mucha pendiente, el apoyo en el relieve no se asienta en algunos píxeles. En las 108 alertas
  no cambia ninguna cifra.
- Para 2026 falta el foco definitivo: `scripts/focos_myd14.py`, en otro PR.

## Verificación

Un verificador en otro modelo, sin contexto, rehízo las 108 con el módulo (iguales) y buscó corrimientos falsos en 234 pasadas de pocos focos
(ninguno). De él salen el nombre `rapida_aproximada`, el máximo de 14,4 km y seis pruebas más.

## Datos

Las dos tablas que pide `--focos-aqua` se arman con `juntar_focos.py`.

Copia de los focos (Aqua y Terra, todas las columnas) y sha256 de cada original: `C:\vrp-trabajo\respaldo_focos_s251\ORIGEN.tsv`.
- INPE: https://dataserver-coids.inpe.br/queimadas/queimadas/focos/csv/mensal/America_Sul/ (enero de 2024 a diciembre de 2026).
- FIRMS: https://firms.modaps.eosdis.nasa.gov/data/country/modis/2025/ (y 2024), diez países de Sudamérica.
- Relieve: https://registry.opendata.aws/terrain-tiles/ (`armar_relieve.py`).
