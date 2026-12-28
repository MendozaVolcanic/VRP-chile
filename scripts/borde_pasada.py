# ════════════════════════════════════════════════════════════════════
# FICHA SDA · borde_pasada.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Decir si una pasada que no dejo record es una en que el satelite paso de lado (borde) u otra cosa.
# Lógica        : Relee la geolocalizacion del granulo y repite la regla con que la via descarta un granulo que no
#                 cubre el volcan: menos de 100 pixeles a 45 km del centro de la grilla de MIROVA o, en MODIS y
#                 VIIRS 375, el pixel mas cercano a mas de 5 km. Ante cualquier duda, «otro».
# Modelo/método : Regla deterministica de geometria. Sin aprendizaje automatico.
# Datos entrada : Archivo de geolocalizacion de NASA ya bajado; grillas_mirova.yaml. SIN datos personales.
# Variables     : latitud y longitud de los pixeles; distancia al centro de la grilla.
#                 S245: en los preliminares, tambien las posiciones del archivo anterior y del siguiente (geo_vecina.py).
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
falta la posición (el hueco pudo caer sobre el volcán) o pasa cualquier otra cosa. También si el archivo
no trae los barridos que pasan a la altura del volcán: pudo llegar cortado, y esa pasada sí se perdió. Si el
volcán estaba en la juntura, lo mide el gránulo vecino, y de eso se ocupa el aviso (vigilar_sombra_34.py).

EN LA JUNTURA Y DE LADO A LA VEZ (S245, decisión 1 del acta de la ronda 19; aprobado por Nicolás el 2026-12-27). POR QUÉ:
NASA corta la órbita en archivos; si el corte cae a la altura del volcán, a cada archivo le faltan los barridos de un lado y
ninguno prueba solo que el satélite pasó de lado. Nadie puede medir esa pasada, y avisaba. Ahora, y sólo si el archivo propio
no cubre el volcán y no alcanza para probarlo, se le pegan los barridos vecinos del archivo anterior y del siguiente y se
hace la misma pregunta al conjunto: que ningún píxel de los tres lo cubra y que los barridos de su altura estén completos y
seguidos. Si falta un vecino, no se puede leer o hay un hueco en la juntura, no se sabe y sale «otro», que avisa. Los 11 con
MIROVA siguen con la regla de antes (run_pipeline.py no les pasa vecinos). Prueba: tests/test_borde_archivo_vecino_s245.py.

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


LINEAS_BARRIDO = {"MODIS": 10, "VIIRS375": 32, "VIIRS750": 16}   # detectores en el sentido del vuelo
BARRIDOS_VECINO = 40     # los más cercanos a la juntura: unos 400 km, de sobra para los 45 km de la vía
PASO_MAX_KM = 15.0        # entre barridos seguidos el satélite avanza 10 km (MODIS) o 12 (VIIRS); más es un barrido ausente


def paso_de_lado(lat, lon, grilla: dict, fam: str) -> bool:
    """¿Trae el archivo, completos y seguidos, los barridos que pasan a la altura del volcán?

    POR QUÉ: a un archivo que llegó cortado le faltan líneas, no posiciones, y desde fuera se ve igual que uno que no cubre
    el volcán. Si los barridos de antes y de después del volcán están y aun así ningún píxel lo cubre, pasó de lado. Si no
    están, no se sabe. No se extrapola la orilla de la franja: la geolocalización de NASA corrige por relieve y la corre
    varios km (verificador limpio de #1441). El relieve mueve los píxeles a lo largo del barrido, así que no cambia de qué
    lado del barrido queda el volcán, que es lo único que se mira."""
    from pipeline import mirova_v750_codigo as via
    n, m = lat.shape
    s = LINEAS_BARRIDO[fam]
    # En 750 m la vía cuenta píxeles a 45 km: hacen falta los barridos de todo ese tramo. En los otros, los vecinos bastan.
    margen = 2 if via.FAMILIAS[fam]["dist_max_centro_km"] else 5
    if n % s:
        return False
    x = (lon - grilla["centro_lon"]) * (GRADO_KM * np.cos(np.radians(grilla["centro_lat"])))
    y = (lat - grilla["centro_lat"]) * GRADO_KM
    columna = int(np.argmin(x * x + y * y)) % m
    filas = np.arange(s // 2, n, s)

    def punto(la, lo):
        la, lo = np.radians(np.asarray(la, float)), np.radians(np.asarray(lo, float))
        return np.stack([np.cos(la) * np.cos(lo), np.cos(la) * np.sin(lo), np.sin(la)], -1)
    centro = punto(lat[filas, m // 2], lon[filas, m // 2])
    orilla = 0 if columna < m // 2 else m - 1
    # Cada barrido es un círculo máximo; el signo dice de qué lado del barrido queda el volcán.
    lado = np.cross(centro, punto(lat[filas, orilla], lon[filas, orilla])) @ punto(grilla["centro_lat"], grilla["centro_lon"])
    cruces = np.flatnonzero(np.sign(lado[:-1]) != np.sign(lado[1:]))
    if cruces.size != 1:
        return False
    a, b = int(cruces[0]) - margen, int(cruces[0]) + 1 + margen
    if a < 0 or b >= len(filas):
        return False
    pasos = 6371.0 * np.linalg.norm(np.diff(centro[a:b + 1], axis=0), axis=1)
    return bool(pasos.max() <= PASO_MAX_KM)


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


def _con_vecinos(fam: str, lat, lon, rutas):
    """(lat, lon) del archivo con los barridos de la juntura del anterior y del siguiente, en orden de paso."""
    antes, despues = rutas                       # exactamente dos
    n = BARRIDOS_VECINO * LINEAS_BARRIDO[fam]
    trozos = []
    for ruta, q in ((antes, slice(-n, None)), (despues, slice(0, n))):
        if ruta is None:
            raise ValueError("falta la geolocalización de un archivo vecino")
        la, lo = _posiciones(fam, ruta)
        if len(la) % LINEAS_BARRIDO[fam] or la.shape != lo.shape:
            raise ValueError("archivo vecino incompleto")
        trozos.append((la[q].copy(), lo[q].copy()))      # copia: en 375 m el archivo entero ocupa 330 MB
    (la0, lo0), (la1, lo1) = trozos
    return np.concatenate([la0, lat, la1]), np.concatenate([lo0, lon, lo1])


def motivo(volcano: dict, plataforma: str, l1b, geo, vecinos=None) -> str:
    """«borde» si la geometría prueba que el gránulo no cubre el volcán; «otro» en cualquier otro caso. `vecinos`: función
    que devuelve las rutas de geolocalización del archivo anterior y del siguiente; sólo se llama si hacen falta."""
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
        if not no_cubre(lat, lon, grilla, fam):
            return "otro"
        if paso_de_lado(lat, lon, grilla, fam):
            return "borde"
        if vecinos is None or len(lat) % LINEAS_BARRIDO[fam]:
            return "otro"
        lat, lon = _con_vecinos(fam, lat, lon, vecinos())
        return "borde" if no_cubre(lat, lon, grilla, fam) and paso_de_lado(lat, lon, grilla, fam) else "otro"
    except Exception as e:   # sin poder comprobarlo no se dice «borde»; tampoco se bota la corrida por un rótulo
        print(f"  AVISO: no se pudo comprobar la geometría de {getattr(l1b, 'name', l1b)}: {type(e).__name__}: {e}")
        return "otro"
