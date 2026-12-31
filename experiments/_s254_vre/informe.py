"""Arma INFORME.md desde medicion.json: ninguna cifra se copia a mano."""
import json
from pathlib import Path

AQUI = Path(__file__).parent
M = json.loads((AQUI / "medicion.json").read_text(encoding="utf-8"))
F = M["filas"]


def n(x, d=0):
    return f"{x:,.{d}f}".replace(",", " ").replace(".", ",")


def tabla(dias):
    cab = ["Volcán", "Hoy: cada pasada por 6 h", "**Propuesta: noche por 24 h**", "Noche, sólo pasadas con calor",
           "Semanal, todas (Coppola)", "Semanal, sólo con calor", "Trapecios", "Propuesta, sólo VIIRS 375",
           "Máx. detecciones en una noche"]
    claves = ["por_pasada_6h", "noche_todas_24h", "noche_detecciones_24h", "semana_todas_7d", "semana_detecciones_7d",
              "trapecios", "noche_solo_v375"]
    out = ["| " + " | ".join(cab) + " |", "|" + "---|" * len(cab)]
    for f in F:
        if f["dias"] == dias:
            out.append("| " + " | ".join([f["volcan"]] + [n(f[k], 1) for k in claves] + [str(f["max_detecciones_una_noche"])]) + " |")
    return "\n".join(out)


def rango(dias, a, b):
    r = [f[a] / f[b] for f in F if f["dias"] == dias and f[b] > 0]
    return n(min(r), 2), n(max(r), 2)


peor = max((f for f in F if f["dias"] == 365), key=lambda f: f["max_horas_una_noche"])
lo, hi = rango(365, "por_pasada_6h", "noche_todas_24h")
slo, shi = rango(365, "semana_todas_7d", "noche_todas_24h")
alo, ahi = rango(365, "noche_detecciones_24h", "noche_todas_24h")

(AQUI / "INFORME.md").write_text(f"""# Energía emitida en el período (VRE): la suma se hacía por pasada

Medido en un navegador sin ventana sobre el tablero de `main` en `{M['commit'][:9]}`, antes y después del cambio, con la
vista «Combinado» y sólo cráter. Las cifras «hoy» y «propuesta» coinciden con el texto que muestra la página en los 33
casos (11 volcanes, 3 períodos). Los otros métodos se calcularon dentro de la misma página, con sus mismos filtros.
Se regenera con `python experiments/_s254_vre/medir_vre.py` y `python experiments/_s254_vre/informe.py`.

## Qué pasa

La energía radiada es potencia por tiempo. Varias pasadas de una misma noche miran el mismo período, pero cada una con
calor sumaba 6 horas. En el último año, la peor noche fue de {peor['volcan']}: {peor['max_detecciones_una_noche']}
pasadas con calor, contadas como {peor['max_horas_una_noche']} horas. La cifra crecía además con el número de satélites.

## Propuesta

Cada noche (fecha UTC) vale el promedio de sus pasadas medidas, las sin calor incluidas, por 24 horas. La pasada que no
se midió no entra. Cambian la caja y la curva «VRE acumulada» de la página del volcán. No cambian la detección, la
potencia de ninguna pasada ni los datos guardados. `diario.html`, `mosaico.html` y `vista_grafico.js` no calculan VRE.

## Qué cambia para quien mira

- En el último año la cifra de hoy es de {lo} a {hi} veces la propuesta, según el volcán.
- La curva tiene un punto por noche, también en las noches sin calor.
- Las noches nubladas cuentan cero y la cifra tiende a quedar corta.
- La cifra sigue dependiendo de qué sensores se miran: MODIS ve menos las anomalías débiles y, con sus ceros, baja el
  promedio. La columna «sólo VIIRS 375» muestra cuánto.

## Las alternativas

- **Semanal, todas las pasadas** (Coppola et al. 2023, doi 10.3389/feart.2023.1240107, p. 4, método 1): en el último año
  da entre {slo} y {shi} veces la propuesta. La propuesta es en la práctica su versión diaria. El artículo dice que su
  método incluye las escenas con nubes y que por eso probablemente queda algo corto. Su base contiene imágenes con
  anomalía, así que «todas las escenas» admite también la lectura de la columna «semanal, sólo con calor».
- **Noche o semana, sólo pasadas con calor**: supone que las noches o pasadas sin calor no informan nada (nube). En el
  último año, la versión diaria da entre {alo} y {ahi} veces la propuesta. Es la elección si se cree que casi todos los
  ceros son nubes.
- **Trapecios** (Coppola y Cigolini 2013): pide descartar antes las escenas con nube o pluma, y el tablero no lo hace
  en esta cifra. Sin ese filtro da valores muy bajos. No se recomienda.

Ninguno es un valor verdadero: sin saber qué ceros son nube, la energía queda entre las columnas «propuesta» y «sólo
pasadas con calor».

## Últimos 30 días (GJ, el período que abre la página)

{tabla(30)}

## Último año (GJ)

{tabla(365)}

## Toda la serie cargada (GJ)

{tabla(0)}
""", encoding="utf-8")
