# ════════════════════════════════════════════════════════════════════
# FICHA SDA · fetch.py  ·  SDA: VRP Chile (clon MIROVA) · ID: VRP-CL
# Objetivo      : Decidir QUE escenas satelitales entran al sistema: busca y baja, por volcan y dia, los
#                 granulos L1B de MODIS y VIIRS que despues se analizan. No detecta ni clasifica, pero lo
#                 que no busca no se puede publicar, y lo que no encuentra tiene que quedar dicho.
# Lógica        : Para cada plataforma (Terra, Aqua, Suomi NPP, NOAA-20, NOAA-21) consulta el catalogo de
#                 NASA (CMR), primero el producto definitivo y despues el de tiempo casi real (LANCE), y baja
#                 solo las pasadas nocturnas. Una plataforma con cese anunciado no se busca para los dias
#                 enteros posteriores al cese (S161). Lo que no se pudo buscar o bajar, y lo que dio cero en
#                 toda la corrida, queda en la cobertura que informa scripts/run_pipeline.py; tambien, por
#                 volcan y dia, la busqueda vacia, el L1B sin geolocalizacion y el dia parcial (S159, I1). S199
#                 (F6-112): tambien cada busqueda hecha (ok o fallida) y el minuto de la pasada que no se bajo.
#                 S203: si CMR da vacio, falla o dice estar congelado, las pasadas NRT de los ultimos 10 dias
#                 que CMR no lista se completan con el buscador propio de LANCE (lance_respaldo.py): mismo
#                 archivo y mismo enlace; el procesador decide, como siempre, si la escena cubre el volcan.
#                 S206 (R6C-105): las busquedas en CMR de los ultimos 10 dias tienen un plazo de red por
#                 volcan (10 min para hoy y ayer, 10 min para los dias anteriores); si CMR responde tan lento
#                 que se agota, esas busquedas quedan como falla de cobertura en vez de cortar la corrida.
# Modelo/método : Reglas deterministicas de busqueda y descarga. Sin aprendizaje automatico.
# Datos entrada : Catalogo CMR (y, de respaldo, la API de LANCE) y granulos MOD021KM/MYD021KM, MOD03/MYD03, VNP02IMG/VJ102IMG/VJ202IMG,
#                 VNP02MOD/VJ102MOD/VJ202MOD y sus geolocalizaciones; scripts/ceses_esperados.json. SIN datos
#                 personales.
# Variables     : Caja de busqueda (radius_km del volcan), dia UTC, orden definitivo/NRT, filtro nocturno,
#                 fecha de cese de cada plataforma.
# Limitaciones  : Cero granulos de una plataforma no distingue «no paso» de «dejo de entregar» en un dia
#                 suelto; solo el conteo sobre toda la corrida lo delata. Si NASA posterga un cese sin
#                 avisar, los dias posteriores a la fecha de la lista no se buscan (se corrige editando la
#                 lista). La fecha de cese es la del aviso del operador, sujeta a cambio.
# Refs/datos    : Aviso de NASA del cese de Suomi NPP (URL en scripts/ceses_esperados.json); docs/AUDIT_S160.md
#                 hallazgo 241 y decision 3; experiments/_s159/cese_snpp/INFORME.md (rama s159-pruebas).
#                 Entrenamiento: No aplica (sin ML). Ficha: docs/FICHA_SDA_VRP_CHILE.md
# ════════════════════════════════════════════════════════════════════
"""
fetch.py — Download MODIS and VIIRS L1B granules from NASA Earthdata via earthaccess.

For each volcano, downloads:
  - MODIS: MOD021KM (Terra) + MYD021KM (Aqua) + corresponding MOD03/MYD03 geolocation
  - VIIRS: VNP02IMG (Suomi-NPP) + VJ102IMG (NOAA-20) + geolocation VNP03IMG/VJ103IMG

Granules are saved to a temp directory, processed, then deleted.
"""

import contextlib
import math
import os
import re
import socket
import time
from datetime import datetime, timedelta
from pathlib import Path


# S72 — local NRT testing support: cargar `.env` del repo root si existe.
# Permite correr pipeline local sin setear env vars en cada shell. El `.env`
# está en `.gitignore` (no se commitea). Parse manual minimal — NO requiere
# python-dotenv para minimizar dependencias en CI. Si la variable ya está
# definida en el ambiente (e.g. CI con GH Secrets), tiene prioridad sobre `.env`.
# Ver docs/LOCAL_NRT_SETUP.md para setup.
def _load_dotenv_if_present() -> None:
    env_path = Path(__file__).resolve().parent.parent / ".env"
    if not env_path.exists():
        return
    try:
        with env_path.open("r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" not in line:
                    continue
                key, _, val = line.partition("=")
                key = key.strip()
                val = val.strip().strip("'").strip('"')
                # Solo seteamos si NO está ya en env (GH Secrets prioridad).
                if key and key not in os.environ:
                    os.environ[key] = val
    except OSError:
        pass  # archivo ilegible — silenciamos para no romper CI.


_load_dotenv_if_present()


import earthaccess  # noqa: E402 — debe ir después de _load_dotenv para que earthaccess vea el token


# ── F55/S77 — Profile-bypass para earthaccess.Store ───────────────────────────
# Bug F55 (PR #199 investigation): earthaccess >= 0.17.0 `Store.__init__`
# llama `set_requests_session("https://urs.earthdata.nasa.gov/profile")` para
# sembrar cookies URS, AUNQUE haya EARTHDATA_TOKEN seteado. En runners Azure
# de GH Actions ese host está bloqueado/timea-out → ConnectTimeoutError →
# NRT cron caído. F51 fix anterior (probe-gate) eliminó el primer síntoma
# pero el GET a /profile sigue pasando dentro de Store.__init__.
#
# Fix: monkey-patch `Store.set_requests_session` para no-op cuando URL
# contiene "/profile" Y EARTHDATA_TOKEN está seteado. Las cookies URS
# NO son necesarias para granule downloads (la session ya lleva
# Authorization: Bearer <token>).
#
# Idempotente: instalar 2 veces = 1 patch efectivo (no recursión).
_profile_bypass_installed = False


def _install_profile_bypass():
    """F55: monkey-patch earthaccess.Store.set_requests_session bypass /profile."""
    global _profile_bypass_installed
    if _profile_bypass_installed:
        return
    import earthaccess.store as eastore  # local import para evitar circular
    if hasattr(eastore.Store, "_original_set_requests_session"):
        # Ya parcheado antes (test fixture reset puede haberlo dejado a medias)
        eastore.Store.set_requests_session = (
            eastore.Store._original_set_requests_session
        )
        delattr(eastore.Store, "_original_set_requests_session")
    original = eastore.Store.set_requests_session

    def _patched_set_requests_session(self, url, *args, **kwargs):
        if "/profile" in (url or "") and os.environ.get("EARTHDATA_TOKEN", "").strip():
            # F55 bypass refined (S84): skip GET a /profile cuando hay token,
            # PERO preservar setup de _http_session — el original lo hacía
            # como side-effect (línea `if not hasattr(self, "_http_session"):
            # self._http_session = self.auth.get_session()`). Sin esto,
            # download() después falla "session hasn't been set up yet" y
            # el NRT termina exit 0 sin records desde 2026-05-23 (bug F55
            # pre-S84). Las cookies URS siguen sin ser necesarias — el token
            # lleva Authorization: Bearer.
            if not hasattr(self, "_http_session"):
                self._http_session = self.auth.get_session()
            return None
        return original(self, url, *args, **kwargs)

    eastore.Store._original_set_requests_session = original
    eastore.Store.set_requests_session = _patched_set_requests_session
    _profile_bypass_installed = True


# Instalar el patch ANTES de cualquier earthaccess.login() en este módulo.
_install_profile_bypass()

# H7 (S35): Force IPv4 for NASA Earthdata DNS resolution. Errno 101
# "Network is unreachable" en GitHub-hosted runners es típicamente IPv6
# routing degradado — el runner resuelve urs.earthdata.nasa.gov a una
# dirección IPv6 y no puede rutear. Forzar AF_INET evita el problema sin
# afectar nada local. Aplica solo al proceso (no al sistema).
_orig_getaddrinfo = socket.getaddrinfo
def _ipv4_only_getaddrinfo(host, *args, **kwargs):
    res = _orig_getaddrinfo(host, *args, **kwargs)
    res4 = [r for r in res if r[0] == socket.AF_INET]
    return res4 if res4 else res  # fallback al original si no hay IPv4
socket.getaddrinfo = _ipv4_only_getaddrinfo

# H7b (S47): Override connect/read timeout para hosts NASA Earthdata.
# earthaccess.auth._find_or_create_token() pasa timeout=10s hardcoded en su
# session.post() → si urs.earthdata.nasa.gov tarda >10s en TLS handshake
# (carga alta o degradación intermitente, observado 9 runs consecutivos
# fallidos 2026-05-16), el connect timeout dispara ANTES de cualquier
# retry de nuestro auth(). Solución: monkeypatch requests.Session.request
# para forzar timeout mínimo 60s en hosts NASA. Tests reales (S47): NASA
# responde en 200-800ms cuando OK, falla limpio cuando down — pero cuando
# está saturada puede tardar 15-30s. 60s es defensivo.
try:
    import requests as _requests
    _NASA_HOSTS = ("urs.earthdata.nasa.gov", "cmr.earthdata.nasa.gov",
                   "data.lpdaac.earthdatacloud.nasa.gov", "ladsweb.modaps.eosdis.nasa.gov",
                   "nrt3.modaps.eosdis.nasa.gov",
                   # S204 (ronda 6 de Codex, R6FL-108, verificado en gravedad 3): nrt4 es el espejo de nrt3 desde el
                   # respaldo LANCE (#1143); sin esta línea sus descargas iban sin tiempo de espera.
                   "nrt4.modaps.eosdis.nasa.gov",
                   # S215 POR QUÉ: los gránulos Standard de LAADS hoy vienen de
                   # `data.laadsdaac.earthdatacloud.nasa.gov` (CMR, 16 de 16 colecciones Standard; las NRT, de nrt3).
                   # Ese host no estaba y earthaccess 0.17.0 descarga sin plazo: un servidor que dejó de mandar bytes
                   # colgó un reproceso local 75 min. El sufijo cubre todo host de NASA en la nube (Earthdata Cloud),
                   # también el que venga después. Prueba: tests/test_fetch_plazo_descarga_s215.py.
                   ".earthdatacloud.nasa.gov")
    _MIN_TIMEOUT = 60.0
    _orig_session_request = _requests.Session.request
    def _request_with_nasa_timeout(self, method, url, **kwargs):
        if any(h in url for h in _NASA_HOSTS):
            t = kwargs.get("timeout")
            if t is None:
                kwargs["timeout"] = _MIN_TIMEOUT
            elif isinstance(t, (int, float)) and t < _MIN_TIMEOUT:
                kwargs["timeout"] = _MIN_TIMEOUT
            elif isinstance(t, tuple) and len(t) == 2:
                connect_t, read_t = t
                kwargs["timeout"] = (max(connect_t, 30.0), max(read_t, _MIN_TIMEOUT))
        # S215 plazo total: dentro de `download_granules` cada petición (también las de los hilos de pqdm y los
        # reintentos de tenacity de earthaccess) se acota al tiempo que le queda a la descarga y su cuerpo queda
        # vigilado. Ver `_PlazoTotal`. Fuera de una descarga `_PLAZO_ACTIVO` es None y nada cambia.
        plazo = _PLAZO_ACTIVO
        if plazo is None:
            return _orig_session_request(self, method, url, **kwargs)
        kwargs["timeout"] = plazo.acotar_timeout(kwargs.get("timeout"))
        try:
            resp = _orig_session_request(self, method, url, **kwargs)
        except Exception:
            plazo.anotar_si_vencio()
            raise
        plazo.vigilar(resp)
        return resp
    _requests.Session.request = _request_with_nasa_timeout
except ImportError:
    pass  # requests no instalado (entornos de test sin red)


def _solar_elevation(lat_deg: float, lon_deg: float, dt_utc: datetime) -> float:
    """Approximate solar elevation angle (degrees). Negative = nighttime."""
    doy = dt_utc.timetuple().tm_yday
    hour_utc = dt_utc.hour + dt_utc.minute / 60.0
    gamma = 2 * math.pi * (doy - 1) / 365.0
    decl = (0.006918 - 0.399912 * math.cos(gamma) + 0.070257 * math.sin(gamma)
            - 0.006758 * math.cos(2 * gamma) + 0.000907 * math.sin(2 * gamma))
    solar_hour = hour_utc + lon_deg / 15.0
    hour_angle = math.radians(15.0 * (solar_hour - 12.0))
    lat_r = math.radians(lat_deg)
    sin_elev = (math.sin(lat_r) * math.sin(decl)
                + math.cos(lat_r) * math.cos(decl) * math.cos(hour_angle))
    return math.degrees(math.asin(max(-1.0, min(1.0, sin_elev))))


# Short names for each product in the NASA CMR catalog.
# S12 fix: each product has a "standard" short_name (calibrated, ~3–5 day lag)
# and an "nrt" fallback (LANCE near-real-time, ~3 h lag but only kept ~7–14 d).
# search_granules() tries standard first (permanent calibration, better for
# historical records) and falls back to NRT when standard is not yet
# published — this closes the 3–5 day gap that we had previously.
# MIROVA uses the same strategy; without the NRT fallback our last date
# always lagged LAADS DAAC publication.
PRODUCTS = {
    # MODIS 1km emissive bands
    # ⚠️ S133 — El NRT de MODIS va en la VERSION, no en el short_name.
    # LANCE nombra sus colecciones de MODIS con el MISMO short_name del Standard y la
    # version con sufijo: `MYD021KM` v`6.1NRT`. Hasta S133 pedíamos `MYD021KM_NRT` v`61`,
    # que NO EXISTE — y una colección inexistente no da error, da CERO granules, que es
    # indistinguible de «todavía no hay dato». Resultado: el fallback NRT de MODIS nunca
    # funcionó y dependíamos sólo del Standard de LAADS.
    # El sufijo `_NRT` del short_name SÍ es el esquema correcto para VIIRS (más abajo);
    # extrapolarlo a MODIS fue el error (misma familia que A37: el esquema de un sensor
    # no se traslada al otro). Verificado contra el CMR el 2026-09-04: con el nombre
    # corregido aparece la pasada Aqua 07:50 que MIROVA publicó a 4,75 MW y nosotros no
    # teníamos. Lo fija `tests/test_nrt_short_names_modis_s133.py`.
    "MODIS_TERRA_L1B":        {"short_name": "MOD021KM",  "version": "6.1",
                               "nrt": {"short_name": "MOD021KM", "version": "6.1NRT"}},
    "MODIS_TERRA_GEO":        {"short_name": "MOD03",     "version": "6.1",
                               "nrt": {"short_name": "MOD03",    "version": "6.1NRT"}},
    "MODIS_AQUA_L1B":         {"short_name": "MYD021KM",  "version": "6.1",
                               "nrt": {"short_name": "MYD021KM", "version": "6.1NRT"}},
    "MODIS_AQUA_GEO":         {"short_name": "MYD03",     "version": "6.1",
                               "nrt": {"short_name": "MYD03",    "version": "6.1NRT"}},
    # VIIRS 375m I-band (IMG product) — Band I04 @ 3.74µm
    "VIIRS_SNPP_L1B":         {"short_name": "VNP02IMG",  "version": "2",
                               "nrt": {"short_name": "VNP02IMG_NRT", "version": "2"}},
    "VIIRS_SNPP_GEO":         {"short_name": "VNP03IMG",  "version": "2",
                               "nrt": {"short_name": "VNP03IMG_NRT", "version": "2"}},
    # NOAA-20 (JPSS-1): try version 2.1 first, then 2, then 1
    "VIIRS_NOAA20_L1B":       {"short_name": "VJ102IMG",  "versions": ["2.1", "2", "1"],
                               "nrt": {"short_name": "VJ102IMG_NRT", "versions": ["2.1", "2"]}},
    "VIIRS_NOAA20_GEO":       {"short_name": "VJ103IMG",  "versions": ["2.1", "2", "1"],
                               "nrt": {"short_name": "VJ103IMG_NRT", "versions": ["2.1", "2"]}},
    # VIIRS 750m M-band (MOD product) — Band M13 @ 4.05µm (same as MIROVA VIIRS750)
    "VIIRS_SNPP_MOD_L1B":     {"short_name": "VNP02MOD",  "version": "2",
                               "nrt": {"short_name": "VNP02MOD_NRT", "version": "2"}},
    "VIIRS_SNPP_MOD_GEO":     {"short_name": "VNP03MOD",  "version": "2",
                               "nrt": {"short_name": "VNP03MOD_NRT", "version": "2"}},
    "VIIRS_NOAA20_MOD_L1B":   {"short_name": "VJ102MOD",  "versions": ["2.1", "2", "1"],
                               "nrt": {"short_name": "VJ102MOD_NRT", "versions": ["2.1", "2"]}},
    "VIIRS_NOAA20_MOD_GEO":   {"short_name": "VJ103MOD",  "versions": ["2.1", "2", "1"],
                               "nrt": {"short_name": "VJ103MOD_NRT", "versions": ["2.1", "2"]}},
    # NOAA-21 (JPSS-2, lanzado nov-2022, operacional ene-2023). MIROVA lo procesa
    # desde 2023; nuestro fetch lo ignoró hasta S18 — cuello de botella recall
    # confirmado H10 (docs/HYPOTHESIS_LOG.md). Solo v2.1 publicada en CMR.
    # Respaldo: JPSS VIIRS SDR Radiometric ATBD Rev C.
    "VIIRS_NOAA21_L1B":       {"short_name": "VJ202IMG",  "versions": ["2.1"],
                               "nrt": {"short_name": "VJ202IMG_NRT", "versions": ["2.1"]}},
    "VIIRS_NOAA21_GEO":       {"short_name": "VJ203IMG",  "versions": ["2.1"],
                               "nrt": {"short_name": "VJ203IMG_NRT", "versions": ["2.1"]}},
    "VIIRS_NOAA21_MOD_L1B":   {"short_name": "VJ202MOD",  "versions": ["2.1"],
                               "nrt": {"short_name": "VJ202MOD_NRT", "versions": ["2.1"]}},
    "VIIRS_NOAA21_MOD_GEO":   {"short_name": "VJ203MOD",  "versions": ["2.1"],
                               "nrt": {"short_name": "VJ203MOD_NRT", "versions": ["2.1"]}},
}


# S70-0 T2: probe rápido NASA Earthdata auth endpoint.
# Cuando urs.earthdata.nasa.gov:443 está caído upstream (saturado, mantenimiento,
# o balancer drop SYN-ACK), el handshake TLS no completa y cada attempt agota su
# connect-timeout de 60s. Con 8 reintentos esto produce ~22 min de espera muerta
# por job — 31 min totales en runners GitHub Actions. T1 (commit c6373aa) midió
# 19/20 runs fallidos en este patrón. El probe TCP rápido (5s) detecta el outage
# antes y permite acortar la budget a ~2 min, liberando los runners para el cron.
NASA_AUTH_HOST = "urs.earthdata.nasa.gov"
NASA_AUTH_PORT = 443
_PROBE_FAIL_DELAYS = [0, 30, 90]  # 3 attempts, ~2 min total when probe fails


def _probe_nasa_auth(timeout: float = 5.0) -> bool:
    """Probe TCP rápido a NASA Earthdata auth endpoint.

    Devuelve True si el handshake TCP a (NASA_AUTH_HOST, 443) completa en <timeout>
    segundos, False en cualquier error (timeout, connection refused, OSError de red).

    NOTA: solo testea reachability TCP/443. NO valida TLS handshake ni credenciales
    — eso lo hace earthaccess.login() después. Es suficiente para distinguir
    "NASA upstream caída" de "todo OK", que es la única decisión que necesitamos
    tomar para escoger entre budget largo (22 min) y budget corto (2 min).
    """
    try:
        with socket.create_connection((NASA_AUTH_HOST, NASA_AUTH_PORT), timeout=timeout):
            return True
    except (socket.timeout, OSError):
        return False


def auth():
    """Authenticate with NASA Earthdata.

    Strategy order: environment vars → netrc (si archivo existe). Falla solo si
    NINGUNA funciona. Permite correr local con `~/_netrc` (Windows) o `~/.netrc`
    (Unix) sin requerir env vars. CI sigue usando env vars (secrets GitHub
    Actions); netrc se skipea automáticamente si no existe.

    S72 EARTHDATA_TOKEN bypass (fix throttling NASA-Azure):
    earthaccess 0.17.0 `_get_credentials` prefiere automáticamente
    `EARTHDATA_TOKEN` env var sobre `EARTHDATA_USERNAME`+`EARTHDATA_PASSWORD`.
    Cuando `EARTHDATA_TOKEN` está seteado: setea `self.token = {"access_token":
    user_token}` + `self.authenticated = True` directamente, SIN llamar
    `_find_or_create_token` (el endpoint que NASA throttle desde rango IP /16
    de Azure GH-hosted runners — DoS-mitigation colateral confirmado en
    forum.earthdata.nasa.gov t=2764). Esto resuelve el issue NRT cron post-#103
    que en S71-S72 fallaba 100% por ConnectTimeout al endpoint token-creation.
    Setup: ver `docs/EARTHDATA_TOKEN_SETUP.md`. Token vida 60 días, rotar c/50.

    H6 S22 retry+backoff: 4 intentos con waits 5s/15s/45s para mitigar
    "Network is unreachable" intermitente. Bug fix S22 (run 07:14 failure):
    netrc fallback solo si archivo existe — antes lanzaba FileNotFoundError
    en CI runners ocultando el verdadero error de environment.

    H7 S35 extended retry: subido a 6 intentos con waits hasta 180s para
    mitigar transients de hasta ~5 min observados en runs 9-10 mayo. Combinar
    con IPv4 force (top of file) que apunta al root cause más probable.

    H7b S47 extended further: 9 runs consecutivos fallidos 2026-05-16 por
    ConnectTimeout en urs.earthdata.nasa.gov:443 — degradación >5 min.
    Subido a 8 intentos hasta 480s (waits 0/10/30/60/120/240/360/480, ~22 min
    total) + override de timeout requests a 60s (top of file). Si NASA tarda
    en recuperarse >22 min, el job falla y el siguiente cron (cada 2h) reintenta.

    S70-0 T2 fix outage upstream: probe TCP a urs.earthdata.nasa.gov:443 antes
    del retry loop. Si el probe falla en 5s, la budget se acorta a _PROBE_FAIL_DELAYS
    (~2 min) y al agotarse lanza RuntimeError("NASA_AUTH_UNREACHABLE: ...") con
    mensaje distinguible para que el workflow nrt.yml pueda etiquetar el run
    como [NASA_DOWN] sin cambiar el exit code (badge sigue rojo, decisión
    conservadora Nicolás S70-0). Si el probe pasa, comportamiento normal con
    budget largo de 22 min.
    """
    import os
    import time
    # F55/S77 defensa-en-profundidad: re-instalar el profile-bypass por si
    # algún caller (test fixture, monkey-patch ajeno) lo deshizo entre
    # imports. Idempotente — no-op si ya está instalado.
    _install_profile_bypass()
    _exigir_token_enviable()
    netrc_path_unix = os.path.expanduser("~/.netrc")
    netrc_path_win = os.path.expanduser("~/_netrc")
    has_netrc = os.path.exists(netrc_path_unix) or os.path.exists(netrc_path_win)

    # F51/S77 fix — Token bypass debe saltar el probe-gate S70-0.
    # earthaccess >= 0.17.0 con EARTHDATA_TOKEN seteado NUNCA toca el host
    # problemático urs.earthdata.nasa.gov (skip _find_or_create_token). El
    # probe TCP S70-0 a ese mismo host NO aporta info útil cuando hay token,
    # y el raise NASA_AUTH_UNREACHABLE final aborta el cron sin razón.
    # Pre-fix: NRT 100% caído 2026-05-23+ aunque token OK en workflow.
    # Whitespace-only treated as no token (defensa vs templating yaml).
    has_token = bool((os.environ.get("EARTHDATA_TOKEN") or "").strip())

    # Probe TCP rápido. Si NASA upstream está caída, acortamos budget de 22 min
    # a ~2 min para no desperdiciar minutos de GitHub Actions × 9 vols × cada cron.
    if has_token:
        # Con token, skip probe completamente (no aporta info — bypass evita
        # el host). Budget largo para retries de otros transients (granule DL).
        probe_ok = True
        delays = [0, 10, 30, 60, 120, 240, 360, 480]
    else:
        probe_ok = _probe_nasa_auth(timeout=5.0)
        if probe_ok:
            delays = [0, 10, 30, 60, 120, 240, 360, 480]
        else:
            delays = list(_PROBE_FAIL_DELAYS)

    last_err = None
    for delay in delays:
        if delay:
            time.sleep(delay)
        try:
            earthaccess.login(strategy="environment")
            return
        except Exception as e:
            last_err = e
        if has_netrc:
            try:
                earthaccess.login(strategy="netrc")
                return
            except Exception as e:
                last_err = e

    # Si aquí, todos los attempts fallaron. Si la causa fue probe failure
    # (y NO había token bypass), marcamos NASA_AUTH_UNREACHABLE para que
    # nrt.yml lo detecte. Con token la etiqueta sería engañosa — el bypass
    # no toca el host del probe, así que un fallo con token es OTRA cosa
    # (credencial inválida, glitch del granule download, etc).
    if not probe_ok and not has_token:
        raise RuntimeError(
            f"NASA_AUTH_UNREACHABLE: NASA Earthdata auth ({NASA_AUTH_HOST}:{NASA_AUTH_PORT}) "
            f"no responde a probe TCP en 5s ni a {len(delays)} reintentos cortos "
            f"(budget {sum(_PROBE_FAIL_DELAYS)}s). Upstream outage. Última excepción: {last_err}"
        )
    # Caso probe OK pero login falló igualmente — credencial inválida, glitch
    # transient o similar. Reraise el último error original (será environment
    # error en CI, netrc error solo si netrc existe).
    raise last_err if last_err else RuntimeError("auth failed")


# S140: movida a pipeline/product_version.py para que los procesadores la importen sin
# arrastrar earthaccess; se reexporta aca para los llamadores existentes.
from pipeline.product_version import product_version_from_granule  # noqa: E402,F401


# ── S116 — circuit-breaker por host de BÚSQUEDA CMR (espejo de A64 para search) ──
# POR QUÉ: el breaker S102/S109 protege el host de DESCARGA (ConnectTimeout). La
# búsqueda de metadata va a `cmr.earthdata.nasa.gov` vía earthaccess.search_data, y
# ese host puede dar ReadTimeout: acepta la conexión TCP pero responde lento. Incidente
# Copahue (run 28244166333, 26-jun-2026): ReadTimeout 60s (el override de timeout del
# top del file) repetido en los 8 sensores → >50min → timeout del job. A diferencia de
# la descarga, ReadTimeout NO se cura con un probe TCP (el connect SÍ completa; el
# problema es la lentitud de respuesta), así que NO replicamos el reprobe S109: al 1er
# Timeout/ConnectionError de CMR marcamos la búsqueda degradada PARA ESTA CORRIDA y las
# búsquedas siguientes devuelven [] al instante. Degradación segura: sin granules ese
# día → la corrida nrt-retry (~30min después) reintenta con el breaker reseteado (estado
# por-proceso). Kill-switch: env VRP_CMR_BREAKER=0 → comportamiento previo (sin breaker).
_CMR_SEARCH_DOWN: bool = False
ENABLE_CMR_SEARCH_BREAKER: bool = os.environ.get("VRP_CMR_BREAKER", "1") != "0"


def reset_transient_breakers():
    """S120 (cacería): los breakers (CMR search + hosts de descarga) se diseñaron
    para corridas de 1 día NRT (estado por-proceso, el retry ~30min los resetea).
    Pero run_pipeline loopea rangos multi-día en UN proceso (backfill/reproc):
    un timeout transitorio del día 1 degradaba TODOS los días restantes a []
    silencioso. run_pipeline llama esto al inicio de cada fecha."""
    global _CMR_SEARCH_DOWN, _N_DESCARGAS_SALTADAS
    _CMR_SEARCH_DOWN = False
    _DOWN_DOWNLOAD_HOSTS.clear()
    _N_DESCARGAS_SALTADAS = 0  # S140 8d
    _HOSTS_AVISADOS.clear()
try:
    # requests.Timeout = base de ReadTimeout y ConnectTimeout; ConnectionError aparte.
    from requests.exceptions import Timeout as _Timeout, \
        ConnectionError as _ReqConnErr, ReadTimeout as _ReadTimeout
    _CMR_SEARCH_ERRORS = (_Timeout, _ReqConnErr)
except Exception:  # pragma: no cover — requests siempre presente
    _CMR_SEARCH_ERRORS = _CONNECT_ERRORS or (Exception,)
    _ReadTimeout = ()


# ---------------------------------------------------------------------------
# S123 — credencial muerta ≠ host caído.
#
# Todo lo de arriba (breakers A64/S102 y S116) asume fallas TRANSITORIAS de red:
# degradar a [] y seguir es correcto porque la corrida siguiente recupera. Una
# credencial rechazada es lo contrario: permanente hasta que un humano rote el
# secret. Reintentarla no la cura y degradarla la esconde — el 2026-07-20 expiró
# el token y el cron corrió 13 días "verde" sin producir un dato (107 runs),
# porque el rechazo terminaba en el catch-all de fetch_for_volcano como un WARN.
#
# earthaccess ≥0.17 envuelve el rechazo HTTP en `RuntimeError(response.text)`,
# perdiendo el tipo pero conservando el status en `__cause__.response`. Por eso
# hay que mirar ambos, y caer al texto cuando ni eso sobrevive.
# ---------------------------------------------------------------------------
class EarthdataCredentialError(RuntimeError):
    """Credencial NASA inválida/expirada: permanente, requiere intervención."""


# Un 401 ya es inequívoco [S210: en la descarga, salvo que el mismo servidor ya haya entregado una descarga buena en la
# corrida; ver la regla del 401 en fetch_for_volcano]. Un 403 NO alcanza: NASA lo usa también para
# colecciones sin EULA aceptada y para throttling, y abortar por eso mataría el
# NRT entero por un solo sensor. Para 403 (o status ausente) exigimos que el
# cuerpo hable explícitamente de la credencial.
_CRED_DEAD_PAT = re.compile(
    r"token .{0,40}?(expired|invalid|revoked)"
    r"|invalid[_ ](credentials|token)"
    r"|unauthorized",
    re.I)

# S175 POR QUÉ: en la descarga earthaccess no conserva la respuesta ni su cuerpo; arma
# DownloadFailure(f"Download failed for {url}. Status code: {status}") y el número queda
# sólo en el texto. Se ancla a la frase completa para no leer un «401» suelto en una URL.
_STATUS_DESCARGA_PAT = re.compile(r"Download failed for \S+ Status code: (\d{3})\b")

# S175 POR QUÉ: lo único que un token puede tener para no salir nunca del runner es lo que
# `requests` rechaza en una cabecera (CR o LF) o lo que `http.client` no sabe codificar
# (fuera de latin-1). Esas fallas no son de red ni de credencial, terminaban en un WARN con
# el token dentro y el NRT en verde. Cualquier otro token raro sí se envía y NASA contesta:
# su 401 ya deja el rojo, y un validador más estricto podría tumbar un token que hoy sirve.
_TOKEN_NO_ENVIABLE = re.compile(r"[\r\n]|[^\x00-\xff]")


def _exigir_token_enviable() -> None:
    """Aborta si EARTHDATA_TOKEN no se puede mandar en una cabecera HTTP.

    POR QUÉ no se limpia: un secreto mal pegado debe verse el día de la rotación, y el
    aviso rojo llega en la corrida siguiente. POR QUÉ el mensaje no lleva el token ni un
    trozo: el log de este repositorio es público y un secreto multilínea puede escapar
    al enmascarado de GitHub.
    """
    if _TOKEN_NO_ENVIABLE.search(os.environ.get("EARTHDATA_TOKEN") or ""):
        raise EarthdataCredentialError(
            "EARTHDATA_CREDENTIAL_INVALID [token]: el secret EARTHDATA_TOKEN tiene un salto de "
            "línea o un carácter que no se puede enviar en una cabecera HTTP. Hay que volver a "
            "pegarlo (ver docs/EARTHDATA_TOKEN_SETUP.md); no es un outage y reintentar no lo cura.")


def _is_credential_dead(exc: BaseException) -> tuple[bool, int | None]:
    """¿Este error es 'la credencial no sirve' (y no 'la red falló')?

    Devuelve (es_credencial_muerta, status_http_si_se_pudo_recuperar).
    """
    # S175 POR QUÉ `is None` y no `or`: un requests.Response con status >= 400 vale falso,
    # así que el `or` descartaba justo la respuesta del rechazo y el 401 quedaba sin leer.
    resp = getattr(getattr(exc, "__cause__", None), "response", None)
    if resp is None:
        resp = getattr(exc, "response", None)
    code = getattr(resp, "status_code", None)
    texto = str(exc) or ""
    if code is None:
        en_texto = _STATUS_DESCARGA_PAT.search(texto)
        if en_texto:
            code = int(en_texto.group(1))
    if code == 401:
        return True, 401
    # S175 POR QUÉ: un 5xx es del servidor aunque su página de error diga «unauthorized».
    # Estos cortes pasan seguido y sólo deben saltar el gránulo. Con el status mal leído
    # (el `or` de arriba) ese texto bastaba para matar la corrida.
    if code is not None and code >= 500:
        return False, code
    if _CRED_DEAD_PAT.search(texto[:400]):
        return True, code
    return False, code


def _raise_if_credential_dead(exc: BaseException, where: str) -> None:
    """Reclasifica y aborta si la causa es la credencial; si no, no hace nada."""
    dead, code = _is_credential_dead(exc)
    if not dead:
        return
    err = EarthdataCredentialError(
        f"EARTHDATA_CREDENTIAL_INVALID [{where}]: NASA rechazó la credencial "
        f"(HTTP {code if code is not None else '?'}). Hay que **rotar** el "
        f"secret EARTHDATA (ver docs/EARTHDATA_TOKEN_SETUP.md) — no es un "
        f"outage y reintentar no lo cura. Detalle: {str(exc)[:200]}"
    )
    err.donde, err.codigo = where, code   # S210: fetch_for_volcano separa el 401 de una descarga (regla del 401)
    raise err from exc


# ---------------------------------------------------------------------------
# S157 — búsqueda por VENTANA y registro de COBERTURA.
#
# POR QUÉ (medido en experiments/_s157_busqueda_ventana/MEDICION.md): cada día y
# plataforma hace dos búsquedas a CMR (L1B y geolocalización), ~590 por trozo de
# 37 días. Con CMR lento (4 a 7 s por búsqueda) eso fue 45 a 63 % del job; con CMR
# caído cada búsqueda devolvió HTTP 500, cayó al `except` genérico de
# fetch_for_volcano y el job salió VERDE sin un solo dato (A108 por otro camino).
#
# QUÉ HACE. Con una ventana configurada (run_pipeline la configura con sus fechas),
# la primera búsqueda de un producto consulta CMR UNA vez por toda la ventana y la
# reparte por día con la MISMA regla con que CMR responde la consulta de un día:
# earthaccess 0.17 manda `temporal=(D, D)` como [D 00:00:00Z, D 23:59:59Z]
# (cmr/queries.py::_format_date) y CMR cruza por traslape con bordes incluidos. La
# regla de hoy (standard primero, versiones en orden, NRT si el día viene vacío) se
# conserva por día: cada intento se consulta sólo sobre el tramo de días que los
# intentos anteriores dejaron vacíos. Donde la equivalencia no es segura (gránulo a
# menos de 2 s de una medianoche, tiempos ilegibles, 20 o más gránulos en un día,
# ventana truncada) ese día se consulta como hoy. Si la consulta de la ventana falla
# dos veces, se vuelve al camino de hoy para el resto del proceso (en el NRT eso
# acota el costo extra de una caída de CMR a ~2,5 min).
#
# NO CAMBIA qué gránulos entran: misma lista, mismo orden, por día. Interruptor:
# VRP_BUSQUEDA_VENTANA=0 (variable de infraestructura como VRP_CMR_BREAKER, no de
# método: no va al perfil). Caché en disco opcional para que el segundo brazo de un
# A/B no vuelva a buscar (scripts/reproc_brazos.py).
# ---------------------------------------------------------------------------
_VENTANA: dict | None = None
_VENTANA_CACHE: dict = {}
_VENTANA_SIN_COMPLEMENTO: dict = {}   # S207 (R7FS-101): {clave de ventana: días con Standard sin complemento NRT}
_VENTANA_APAGADA: bool = False
_VENTANA_COUNT = 2000          # una página de CMR; si se llena, la ventana no se usa
_VENTANA_ESPERAS_S = [0, 20]   # un intento y un reintento
_COUNT_POR_DIA = 20            # lo que pide la consulta de un día (search_granules)
_MARGEN_MEDIANOCHE_S = 2.0

# Cobertura: lo que no se pudo buscar ni bajar, por volcán, día y producto.
_FALLAS: list = []

# S161: lo que dio cada plataforma en la corrida (búsquedas con gránulos, sin gránulos, y días no
# buscados por cese). POR QUÉ: cuando un satélite deja de entregar, CMR devuelve cero gránulos y eso
# no es una falla; sin este conteo la cobertura decía «completa» aunque faltara una plataforma entera
# (hallazgo 241 de docs/AUDIT_S160.md).
_PLATAFORMAS: dict = {}

# S176 (VPR966-01): si algo se bajó bien en esta corrida. POR QUÉ del proceso y no del volcán y la
# fecha: el NRT baja 8 fechas en orden y deja el día en curso al final; a las 06 UTC ese día suele
# tener una sola plataforma publicada. Con el contador por fecha, un 403 ahí abortaba mandando a
# rotar un token que acababa de bajar días enteros. Se reinicia con limpiar_fallas(), no con
# reset_transient_breakers(), que corre por fecha.
_DESCARGA_BUENA: bool = False
# S210 (regla del 401; verificador limpio de S210, gravedad 3): los servidores (netloc) que entregaron una descarga
# buena en esta corrida. Un 401 se tolera sólo si el servidor del archivo ya entregó algo: si LANCE rechazara siempre y
# LAADS aceptara, las descargas de LAADS no deben esconder el rechazo de LANCE. Se reinicia con limpiar_fallas().
_HOSTS_DESCARGA_BUENA: set = set()

# S198 (auditoría de Codex, ronda 2, F6-114; opción (a) aprobada por Nicolás el 2026-11-24): pasadas que ya tienen
# record, como pares (plataforma, «AAAA-MM-DD HH:MM»), la misma clave (sensor, datetime_utc) con que store.py
# deduplica. POR QUÉ: el barrido semanal de huecos (.github/workflows/barrido-huecos.yml) vuelve a los días 9 a 30, que
# el NRT ya no busca, y debe bajar SÓLO las pasadas sin record; bajar el resto costaría una descarga por pasada para
# nada, porque store.py igual las descartaría por duplicadas. None (el NRT y los reprocesos): no se filtra nada. Lo
# configura scripts/run_pipeline.py con --solo-sin-record. Prueba: tests/test_barrido_huecos_s198.py.
_PASADAS_EXISTENTES: set | None = None
_PAT_TIEMPO_GRANULO = re.compile(r"\.A(\d{4})(\d{3})\.(\d{2})(\d{2})\.")


def configurar_pasadas_existentes(claves) -> None:
    """Fija las pasadas (plataforma, minuto) que ya tienen record; None apaga el filtro."""
    global _PASADAS_EXISTENTES
    _PASADAS_EXISTENTES = set(claves) if claves is not None else None


def _minuto_granulo(g) -> str | None:
    """Minuto de inicio de la pasada, «AAAA-MM-DD HH:MM». Primero del nombre (A<año><día>.<hhmm>), de donde salen el
    datetime_utc del record (_parse_datetime de los procesadores); si el nombre no lo trae, del inicio en CMR."""
    try:
        m = _PAT_TIEMPO_GRANULO.search(str(g["umm"].get("GranuleUR", "")))
        if m:
            anio, dia, hh, mi = (int(x) for x in m.groups())
            return (datetime(anio, 1, 1) + timedelta(days=dia - 1, hours=hh, minutes=mi)).strftime("%Y-%m-%d %H:%M")
        inicio = g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]
        return datetime.strptime(inicio[:16], "%Y-%m-%dT%H:%M").strftime("%Y-%m-%d %H:%M")
    except (KeyError, TypeError, ValueError, AttributeError):
        return None


def _quitar_pasadas_existentes(platform: str, granules: list) -> list:
    """Quita los gránulos cuya pasada ya tiene record. Uno cuyo minuto no se lee se queda: ante la duda, se procesa
    (store.py igual deduplica)."""
    if _PASADAS_EXISTENTES is None:
        return granules
    quedan = [g for g in granules if (platform, _minuto_granulo(g)) not in _PASADAS_EXISTENTES]
    if len(quedan) < len(granules):
        print(f"  {platform}: {len(granules) - len(quedan)} de {len(granules)} pasadas ya tienen record, "
              f"no se bajan (sólo sin record)")
    return quedan


# S220 (barrido semanal de records NRT a Standard, aprobado por Nicolás el 2026-12-11): las únicas pasadas que se bajan,
# como pares (plataforma, «AAAA-MM-DD HH:MM»), y sólo su archivo Standard. POR QUÉ: el NRT vuelve a una fecha durante 8
# días; si el Standard llega después, el record queda provisorio para siempre, porque store.py sólo lo cambia cuando
# una corrida vuelve a procesar la pasada. El barrido (.github/workflows/barrido-nrt-standard.yml) vuelve SÓLO a esas
# pasadas: una que ya es Standard, una de otra fecha o el NRT de la misma pasada no se bajan, así que no se procesan ni
# se reescriben. Un gránulo cuyo minuto no se lee no se baja (al revés que en _PASADAS_EXISTENTES: aquí la duda es si
# es otra pasada). None (NRT, reprocesos, barrido de huecos): no se filtra. Lo configura scripts/run_pipeline.py con
# --solo-nrt-a-standard. Prueba: tests/test_barrido_nrt_standard_s220.py.
_PASADAS_OBJETIVO: set | None = None


def configurar_pasadas_objetivo(claves) -> None:
    """Fija las únicas pasadas (plataforma, minuto) cuyo Standard se baja; None apaga el filtro."""
    global _PASADAS_OBJETIVO
    _PASADAS_OBJETIVO = set(claves) if claves is not None else None


def _quedar_pasadas_objetivo(platform: str, granules: list) -> list:
    """Deja sólo los gránulos Standard de las pasadas objetivo."""
    if _PASADAS_OBJETIVO is None:
        return granules
    quedan = [g for g in granules
              if (platform, _minuto_granulo(g)) in _PASADAS_OBJETIVO
              and product_version_from_granule(_nombre_archivo(g) or "") == "standard"]
    print(f"  {platform}: {len(quedan)} de {len(granules)} gránulos son el Standard de una pasada NRT pendiente "
          f"(sólo NRT a Standard)")
    return quedan


# S211: nombres de archivo L1B que ya dejaron su record en el volcán. POR QUÉ: el NRT vuelve cada hora a los 7 días
# anteriores para recoger pasadas atrasadas y cambiar el provisorio por el definitivo, y de paso bajaba otra vez, archivo
# por archivo, todo lo ya procesado; store.py lo descarta por repetido (sin `overwrite` sólo cambia un record cuando llega
# el definitivo, que es OTRO archivo). Eran unos 6 de los 10 minutos de cada trabajo, y el tablero espera a que terminen
# todos. Se compara el nombre exacto (lleva la hora de producción de NASA), así que un archivo nuevo de la misma pasada se
# baja. None: no se filtra nada (reprocesos, sombras, barrido). Lo configura scripts/run_pipeline.py con
# --omitir-repetidos. Prueba: tests/test_nrt_omitir_repetidos_s211.py.
# Un archivo repetido sólo se salta si su servidor YA entregó algo en esta corrida (_HOSTS_DESCARGA_BUENA, S210): el
# primero de cada servidor se baja siempre y sirve de control del token. Sin ese control, un 401 o un 403 pasajero de la
# primera pasada nueva botaría el trabajo entero (verificador limpio de S211, D1: la corrida va del día más viejo al más
# nuevo y lo de hoy queda al final).
_ARCHIVOS_VISTOS: set | None = None


def configurar_archivos_vistos(nombres) -> None:
    """Fija los nombres de archivo que ya dejaron record; None apaga el filtro."""
    global _ARCHIVOS_VISTOS
    _ARCHIVOS_VISTOS = set(nombres) if nombres is not None else None


def _nombre_archivo(g) -> str | None:
    """Nombre del archivo L1B. En LANCE el GranuleUR es un número y el nombre viene en ProducerGranuleId."""
    try:
        for i in (g["umm"].get("DataGranule") or {}).get("Identifiers") or []:
            if i.get("IdentifierType") == "ProducerGranuleId" and i.get("Identifier"):
                return str(i["Identifier"])
        return str(g["umm"].get("GranuleUR") or "") or None
    except (KeyError, TypeError, AttributeError, IndexError):
        return None


def _quitar_archivos_vistos(platform: str, granules: list) -> list:
    """Quita los gránulos cuyo archivo exacto ya dejó record y cuyo servidor ya entregó algo en esta corrida."""
    if _ARCHIVOS_VISTOS is None:
        return granules

    def repetido(g):
        hosts = _granule_hosts([g])
        return _nombre_archivo(g) in _ARCHIVOS_VISTOS and bool(hosts) and hosts <= _HOSTS_DESCARGA_BUENA

    quedan = [g for g in granules if not repetido(g)]
    if len(quedan) < len(granules):
        print(f"  {platform}: {len(granules) - len(quedan)} de {len(granules)} archivos ya tienen su record, "
              f"no se bajan de nuevo")
    return quedan


# S161: ceses anunciados por el operador de cada satélite. POR QUÉ esta lista y no una fecha aquí: es la
# misma que lee la vigilancia por plataforma de #892 y que el tablero exige por prueba, así que si NASA
# mueve la fecha se edita un solo archivo. Se lee una vez por proceso.
_RUTA_CESES = Path(__file__).resolve().parent.parent / "scripts" / "ceses_esperados.json"
_CESES: dict | None = None


def reiniciar_ventana() -> None:
    """Olvida la ventana y su caché en memoria (un proceso nuevo)."""
    global _VENTANA, _VENTANA_APAGADA
    _VENTANA = None
    _VENTANA_CACHE.clear()
    _VENTANA_SIN_COMPLEMENTO.clear()
    _VENTANA_APAGADA = False


def configurar_ventana(fechas, cache_dir=None, ventana=None, ahora=None) -> bool:
    """Activa la búsqueda por ventana. `ventana=(ini, fin)` en 'YYYY-MM-DD' la fija
    (un brazo que corre un solo día dentro de la ventana del A/B); si no, va de la
    primera a la última de `fechas`. Devuelve False si el interruptor la apaga o si
    no queda ningún día fuera de los recientes.

    Los dos últimos días (hoy y ayer en UTC, según `ahora`) quedan FUERA de la
    ventana y se consultan como hoy, cuando el proceso llega a ellos: en el NRT esos
    días se buscaban al final del job y LANCE puede haber publicado más gránulos
    entre el inicio y ese momento (hallazgo del verificador limpio de S157)."""
    global _VENTANA
    if os.environ.get("VRP_BUSQUEDA_VENTANA", "1") == "0":
        _VENTANA = None
        return False
    if ventana:
        ini, fin = ventana
    else:
        fechas = list(fechas)
        if not fechas:
            _VENTANA = None
            return False
        ini, fin = min(fechas).strftime("%Y-%m-%d"), max(fechas).strftime("%Y-%m-%d")
    ahora = ahora or datetime.utcnow()
    primer_reciente = (datetime(ahora.year, ahora.month, ahora.day) - timedelta(days=1)).strftime("%Y-%m-%d")
    d, d_fin = datetime.strptime(ini, "%Y-%m-%d"), datetime.strptime(fin, "%Y-%m-%d")
    dias = []
    while d <= d_fin:
        if d.strftime("%Y-%m-%d") < primer_reciente:
            dias.append(d.strftime("%Y-%m-%d"))
        d += timedelta(days=1)
    if not dias:
        _VENTANA = None
        return False
    ini, fin = dias[0], dias[-1]
    _VENTANA = {"ini": ini, "fin": fin, "dias": dias,
                "cache_dir": Path(cache_dir) if cache_dir else None}
    return True


def _intentos(product_key: str) -> list[tuple[str, str]]:
    """(short_name, versión) en el orden en que se consultan: standard y sus
    versiones primero, después NRT (LANCE). S12."""
    p = PRODUCTS[product_key]
    out = [(p["short_name"], v) for v in
           (p["versions"] if isinstance(p.get("versions"), list) else [p["version"]])]
    if "nrt" in p:
        nrt = p["nrt"]
        out += [(nrt["short_name"], v) for v in
                (nrt["versions"] if isinstance(nrt.get("versions"), list) else [nrt["version"]])]
    return out


# ── S205 (issue #1146): un Standard publicado a medias no tapa al NRT ────────────────────────────────────────────
# POR QUÉ: la regla de S12 (Standard primero; NRT sólo si el Standard del día viene vacío) supone que el Standard de un
# día llega entero. No es así: NASA lo publica por partes durante varios días, y cuando además el catálogo de CMR se
# congeló (26-nov), el NRT no alcanzó a procesar la pasada antes de que apareciera el Standard parcial. El 26-nov la caja
# de Chillán tenía en Standard sólo la pasada 02:10 y la 13:10 (MIROVA 26,87 MW) existía sólo como NRT: nunca se bajó.
# Medido en S205: 12 pasadas MODIS de los 11 Tier A del 25 y 26-nov. Ahora, para los días recientes, las pasadas NRT
# cuyo minuto el Standard no tiene se suman; en los minutos que sí tiene manda el Standard (nada de lo que trajo se
# quita). Sólo los últimos LANCE_DIAS días: el NRT de CMR dura unos 7 días y los reprocesos de historia no cambian.
# Plan: docs/superpowers/plans/2026-11-29-standard-parcial-complemento-nrt.md. Pruebas: tests/test_standard_parcial_nrt_s205.py.
def _intentos_por_tipo(product_key: str) -> tuple[list, list]:
    """(intentos Standard, intentos NRT) en el orden de _intentos."""
    p = PRODUCTS[product_key]
    n_std = len(p["versions"]) if isinstance(p.get("versions"), list) else 1
    todos = _intentos(product_key)
    return todos[:n_std], todos[n_std:]


def _complementa_nrt(dia: str) -> bool:
    """True si el día ('YYYY-MM-DD') está entre los LANCE_DIAS más recientes (hoy UTC incluido)."""
    hoy = datetime.utcnow().date()
    return 0 <= (hoy - datetime.strptime(dia, "%Y-%m-%d").date()).days <= LANCE_DIAS


def _unir_por_minuto(standard: list, nrt: list, product_key: str, dia: str) -> list:
    """El Standard entero más las pasadas NRT cuyo minuto de inicio el Standard no tiene."""
    ya = {_minuto_granulo(g) for g in standard}
    extra = []
    for g in nrt:   # sin duplicar minutos, tampoco dentro del NRT (verificador limpio S205, H5)
        m = _minuto_granulo(g)
        if m not in ya:
            ya.add(m)
            extra.append(g)
    if extra:
        _diag(f"SEARCH_STD_PARCIAL [{product_key} {dia}] +{len(extra)} pasada(s) NRT que el Standard aún no publica "
              f"({', '.join(str(_minuto_granulo(g))[11:] for g in extra)})")
    return list(standard) + extra


def _parse_cmr(s: str) -> datetime:
    return datetime.fromisoformat(str(s).replace("Z", "+00:00")).replace(tzinfo=None)


def _repartir_por_dia(granulos: list, dias: list[str]) -> dict:
    """Reparte por día los gránulos de una consulta de ventana con la regla de CMR
    para `temporal=(D, D)`: entra el gránulo cuyo [inicio, fin] toca
    [D 00:00:00, D 23:59:59], bordes incluidos. `None` = ese día se consulta como
    hoy (equivalencia no asegurada)."""
    out: dict = {d: [] for d in dias}
    lim = {d: (datetime.strptime(d, "%Y-%m-%d"),
               datetime.strptime(d, "%Y-%m-%d") + timedelta(hours=23, minutes=59, seconds=59))
           for d in dias}
    for g in granulos:
        try:
            rd = g["umm"]["TemporalExtent"]["RangeDateTime"]
            ini, fin = _parse_cmr(rd["BeginningDateTime"]), _parse_cmr(rd["EndingDateTime"])
        except (KeyError, TypeError, ValueError):
            return {d: None for d in dias}
        # Cerca de una medianoche la regla depende de milisegundos y de cómo CMR
        # compara los bordes: esos dos días se consultan como hoy.
        for t in (ini, fin):
            m = datetime(t.year, t.month, t.day) + (timedelta(days=1) if t.hour >= 12 else timedelta(0))
            if abs((t - m).total_seconds()) <= _MARGEN_MEDIANOCHE_S:
                for dd in ((m - timedelta(days=1)).strftime("%Y-%m-%d"), m.strftime("%Y-%m-%d")):
                    if dd in out:
                        out[dd] = None
        for d in dias:
            if out[d] is not None and ini <= lim[d][1] and fin >= lim[d][0]:
                out[d].append(g)
    for d in dias:
        if out[d] is not None and len(out[d]) >= _COUNT_POR_DIA:
            out[d] = None
    return out


def _consultar_ventana(product_key, short_name, version, bbox, lo, hi) -> list:
    import time
    ultimo = None
    for k, espera in enumerate(_VENTANA_ESPERAS_S):
        # S206 (R6C-105): la consulta de la ventana gasta del plazo de CMR de su día más reciente; sin plazo, CMRSinPlazo
        # sale de aquí y _desde_ventana pasa a la búsqueda por día, que tampoco sale a la red.
        with _PlazoCMR(hi):
            if espera:
                time.sleep(espera)
            t0 = time.time()
            try:
                res = earthaccess.search_data(short_name=short_name, version=version,
                                              bounding_box=bbox, temporal=(lo, hi),
                                              count=_VENTANA_COUNT)
                _diag(f"SEARCH_VENTANA [{product_key}] {short_name} v{version} {lo}..{hi} "
                      f"n={len(res)} elapsed={time.time()-t0:.1f}s")
                return res
            except Exception as e:
                _raise_if_credential_dead(e, f"search-ventana:{product_key}")
                ultimo = e
                _diag(f"SEARCH_VENTANA_ERR intento={k} [{product_key}] "
                      f"err={type(e).__name__}: {str(e)[:90]}")
    raise ultimo


# ── S207 (auditoría de Codex, ronda 7, R7FS-101 y R7VS-101; CONFIRMADOS por el verificador limpio del frente S) ─────
# POR QUÉ: la ventana pide a CMR todos sus días de una vez, colección por colección (Standard y después el NRT que
# completa lo que el Standard aún no publica). Antes, cualquier error de una consulta botaba la ventana entera, también
# lo que las consultas anteriores ya habían traído: (R7FS-101) si el plazo de CMR se agotaba entre la consulta Standard
# y la del complemento NRT, el Standard ya recibido se perdía y esos días quedaban en [] con SEARCH_SIN_PLAZO; (R7VS-101)
# en el barrido de huecos (días 30 a 9) la consulta gasta de la bolsa de su día más reciente, y al agotarse la ventana se
# apagaba y los días 11 a 30, que no tienen plazo, se buscaban uno por uno (53 min contra 16 a 30 s por consulta). Ahora
# una consulta que falla suelta sólo los días que no resolvió: los que ya tienen Standard lo conservan y piden su
# complemento día por día en _buscar_en_cmr (con su falla de cobertura si tampoco sale); los demás van por día como
# antes. Si lo que falta es el plazo, la ventana sigue para los días sin plazo (más viejos que LANCE_DIAS). Pruebas:
# tests/test_ventana_plazo_r7fs_s207.py.
class _VentanaParcial(Exception):
    """Una consulta de la ventana falló. `resultado`: {día: lista | None} con lo ya resuelto (None = va por día);
    `sin_complemento`: días con Standard a los que les falta buscar el complemento NRT."""

    def __init__(self, causa: BaseException, resultado: dict, sin_complemento: set):
        super().__init__(f"{type(causa).__name__}: {str(causa)[:90]}")
        self.causa, self.resultado, self.sin_complemento = causa, resultado, sin_complemento


def _buscar_ventana(product_key: str, bbox: tuple, dias: list[str]) -> tuple[dict, set, bool]:
    """({día: lista | None}, días sin complemento NRT, completa) para toda la ventana, con la regla standard → NRT por
    día. `completa` es False si el plazo dejó días fuera (no se guarda en la caché de disco)."""
    pendientes = list(dias)
    resultado: dict = {}
    sin_complemento: set = set()
    completa = True
    intentos_std, intentos_nrt = _intentos_por_tipo(product_key)
    sin_std: list = []

    def soltar(ds, en_nrt):
        # S207: los días que esta consulta no resolvió. Con Standard (etapa NRT): lo conservan y falta el complemento.
        for d in ds:
            if en_nrt and d not in sin_std:
                sin_complemento.add(d)
            else:
                resultado[d] = None

    for k, (short_name, version) in enumerate(intentos_std + intentos_nrt):
        if k == len(intentos_std):
            # S205: los días recientes que el Standard resolvió buscan su complemento en las mismas consultas NRT que
            # los días sin Standard (mismo resultado que _buscar_en_cmr). `pendientes` = días sin Standard.
            con_std = [d for d in dias if d not in pendientes and resultado.get(d) and _complementa_nrt(d)]
            sin_std = list(pendientes)
            pendientes = sorted(set(pendientes) | set(con_std))
        if not pendientes:
            if k < len(intentos_std):
                continue   # sin pendientes en el Standard igual se llega a la etapa NRT (complemento)
            break
        en_nrt = k >= len(intentos_std)
        try:
            try:
                res = _consultar_ventana(product_key, short_name, version, bbox,
                                         pendientes[0], pendientes[-1])
            except CMRSinPlazo as e:
                # R7VS-101: sin plazo sólo quedan fuera los días que tienen plazo; los más viejos siguen por ventana
                # (su consulta, de lo a hi sin plazo, no gasta de ninguna bolsa).
                viejos = [d for d in pendientes if _bolsa_cmr(d) is None]
                soltar([d for d in pendientes if d not in viejos], en_nrt)
                completa = False
                _diag(f"SEARCH_VENTANA_SIN_PLAZO [{product_key}] {short_name} v{version}: "
                      f"{len(pendientes) - len(viejos)} día(s) por día, {len(viejos)} siguen por ventana ({str(e)[:80]})")
                pendientes = viejos
                if not pendientes:
                    continue
                res = _consultar_ventana(product_key, short_name, version, bbox,
                                         pendientes[0], pendientes[-1])
        except EarthdataCredentialError:
            raise
        except Exception as e:
            # R7FS-101: lo ya resuelto se conserva; lo pendiente va por día.
            soltar(pendientes, en_nrt)
            if not en_nrt:
                # V1 del verificador limpio de S207: si falla una versión Standard posterior (NOAA-20 tiene tres), la
                # etapa NRT no llega a correr; los días que una versión anterior ya resolvió piden su complemento por día.
                sin_complemento.update(d for d in dias if resultado.get(d) and _complementa_nrt(d))
            raise _VentanaParcial(e, {d: resultado.get(d) for d in dias}, sin_complemento) from e
        if len(res) >= _VENTANA_COUNT:  # truncada: no se puede repartir con certeza
            _diag(f"SEARCH_VENTANA_TRUNCADA [{product_key}] -> por día")
            return {d: None for d in dias}, set(), True   # como antes: se guarda (todo por día)
        por_dia = _repartir_por_dia(res, pendientes)
        siguen = []
        for d in pendientes:
            if k >= len(intentos_std) and d not in sin_std:   # día con Standard: complemento por minuto
                if por_dia[d] is None:
                    resultado[d] = None                          # no se puede repartir: ese día va por día
                elif por_dia[d]:
                    resultado[d] = _unir_por_minuto(resultado[d], por_dia[d], product_key, d)
                else:
                    siguen.append(d)                             # se prueba la versión NRT siguiente
            elif por_dia[d] is None or por_dia[d]:
                resultado[d] = por_dia[d]
            else:
                siguen.append(d)
        pendientes = siguen
    for d in pendientes:
        resultado.setdefault(d, [])
    return resultado, sin_complemento, completa and not sin_complemento


def _archivo_cache(key) -> Path | None:
    if not (_VENTANA and _VENTANA["cache_dir"]):
        return None
    import hashlib
    product_key, bbox, ini, fin = key
    h = hashlib.sha1(repr(tuple(round(x, 6) for x in bbox)).encode()).hexdigest()[:12]
    return _VENTANA["cache_dir"] / f"{product_key}_{h}_{ini}_{fin}.json"


def _cargar_cache(key):
    ruta = _archivo_cache(key)
    if ruta is None or not ruta.exists():
        return None
    import json
    from earthaccess.results import DataGranule
    with open(ruta, encoding="utf-8") as fh:
        crudo = json.load(fh)
    return {d: (None if v is None else
                [DataGranule(x["granulo"], cloud_hosted=x["cloud_hosted"]) for x in v])
            for d, v in crudo["dias"].items()}


def _guardar_cache(key, por_dia) -> None:
    ruta = _archivo_cache(key)
    if ruta is None:
        return
    import json
    ruta.parent.mkdir(parents=True, exist_ok=True)
    crudo = {"producto": key[0], "bbox": list(key[1]), "ini": key[2], "fin": key[3],
             "dias": {d: (None if v is None else
                          [{"granulo": dict(g), "cloud_hosted": bool(getattr(g, "cloud_hosted", False))}
                           for g in v])
                      for d, v in por_dia.items()}}
    tmp = ruta.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(crudo, fh)
    os.replace(tmp, ruta)


def _desde_ventana(product_key: str, bbox: tuple, dia: str):
    """Lista del día servida desde la ventana, o None para consultar como hoy."""
    global _VENTANA_APAGADA
    if _VENTANA is None or not (_VENTANA["ini"] <= dia <= _VENTANA["fin"]):
        return None
    key = (product_key, bbox, _VENTANA["ini"], _VENTANA["fin"])
    if key not in _VENTANA_CACHE:
        # Apagada sólo para consultas NUEVAS: lo ya cargado se sigue sirviendo.
        if _VENTANA_APAGADA:
            return None
        try:
            por_dia = _cargar_cache(key)
        except (OSError, ValueError, KeyError, TypeError) as e:
            _diag(f"SEARCH_VENTANA_CACHE_ILEGIBLE [{product_key}] {type(e).__name__}: {str(e)[:80]} -> se consulta")
            por_dia = None
        faltan: set = set()
        if por_dia is None:
            try:
                por_dia, faltan, completa = _buscar_ventana(product_key, bbox, _VENTANA["dias"])
            except EarthdataCredentialError:
                raise
            except _VentanaParcial as e:
                # S207 (R7FS-101): apagada para las consultas nuevas, como antes, pero lo ya resuelto se sirve.
                _VENTANA_APAGADA = True
                por_dia, faltan, completa = e.resultado, e.sin_complemento, False
                _diag(f"SEARCH_VENTANA_OFF [{product_key}] -> búsqueda por día el resto del proceso; se conservan "
                      f"{sum(1 for v in por_dia.values() if v is not None)} día(s) ya resueltos err={e}")
            except Exception as e:
                _VENTANA_APAGADA = True
                _diag(f"SEARCH_VENTANA_OFF [{product_key}] -> búsqueda por día el resto del "
                      f"proceso err={type(e).__name__}: {str(e)[:90]}")
                return None
            if completa:
                _guardar_cache(key, por_dia)
        _VENTANA_CACHE[key] = por_dia
        _VENTANA_SIN_COMPLEMENTO[key] = faltan
    lista = _VENTANA_CACHE[key].get(dia)
    return None if lista is None else list(lista)


def _ventana_sin_complemento(product_key: str, bbox: tuple, dia: str) -> bool:
    """S207 (R7FS-101): True si la ventana sirvió el Standard de este día pero su complemento NRT no se pudo buscar."""
    if _VENTANA is None:
        return False
    key = (product_key, bbox, _VENTANA["ini"], _VENTANA["fin"])
    return dia in _VENTANA_SIN_COMPLEMENTO.get(key, ())


def _registrar_falla(producto, fecha, motivo, etapa="busqueda", plataforma=None, pasada=None) -> None:
    """S199 (F6-112): `pasada` es el minuto de inicio de la pasada que no se pudo bajar («AAAA-MM-DD HH:MM», la clave
    datetime_utc del record); va sólo cuando se conoce, para que scripts/cobertura_publicada.py la publique."""
    f = {"volcan": None, "fecha": fecha, "plataforma": plataforma,
         "producto": producto, "etapa": etapa, "motivo": str(motivo)[:200]}
    if pasada:
        f["pasada"] = pasada
    _FALLAS.append(f)


def fallas_de_cobertura() -> list[dict]:
    """Búsquedas y descargas que no se pudieron hacer desde el último limpiar_fallas()."""
    return [dict(f) for f in _FALLAS]


# S199 (auditoría externa con Codex, ronda 2, F6-112) POR QUÉ: la cobertura sólo guardaba lo que falló, así que un día
# y plataforma sin fallas no se distinguía de uno que no se buscó. Para publicar «pasada no medida» y quitarla cuando
# una corrida posterior sí la mide, scripts/cobertura_publicada.py necesita saber qué búsquedas se hicieron y cuáles
# respondieron: una entrada por volcán, día y plataforma intentada, con la hora (UTC) de la búsqueda. Las plataformas
# retiradas por cese no se buscan y no entran.
_BUSQUEDAS: list = []


def _registrar_busqueda(volcan, fecha, plataforma, n_fallas_antes: int, ofrecidas=None) -> None:
    """Anota la búsqueda de una plataforma: `ok` si ninguna falla de esta plataforma fue de búsqueda.

    S212 (auditoría de Codex, ronda 11, R11FY-103 y R11FY-V201) POR QUÉ `ofrecidas`: los minutos de las pasadas que el
    catálogo devolvió. scripts/cobertura_publicada.py sólo da por medida una pasada pendiente si la búsqueda la ofreció;
    una corrida que no la vio (CMR con huecos) no la midió. None si la búsqueda no respondió."""
    ok = not any(f.get("etapa") == "busqueda" for f in _FALLAS[n_fallas_antes:])
    _BUSQUEDAS.append({"volcan": volcan, "fecha": fecha, "plataforma": plataforma, "ok": ok,
                       "utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
                       "ofrecidas": sorted(set(ofrecidas)) if ok and ofrecidas is not None else None})


def busquedas_de_cobertura() -> list[dict]:
    """S199: las búsquedas hechas desde el último limpiar_fallas(), por volcán, día y plataforma."""
    return [dict(b) for b in _BUSQUEDAS]


def limpiar_fallas() -> None:
    """Olvida las fallas, el conteo por plataforma, las incidencias, las búsquedas y la descarga buena (inicio de una
    corrida)."""
    global _DESCARGA_BUENA
    _DESCARGA_BUENA = False
    _HOSTS_DESCARGA_BUENA.clear()
    _FALLAS.clear()
    _PLATAFORMAS.clear()
    _INCIDENCIAS.clear()
    _BUSQUEDAS.clear()


# ── S159 (tarea I1; AUDIT_S158_R2, R2-9 y VB-1): incidencias de cobertura que no son fallas ──────────
# POR QUÉ: la cobertura sólo contaba búsquedas y descargas que FALLARON, así que tres situaciones salían como
# «Cobertura: completa» sin serlo. (1) Una búsqueda que responde vacía para un volcán y un día: puede ser normal (la
# plataforma no pasó sobre el volcán) o un catálogo vacío, como el 2026-10-18 en que CMR devolvía cero gránulos de todo
# el día (R2-13). Este módulo no tiene un modelo de órbita para distinguirlas, así que se registra SIN JUICIO y no
# cuenta como falla ni en modo estricto. El conteo por plataforma de S161 (_PLATAFORMAS) sólo avisa cuando una
# plataforma dio cero en TODA la corrida; esto deja dicho el volcán y el día aunque la plataforma haya entregado en
# otros. (2) Un L1B sin su geolocalización (el 20-oct CMR tenía 72 MOD021KM NRT contra 68 MOD03, VB-1): se descartaba
# en silencio; es pérdida segura y cuenta en modo estricto. (3) Un día que no había terminado, más la latencia mínima
# de LANCE, cuando se buscó: es parcial por construcción (el NRT procesa siempre el día en curso); cuenta en modo
# estricto. El NRT no usa el modo estricto: su código de salida no cambia.
# Valor: si la incidencia cuenta para --estricto-cobertura.
# S165 (V165-03): (4) una pasada MODIS que ENABLE_MODIS_CRATER_SIN_DATO (apagado) descarta porque el cráter no tiene
# posición en el gránulo: noche sin dato, no noche observada. No cuenta en modo estricto (Nicolás, S165): sale de la
# órbita y repetir el job no la recupera (A108); contra un control sin el flag la explica evaluador_comun, no el estricto.
# S190 (H07 de la auditoría de Codex, verificado en V4): un gránulo bajado y con su geolocalización que no dejó record.
# (5) `error_procesamiento`: el procesador lanzó una excepción (archivo truncado, banda ausente, error de la vía). Es
# pérdida segura de una pasada que existió y cuenta en modo estricto: antes los reprocesos que reemplazan la historia
# la dejaban como hueco con el rótulo «completa». (6) `sin_record`: el procesador devolvió None sin anotar nada. Suele ser
# legítimo (descarte de borde de la vía, 171-01; volcán fuera del gránulo), así que va SIN JUICIO y no cuenta en modo
# estricto, como `sin_granulos`; sólo impide que el resumen diga «completa». Los registra scripts/run_pipeline.py.
TIPOS_INCIDENCIA = {"sin_granulos": False, "sin_geolocalizacion": True, "dia_parcial": True,
                    "crater_sin_dato": False, "error_procesamiento": True, "sin_record": False}
# Latencia de LANCE NRT: «~3h» (CLAUDE.md del proyecto, Constraints técnicos: «NASA LANCE NRT ~3h latencia»).
# Se usa como la MÍNIMA: un día más joven que su fin más esto seguro está incompleto; uno más viejo todavía puede
# estarlo (Standard publicado a medias, gránulos que llegan tarde) y eso el código no lo puede saber.
LATENCIA_MINIMA_NRT_H = 3
_INCIDENCIAS: list = []


def registrar_incidencia(tipo: str, volcan, fecha, plataforma=None, motivo: str = "", pasada=None) -> None:
    """Anota una incidencia de cobertura (TIPOS_INCIDENCIA). No es una falla: no entra en fallas_de_cobertura().
    S199 (F6-112): `pasada`, el minuto de inicio de la pasada, va sólo cuando se conoce (ver _registrar_falla)."""
    if tipo not in TIPOS_INCIDENCIA:
        raise ValueError("tipo de incidencia desconocido: %r" % tipo)
    i = {"tipo": tipo, "cuenta_estricto": TIPOS_INCIDENCIA[tipo], "volcan": volcan,
         "fecha": fecha, "plataforma": plataforma, "motivo": str(motivo)[:200]}
    if pasada:
        i["pasada"] = pasada
    _INCIDENCIAS.append(i)


def incidencias_de_cobertura() -> list[dict]:
    """Incidencias registradas desde el último limpiar_fallas()."""
    return [dict(i) for i in _INCIDENCIAS]


def dia_incompleto(date: datetime, ahora: datetime | None = None) -> bool:
    """True si al momento `ahora` (UTC) el día UTC de `date` todavía no terminó más LATENCIA_MINIMA_NRT_H."""
    inicio = datetime(date.year, date.month, date.day)
    ahora = ahora or datetime.utcnow()
    return ahora < inicio + timedelta(days=1, hours=LATENCIA_MINIMA_NRT_H)


def _contar_plataforma(platform: str, campo: str, desde: datetime | None = None) -> None:
    c = _PLATAFORMAS.setdefault(platform, {"con_granulos": 0, "sin_granulos": 0, "retirada": 0,
                                           "cese_desde": None})
    c[campo] += 1
    if desde is not None:
        c["cese_desde"] = desde.strftime("%Y-%m-%dT%H:%M:%SZ")


def cobertura_por_plataforma() -> dict:
    """S161: por plataforma, búsquedas con gránulos, sin gránulos y días no buscados por cese."""
    return {p: dict(c) for p, c in _PLATAFORMAS.items()}


def _ceses() -> dict:
    """{plataforma: instante UTC del cese} de scripts/ceses_esperados.json."""
    global _CESES
    if _CESES is None:
        import json
        try:
            datos = json.loads(Path(_RUTA_CESES).read_text(encoding="utf-8"))
            _CESES = {s: datetime.strptime(c["desde_utc"], "%Y-%m-%dT%H:%M:%SZ")
                      for c in datos["ceses"] for s in c["sensores"]}
        except (OSError, ValueError, KeyError, TypeError) as e:
            # POR QUÉ buscar todo y no callar: sin la lista no se sabe qué cesó, y lo seguro es el
            # comportamiento anterior (buscar), que a lo más gasta consultas vacías.
            print(f"  WARN: no se pudo leer {_RUTA_CESES} ({type(e).__name__}: {e}); "
                  f"se buscan todas las plataformas")
            _CESES = {}
    return _CESES


def cese_cumplido(platform: str, date: datetime) -> datetime | None:
    """S161: instante del cese de `platform` si el día UTC `date` empieza después de él; si no, None.

    POR QUÉ el día entero: el día del cese todavía trae pasadas (las nocturnas de Suomi NPP sobre Chile
    son de 04:54 a 07:06 UTC y el cese es a las 13:00), y un reproceso anterior al cese debe seguir
    buscando, porque el archivo histórico sigue disponible (LAADS 199516)."""
    desde = _ceses().get(platform)
    if desde is not None and datetime(date.year, date.month, date.day) >= desde:
        return desde
    return None


# S190 POR QUÉ (issues #1027 y #1028, experiments/_s190_sombras/DIAGNOSTICO.md). La búsqueda por día encendía el
# breaker al PRIMER ReadTimeout (S116) y la fecha entera quedaba sin buscar. El 2026-11-16, entre las 23:50 y las 00:30
# UTC, CMR dio ReadTimeout sueltos a las dos sombras y al NRT: la búsqueda por ventana (S157), que reintenta una vez a
# los 20 s, se recuperó en 3 de 3; la búsqueda por día, sin reintento, perdió el último día de Tupungatito y los VIIRS
# de Putana y SanJose. A64: ReadTimeout (CMR acepta la conexión y responde lento) se reintenta; ConnectTimeout y
# ConnectionError no. Un solo reintento, del mismo producto y versión: si también falla, el breaker se enciende como
# antes, así que el costo extra está acotado a una espera y un intento por fecha y sigue en pie la garantía de S116
# contra el cuelgue de Copahue (8 sensores por 60 s). Con el breaker apagado (VRP_CMR_BREAKER=0) no se reintenta:
# comportamiento previo. Prueba: tests/test_sombra_cmr_s190.py.
_CMR_DIA_ESPERAS_S = list(_VENTANA_ESPERAS_S)   # [0, 20]: la misma espera que la búsqueda por ventana


# ── S206 (R6C-105, ronda 6 de Codex; opción (a) aprobada por Nicolás el 2026-11-30): plazo de red para CMR ──────────
# POR QUÉ: el cortacircuito de arriba (S116) salta con un tiempo de espera o un error de conexión, pero un 503 de CMR
# sale de earthaccess como RuntimeError y no lo enciende: cada búsqueda paga la respuesta lenta completa. La ronda 6 lo
# simuló con 503 a los 60 s: 66 búsquedas y 81,6 min para un volcán, más que el paso de 50 min del NRT y que el job de
# 80. El paso se corta y el volcán pierde la corrida entera, también lo que ya había buscado y bajado. Aquí cada
# consulta a CMR (por día o por ventana, intentos y esperas del reintento incluidos) gasta de un plazo por volcán y
# proceso; al agotarse, las búsquedas de esos días no salen a la red, quedan como falla de cobertura (SEARCH_SIN_PLAZO)
# y, en los productos NRT, el respaldo LANCE puede completarlas con su propio plazo (#1147). Dos bolsas, como LANCE: el
# NRT busca de lo más viejo a hoy, y una caída larga no puede gastar en los días viejos el tiempo de hoy y ayer. Un
# reproceso de historia (días más viejos que LANCE_DIAS) no tiene plazo: su búsqueda es la de antes. 600 s por bolsa:
# en 176 procesos del NRT del 26 al 30-nov un volcán gastó buscando a lo más 29 s en los días viejos y 49 s en hoy y
# ayer (LANCE incluido), y el paso entero duró a lo más 718 s (experiments/_s206_cmr_plazo/salida_medir.txt). Peor caso
# con CMR y LANCE caídos y lentos: unos 38 min de búsqueda de los 50 del paso. COSTO CONOCIDO (verificador limpio de
# S206, gravedad 2): es un plazo de tiempo, no un detector de fallas; con CMR lento pero que sí responde, la bolsa de hoy
# y ayer (unas 88 consultas por volcán) se agota desde unos 7 s por consulta, y sin la ventana (sus días se buscan uno a
# uno) la de los días anteriores desde unos 5 s; lo cortado queda en la cobertura y LANCE completa lo NRT. Plan:
# docs/superpowers/plans/2026-11-30-plazo-red-cmr.md. Pruebas: tests/test_cmr_plazo_r6c105_s206.py.
CMR_PLAZO_S = {"reciente": 600.0, "antiguo": 600.0}
_CMR_GASTADO = {"reciente": 0.0, "antiguo": 0.0}
_reloj_cmr = time.monotonic


class CMRSinPlazo(RuntimeError):
    """El plazo de red de CMR de esta bolsa ya se gastó en este volcán y proceso: la búsqueda no sale a la red."""


def reiniciar_plazo_cmr() -> None:
    """Devuelve el plazo entero (run_pipeline lo llama al empezar cada volcán)."""
    _CMR_GASTADO.update({b: 0.0 for b in _CMR_GASTADO})


def _bolsa_cmr(dia: str) -> str | None:
    """«reciente» para hoy y ayer (y fechas futuras), «antiguo» hasta LANCE_DIAS, None (sin plazo) para lo anterior."""
    edad = (datetime.utcnow().date() - datetime.strptime(dia, "%Y-%m-%d").date()).days
    if edad > LANCE_DIAS:
        return None
    return "reciente" if edad <= 1 else "antiguo"


class _PlazoCMR:
    """Bloque que gasta del plazo de la bolsa del día todo lo que dure (también si termina en error). Si la bolsa ya se
    agotó, lanza CMRSinPlazo sin salir a la red. Una sola llamada puede pasar el tope por lo que dure esa llamada."""

    def __init__(self, dia: str):
        self.bolsa = _bolsa_cmr(dia)
        self.dia = dia

    def __enter__(self):
        if self.bolsa is not None:
            if _CMR_GASTADO[self.bolsa] >= CMR_PLAZO_S[self.bolsa]:
                raise CMRSinPlazo(f"SEARCH_SIN_PLAZO: plazo de {CMR_PLAZO_S[self.bolsa]:.0f} s de CMR ({self.bolsa}) "
                                  f"agotado en este volcán y proceso [{self.dia}]")
            self.t0 = _reloj_cmr()
        return self

    def __exit__(self, *exc):
        if self.bolsa is not None:
            _CMR_GASTADO[self.bolsa] += _reloj_cmr() - self.t0
        return False


def _buscar_dia_con_reintento(product_key, short_name, ver, bbox, date_str):
    import time
    for k, espera in enumerate(_CMR_DIA_ESPERAS_S):
        with _PlazoCMR(date_str):   # S206: el intento y su espera gastan del plazo de CMR
            if espera:
                time.sleep(espera)
            try:
                return earthaccess.search_data(
                    short_name=short_name,
                    version=ver,
                    bounding_box=bbox,
                    temporal=(date_str, date_str),
                    count=_COUNT_POR_DIA,
                )
            except _CMR_SEARCH_ERRORS as e:
                reintentable = (ENABLE_CMR_SEARCH_BREAKER and _ReadTimeout and isinstance(e, _ReadTimeout)
                                and k < len(_CMR_DIA_ESPERAS_S) - 1)
                if not reintentable:
                    raise
                _diag(f"SEARCH_DIA_REINTENTO intento={k} [{product_key}] err={type(e).__name__}: {str(e)[:90]}")


# ── S203: respaldo de búsqueda por LANCE (plan docs/superpowers/plans/2026-11-27-respaldo-lance.md) ──
# POR QUÉ: las pasadas NRT llegan primero a LANCE y segundos después CMR las cataloga. Cuando el indexador de CMR se
# cae (26-nov, aviso 3294) o se congela (27-nov desde ~07:00 UTC, `search/health` con `indexer ok? false`), CMR responde
# vacío o una lista vieja SIN error: el cortacircuito no salta y el tablero queda atrasado como si el volcán no hubiera
# tenido pasada (el 27-nov a las 12:37 UTC LANCE tenía 47 VJ102IMG_NRT y 59 MYD021KM del día que CMR no listaba). Aquí
# se completan esas pasadas con el buscador propio de LANCE (pipeline/lance_respaldo.py): mismo archivo, mismo enlace
# y mismo token que daría CMR, sin cambio científico. Sólo para productos NRT de los últimos LANCE_DIAS días (lo que
# LANCE retiene) y sólo cuando la búsqueda en CMR falló (error, timeout o cortacircuito), CMR dice estar congelado
# (`search/health`, una consulta por proceso) o al catálogo le faltan archivos de ese producto y día (la carpeta de LANCE
# tiene 3 o más que los que CMR lista; una medición por producto y día por proceso, sólo hoy y ayer): al volver, el indexador cataloga
# las pasadas nuevas pero no las del tiempo caído (27-nov, 13:36 UTC). Con CMR sano y completo no se busca en LANCE,
# ni siquiera si CMR responde vacío (el día en curso a las 00 UTC no tiene pasadas; verificador limpio S203, R-3). Nada
# de lo que pase en LANCE puede quitar lo que CMR ya trajo. Interruptor: VRP_LANCE_RESPALDO=0.
LANCE_DIAS = 10
LANCE_DIAS_HUECO = 1
_RESPALDOS_LANCE: list = []
_LANCE_AVISADO = False


def respaldos_lance() -> list[dict]:
    """S203: búsquedas completadas con LANCE desde el último reinicio (producto, día, pasadas agregadas)."""
    return [dict(r) for r in _RESPALDOS_LANCE]


def reiniciar_respaldos_lance() -> None:
    global _LANCE_AVISADO
    _RESPALDOS_LANCE.clear()
    _LANCE_AVISADO = False


def _avisar_respaldo_lance(n: int, congelado: bool) -> None:
    """Un aviso por proceso en Actions y una línea en el resumen del job; fuera de Actions basta el _diag."""
    global _LANCE_AVISADO
    if _LANCE_AVISADO:
        return
    _LANCE_AVISADO = True
    causa = "congelado (indexador caído)" if congelado else "incompleto o caído"
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title=Catálogo CMR de NASA {causa}::las pasadas NRT que CMR no lista se toman de "
              f"LANCE (mismos archivos). Primera búsqueda completada: {n} pasada(s).", flush=True)
    _escribir_resumen(f"- Catálogo CMR {causa}: pasadas NRT completadas con LANCE (ver `respaldos_lance`).")


def search_granules(product_key: str, lat: float, lon: float,
                    radius_km: float, date: datetime) -> list:
    """Busca en CMR (_buscar_en_cmr, sin cambios) y, si hace falta, completa con LANCE (S203, ver el bloque de
    arriba). Devuelve gránulos de earthaccess; los de LANCE tienen la misma forma que los de CMR."""
    n_fallas_antes = len(_FALLAS)
    nrt = PRODUCTS[product_key].get("nrt")
    hoy = datetime.utcnow().replace(hour=0, minute=0, second=0, microsecond=0)
    dia = date.replace(tzinfo=None, hour=0, minute=0, second=0, microsecond=0)
    aplica = (os.environ.get("VRP_LANCE_RESPALDO", "1") != "0" and bool(nrt)
              and (hoy - dia).days <= LANCE_DIAS)
    error_cmr = None
    try:
        res = _buscar_en_cmr(product_key, lat, lon, radius_km, date)
    except EarthdataCredentialError:
        raise
    except Exception as e:
        # Verificador limpio S203 (R-4): un 503 de CMR sale de earthaccess como RuntimeError, no como timeout, y no
        # pasaba por el respaldo. Se intenta LANCE; si LANCE no trae nada, la excepción sigue como antes.
        if not aplica:
            raise
        error_cmr, res = e, []
    if not aplica:
        return res
    try:
        nuevos, congelado = _completar_con_lance(product_key, lat, lon, radius_km, date, nrt, res,
                                                 fallo=error_cmr is not None or len(_FALLAS) > n_fallas_antes)
    except Exception as e:   # R-5: nada de LANCE puede quitar lo que CMR trajo
        _diag(f"LANCE_RESPALDO_ERROR [{product_key}] {type(e).__name__}: {str(e)[:120]}")
        nuevos, congelado = [], None
    if not nuevos:
        if error_cmr is not None:
            raise error_cmr
        return res
    # Los datos sí se encontraron: la falla de búsqueda de CMR de este producto no es una pasada perdida.
    fecha = date.strftime("%Y-%m-%d")
    fallas_cmr = _FALLAS[n_fallas_antes:]
    del _FALLAS[n_fallas_antes:]
    motivo_cmr = "; ".join(f["motivo"] for f in fallas_cmr)
    if error_cmr is not None:
        motivo_cmr = (motivo_cmr + "; " if motivo_cmr else "") + f"{type(error_cmr).__name__}: {str(error_cmr)[:120]}"
    _RESPALDOS_LANCE.append({"producto": product_key, "fecha": fecha, "n": len(nuevos),
                             "pasadas": [_minuto_granulo(g) for g in nuevos], "congelado": congelado,
                             "falla_cmr": motivo_cmr})
    _diag(f"LANCE_RESPALDO [{product_key} {fecha}] +{len(nuevos)} pasada(s) que CMR no listó "
          f"(CMR: {len(res)}, congelado={congelado}, falla_cmr={bool(motivo_cmr)})")
    _avisar_respaldo_lance(len(nuevos), congelado)
    return list(res) + nuevos


def _completar_con_lance(product_key, lat, lon, radius_km, date, nrt, res, fallo) -> tuple[list, bool | None]:
    """Las pasadas que LANCE tiene y `res` no (por minuto de inicio), si corresponde consultar. (nuevos, congelado)."""
    versiones = nrt["versions"] if isinstance(nrt.get("versions"), list) else [nrt["version"]]
    clave_nrt = (nrt["short_name"], versiones[0])   # la que publica LANCE hoy (v2.1 en NOAA-20 y 21)
    colecciones_nrt = {(nrt["short_name"], v) for v in versiones}

    def coleccion(g):
        ref = (g.get("umm") or {}).get("CollectionReference") or {}
        return ref.get("ShortName"), ref.get("Version")

    # S208 (auditoría de Codex, ronda 7, cierre, R7C-101; verificador limpio: CONFIRMADO, gravedad 2, regresión de
    # #1161). POR QUÉ `not fallo`: con Standard en `res`, una falla de CMR de esta búsqueda sólo puede venir del
    # complemento NRT que no se pudo buscar (plazo agotado, 503 o ReadTimeout; _complementar_por_dia o el SEARCH_SKIP del
    # complemento la anotan). Antes de #1161 ese día se buscaba desde cero, CMR daba [] y LANCE traía las pasadas; con
    # #1161 el Standard a medias se conserva y LANCE no se consultaba, así que las pasadas sólo NRT se perdían en esa
    # corrida. Ahora LANCE completa los minutos que el Standard no tiene (nada de lo de CMR se quita). Con CMR sano no
    # cambia nada: siguen la decisión de S203 y el límite H2 de abajo. Prueba:
    # tests/test_r7c101_lance_tras_complemento_fallido_s208.py.
    from pipeline import lance_respaldo
    # S210 (auditoría de Codex, ronda 9, R9FW-102; verificador limpio: CONFIRMADO, gravedad 3; autorizado por Nicolás con
    # el acta de la ronda 9, decisión 1). POR QUÉ `catalogo_congelado()` también aquí: con el catálogo CMR congelado el
    # NRT de CMR no lista las pasadas nuevas, así que un Standard a medias deja fuera las que sólo están en LANCE, sin
    # falla y con el día cerrado como medido. Con el catálogo congelado, LANCE completa los minutos que el Standard no
    # tiene (nada de lo de CMR se quita) o, si no responde, queda falla. Con CMR sano no cambia nada (la salud de CMR ya
    # se consultaba una vez por proceso). Costo durante un congelamiento (verificador limpio de S210, simulado sin red con
    # 11 volcanes, 8 días y 10 productos): unas 4 veces más consultas a LANCE por corrida (880 contra 220), y con LANCE
    # caído, falla de cobertura también en días cuyo Standard estaba entero (en el tablero sólo pesa si el día no estaba
    # cerrado). Esas consultas gastan de su propia bolsa (`con_bolsa("estandar")`, lance_respaldo): con la «antigua»
    # dejaban sin respaldo a los días sin Standard. Prueba: tests/test_r9fw102_estandar_congelado_s210.py.
    con_estandar = any(coleccion(g) not in colecciones_nrt for g in res)
    if not fallo and con_estandar and not lance_respaldo.catalogo_congelado():
        # CMR dio el producto estándar. S205: el Standard puede estar publicado a medias, pero sus huecos ya los completa
        # el NRT de CMR en _buscar_en_cmr (_unir_por_minuto); LANCE sigue sin consultarse cuando hay Standard.
        # [SUPERADO en S210 por R9FW-102, texto conservado:] LÍMITE CONOCIDO (verificador limpio S205, H2): si el
        # Standard está a medias Y el NRT de CMR tampoco tiene la pasada (catálogo congelado), LANCE no la recupera.
        # Cambiarlo revierte una decisión sellada de S203
        # (tests/test_fetch_respaldo_lance_s203.py::test_estandar_de_cmr_no_consulta_lance): queda para decidir aparte.
        return [], None
    fecha = date.strftime("%Y-%m-%d")
    congelado = lance_respaldo.catalogo_congelado()
    # El hueco se mide sólo para hoy y ayer (LANCE_DIAS_HUECO): desde el tercer día el producto estándar ya cubre el día
    # (_intentos lo pide primero) y cada medición son dos pedidos por producto y día en cada job (verificador limpio S203,
    # segunda pasada: con 10 días eran hasta 96 listados de LANCE por job con CMR sano).
    reciente = (datetime.utcnow().date() - date.replace(tzinfo=None).date()).days <= LANCE_DIAS_HUECO
    if not fallo and not congelado and not (reciente and lance_respaldo.catalogo_incompleto(*clave_nrt, fecha)):
        return [], congelado   # CMR sano y completo para el producto y día: su respuesta, vacía o no, es la que vale
    delta = radius_km / 111.0
    bbox = (lon - delta, lat - delta, lon + delta, lat + delta)
    try:
        with lance_respaldo.con_bolsa("estandar") if con_estandar else contextlib.nullcontext():
            items = lance_respaldo.consultar(clave_nrt[0], bbox, fecha)
    except lance_respaldo.LanceNoResponde as e:
        _diag(f"LANCE_RESPALDO_SIN_RESPUESTA [{product_key} {fecha}] {str(e)[:120]}")
        if not fallo:
            # S207 (auditoría de Codex, ronda 7, R7FS-102): LANCE se consultó porque CMR respondió sin error pero no era
            # de fiar (congelado o con archivos de menos). Sin LANCE, lo de CMR no prueba que el día esté medido: sin
            # esta falla la búsqueda quedaba «ok» y scripts/cobertura_publicada.py cerraba el día como medido. Con
            # `fallo` la falla de CMR ya está anotada. Prueba: tests/test_ventana_plazo_r7fs_s207.py.
            _registrar_falla(product_key, fecha, f"LANCE sin respuesta con CMR "
                             f"{'congelado' if congelado else 'incompleto'}: {str(e)[:120]}")
        return [], congelado
    except lance_respaldo.LanceFormatoDesconocido as e:
        # S215 (R9FW-107, verificador limpio de #1241, hueco 2): LANCE respondió, pero con ítems que consultar no reconoce
        # como gránulos del producto. Igual que LANCE sin respuesta: el día no está medido.
        _diag(f"LANCE_RESPALDO_FORMATO_DESCONOCIDO [{product_key} {fecha}] {str(e)[:120]}")
        if not fallo:
            _registrar_falla(product_key, fecha, f"LANCE con CMR {'congelado' if congelado else 'incompleto'}: "
                             f"{str(e)[:140]}")
        return [], congelado
    except Exception as e:   # noqa: BLE001
        # S216 (seguimiento de R9FW-107, verificador limpio de #1241). POR QUÉ: LANCE se consultó y no se sabe qué
        # respondió. Antes esto subía al `except Exception` de search_granules (R-5), que sólo escribe el diagnóstico, y
        # el día quedaba medido sin falla (así pasaba con `content` null, que consultar ahora reconoce). Ante la duda,
        # falla, como LanceFormatoDesconocido; lo de CMR sigue igual (R-5). Sólo cubre la consulta: lo de antes
        # (catalogo_congelado, catalogo_incompleto) decide si LANCE hace falta y, si no puede medir, confía en CMR por
        # diseño, así que sigue por el R-5 sin falla. Prueba: tests/test_r9fw107_lance_content_raro_s216.py.
        _diag(f"LANCE_RESPALDO_ERROR_CONSULTA [{product_key} {fecha}] {type(e).__name__}: {str(e)[:120]}")
        if not fallo:
            _registrar_falla(product_key, fecha, f"LANCE con CMR {'congelado' if congelado else 'incompleto'}: "
                             f"error inesperado al leer la respuesta, {type(e).__name__}: {str(e)[:120]}")
        return [], congelado
    ya = {_minuto_granulo(g) for g in res}
    nuevos = []
    leidos, ilegibles, primer_error = 0, 0, ""
    for it in items:
        try:
            # S215 (verificador limpio de #1241, hueco 1): a_granulo antes del filtro de caja. «Leído» es sólo lo que
            # a_granulo pudo convertir: un ítem lejano con el polígono intacto no prueba que LANCE siga en el formato de
            # siempre, y LANCE devuelve ítems lejanos de rutina (TOLERANCIA_KM).
            g = lance_respaldo.a_granulo(it, *clave_nrt)
            if not lance_respaldo.toca_caja(it, lat, lon, radius_km + lance_respaldo.TOLERANCIA_KM):
                leidos += 1
                continue
        # S216 (seguimiento de R9FW-107): AttributeError también. Un `downloadsLink` que no es texto (si LANCE lo pasara
        # a objeto) hace levantar AttributeError en a_granulo (urlparse); antes escapaba de aquí, tumbaba el respaldo
        # entero de la búsqueda, también los ítems buenos, y el R-5 de search_granules lo tragaba sin falla.
        except (KeyError, TypeError, ValueError, AttributeError) as e:   # R-5: un ítem incompleto se salta
            _diag(f"LANCE_RESPALDO_ITEM_ILEGIBLE [{product_key} {fecha}] {type(e).__name__}: {str(e)[:80]}")
            ilegibles += 1
            primer_error = primer_error or f"{type(e).__name__}: {str(e)[:80]}"
            continue
        leidos += 1
        m = _minuto_granulo(g)
        if m not in ya:
            ya.add(m)
            nuevos.append(g)
    # S215 (auditoría de Codex, ronda 9, R9FW-107, gravedad 2). POR QUÉ: si LANCE cambia el formato de sus ítems, cada
    # uno cae en LANCE_RESPALDO_ITEM_ILEGIBLE y el respaldo vuelve vacío; sin esta falla la búsqueda quedaba «ok» y
    # scripts/cobertura_publicada.py cerraba el día como medido, así que con CMR congelado una pasada que sólo LANCE
    # tiene se perdía en silencio. Si LANCE respondió con ítems y no se leyó NINGUNO, el respaldo no midió nada: falla
    # de cobertura con su motivo, como cuando LANCE no responde (R7FS-102, arriba). Un ítem roto suelto entre legibles
    # no es un cambio de formato y sigue saltándose (R-5). Con `fallo` la falla de CMR ya está anotada. Prueba:
    # tests/test_r9fw107_lance_formato_desconocido_s215.py.
    if ilegibles and not leidos and not fallo:
        _registrar_falla(product_key, fecha, f"LANCE respondió {ilegibles} ítem(s) y ninguno legible (¿formato "
                         f"nuevo?) con CMR {'congelado' if congelado else 'incompleto'}: {primer_error}")
    return nuevos, congelado


def _buscar_en_cmr(product_key: str, lat: float, lon: float,
                   radius_km: float, date: datetime) -> list:
    """
    Search for granules covering a given location on a given date (sólo CMR; S203: search_granules la envuelve).

    Returns a list of earthaccess granule objects.

    S116 circuit-breaker (incidente Copahue): si CMR (`cmr.earthdata.nasa.gov`)
    ya dio Timeout/ConnectionError en esta corrida, devuelve [] al instante (no
    quema otro ReadTimeout de 60s por cada sensor restante). Ver bloque arriba.

    S157: con una ventana configurada la lista sale de la consulta de la ventana
    (misma lista que la consulta de un día); un día ya resuelto se sirve aunque el
    breaker esté encendido. Cada degradación a [] por falla queda en la cobertura.
    """
    global _CMR_SEARCH_DOWN
    p = PRODUCTS[product_key]
    # Bounding box from radius (rough approximation: 1 degree lat ~ 111 km)
    delta = radius_km / 111.0
    bbox = (lon - delta, lat - delta, lon + delta, lat + delta)
    date_str = date.strftime("%Y-%m-%d")

    desde_ventana = _desde_ventana(product_key, bbox, date_str)
    if desde_ventana is not None:
        if not _ventana_sin_complemento(product_key, bbox, date_str):
            return desde_ventana
        # S207 (R7FS-101): la ventana trajo el Standard pero no pudo buscar el complemento NRT: se busca por día.
        if ENABLE_CMR_SEARCH_BREAKER and _CMR_SEARCH_DOWN:
            _diag(f"SEARCH_SKIP complemento NRT, CMR degradada esta corrida [{product_key} {date_str}]")
            _registrar_falla(product_key, date_str, "complemento NRT: SEARCH_SKIP: CMR degradada esta corrida")
            return desde_ventana
        return _complementar_por_dia(product_key, bbox, date_str, desde_ventana)

    # Breaker CMR-search: si ya tripeó en esta corrida, fast-fail (degrada a []).
    if ENABLE_CMR_SEARCH_BREAKER and _CMR_SEARCH_DOWN:
        _diag(f"SEARCH_SKIP CMR degradada esta corrida [{product_key}]")
        _registrar_falla(product_key, date_str, "SEARCH_SKIP: CMR degradada esta corrida")
        return []

    # S12: try STANDARD (calibrated, permanent) first, then NRT (LANCE, ~3h
    # latency but only kept ~7-14 days). This closes the 3-5 day gap we
    # previously had whenever the standard product hadn't been published yet.
    # S157: el orden vive en _intentos(), que comparte la búsqueda por ventana.
    # S205: Standard primero (S12); en los días recientes, el NRT completa los minutos que el Standard no tiene.
    intentos_std, intentos_nrt = _intentos_por_tipo(product_key)
    standard = []
    for short_name, ver in intentos_std:
        res = _un_intento_cmr(product_key, short_name, ver, bbox, date_str)
        if res is None:
            return []
        if res:
            standard = res
            break
    if standard:
        return _complementar_por_dia(product_key, bbox, date_str, standard) \
            if (intentos_nrt and _complementa_nrt(date_str)) else standard
    for short_name, ver in intentos_nrt:
        res = _un_intento_cmr(product_key, short_name, ver, bbox, date_str)
        if res is None:
            return []   # CMR cayó (la falla ya quedó anotada)
        if res:
            return res
    return []


def _complementar_por_dia(product_key: str, bbox: tuple, date_str: str, standard: list) -> list:
    """S205: el Standard del día más las pasadas NRT cuyo minuto no tiene (S207: también para un día servido por la
    ventana cuyo complemento no se pudo buscar ahí)."""
    _, intentos_nrt = _intentos_por_tipo(product_key)
    for short_name, ver in intentos_nrt:
        # Un error del complemento (timeout, o un 503 que llega como RuntimeError) no puede botar lo que el Standard
        # ya trajo: se anota en la cobertura y se devuelve el Standard. Tampoco enciende el cortacircuito de CMR: el
        # complemento es opcional y encenderlo dejaría en [] hoy, ayer y los demás sensores de la corrida
        # (verificador limpio S205, H1). La credencial muerta sí aborta.
        try:
            res = _buscar_dia_con_reintento(product_key, short_name, ver, bbox, date_str)
        except EarthdataCredentialError:
            raise
        except Exception as e:   # noqa: BLE001
            _raise_if_credential_dead(e, f"search:{product_key}")
            _diag(f"SEARCH_STD_PARCIAL_ERROR [{product_key} {date_str}] {type(e).__name__}: {str(e)[:90]}")
            _registrar_falla(product_key, date_str, f"complemento NRT: {type(e).__name__}: {str(e)[:120]}")
            return standard
        if res:
            return _unir_por_minuto(standard, res, product_key, date_str)
    return standard


def _un_intento_cmr(product_key: str, short_name: str, ver: str, bbox: tuple, date_str: str):
    """Una colección (short_name, versión) en CMR para un día. None si CMR cayó y se encendió el cortacircuito (la
    falla queda registrada); si no, la lista (vacía o no). Credencial muerta y errores no de red se propagan."""
    global _CMR_SEARCH_DOWN
    try:
        return _buscar_dia_con_reintento(product_key, short_name, ver, bbox, date_str)
    except CMRSinPlazo as e:
        # S206 (R6C-105): sin plazo no se sale a la red. Es falla de cobertura, como el cortacircuito, pero no lo
        # enciende: el cortacircuito dejaría en [] también la otra bolsa (hoy y ayer) y sólo se reinicia por fecha.
        _diag(f"SEARCH_SIN_PLAZO [{product_key} {date_str}] {str(e)[:140]}")
        _registrar_falla(product_key, date_str, str(e)[:160])
        return None
    except _CMR_SEARCH_ERRORS as e:
        # S116: CMR caído/lento → tripear el breaker para la corrida y
        # degradar a [] (no reintentar versiones ni quemar 60s × sensores).
        if ENABLE_CMR_SEARCH_BREAKER:
            _CMR_SEARCH_DOWN = True
            _diag(f"SEARCH_CMR_TIMEOUT host=cmr.earthdata.nasa.gov -> breaker ON "
                  f"esta corrida [{product_key}] err={type(e).__name__}: {str(e)[:90]}")
            _registrar_falla(product_key, date_str,
                             f"SEARCH_CMR_TIMEOUT: {type(e).__name__}: {str(e)[:120]}")
            return None
        raise  # breaker OFF → comportamiento previo (propaga)
    except Exception as e:
        # S123: acá llega el rechazo de credencial (earthaccess lo
        # envuelve en RuntimeError, así que no cae en el except de
        # arriba, y está bien que no caiga: no debe tripear el breaker
        # de red). Si es la credencial, aborta; cualquier otra cosa
        # sigue propagando como antes.
        _raise_if_credential_dead(e, f"search:{product_key}")
        raise


def _diag(msg: str) -> None:
    """S102 — diagnostic boundary log (timestamped, flushed). print-only, sin
    cambio de comportamiento. Sirve para ubicar EXACTAMENTE dónde se cuelga el
    NRT cron cuando un job timeoutea a 50 min (hipótesis: earthaccess.download
    sin timeout de pared). flush=True es crítico: el stdout debe llegar al log
    de GitHub ANTES de que el timeout mate el proceso. Ver
    docs/superpowers/specs (incidente NRT) + project_s102_estado."""
    import time as _t
    print(f"[diag {_t.strftime('%H:%M:%S', _t.gmtime())}Z] {msg}", flush=True)


# ── S102 — circuit-breaker por host de descarga ───────────────────────────────
# Root cause incidente NRT (run 27085208578, prueba instrumentada): el host LANCE
# `nrt3.modaps.eosdis.nasa.gov` da ConnectTimeout a 183s; reintentar 4× por cada
# granule × varias plataformas VIIRS NRT acumula >50min → timeout del job. Un host
# caído NO se cura reintentando. Patrón análogo a _probe_nasa_auth (S70-0) pero para
# el host de descarga: al 1er ConnectTimeout marcamos el host caído PARA ESTA CORRIDA
# y las descargas siguientes de ese host fallan al instante (devolvemos lo de LAADS,
# que sí responde). El reintento real lo da nrt-retry.yml (~30min después, host puede
# haberse recuperado). Estado por-proceso → cada job de GH Actions arranca limpio.
_DOWN_DOWNLOAD_HOSTS: set = set()

# S140 (Fase 0, tarea 8d): el host caido deja de ser invisible (A64 visible).
# POR QUE: el breaker de arriba es la decision correcta, pero solo deja una linea [diag]
# en el log; el job termina verde con menos granules y nadie lo ve. Dentro de GitHub
# Actions se emite un ::warning:: por host (no por granule, para no inundar la pagina del
# run) y el resumen del job cuenta las descargas saltadas. Fuera de Actions no se imprime
# ningun comando de GitHub. Solo agrega avisos: no cambia que se descarga.
_HOSTS_AVISADOS: set = set()
_N_DESCARGAS_SALTADAS = 0


def _escribir_resumen(linea: str) -> None:
    ruta = os.environ.get("GITHUB_STEP_SUMMARY")
    if not ruta:
        return
    try:
        with open(ruta, "a", encoding="utf-8") as fh:
            fh.write(linea + "\n")
    except OSError:
        pass  # el resumen es informativo: no puede tumbar la descarga


def _avisar_host_caido(hosts, detalle: str) -> None:
    """Un aviso por host por corrida: ::warning:: en Actions y una linea en el resumen."""
    nuevos = sorted(set(hosts) - _HOSTS_AVISADOS)
    if not nuevos:
        return
    _HOSTS_AVISADOS.update(nuevos)
    if os.environ.get("GITHUB_ACTIONS") == "true":
        print(f"::warning title=Host de descarga NASA caido::{', '.join(nuevos)} no responde; "
              f"sus descargas se saltan en esta corrida (A64). Primer granule: {detalle[:80]}",
              flush=True)
    _escribir_resumen(f"- Host de descarga caido: `{', '.join(nuevos)}` (primer granule: `{detalle[:80]}`)")


def descargas_saltadas() -> int:
    """Descargas saltadas por el circuit-breaker desde el ultimo reset."""
    return _N_DESCARGAS_SALTADAS


def _resumen_hosts_caidos(volcan: str) -> None:
    """Linea final por volcan en el resumen del job; nada si no hubo host caido."""
    if not _DOWN_DOWNLOAD_HOSTS and not _N_DESCARGAS_SALTADAS:
        return
    _escribir_resumen(f"**{volcan}**: hosts caidos {sorted(_DOWN_DOWNLOAD_HOSTS)}; "
                      f"descargas saltadas por el circuit-breaker: {_N_DESCARGAS_SALTADAS}")

# S109 — resiliencia a timeouts TRANSITORIOS: antes de marcar un host caído para TODA
# la corrida (S102 all-or-nothing), probe TCP rápido (5s). Si responde = blip ya
# recuperado → reintentar; si no = caído de verdad → marcar + saltar (S102). Acota el
# caso "un blip de 60s en la 1ª descarga pierde el día del volcán" (incidente S109:
# Láscar/Isluga/Villarrica ~1 día atrás por `nrt3.modaps` intermitente). El loop de 4
# intentos acota el peor caso (NO reintroduce el cuelgue de 50min). Kill-switch: env
# VRP_HOST_REPROBE=0 desactiva y vuelve al comportamiento S102. Default ON.
ENABLE_DOWNLOAD_HOST_REPROBE: bool = os.environ.get("VRP_HOST_REPROBE", "1") != "0"

# ConnectTimeout/ConnectionError = el host no acepta la conexión (caído/bloqueado).
# Se distingue de ReadTimeout u otros transients (esos SÍ se reintentan).
try:
    from requests.exceptions import ConnectTimeout as _ConnectTimeout, \
        ConnectionError as _ConnectionError
    _CONNECT_ERRORS = (_ConnectTimeout, _ConnectionError)
except Exception:  # pragma: no cover — requests siempre está, defensa
    _CONNECT_ERRORS = ()
    _ConnectTimeout = None

# S215 POR QUÉ: requests entrega un plazo de lectura vencido A MITAD DEL CUERPO (el servidor mandó cabeceras y se calló)
# como `ConnectionError` que envuelve un `urllib3.ReadTimeoutError` (requests/models.py, `iter_content`), no como
# `ReadTimeout`. Por eso caía en `_CONNECT_ERRORS` y el host quedaba caído para toda la corrida. Ese host sí aceptó la
# conexión: es un ReadTimeout y, por A64, se reintenta. Un ConnectTimeout de verdad sigue cortando el host.
try:
    from urllib3.exceptions import ReadTimeoutError as _Urllib3ReadTimeout
except Exception:  # pragma: no cover (urllib3 viene con requests, defensa)
    _Urllib3ReadTimeout = None


def _es_plazo_de_lectura_vencido(e: BaseException) -> bool:
    """True si la excepción de descarga es un plazo de LECTURA vencido (aunque requests la envuelva en
    ConnectionError). False para ConnectTimeout y para cualquier otro error de conexión."""
    if _Urllib3ReadTimeout is None or (_ConnectTimeout is not None and isinstance(e, _ConnectTimeout)):
        return False
    x, vistos = e, 0
    while x is not None and vistos < 6:
        if isinstance(x, _Urllib3ReadTimeout):
            return True
        vistos += 1
        envuelta = x.args[0] if getattr(x, "args", None) and isinstance(x.args[0], BaseException) else None
        x = envuelta or x.__cause__ or x.__context__
    return False


# S215 POR QUÉ (plazo TOTAL por descarga): el plazo de 60 s de H7b es por lectura de socket. Un servidor que manda el
# cuerpo a goteo (un byte cada pocos segundos) nunca lo vence y una sola descarga puede durar horas; en el NRT eso agota
# los 50 min del paso del volcán y se pierde la corrida entera, no sólo el gránulo. Por eso cada llamada a
# `earthaccess.download` (un lote: L1B y geolocalización en paralelo) tiene un plazo total.
#
# Valor, con números medidos (D:/vrp-trabajo/temporales/s215/s215-plazo-total/medir_plazo.py y su salida):
# - NRT, 24 corridas (2026-12-07 a 2026-12-08), 1.735 lotes sanos: mediana 3,3 s, p99 9,0 s, máximo 344,4 s (un solo
#   lote sobre 60 s). En 14.672 lotes de las 59 corridas anteriores el máximo sano fue 138,2 s.
# - Reproceso local de San Pedro (conexión de la casa), 4.332 lotes: mediana 10,8 s, p99 52,5 s, máximo 178,0 s.
# - Gránulos de 24 a 273 MB (CMR, 11 colecciones).
# 240 s queda 35 % sobre el máximo local y 27 veces sobre el p99 del NRT. El lote de 344 s se habría cortado una vez
# y reintentado (los archivos que ya terminaron no se vuelven a bajar: earthaccess salta los que existen).
# Peor caso de un lote que gotea en los 4 intentos: 4 × (240 s + ~13 s de reintentos internos de earthaccess, que
# chocan al instante con el plazo) + 100 s de esperas (10/30/60) ≈ 1.112 s ≈ 18,5 min; con el job más largo medido
# (19,5 min) suma ~38 min, bajo los 50 min del paso. Después el host queda caído y los lotes siguientes se saltan.
# `VRP_PLAZO_TOTAL_DESCARGA_S=0` lo apaga (vuelve a sólo el plazo de lectura); otro número lo cambia.
# Prueba: tests/test_fetch_plazo_total_descarga_s215.py.
_PLAZO_TOTAL_POR_OMISION_S = 240.0


def _leer_plazo_total_s(valor) -> float:
    """Plazo total en segundos desde el texto de la variable de entorno; inválido o negativo: el de omisión."""
    if valor is None:
        return _PLAZO_TOTAL_POR_OMISION_S
    try:
        v = float(valor)
    except ValueError:
        return _PLAZO_TOTAL_POR_OMISION_S
    return v if v >= 0 else _PLAZO_TOTAL_POR_OMISION_S


PLAZO_TOTAL_DESCARGA_S: float = _leer_plazo_total_s(os.environ.get("VRP_PLAZO_TOTAL_DESCARGA_S"))


class PlazoTotalVencido(TimeoutError):
    """La descarga de un lote superó `PLAZO_TOTAL_DESCARGA_S`. Es un ReadTimeout (el host respondió): A64, se
    reintenta. Hereda de TimeoutError para que urllib3 la trate como plazo de socket vencido."""


class _PlazoTotal:
    """Plazo total de una llamada a `earthaccess.download`, visible desde los hilos de pqdm.

    POR QUÉ este mecanismo: earthaccess 0.17 baja cada archivo en un hilo con `iter_content(1 MB)`, y cada trozo de
    1 MB se arma en C (BufferedReader) con muchas lecturas de socket; revisar el reloj entre trozos no sirve con un
    goteo (un trozo tardaría días). Por eso se envuelve el `readinto` del SocketIO de la respuesta: el reloj se revisa
    en CADA lectura de socket, y además el plazo de socket se acota a lo que queda (también corta a un servidor
    callado antes de sus 60 s). Al vencer se lanza una excepción DENTRO de la lectura: earthaccess escribe en un
    temporal `partial_*` que borra ante cualquier excepción, así que nunca queda un archivo truncado con el nombre
    final, y pqdm espera a todos sus hilos antes de devolver, así que ninguno sigue escribiendo después. Los
    reintentos internos de tenacity chocan con el plazo vencido al instante (`acotar_timeout`).
    """

    def __init__(self, segundos: float):
        self.segundos = segundos
        self.hasta = time.monotonic() + segundos
        self.disparado = False   # True sólo si una lectura o petición falló por este plazo

    def restante(self) -> float:
        return self.hasta - time.monotonic()

    def _cortar(self):
        self.disparado = True
        raise PlazoTotalVencido(f"plazo total de {self.segundos:g} s por descarga vencido")

    def anotar_si_vencio(self) -> None:
        # Un plazo de socket acotado por `restante()` vence con el reloj ya pasado `hasta` (CPython cuenta el plazo
        # de socket con el mismo reloj monótono), así que una falla después de `hasta` es de este plazo.
        if self.restante() <= 0:
            self.disparado = True

    def acotar_timeout(self, t):
        r = self.restante()
        if r <= 0:
            self._cortar()
        if t is None:
            return r
        if isinstance(t, (int, float)):
            return min(t, r)
        if isinstance(t, tuple) and len(t) == 2:
            c, l = t
            return (r if c is None else min(c, r), r if l is None else min(l, r))
        return t

    def vigilar(self, resp) -> bool:
        try:
            io_crudo = resp.raw._fp.fp.raw   # urllib3 2 → http.client → BufferedReader → SocketIO
            sock = io_crudo._sock
            leer = io_crudo.readinto
        except AttributeError:
            return False   # respuesta sin cuerpo pendiente (o forma desconocida): queda el plazo de lectura
        base = sock.gettimeout()
        plazo = self

        def readinto(b):
            r = plazo.restante()
            if r <= 0:
                plazo._cortar()
            try:
                sock.settimeout(r if base is None else min(base, r))
            except OSError:
                pass
            try:
                return leer(b)
            except Exception:
                plazo.anotar_si_vencio()
                raise

        io_crudo.readinto = readinto
        return True


_PLAZO_ACTIVO = None   # el `_PlazoTotal` de la descarga en curso (download_granules es secuencial)


def _descargar_con_plazo_total(granules: list, dest_dir: Path) -> list:
    """`earthaccess.download` con plazo total; si el plazo cortó, la falla sale como PlazoTotalVencido sea cual sea
    la forma en que earthaccess la entregó (ConnectionError de requests, la de tenacity, etc.)."""
    global _PLAZO_ACTIVO
    plazo = _PlazoTotal(PLAZO_TOTAL_DESCARGA_S) if PLAZO_TOTAL_DESCARGA_S > 0 else None
    _PLAZO_ACTIVO = plazo
    try:
        return earthaccess.download(granules, local_path=str(dest_dir))
    except Exception as e:
        if plazo is not None and plazo.disparado and not isinstance(e, PlazoTotalVencido):
            raise PlazoTotalVencido(f"plazo total de {plazo.segundos:g} s por descarga vencido "
                                    f"({type(e).__name__}: {str(e)[:80]})") from e
        raise
    finally:
        _PLAZO_ACTIVO = None


def _granule_hosts(granules: list) -> set:
    """Hosts (netloc) de los data_links de los granules. Vacío si no se puede
    determinar (degradación segura: no se hace skip). earthaccess DataGranule
    expone .data_links()."""
    from urllib.parse import urlparse
    hosts = set()
    for g in granules:
        try:
            for url in g.data_links():
                h = urlparse(url).netloc
                if h:
                    hosts.add(h)
        except Exception:
            pass
    return hosts


def _probe_download_host(host: str, timeout: float = 5.0) -> bool:
    """Probe TCP rápido a un host de descarga (puerto 443). True si el connect TCP
    completa en <timeout>s, False en timeout/refused/OSError de red. Espejo de
    _probe_nasa_auth (S70-0): distingue 'host caído' de 'blip transitorio ya
    recuperado' ANTES de tripear el circuit-breaker para toda la corrida (S109).
    Solo testea reachability TCP/443 (no el download) — suficiente para la decisión
    retry-vs-skip, igual que el probe de auth para la decisión budget-largo-vs-corto."""
    if not host:
        return False
    try:
        with socket.create_connection((host, 443), timeout=timeout):
            return True
    except (socket.timeout, OSError):
        return False


class DescargaIncompleta(RuntimeError):
    """La biblioteca respondió sin excepción pero faltan archivos en disco (S190, F6-101)."""


def download_granules(granules: list, dest_dir: Path) -> list[Path]:
    """Download a list of granules to dest_dir. Returns list of local file paths.

    H6 S22 retry+backoff: para errores transitorios (ReadTimeout, etc.) reintenta
    con waits 10s/30s/60s. Cada intento llama earthaccess.download completo; si
    parcialmente exitoso (algunos files OK), retorna lo que pudo.

    S102 circuit-breaker (root cause NRT, run 27085208578): para ConnectTimeout
    /ConnectionError (host caído) NO reintenta 4× (no se cura) — falla rápido y
    marca el host caído para la corrida, de modo que las descargas siguientes de
    ese host se saltan al instante. Esto evita acumular 4×183s × N granules > 50min.
    Markers _diag para diagnóstico continuo.

    S215 (A64): el ConnectionError que envuelve un plazo de LECTURA vencido a mitad del
    cuerpo no es host caído: se reintenta como ReadTimeout.

    S215 (plazo total): cada intento tiene `PLAZO_TOTAL_DESCARGA_S` (240 s) en total, no sólo por lectura; vencido
    se reintenta y, agotados los 4 intentos, el host queda caído para la corrida.
    """
    import time
    global _N_DESCARGAS_SALTADAS
    dest_dir.mkdir(parents=True, exist_ok=True)
    names = ",".join(str(g.get("umm", {}).get("GranuleUR", "?"))[:40] for g in granules) \
        if all(hasattr(g, "get") for g in granules) else f"{len(granules)} items"
    hosts = _granule_hosts(granules)

    # Circuit-breaker: si TODOS los hosts destino ya fallaron ConnectTimeout en
    # esta corrida, fallar al instante (no quemar otro connect-timeout largo).
    if hosts and hosts <= _DOWN_DOWNLOAD_HOSTS:
        _N_DESCARGAS_SALTADAS += 1  # S140 8d
        _avisar_host_caido(hosts, names)
        _diag(f"DOWNLOAD_SKIP host caído {sorted(hosts)} [{names}]")
        raise RuntimeError(f"download host(s) down this run: {sorted(hosts)}")

    # S182, POR QUÉ: siempre por HTTPS, también si el runner cae en AWS us-west-2.
    # Desde nov-2026 parte de los runners ubuntu-24.04 de GitHub corren en AWS us-west-2
    # (cabecera del log «Region: us-west-2 / Cloud: AWS»). earthaccess consulta el
    # servicio de metadatos de AWS, se marca `in_region=True` y baja por S3 directo.
    # Con Python 3.11 el pip queda en earthaccess 0.17.0 (0.18+ exige 3.12), cuya vía
    # S3 llama `s3_fs.get([archivo], partial_*)` con una lista: fsspec trata el destino
    # como carpeta y revienta con FileExistsError sobre el temporal. Resultado: el job
    # que cae ahí pierde TODAS sus descargas (sombras #998/#1004, reproceso de PCC, y
    # 5 de 121 jobs NRT revisados). HTTPS es la vía de todas las corridas verdes; los
    # bytes son los mismos. Se fuerza en cada llamada porque cada login crea un Store
    # nuevo. Prueba: tests/test_fetch_descarga_https_en_aws_s182.py.
    store = getattr(earthaccess, "__store__", None)
    if store is not None and getattr(store, "in_region", False):
        _diag("DOWNLOAD_FORCE_HTTPS runner en AWS us-west-2: in_region=True -> False")
        store.in_region = False

    delays = [0, 10, 30, 60]
    last_err = None
    for attempt, delay in enumerate(delays):
        if delay:
            time.sleep(delay)
        t0 = time.time()
        _diag(f"DOWNLOAD_START attempt={attempt} n={len(granules)} dest={dest_dir.name} [{names}]")
        try:
            paths = _descargar_con_plazo_total(granules, dest_dir)
            _diag(f"DOWNLOAD_DONE attempt={attempt} elapsed={time.time()-t0:.1f}s n_files={len(paths)}")
            existentes = [Path(p) for p in paths if Path(p).exists()]
            # S190 (auditoría de Codex, ronda 2, F6-101 y F6-V201) POR QUÉ: earthaccess 0.17.0, la del runner,
            # devuelve una lista vacía SIN excepción cuando el gránulo no trae enlace GET DATA o el almacén no
            # tiene sesión. Antes eso salía de aquí como éxito: la pasada se perdía sin falla ni incidencia (en el
            # tablero, una noche sin anomalía) y además contaba como «descarga buena», lo que apagaba el aborto por
            # token rechazado con 403 (S175). Un archivo por gránulo es lo mínimo (L1B y su geolocalización): si
            # falta alguno es una descarga incompleta, que se reintenta como cualquier error de lectura y, si
            # persiste, queda como falla de descarga en la cobertura. Prueba: tests/test_fetch_descarga_vacia_s190.py.
            if len(existentes) < len(granules):
                raise DescargaIncompleta(f"descarga incompleta: {len(existentes)} de {len(granules)} archivos "
                                         f"en disco [{names}]")
            return existentes
        except PlazoTotalVencido as e:
            # S215 (A64): plazo total vencido = el host respondió pero el lote no terminó a tiempo (goteo lento o
            # callado); se reintenta como un ReadTimeout. Agotados los 4 intentos el host queda caído para la
            # corrida, como el plazo de lectura de #1225, para que cada lote siguiente no gaste otros ~18 min.
            last_err = e
            if attempt < len(delays) - 1:
                _diag(f"DOWNLOAD_ERR attempt={attempt} elapsed={time.time()-t0:.1f}s plazo total vencido "
                      f"({PLAZO_TOTAL_DESCARGA_S:g} s por descarga, reintentable, A64) host={sorted(hosts) or 'unknown'}")
                continue
            if hosts:
                _DOWN_DOWNLOAD_HOSTS.update(hosts)
                _avisar_host_caido(hosts, names)
            _diag(f"DOWNLOAD_CONNFAIL attempt={attempt} elapsed={time.time()-t0:.1f}s "
                  f"host_down={sorted(hosts) or 'unknown'} plazo total vencido en los {len(delays)} intentos")
            break
        except _CONNECT_ERRORS as e:
            last_err = e
            # S215 (A64): plazo de lectura vencido a mitad del cuerpo = el host respondió; se reintenta como cualquier
            # ReadTimeout y no se marca caído al primer intento (antes saltaba el host entero para la corrida). Ver
            # `_es_plazo_de_lectura_vencido`. POR QUÉ sólo hasta el penúltimo intento (verificador limpio de #1225): si
            # el servidor sigue callado en los 4 intentos (~14 min), el host queda caído como antes y los lotes
            # siguientes lo saltan; si no, cada lote volvería a gastar ~14 min y un job de 4 o más lotes agotaría
            # los 50 min del paso. Prueba: tests/test_fetch_plazo_descarga_s215.py.
            if _es_plazo_de_lectura_vencido(e) and attempt < len(delays) - 1:
                _diag(f"DOWNLOAD_ERR attempt={attempt} elapsed={time.time()-t0:.1f}s plazo de lectura vencido "
                      f"(reintentable, A64) host={sorted(hosts) or 'unknown'} err={type(e).__name__}: {str(e)[:90]}")
                continue
            # S109 — resiliencia a blip transitorio: antes de marcar el host caído PARA
            # LA CORRIDA, probe TCP rápido (5s). Si el host responde = fue un timeout
            # transitorio (ya recuperado) → reintentar (continue, sin marcar caído). Si
            # no responde, o ya es el último intento → caído de verdad → marcar + fallar
            # rápido (comportamiento S102). El loop de 4 intentos acota el peor caso →
            # NO reintroduce el cuelgue de 50min (probe 5s << ConnectTimeout 60s).
            if (ENABLE_DOWNLOAD_HOST_REPROBE and hosts
                    and attempt < len(delays) - 1
                    and all(_probe_download_host(h) for h in hosts)):
                _diag(f"DOWNLOAD_REPROBE_OK attempt={attempt} elapsed={time.time()-t0:.1f}s "
                      f"host={sorted(hosts)} → blip transitorio, reintentando")
                continue
            # Host caído: marcar + fallar rápido (no reintentar). nrt-retry.yml
            # reintenta la corrida ~30min después con el circuit-breaker reseteado.
            if hosts:
                _DOWN_DOWNLOAD_HOSTS.update(hosts)
                _avisar_host_caido(hosts, names)  # S140 8d
            _diag(f"DOWNLOAD_CONNFAIL attempt={attempt} elapsed={time.time()-t0:.1f}s "
                  f"host_down={sorted(hosts) or 'unknown'} err={type(e).__name__}: {str(e)[:90]}")
            break
        except Exception as e:
            # S124: el token de NASA se usa en la DESCARGA — la busqueda CMR es
            # publica. El guard S123 (#507) habia quedado solo en search_granules,
            # o sea en el camino que NO necesita credencial: una credencial muerta
            # seguia degradando en silencio por aca. Mismo criterio que alla: 401
            # siempre aborta [S210: aquí sí; fetch_for_volcano lo tolera si el mismo
            # servidor ya entregó una descarga buena]; 403/sin-status solo si el cuerpo habla de la credencial
            # (un 403 de EULA o un throttling NO deben matar el NRT entero).
            _raise_if_credential_dead(e, "download")
            _diag(f"DOWNLOAD_ERR attempt={attempt} elapsed={time.time()-t0:.1f}s err={type(e).__name__}: {str(e)[:120]}")
            last_err = e
    raise last_err if last_err else RuntimeError("download failed")


def _filter_nighttime_granules(granules: list, lat: float, lon: float,
                                 debug: bool = False) -> list:
    """Filter granule list to only nighttime passes (solar elevation < 0).
    This prevents downloading daytime granules that would be discarded later,
    saving ~50% of bandwidth.

    Set debug=True to print each granule's time+elevation. Useful when
    diagnosing why NRT searches return only "daytime" — distinguishes
    "catalog genuinely only has daytime passes" from "metadata field
    points to the wrong time".
    """
    night = []
    for g in granules:
        try:
            begin = g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]
            # Parse ISO datetime: "2026-01-01T05:36:00.000Z"
            dt = datetime.strptime(begin[:19], "%Y-%m-%dT%H:%M:%S")
            elev = _solar_elevation(lat, lon, dt)
            if debug:
                name = g.get("umm", {}).get("GranuleUR", "?")
                print(f"    [nightfilter] {name[:70]} begin={begin[:19]} elev={elev:+.1f}deg")
            if elev < 0:
                night.append(g)
        except (KeyError, TypeError, ValueError) as e:
            if debug:
                print(f"    [nightfilter] granule unparseable ({e}), keeping")
            night.append(g)
    return night


def fetch_for_volcano(volcano: dict, date: datetime,
                      tmp_dir: Path, sensors: list[str] = None,
                      skip_noaa20: bool = False,
                      nighttime_only: bool = True,
                      ahora: datetime | None = None) -> dict[str, list[Path]]:
    """
    Download all relevant L1B + geolocation granules for a volcano on a given date.

    Args:
        nighttime_only: If True, filter granules to nighttime passes BEFORE
            downloading (saves ~50% bandwidth). Default True.

    Returns:
        {
          "MODIS_TERRA": [l1b_path, geo_path],
          "MODIS_AQUA":  [l1b_path, geo_path],
          "VIIRS_SNPP":  [l1b_path, geo_path],
          "VIIRS_NOAA20":[l1b_path, geo_path],
        }
    """
    _diag(f"AUTH_START volcano={volcano.get('name','?')} date={date:%Y-%m-%d}")
    auth()
    _diag("AUTH_OK")
    lat, lon = volcano["lat"], volcano["lon"]
    radius = volcano.get("radius_km", 30)
    sensors = sensors or volcano.get("sensors", ["MODIS", "VIIRS"])
    results = {}

    all_platforms = []
    if "MODIS" in sensors:
        all_platforms += [
            ("MODIS_TERRA", "MODIS_TERRA_L1B", "MODIS_TERRA_GEO"),
            ("MODIS_AQUA",  "MODIS_AQUA_L1B",  "MODIS_AQUA_GEO"),
        ]
    if "VIIRS" in sensors:
        # 375m I-band — 3 plataformas: SNPP (2011), NOAA-20 (2017), NOAA-21 (2022)
        all_platforms += [
            ("VIIRS_SNPP",    "VIIRS_SNPP_L1B",    "VIIRS_SNPP_GEO"),
            ("VIIRS_NOAA20",  "VIIRS_NOAA20_L1B",  "VIIRS_NOAA20_GEO"),
            ("VIIRS_NOAA21",  "VIIRS_NOAA21_L1B",  "VIIRS_NOAA21_GEO"),
        ]
        # 750m M-band (MIROVA's "VIIRS" or "VIIRS750")
        all_platforms += [
            ("VIIRS_SNPP_750",    "VIIRS_SNPP_MOD_L1B",    "VIIRS_SNPP_MOD_GEO"),
            ("VIIRS_NOAA20_750",  "VIIRS_NOAA20_MOD_L1B",  "VIIRS_NOAA20_MOD_GEO"),
            ("VIIRS_NOAA21_750",  "VIIRS_NOAA21_MOD_L1B",  "VIIRS_NOAA21_MOD_GEO"),
        ]

    if skip_noaa20:
        all_platforms = [(p, l, g) for p, l, g in all_platforms if "NOAA20" not in p]

    fecha_str = date.strftime("%Y-%m-%d")
    # S175: ver el cierre de este bucle.
    global _DESCARGA_BUENA
    rechazos_403 = 0
    # S159 (I1): el día en curso (o recién terminado) es parcial por construcción; una vez por volcán y día.
    if dia_incompleto(date, ahora):
        registrar_incidencia("dia_parcial", volcano.get("name", "?"), fecha_str, None,
                             "el día UTC no había terminado más %d h de latencia de LANCE" % LATENCIA_MINIMA_NRT_H)
    for platform, l1b_key, geo_key in all_platforms:
        # S161 POR QUÉ: después de un cese anunciado (Suomi NPP, 2026-11-02 13:00 UTC) los gránulos
        # no van a existir; buscarlos da cero, que el log no distingue de «no pasó». Se salta la
        # búsqueda, se dice en el log y se cuenta para que la cobertura lo informe.
        desde = cese_cumplido(platform, date)
        if desde is not None:
            _contar_plataforma(platform, "retirada", desde)
            _diag(f"SEARCH_RETIRADA {platform} cese anunciado desde {desde:%Y-%m-%d %H:%M} UTC "
                  f"(scripts/ceses_esperados.json), no se busca")
            continue
        # S157: lo que no se pudo buscar ni bajar queda en la cobertura con volcán,
        # día y plataforma (antes era un WARN y el job salía verde, MEDICION.md §3).
        n_fallas_antes = len(_FALLAS)
        etapa, producto = "busqueda", l1b_key
        ofrecidas = None                   # S212 (R11FY-103): lo que el catálogo devolvió, antes de todo filtro
        try:
            _diag(f"SEARCH_START {platform}")
            l1b_granules = search_granules(l1b_key, lat, lon, radius, date)
            ofrecidas = [m for m in (_minuto_granulo(g) for g in l1b_granules) if m]
            _diag(f"SEARCH_DONE {platform} n_l1b={len(l1b_granules)}")
            # S161: sólo cuenta una búsqueda que no falló; una falla ya va a la cobertura como falla.
            if len(_FALLAS) == n_fallas_antes:
                _contar_plataforma(platform, "con_granulos" if l1b_granules else "sin_granulos")
            if not l1b_granules:
                # S159 (I1): «no devolvió nada» y «no pudo buscar» son cosas distintas. Si la búsqueda falló,
                # ya quedó como falla (cortacircuito o error) y no se duplica; si respondió vacía, sin juicio.
                if len(_FALLAS) == n_fallas_antes:
                    registrar_incidencia("sin_granulos", volcano.get("name", "?"), fecha_str, platform,
                                         "la búsqueda de %s respondió sin gránulos" % l1b_key)
                continue

            # Pre-download nighttime filter: skip daytime granules entirely.
            # S151 D-10: con ENABLE_DAYTIME_VIIRS las plataformas VIIRS NO se filtran
            # (MIROVA procesa VIIRS de día, Campus et al. 2022 p. 16-17). Es la primera
            # de las compuertas del día; si sólo se abriera la del procesador, el gránulo
            # diurno nunca llegaría a bajarse (lo que le pasó al A/B MODIS de S92).
            from pipeline.diurno import aplica_filtro_nocturno
            if aplica_filtro_nocturno(nighttime_only, platform):
                before = len(l1b_granules)
                l1b_granules = _filter_nighttime_granules(l1b_granules, lat, lon)
                after = len(l1b_granules)
                skipped = before - after
                # S12: clearer log. "skipped X of Y" removes the ambiguity
                # of the old "skipped X daytime" which sounded like the
                # whole search was daytime when it was just a subset.
                if before:
                    print(f"  {platform}: kept {after} of {before} granules (night filter)")
                if not l1b_granules:
                    continue

            # S198 (F6-114): en el barrido de huecos, sólo las pasadas sin record (ver _PASADAS_EXISTENTES).
            if _PASADAS_EXISTENTES is not None:
                l1b_granules = _quitar_pasadas_existentes(platform, l1b_granules)
                if not l1b_granules:
                    continue
            # S220: en el barrido de NRT a Standard, sólo el Standard de las pasadas pendientes (ver _PASADAS_OBJETIVO).
            if _PASADAS_OBJETIVO is not None:
                l1b_granules = _quedar_pasadas_objetivo(platform, l1b_granules)
                if not l1b_granules:
                    continue
            # S211: en el NRT, los archivos que ya dejaron record (ver _ARCHIVOS_VISTOS).
            l1b_granules = _quitar_archivos_vistos(platform, l1b_granules)
            if not l1b_granules:
                continue

            producto = geo_key
            geo_granules = search_granules(geo_key, lat, lon, radius, date)
            _diag(f"SEARCH_GEO_DONE {platform} n_geo={len(geo_granules)}")
            matched = _match_granules(l1b_granules, geo_granules)
            # S159 (I1, VB-1): _match_granules descarta en silencio los L1B sin geolocalización.
            sin_geo = len(l1b_granules) - len(matched)
            if sin_geo and len(_FALLAS) == n_fallas_antes:
                registrar_incidencia("sin_geolocalizacion", volcano.get("name", "?"), fecha_str, platform,
                                     "%d de %d L1B sin su geolocalización en el catálogo (%s)"
                                     % (sin_geo, len(l1b_granules), geo_key))
            etapa, producto = "descarga", l1b_key
            platform_dir = tmp_dir / platform
            paths = []
            # S190 (auditoría de Codex, ronda 2, F6-102 y F6-V202) POR QUÉ: el try de afuera envolvía este bucle
            # entero, así que la primera pasada que fallaba al bajar botaba las ya bajadas de la plataforma y ni se
            # intentaban las siguientes. Cada par (L1B y su geolocalización) es una pasada independiente: su falla
            # se registra sola y el resto sigue. Un 403 cuenta una vez por plataforma, como antes; la credencial
            # muerta (401) sigue abortando la corrida entera [S210: salvo con una descarga buena antes, ver abajo].
            rechazo_403_plataforma = False
            for l1b_g, geo_g in matched:
                try:
                    paths += download_granules([l1b_g, geo_g], platform_dir)
                    _DESCARGA_BUENA = True
                    _HOSTS_DESCARGA_BUENA.update(_granule_hosts([l1b_g, geo_g]))
                except EarthdataCredentialError as e_cred:
                    # S210 (regla del 401, Nicolás, 2026-12-03): el 401 de una descarga, cuando el MISMO servidor ya
                    # entregó una descarga buena en esta corrida, es de ese archivo y no del token (2026-12-03 08:10
                    # UTC: un 401 pasajero de LANCE botó la corrida entera de Chaitén después de que LANCE le hubiera
                    # entregado otros archivos; el mismo archivo bajó a las 07:14). Cuenta como falla de esa pasada y
                    # la corrida sigue. Sin una descarga buena previa de ese servidor sigue abortando (verificador
                    # limpio de S210: con un LANCE que rechazara siempre, las descargas de LAADS no deben esconderlo).
                    # Costo declarado: si el token vence a mitad de corrida, esa corrida sale verde con fallas y la
                    # siguiente, que no baja nada, sale roja. Prueba: tests/test_fetch_token_rechazado_s175.py (S210).
                    hosts_par = _granule_hosts([l1b_g, geo_g])
                    if not (getattr(e_cred, "donde", None) == "download" and getattr(e_cred, "codigo", None) == 401
                            and hosts_par and hosts_par <= _HOSTS_DESCARGA_BUENA):
                        raise
                    print(f"  WARN: HTTP 401 en una pasada de {platform}; {sorted(hosts_par)} ya entregó descargas "
                          f"buenas en esta corrida: se registra como falla de esa pasada")
                    _registrar_falla(producto, fecha_str, f"HTTP 401 en la descarga, con descargas buenas del mismo "
                                     f"servidor en esta corrida: {str(e_cred.__cause__ or e_cred)[:120]}",
                                     etapa=etapa, pasada=_minuto_granulo(l1b_g))
                except Exception as e_par:
                    if _is_credential_dead(e_par)[1] == 403:
                        rechazo_403_plataforma = True
                    print(f"  WARN: Failed to fetch {platform} (una pasada): {e_par}")
                    _registrar_falla(producto, fecha_str, f"{type(e_par).__name__}: {str(e_par)[:150]}",
                                     etapa=etapa, pasada=_minuto_granulo(l1b_g))   # S199 (F6-112): qué pasada
            if rechazo_403_plataforma:
                rechazos_403 += 1
            results[platform] = paths
        except EarthdataCredentialError:
            # S123: NO degradar. Este catch-all es justo donde el token expirado
            # se convertía en un WARN inofensivo y el job terminaba exit 0 con
            # cero granules — 13 días de cron "verde" sin datos. Si la credencial
            # está muerta, todas las plataformas van a fallar igual: que el run
            # muera ruidoso y con la causa en el mensaje.
            raise
        except Exception as e:
            if etapa == "descarga" and _is_credential_dead(e)[1] == 403:
                rechazos_403 += 1
            print(f"  WARN: Failed to fetch {platform}: {e}")
            results[platform] = []
            _registrar_falla(producto, fecha_str, f"{type(e).__name__}: {str(e)[:150]}", etapa=etapa)
        finally:
            # finally y no despues del try: los `continue` de una busqueda vacia saltaban el
            # etiquetado y la falla del cortacircuito quedaba sin volcan ni plataforma
            # (verificador limpio S157).
            for f in _FALLAS[n_fallas_antes:]:
                f["volcan"] = volcano.get("name", "?")
                f["plataforma"] = f["plataforma"] or platform
            # S199 (F6-112): en el finally por la misma razón, los `continue` de una búsqueda vacía o filtrada.
            _registrar_busqueda(volcano.get("name", "?"), fecha_str, platform, n_fallas_antes, ofrecidas)

    # S175 POR QUÉ: un 403 de LAADS puede ser una colección con permiso propio o un throttling
    # (S123: eso no debe matar el NRT), o un token que CMR acepta y LAADS no. earthaccess descarta
    # el cuerpo, así que uno solo no los separa. Lo que sí los separa es el conjunto: si alguna
    # descarga funcionó, el token sirve; si ninguna y hubo 403 (agotados ya sus reintentos), no hay
    # nada que perder al abortar y sí un NRT verde sin datos que evitar.
    # S176 (VPR966-01): «alguna» es de toda la corrida, ver _DESCARGA_BUENA. Si el token vence justo
    # a mitad de corrida con un 403, esta no aborta y la siguiente, sin ninguna descarga buena, sí.
    if rechazos_403 and not _DESCARGA_BUENA:
        raise EarthdataCredentialError(
            f"EARTHDATA_CREDENTIAL_INVALID [download]: {rechazos_403} plataforma(s) de "
            f"{volcano.get('name', '?')} con HTTP 403 en la descarga y ninguna descarga buena en esta corrida. "
            f"Hay que revisar y, si corresponde, **rotar** el secret EARTHDATA "
            f"(ver docs/EARTHDATA_TOKEN_SETUP.md).")

    _resumen_hosts_caidos(volcano.get("name", "?"))  # S140 8d
    return results


def _match_granules(l1b_list: list, geo_list: list) -> list[tuple]:
    """
    Match L1B and geolocation granules by their acquisition datetime.
    MODIS/VIIRS filenames encode the datetime (e.g. A2024074.0000 = day 74 of 2024, 00:00 UTC).
    Returns list of (l1b_granule, geo_granule) tuples.
    """
    def granule_time(g):
        # earthaccess granule has .data_links() and metadata
        try:
            return g["umm"]["TemporalExtent"]["RangeDateTime"]["BeginningDateTime"]
        except (KeyError, TypeError):
            return str(g)

    geo_by_time = {granule_time(g): g for g in geo_list}
    matched = []
    for l1b in l1b_list:
        t = granule_time(l1b)
        if t in geo_by_time:
            matched.append((l1b, geo_by_time[t]))
    return matched
