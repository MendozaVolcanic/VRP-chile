"""S215: plazo de lectura en las descargas de gránulos y A64 (un plazo de lectura vencido se reintenta).

POR QUÉ existen estas pruebas:
- El parche H7b de `pipeline/fetch.py` pone 60 s de plazo sólo a las URL de hosts de NASA de su lista. Los gránulos
  Standard de LAADS hoy vienen de `data.laadsdaac.earthdatacloud.nasa.gov` (CMR, 2026-12-07,
  D:/vrp-trabajo/temporales/s215/s215-plazo/hosts_por_coleccion_salida.txt), que no estaba: earthaccess 0.17.0 descarga
  con `session.get(url, stream=True)` sin plazo y un servidor que deja de mandar bytes la colgaba para siempre (75 min
  en un reproceso local, S215).
- Con plazo, un servidor que se calla A MITAD DEL CUERPO llega a `download_granules` como `requests.ConnectionError`
  que envuelve un `urllib3.ReadTimeoutError` (requests/models.py, `iter_content`; medido en
  D:/vrp-trabajo/temporales/s215/s215-plazo/forma_excepcion_salida.txt). El cortacircuito lo leía como host caído y
  saltaba ese host para toda la corrida. A64: ConnectTimeout no se reintenta, ReadTimeout sí.

Las pruebas usan un servidor HTTP local en un puerto que asigna el sistema y el camino real de descarga de
earthaccess (`Store._download_onprem_granules`), sin red ni credenciales.
"""
import http.server
import socket
import threading
import time
from pathlib import Path

import pytest
import requests
from requests.exceptions import ConnectTimeout

import pipeline.fetch as fetch


# ── (a) el host de LAADS en la nube recibe el plazo ──────────────────────────────────────────────────────────────

@pytest.mark.parametrize("host", ["data.laadsdaac.earthdatacloud.nasa.gov",
                                  "data.lpdaac.earthdatacloud.nasa.gov",
                                  "ladsweb.modaps.eosdis.nasa.gov",
                                  "nrt3.modaps.eosdis.nasa.gov"])
def test_hosts_de_granulos_reciben_plazo(monkeypatch, host):
    """Todo host que hoy sirve gránulos sale con el plazo mínimo de 60 s, no con `timeout=None`."""
    vistos = {}

    def registrar(self, method, url, **kwargs):
        vistos[url] = kwargs.get("timeout")
        return None

    monkeypatch.setattr(fetch, "_orig_session_request", registrar)
    url = f"https://{host}/prod-lads/VNP02IMG/VNP02IMG.A2025050.0448.002.2025050124443.nc"
    requests.Session().get(url, stream=True, allow_redirects=True)   # como earthaccess 0.17 `_download_file`
    assert vistos[url] == 60.0, f"{host} salió con timeout={vistos[url]!r}"


def test_host_ajeno_a_nasa_no_recibe_plazo(monkeypatch):
    """Control del sufijo: un host que no es de NASA no cambia (el parche no toca otras llamadas)."""
    vistos = {}

    def registrar(self, method, url, **kwargs):
        vistos[url] = kwargs.get("timeout")
        return None

    monkeypatch.setattr(fetch, "_orig_session_request", registrar)
    url = "https://earthdatacloud.example.com/x.nc"
    requests.Session().get(url)
    assert vistos[url] is None


# ── (b) y (c) servidor local que se calla, y controles de A64 ───────────────────────────────────────────────────

class _Granulo(dict):
    def __init__(self, url):
        super().__init__(umm={"GranuleUR": url.rsplit("/", 1)[-1]})
        self._url = url

    def data_links(self):
        return [self._url]


@pytest.fixture
def servidor_callado():
    """Manda cabeceras y 100 bytes de un cuerpo de 1 MB y se calla hasta que la prueba termina."""
    liberar = threading.Event()

    class Callado(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Length", "1000000")
            self.end_headers()
            self.wfile.write(b"x" * 100)
            self.wfile.flush()
            liberar.wait(30)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Callado)
    srv.daemon_threads = True
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    yield srv.server_address[1]
    liberar.set()
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def descarga_earthaccess_local(monkeypatch):
    """`earthaccess.download` reemplazado por el camino real de descarga de earthaccess (pqdm, tenacity,
    `session.get(stream=True)` e `iter_content`) sin login. Plazo H7b reducido a 0,5 s y 127.0.0.1 tratado como
    host de NASA para que la prueba dure segundos. Sin esperas entre reintentos."""
    from earthaccess.store import Store

    class _Auth:
        def get_session(self):
            return requests.Session()

    llamadas = {"n": 0}

    def descargar(granules, local_path=None, **kw):
        llamadas["n"] += 1
        st = Store.__new__(Store)
        st.auth = _Auth()
        st._http_session = requests.Session()
        st.thread_locals = threading.local()
        urls = [u for g in granules for u in g.data_links()]
        return st._download_onprem_granules(urls, Path(local_path), pqdm_kwargs={"n_jobs": 1})

    monkeypatch.setattr(fetch.earthaccess, "download", descargar)
    monkeypatch.setattr(fetch, "_NASA_HOSTS", tuple(fetch._NASA_HOSTS) + ("127.0.0.1",))
    monkeypatch.setattr(fetch, "_MIN_TIMEOUT", 0.5)
    monkeypatch.setattr("time.sleep", lambda *a, **k: None)
    diags = []
    monkeypatch.setattr(fetch, "_diag", lambda m: diags.append(m))
    fetch._DOWN_DOWNLOAD_HOSTS.clear()
    yield llamadas, diags
    fetch._DOWN_DOWNLOAD_HOSTS.clear()


def test_cuerpo_callado_se_reintenta_y_cae_sólo_al_agotar_los_intentos(servidor_callado, descarga_earthaccess_local,
                                                          monkeypatch, tmp_path):
    """(b) El servidor responde y se calla: la descarga termina en segundos (no espera para siempre) y queda como
    reintentable (4 intentos), sin marcar el host caído. El sondeo TCP dice que el host acepta conexiones, como
    CloudFront el día del cuelgue."""
    llamadas, diags = descarga_earthaccess_local
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: True)
    host = f"127.0.0.1:{servidor_callado}"
    g = _Granulo(f"http://{host}/prod-lads/VNP02IMG/VNP02IMG.A2025050.0448.002.2025050124443.nc")
    t0 = time.time()
    with pytest.raises(requests.ConnectionError):
        fetch.download_granules([g], tmp_path)
    assert time.time() - t0 < 60, "con plazo la descarga tiene que cortar en segundos"
    assert llamadas["n"] == 4, f"un plazo de lectura vencido se reintenta 4 veces, hubo {llamadas['n']}"
    assert sum("plazo de lectura vencido (reintentable, A64)" in d for d in diags) == 3,         "los 3 primeros intentos se reintentan sin marcar el host (A64)"
    # Verificador limpio de #1225: callado en los 4 intentos = host caído para la corrida, como antes del PR, para
    # que los lotes siguientes no gasten otros ~14 min cada uno.
    assert host in fetch._DOWN_DOWNLOAD_HOSTS
    assert sum("DOWNLOAD_CONNFAIL" in d for d in diags) == 1


def test_host_callado_en_los_4_intentos_se_salta_en_el_lote_siguiente(servidor_callado, descarga_earthaccess_local,
                                                                      monkeypatch, tmp_path):
    """El segundo lote contra el mismo host callado no vuelve a gastar los 4 intentos."""
    llamadas, _ = descarga_earthaccess_local
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: True)
    host = f"127.0.0.1:{servidor_callado}"
    for nombre in ("a.hdf", "b.hdf"):
        with pytest.raises(Exception):
            fetch.download_granules([_Granulo(f"http://{host}/{nombre}")], tmp_path)
    assert llamadas["n"] == 4, f"el segundo lote debía saltarse el host caído; hubo {llamadas['n']} descargas"


def test_cuerpo_callado_con_sondeo_fallido_no_corta_antes_del_ultimo_intento(servidor_callado, descarga_earthaccess_local,
                                                             monkeypatch, tmp_path):
    """(b') Aunque el sondeo TCP falle en ese instante, un plazo vencido a mitad del cuerpo no corta el host: el
    servidor sí aceptó la conexión y mandó cabeceras."""
    llamadas, _ = descarga_earthaccess_local
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: False)
    host = f"127.0.0.1:{servidor_callado}"
    g = _Granulo(f"http://{host}/x.hdf")
    with pytest.raises(requests.ConnectionError):
        fetch.download_granules([g], tmp_path)
    assert llamadas["n"] == 4, "el sondeo fallido no corta antes: se agotan los 4 intentos"
    assert host in fetch._DOWN_DOWNLOAD_HOSTS, "agotados los 4 intentos, el host queda caído"


def test_puerto_cerrado_sigue_marcando_host_caido(descarga_earthaccess_local, monkeypatch, tmp_path):
    """(c) Control A64 con una conexión real que no se establece (puerto local cerrado: ConnectTimeout en Windows,
    conexión rechazada en Linux): el host sigue quedando caído al primer intento."""
    llamadas, diags = descarga_earthaccess_local
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: False)
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    puerto = s.getsockname()[1]
    s.close()
    host = f"127.0.0.1:{puerto}"
    with pytest.raises(requests.ConnectionError):
        fetch.download_granules([_Granulo(f"http://{host}/z.hdf")], tmp_path)
    assert host in fetch._DOWN_DOWNLOAD_HOSTS
    assert llamadas["n"] == 1
    assert any("DOWNLOAD_CONNFAIL" in d for d in diags)


def test_connect_timeout_con_forma_real_sigue_marcando_host_caido(monkeypatch, tmp_path):
    """(c') ConnectTimeout con la forma que arma requests (MaxRetryError con ConnectTimeoutError dentro): host caído
    al primer intento, aunque dentro haya un TimeoutError."""
    from urllib3.exceptions import ConnectTimeoutError, MaxRetryError
    fetch._DOWN_DOWNLOAD_HOSTS.clear()
    monkeypatch.setattr("time.sleep", lambda *a, **k: None)
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: False)
    llamadas = {"n": 0}

    def boom(*a, **k):
        llamadas["n"] += 1
        raise ConnectTimeout(MaxRetryError(None, "/x", ConnectTimeoutError(None, "connect timed out")))

    monkeypatch.setattr(fetch.earthaccess, "download", boom)
    try:
        with pytest.raises(ConnectTimeout):
            fetch.download_granules([_Granulo("https://data.laadsdaac.earthdatacloud.nasa.gov/x.nc")], tmp_path)
        assert "data.laadsdaac.earthdatacloud.nasa.gov" in fetch._DOWN_DOWNLOAD_HOSTS
        assert llamadas["n"] == 1
    finally:
        fetch._DOWN_DOWNLOAD_HOSTS.clear()


# ── clasificador: casos de cadena que el camino real de hoy no produce, pero que el código decide a propósito ─────

def _lanzar_en_contexto(externa, interna):
    """Devuelve `externa` lanzada mientras se manejaba `interna` (queda en `__context__`, no en `args`)."""
    try:
        try:
            raise interna
        except Exception:
            raise externa
    except Exception as e:
        return e


def test_clasificador_connect_timeout_nunca_es_plazo_de_lectura():
    """Un ConnectTimeout es host que no acepta la conexión (A64) aunque se haya lanzado durante el manejo de un
    plazo de lectura (por ejemplo, el reintento siguiente de earthaccess)."""
    from urllib3.exceptions import ReadTimeoutError
    e = _lanzar_en_contexto(ConnectTimeout("connect timed out"), ReadTimeoutError(None, "/x", "Read timed out."))
    assert fetch._es_plazo_de_lectura_vencido(e) is False


def test_clasificador_ve_el_plazo_de_lectura_en_el_contexto():
    """Si una capa intermedia envuelve el plazo de lectura sin pasarlo como argumento, igual se reconoce."""
    from urllib3.exceptions import ReadTimeoutError
    e = _lanzar_en_contexto(requests.ConnectionError("lectura cortada"), ReadTimeoutError(None, "/x", "Read timed out."))
    assert fetch._es_plazo_de_lectura_vencido(e) is True
    assert fetch._es_plazo_de_lectura_vencido(requests.ConnectionError("conexión rechazada")) is False
