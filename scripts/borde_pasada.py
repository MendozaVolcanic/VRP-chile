# ════════════════════════════════════════════════════════════════════
# FICHA SDA · borde_pasada.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Decir si una pasada que no dejo record es una en que el satelite paso de lado (borde) u otra cosa.
# Lógica        : Relee la geolocalizacion del granulo y repite la regla con que la via descarta un granulo que no
#                 cubre el volcan: menos de 100 pixeles a 45 km del centro de la grilla de MIROVA o, en MODIS y
#                 VIIRS 375, el pixel mas cercano a mas de 5 km. Ante cualquier duda, «otro».
# Modelo/método : Regla deterministica de geometria. Sin aprendizaje automatico.
# Datos entrada : Archivo de geolocalizacion de NASA ya bajado; grillas_mirova.yaml. SIN datos personales.
# Variables     : latitud y longitud de los pixeles; distancia al centro de la grilla.
# Limitaciones  : No cambia ninguna deteccion ni ningun valor publicado: solo explica una ausencia. Un granulo con
#                 algun pixel sin posicion, o que termina antes del volcan, sale «otro» aunque no haya perdida.
# Refs/datos    : pipeline/mirova_v750_codigo.py::calcular_vrp_granulo. Entrenamiento: No aplica (sin ML).
#                 Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""S237 (auditoría de Codex, ronda 18, R18-A-01 y R18-A-03; aprobado por Nicolás el 2026-12-24): el motivo de una pasada
sin record.

POR QUÉ. El satélite barre una franja y a veces el volcán queda en la orilla: hay imagen, pero ningún píxel encima. Eso
no es una pérdida. Si desapareciera una pasada que sí cubría el volcán, por un defecto nuestro, desde fuera se vería
igual. La geometría las separa. El error grave es llamar «borde» a una pérdida real, porque «borde» no avisa nunca; por
eso sale «otro» si la vía no estaba encendida, el volcán no tiene grilla, el archivo no se puede leer, a algún píxel le
falta la posición (el hueco pudo caer sobre el volcán) o pasa cualquier otra cosa. También si el volcán queda más allá de
la primera o la última línea y no al costado: un archivo que llegó cortado se ve igual, y esa pasada sí se perdió. Si el
volcán estaba en la juntura, lo mide el gránulo vecino, y de eso se ocupa el aviso (vigilar_sombra_34.py).

ES UNA COPIA de la regla de la vía, que devuelve «nada» sin decir por qué (A102). La prueba
tests/test_borde_pasada_s237.py llama a la función real en los dos sentidos: donde ella devuelve «nada», esto dice
«borde», y donde ella mide, no. Los 45 km y los 5 km se leen de la vía; los 100 píxeles están escritos allá."""
from __future__ import annotations

import numpy as np

MIN_PIXELES = 100      # el de calcular_vrp_granulo
GRADO_KM = 111.0       # por lo bajo: un grado de latitud mide 111,19 km con el radio de la vía (6371 km)


def familia(plataforma: str) -> str:
    if plataforma.startswith("MODIS"):
        return "MODIS"
    return "VIIRS750" if plataforma.endswith("_750") else "VIIRS375"


def no_cubre(lat, lon, grilla: dict, fam: str) -> bool:
    """¿La vía descartaría un gránulo con estas posiciones? Exige que todas sean finitas (si no, ValueError)."""
    from pipeline import mirova_v750_codigo as via
    lat, lon = np.asarray(lat), np.asarray(lon)
    if lat.shape != lon.shape or not lat.size or not (np.isfinite(lat).all() and np.isfinite(lon).all()):
        raise ValueError("geolocalización incompleta")
    # Sólo por costo: a menos de 45 km no hay ningún píxel fuera de esta banda de latitud.
    banda = np.abs(lat - grilla["centro_lat"]) <= via.RADIO_RECORTE_KM / GRADO_KM
    d = via._haversine(lat[banda].astype(np.float64), lon[banda].astype(np.float64),
                       grilla["centro_lat"], grilla["centro_lon"])
    d = d[d < via.RADIO_RECORTE_KM]
    tope = via.FAMILIAS[fam]["dist_max_centro_km"]
    return d.size < MIN_PIXELES or (tope is not None and bool(d.min() > tope))


# Líneas por barrido (detectores en el sentido del vuelo): los barridos vecinos se solapan, así que se comparan líneas del
# mismo detector.
LINEAS_BARRIDO = {"MODIS": 10, "VIIRS375": 32, "VIIRS750": 16}


def paso_de_lado(lat, lon, grilla: dict, fam: str) -> bool:
    """¿El volcán queda al costado de la franja, y no delante o detrás de lo que trae el archivo?"""
    from pipeline import mirova_v750_codigo as via
    n, m = lat.shape
    s, c = LINEAS_BARRIDO[fam], 10
    if n <= 2 * s or m <= 2 * c:
        return False
    # Plano local en km, con el volcán en el origen.
    x = (lon - grilla["centro_lon"]) * (GRADO_KM * np.cos(np.radians(grilla["centro_lat"])))
    y = (lat - grilla["centro_lat"]) * GRADO_KM
    i, j = np.unravel_index(int(np.argmin(x * x + y * y)), x.shape)
    if 2 < j < m - 3:
        return False                 # el más cercano no está en la orilla de la franja
    if s <= i < n - s:
        return True
    # En la primera o la última pasada del barredor: si la órbita siguiera, ¿a qué distancia pasaría la orilla?
    en = lambda a, b: np.array([float(x[a, b]), float(y[a, b])])
    p = en(i, j)
    vuelo = p - en(i + s if i < s else i - s, j)
    afuera = p - en(i, j + c if j < c else j - c)
    vuelo = vuelo / np.linalg.norm(vuelo)
    afuera = afuera - vuelo * float(afuera @ vuelo)
    costado = float(-p @ afuera) / float(np.linalg.norm(afuera))
    return costado > (via.FAMILIAS[fam]["dist_max_centro_km"] or via.RADIO_RECORTE_KM)


def _posiciones(fam: str, geo):
    """(lat, lon) del archivo de geolocalización, con el relleno en NaN como en la vía.

    POR QUÉ no se usa leer_geo_l1b en VIIRS: lee además los cuatro ángulos, que aquí no se usan, y en 375 m cada archivo
    tiene 41 millones de píxeles. La prueba compara las dos lecturas."""
    if fam == "MODIS":
        from pipeline import mirova_v750_codigo as via
        return via.leer_geo_mxd03(geo)[:2]
    import h5py
    with h5py.File(geo, "r") as f:
        lat, lon = (f["geolocation_data"][k][:] for k in ("latitude", "longitude"))
    lat[lat < -90] = np.nan
    lon[lon < -180] = np.nan
    return lat, lon


def _misma_forma_modis(l1b, lat) -> bool:
    """Si el MxD03 no calza con el L1B, la vía no corre y sigue K: esa ausencia no la explica esta regla."""
    from pyhdf.SD import SD, SDC
    sd = SD(str(l1b), SDC.READ)
    try:
        return tuple(sd.select("EV_1KM_Emissive").info()[2][1:]) == tuple(lat.shape)
    finally:
        sd.end()


def motivo(volcano: dict, plataforma: str, l1b, geo) -> str:
    """«borde» si la geometría prueba que el gránulo no cubre el volcán; «otro» en cualquier otro caso."""
    try:
        from pipeline import mirova_v750_codigo as via
        from pipeline import profile
        fam = familia(plataforma)
        if not {"MODIS": profile.ENABLE_MODIS_CODIGO_MIROVA, "VIIRS375": profile.ENABLE_V375_CODIGO_MIROVA,
                "VIIRS750": profile.ENABLE_V750_CODIGO_MIROVA}[fam]:
            return "otro"
        cfg = via.FAMILIAS[fam]
        nombre = via.volcan_por_coordenadas(volcano["lat"], volcano["lon"])
        grilla = nombre and via.grilla_del_volcan(nombre, paso_m=cfg["paso_m"], clave_roi=cfg["clave_roi"])
        if not grilla:
            return "otro"
        lat, lon = _posiciones(fam, geo)
        if fam == "MODIS" and not _misma_forma_modis(l1b, lat):
            return "otro"
        return "borde" if no_cubre(lat, lon, grilla, fam) and paso_de_lado(lat, lon, grilla, fam) else "otro"
    except Exception as e:   # sin poder comprobarlo no se dice «borde»; tampoco se bota la corrida por un rótulo
        print(f"  AVISO: no se pudo comprobar la geometría de {getattr(l1b, 'name', l1b)}: {type(e).__name__}: {e}")
        return "otro"
