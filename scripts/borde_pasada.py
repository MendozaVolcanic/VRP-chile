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


# Líneas por barrido (detectores en el sentido del vuelo): los barridos vecinos se solapan hacia la orilla, así que se
# comparan líneas del mismo detector.
LINEAS_BARRIDO = {"MODIS": 10, "VIIRS375": 32, "VIIRS750": 16}
BARRIDOS = (5, 30)        # mínimo y máximo de barridos para trazar la orilla
MAX_ADELANTE_KM = 150.0   # más lejos que esto en el sentido del vuelo no se extrapola la orilla
HOLGURA = 0.02            # km de duda por km extrapolado (medido con una órbita simulada, ver la prueba)


def paso_de_lado(lat, lon, grilla: dict, fam: str) -> bool:
    """¿El volcán queda al costado de la franja, y no delante, detrás o en medio de lo que trae el archivo?

    POR QUÉ: a un archivo que llegó cortado le faltan líneas, no posiciones, y desde fuera se ve igual que uno que no cubre
    el volcán. Se traza la orilla de la franja como un círculo máximo y se mide a qué distancia de ella, hacia afuera, está
    el volcán: si la órbita siguiera y aun así no lo cubriera, pasó de lado. Se mide desde la orilla y no desde el píxel más
    cercano, que en una franja inclinada cae varias columnas adentro (verificador limpio de #1441)."""
    from pipeline import mirova_v750_codigo as via
    n, m = lat.shape
    s = LINEAS_BARRIDO[fam]
    x = (lon - grilla["centro_lon"]) * (GRADO_KM * np.cos(np.radians(grilla["centro_lat"])))
    y = (lat - grilla["centro_lat"]) * GRADO_KM
    i, j = np.unravel_index(int(np.argmin(x * x + y * y)), x.shape)
    orilla = 0 if j < m // 2 else m - 1
    sentido = 1 if i < n // 2 else -1
    barridos = min((n - 1 - i if sentido > 0 else i) // s, BARRIDOS[1])
    if barridos < BARRIDOS[0]:
        return False

    def punto(la, lo):
        la, lo = np.radians(float(la)), np.radians(float(lo))
        return np.array([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)])
    a = punto(lat[i, orilla], lon[i, orilla])
    k = i + sentido * barridos * s
    normal = np.cross(a, punto(lat[k, orilla], lon[k, orilla]))
    normal /= np.linalg.norm(normal)
    if float(punto(lat[i, m // 2], lon[i, m // 2]) @ normal) > 0:      # que apunte hacia afuera
        normal = -normal
    volcan = punto(grilla["centro_lat"], grilla["centro_lon"])
    costado = 6371.0 * float(np.arcsin(volcan @ normal))
    adelante = 6371.0 * abs(float(np.arcsin(np.clip(volcan @ np.cross(normal, a), -1, 1))))
    tope = via.FAMILIAS[fam]["dist_max_centro_km"] or via.RADIO_RECORTE_KM
    return adelante <= MAX_ADELANTE_KM and costado > tope + HOLGURA * adelante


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
