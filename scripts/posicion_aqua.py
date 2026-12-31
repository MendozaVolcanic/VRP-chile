# ════════════════════════════════════════════════════════════════════
# FICHA SDA · posicion_aqua.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Rehacer la posición con que MIROVA midió la historia del satélite Aqua, sin usar nada de MIROVA.
# Lógica        : Resta, foco a foco, la posición de los incendios en la versión rápida (INPE) y en la definitiva (NASA). Esa resta es
#                 el corrimiento de toda la pasada; se le suma a la posición definitiva y se apoya el rayo de nuevo en el relieve.
# Modelo/método : Mediana de diferencias y geometría. Sin aprendizaje automático. No detecta ni mide calor.
# Datos entrada : Focos MODIS de INPE (Brasil) y de FIRMS o MYD14 (NASA), públicos; relieve público. SIN datos personales.
# Limitaciones  : Sin 3 focos que concuerden queda la posición definitiva, y el record lo dice. Sobre 1,2 km es aproximada, y también
#                 lo dice. Sólo reprocesos: el NRT no lo usa.
# Refs/datos    : tests/test_posicion_aqua_s251.py; experiments/_s251_aqua_posicion/. Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S251: la posición rápida de Aqua, reconstruida.

POR QUÉ. NASA entrega Aqua dos veces. La versión rápida ubica al satélite con la órbita que él mismo lleva a bordo; un día después la
rehace con la órbita recalculada y borra la primera. MIROVA mide con la rápida. La imagen es idéntica, pero queda corrida entera a lo
largo de la trayectoria, de unos metros a varios kilómetros, y con eso el calor de un cráter se reparte distinto entre las celdas.

CÓMO. Los incendios son marcas en el suelo que quedaron anotadas dos veces: INPE archiva los que NASA detecta en la versión rápida,
y FIRMS (o el MYD14 definitivo) los de la otra. Es el mismo píxel, con la misma potencia. La diferencia de posición es el corrimiento.

La pareja se busca por potencia y minuto, no por cercanía: si la pasada está corrida más de un píxel, el foco más cercano es otro."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import NamedTuple

import numpy as np

RELIEVE = Path(__file__).resolve().parents[1] / "config" / "relieve_aqua_s251.npz"
M_POR_GRADO = 111195.0
MUNDO = 65536                       # puntos de lado del mosaico de relieve (zoom 8)
INCLINACION = np.radians(98.2)      # de la órbita de Aqua
VENTANA_S = 16 * 60                 # media pasada sobre Sudamérica; la órbita vecina está a unos 99 minutos
MINUTOS_PAREJA_S = 125              # INPE y FIRMS dan la hora al minuto
RADIO_M = 20000.0                   # en 2024 y 2025 la mediana mensual va de 82 a 725 m y el máximo es 14,4 km (13-feb-2025)
COMPROBADO_M = 1200.0               # la alerta más corrida que se comprobó contra MIROVA tenía 1.174 m
TOL_FRP = 0.051                     # las dos tablas redondean la potencia a 0,1 MW
MIN_FOCOS, MAX_DISPERSION_M = 3, 15.0      # regla sellada en S251 antes de medir una cifra
SIGMA_BARRIDO_M = 6.0               # a lo ancho la órbita se mueve poco: 13 m a lo más en las 25 pasadas con verdad conocida


class Focos(NamedTuple):
    t: np.ndarray
    lat: np.ndarray
    lon: np.ndarray
    frp: np.ndarray

    def entre(self, a, b) -> "Focos":
        k = (self.t >= a) & (self.t <= b)
        return Focos(*(x[k] for x in self))


def leer_focos(ruta) -> Focos:
    """INPE (lat, lon, data_hora_gmt, satelite, frp), FIRMS (latitude, longitude, acq_date, acq_time, satellite, frp) o la tabla que
    arma scripts/focos_myd14.py (granulo, hora_utc, lat, lon, frp_mw). Sólo Aqua."""
    import pandas as pd
    d = pd.read_csv(ruta, dtype=str, keep_default_na=False)
    if "data_hora_gmt" in d:
        d, cols = d[d.satelite.str.contains("AQUA")], ("lat", "lon", "frp")
        t = d.data_hora_gmt
    elif "acq_date" in d:
        if d.get("version", d.acq_date).str.contains("NRT").any():
            raise ValueError(f"{ruta}: trae focos de la versión rápida; el corrimiento saldría 0")
        d, cols = d[d.satellite.isin(["Aqua", "A"])], ("latitude", "longitude", "frp")
        h = d.acq_time.str.zfill(4)
        t = d.acq_date + "T" + h.str[:2] + ":" + h.str[2:]
    elif "hora_utc" in d and "frp_mw" in d:
        d, cols = d[d.granulo.str.startswith("MYD14")], ("lat", "lon", "frp_mw")
        t = d.hora_utc
    else:
        raise ValueError(f"{ruta}: no es una tabla de focos conocida ({', '.join(d.columns[:6])})")
    la, lo, frp = (pd.to_numeric(d[c], errors="coerce").to_numpy(float) for c in cols)
    f = Focos(pd.to_datetime(t).to_numpy("datetime64[s]"), la, lo, frp)
    ok = np.isfinite(la) & np.isfinite(lo) & np.isfinite(frp)
    return Focos(*(x[ok] for x in f))


def ejes_trayectoria(lat, sube: bool):
    """(avance, derecha) del satélite sobre el suelo, cada uno (este, norte). `sube`: pasada de día, hacia el norte."""
    a = np.arcsin(np.clip(np.cos(INCLINACION) / np.cos(np.radians(lat)), -1, 1))
    e, n = np.sin(a), np.cos(a) if sube else -np.cos(a)
    return (e, n), (n, -e)


def corrimiento(t, rapida: Focos, definitiva: Focos) -> dict:
    """El corrimiento (rápida menos definitiva) de la pasada que cruza Chile en `t`, o el motivo de no tenerlo."""
    t = np.datetime64(t, "s")
    v = np.timedelta64(VENTANA_S, "s")
    a, b = rapida.entre(t - v, t + v), definitiva.entre(t - v, t + v)
    pares = []
    for i in range(len(a.t)):
        dn = (a.lat[i] - b.lat) * M_POR_GRADO
        de = (a.lon[i] - b.lon) * M_POR_GRADO * np.cos(np.radians(a.lat[i]))
        j = np.flatnonzero((np.hypot(de, dn) < RADIO_M) & (abs(b.frp - a.frp[i]) < TOL_FRP) &
                           (abs((b.t - a.t[i]) / np.timedelta64(1, "s")) <= MINUTOS_PAREJA_S))
        if len(j) == 1:                 # con dos candidatos no se sabe cuál es el mismo píxel
            pares.append((i, j[0], de[j[0]], dn[j[0]]))
    usos = np.bincount([p[1] for p in pares], minlength=len(b.t)) if pares else None
    pares = np.array([p for p in pares if usos[p[1]] == 1], float).reshape(-1, 4)
    n = len(pares)
    if n < MIN_FOCOS:
        return {"focos": n, "motivo": f"{n} focos pareados; hacen falta {MIN_FOCOS}" + (
            " (la tabla definitiva no trae ningún foco de esta pasada)" if len(a.t) and not len(b.t) else "")}
    (we, wn), (se, sn) = ejes_trayectoria(a.lat[pares[:, 0].astype(int)], sube=t.astype(datetime).hour >= 12)
    al, ac = pares[:, 2] * we + pares[:, 3] * wn, pares[:, 2] * se + pares[:, 3] * sn
    m, disp = np.median(al), float(np.median(abs(al - np.median(al))))
    if disp > MAX_DISPERSION_M:
        return {"focos": n, "motivo": f"los {n} focos no concuerdan: dispersión de {disp:.1f} m"}
    # POR QUÉ el barrido se encoge hacia cero: ahí cada foco trae el error del relieve bajo él, que en cordillera pasa de 50 m, y la
    # órbita se mueve pocos metros. Pesa lo medido según cuántos focos hay y cuánto concuerdan.
    b_, db = np.median(ac), 1.4826 * np.median(abs(ac - np.median(ac))) + 1.0
    b_ *= SIGMA_BARRIDO_M ** 2 / (SIGMA_BARRIDO_M ** 2 + 1.57 * db ** 2 / n)
    return {"focos": n, "trayectoria_m": round(float(m), 1), "barrido_m": round(float(b_), 1), "dispersion_m": round(disp, 1)}


def a_mosaico(lat, lon):
    """Columna y fila (con decimales) en el mosaico de relieve, proyección Mercator de la web."""
    y = (1 - np.arcsinh(np.tan(np.radians(lat))) / np.pi) / 2
    return (np.asarray(lon) + 180) / 360 * MUNDO - .5, y * MUNDO - .5


_relieve: dict = {}


def altura(volcan: str, lat, lon):
    if volcan not in _relieve:
        with np.load(RELIEVE) as z:
            _relieve[volcan] = z[volcan].astype(float) / 10, z[volcan + "__origen"]
    m, (i0, j0) = _relieve[volcan]
    x, y = a_mosaico(lat, lon)
    x, y = np.clip(np.nan_to_num(x - j0), 0, m.shape[1] - 1.001), np.clip(np.nan_to_num(y - i0), 0, m.shape[0] - 1.001)
    i, j = y.astype(int), x.astype(int)
    a, b = y - i, x - j
    return (1 - a) * ((1 - b) * m[i, j] + b * m[i, j + 1]) + a * ((1 - b) * m[i + 1, j] + b * m[i + 1, j + 1])


def mover(d: dict, volcan: str, c: dict, relieve: bool = True):
    """(lat, lon) del recorte `d` corridas. Con relieve: al mover el satélite, cada rayo sigue hasta el suelo que hay en el punto nuevo;
    si ahí es más alto, topa antes, del lado del satélite."""
    la, lo = np.asarray(d["lat"], float), np.asarray(d["lon"], float)
    al, ac = c["trayectoria_m"], c["barrido_m"]
    if not al and not ac:
        return la, lo
    k = np.cos(np.radians(la))
    u = np.array([np.nanmedian(np.diff(lo, axis=1) * k[:, 1:]), np.nanmedian(np.diff(la, axis=1))])
    u /= np.hypot(*u)                                   # sentido del barrido: columna que crece
    w = np.array([-u[1], u[0]])                         # avance: perpendicular, hacia donde crecen las líneas
    paso = min(10, la.shape[0] - 1)
    if w[1] * np.nanmedian(la[paso:] - la[:-paso]) < 0:
        w = -w
    s = np.array([w[1], -w[0]])                         # a la derecha del avance
    e, n = al * w + ac * s
    la1, lo1 = la + n / M_POR_GRADO, lo + e / (M_POR_GRADO * k)
    if not relieve:
        return la1, lo1
    tz, az = np.tan(np.radians(np.asarray(d["ang_sensor_zenith"], float))), np.radians(np.asarray(d["ang_sensor_azimuth"], float))
    h0, a, o = altura(volcan, la, lo), la1, lo1
    for _ in range(12):                                 # mirando muy de lado tarda en asentarse
        dh = altura(volcan, a, o) - h0
        a, o = la1 + tz * np.cos(az) * dh / M_POR_GRADO, lo1 + tz * np.sin(az) * dh / (M_POR_GRADO * k)
    return a, o


class PosicionAqua:
    """Da la posición que hay que usar en cada pasada y la marca que va en el record."""

    def __init__(self, rapida, definitiva):
        self.rapida, self.definitiva = leer_focos(rapida), leer_focos(definitiva)

    def corregir(self, volcan: str, granulo: str, d: dict):
        """(lat, lon, marca). marca None: no es Aqua y no se toca."""
        if not granulo.startswith("MYD"):
            return d["lat"], d["lon"], None
        if ".NRT" in granulo or "_NRT" in granulo:
            return d["lat"], d["lon"], {"origen": "rapida"}
        c = corrimiento(datetime.strptime(".".join(granulo.split(".")[1:3]), "A%Y%j.%H%M"), self.rapida, self.definitiva)
        if "motivo" in c:
            return d["lat"], d["lon"], {"origen": "definitiva", **c}
        # POR QUÉ dos nombres: con más de un kilómetro la órbita rápida ya no es la definitiva corrida en bloque. El corrimiento crece
        # mientras avanza la pasada y el rumbo cambia hacia los lados: quedan errores de 20 a 200 m que la dispersión no muestra. Sigue
        # siendo mucho mejor que la definitiva, que está a kilómetros, pero nadie debe leerla como una cifra comprobada.
        origen = "rapida_reconstruida" if abs(c["trayectoria_m"]) <= COMPROBADO_M else "rapida_aproximada"
        return (*mover(d, volcan, c), {"origen": origen, **c})
