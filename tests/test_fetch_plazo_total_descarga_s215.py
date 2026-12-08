"""S215: plazo TOTAL por descarga de gránulos (una llamada a `earthaccess.download` de `download_granules`).

POR QUÉ existen estas pruebas:
- #1225 puso plazo de LECTURA (60 s) a las descargas de LAADS en la nube. Ese plazo es por lectura de socket: un
  servidor que manda el cuerpo a goteo (un byte cada medio segundo) nunca lo vence y la descarga puede durar horas. En
  el NRT eso agota los 50 min del paso de un volcán.
- El plazo total vencido es un ReadTimeout (el host respondió): por A64 se reintenta dentro de los 4 intentos y sólo
  agotados los 4 el host queda caído para la corrida, igual que #1225 con el plazo de lectura.
- La descarga cortada no puede dejar un `.nc` truncado con su nombre final (contaría como bueno) ni hilos que sigan
  escribiendo después de que `download_granules` devolvió.

Servidor HTTP local en un puerto que asigna el sistema y el camino real de descarga de earthaccess 0.17
(`Store._download_onprem_granules`: pqdm con 2 hilos, tenacity, `session.get(stream=True)`, `iter_content`), sin red ni
credenciales. El servidor espera con `Event.wait`, no con `time.sleep` (la prueba anula `time.sleep` para no esperar
10/30/60 s entre intentos).
"""
import http.server
import threading
import time
from pathlib import Path

import pytest
import requests

import pipeline.fetch as fetch

TAM = 1_000_000          # bytes del cuerpo (Content-Length)
GOTEO_MAX_S = 8.0        # el servidor deja de gotear a los 8 s (para que la prueba roja no cuelgue)
CALLADO_MAX_S = 12.0


class _Granulo(dict):
    def __init__(self, url):
        super().__init__(umm={"GranuleUR": url.rsplit("/", 1)[-1]})
        self._url = url

    def data_links(self):
        return [self._url]


@pytest.fixture
def servidor():
    """Modos por el primer tramo de la ruta: /normal/ manda el cuerpo entero; /goteo/ manda un byte cada 0,5 s;
    /goteo-una-vez/ gotea la primera vez y después manda entero; /callado/ manda cabeceras y se calla;
    /goteo-y-calla/ gotea 2,5 s y se calla."""
    liberar = threading.Event()
    cuenta, lock = {}, threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            modo = self.path.split("/")[1]
            if modo == "goteo-una-vez":
                with lock:
                    cuenta[self.path] = cuenta.get(self.path, 0) + 1
                    modo = "goteo" if cuenta[self.path] == 1 else "normal"
            self.send_response(200)
            self.send_header("Content-Length", str(TAM))
            self.end_headers()
            try:
                if modo == "normal":
                    self.wfile.write(b"x" * TAM)
                elif modo == "callado":
                    liberar.wait(CALLADO_MAX_S)
                elif modo == "goteo-y-calla":
                    for _ in range(5):                 # 2,5 s de goteo y después silencio
                        self.wfile.write(b"x")
                        self.wfile.flush()
                        liberar.wait(0.5)
                    liberar.wait(CALLADO_MAX_S)
                else:
                    fin = time.monotonic() + GOTEO_MAX_S
                    while time.monotonic() < fin and not liberar.is_set():
                        self.wfile.write(b"x")
                        self.wfile.flush()
                        liberar.wait(0.5)
            except OSError:
                pass  # el cliente cortó

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"127.0.0.1:{srv.server_address[1]}"
    liberar.set()
    srv.shutdown()
    srv.server_close()


@pytest.fixture
def descarga_local(monkeypatch):
    """`earthaccess.download` reemplazado por el camino real de earthaccess sin login, con 2 hilos de pqdm como un lote
    L1B + geolocalización. 127.0.0.1 tratado como host de NASA; plazo de lectura H7b de 2 s (el goteo de 0,5 s nunca
    lo vence) y plazo total de 1,5 s. Sin esperas entre reintentos."""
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
        return st._download_onprem_granules(urls, Path(local_path), pqdm_kwargs={"n_jobs": 2})

    monkeypatch.setattr(fetch.earthaccess, "download", descargar)
    monkeypatch.setattr(fetch, "_NASA_HOSTS", tuple(fetch._NASA_HOSTS) + ("127.0.0.1",))
    monkeypatch.setattr(fetch, "_MIN_TIMEOUT", 2.0)
    # raising=False: sobre el código anterior al arreglo la constante no existe y la prueba muestra lo que pasa sin
    # plazo total (roja por tiempo), en vez de romper en el montaje.
    monkeypatch.setattr(fetch, "PLAZO_TOTAL_DESCARGA_S", 1.5, raising=False)
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: True)
    monkeypatch.setattr("time.sleep", lambda *a, **k: None)
    diags = []
    monkeypatch.setattr(fetch, "_diag", lambda m: diags.append(m))
    fetch._DOWN_DOWNLOAD_HOSTS.clear()
    yield llamadas, diags
    fetch._DOWN_DOWNLOAD_HOSTS.clear()


def _archivos(d: Path):
    return sorted(p.name for p in d.iterdir())


def test_goteo_corta_por_plazo_total_reintenta_y_marca_host_al_agotar(servidor, descarga_local, tmp_path):
    """Goteo en los dos archivos del lote: cada intento corta por plazo total en segundos, los 3 primeros se
    reintentan sin marcar el host (A64), el cuarto lo marca caído; no queda archivo truncado ni temporal, y ningún
    hilo sigue escribiendo después."""
    llamadas, diags = descarga_local
    gs = [_Granulo(f"http://{servidor}/goteo/VJ102IMG.A2026126.0636.021.nc"),
          _Granulo(f"http://{servidor}/goteo/VJ103IMG.A2026126.0636.021.nc")]
    t0 = time.time()
    with pytest.raises(Exception):
        fetch.download_granules(gs, tmp_path)
    dur = time.time() - t0
    assert dur < 30, f"sin plazo total el goteo no corta: {dur:.1f} s"
    assert llamadas["n"] == 4, f"un plazo total vencido se reintenta hasta 4 veces; hubo {llamadas['n']}"
    assert sum("plazo total vencido" in d and "reintentable, A64" in d for d in diags) == 3, diags
    assert servidor in fetch._DOWN_DOWNLOAD_HOSTS, "agotados los 4 intentos, el host queda caído para la corrida"
    assert sum("DOWNLOAD_CONNFAIL" in d and "plazo total" in d for d in diags) == 1, diags
    assert _archivos(tmp_path) == [], "no puede quedar un .nc truncado ni un partial_"
    threading.Event().wait(1.5)   # si quedara un hilo descargando, escribiría aquí
    assert _archivos(tmp_path) == [], "un hilo siguió escribiendo después de que download_granules devolvió"
    assert fetch._PLAZO_ACTIVO is None, "el plazo no queda activo fuera de la descarga"


def test_host_cortado_por_plazo_total_se_salta_en_el_lote_siguiente(servidor, descarga_local, tmp_path):
    """El lote siguiente contra el mismo host no vuelve a gastar 4 plazos totales."""
    llamadas, _ = descarga_local
    for nombre in ("a.hdf", "b.hdf"):
        with pytest.raises(Exception):
            fetch.download_granules([_Granulo(f"http://{servidor}/goteo/{nombre}")], tmp_path)
    assert llamadas["n"] == 4, f"el segundo lote debía saltarse el host caído; hubo {llamadas['n']}"


def test_goteo_una_vez_se_recupera_en_el_reintento(servidor, descarga_local, tmp_path):
    """El primer intento gotea y corta por plazo total; el reintento baja el archivo entero y el host no queda caído."""
    llamadas, diags = descarga_local
    g = _Granulo(f"http://{servidor}/goteo-una-vez/MOD021KM.A2026342.0215.061.hdf")
    t0 = time.time()
    paths = fetch.download_granules([g], tmp_path)
    assert time.time() - t0 < 30
    assert llamadas["n"] == 2
    assert [p.name for p in paths] == ["MOD021KM.A2026342.0215.061.hdf"]
    assert paths[0].stat().st_size == TAM, "el archivo bueno tiene que estar completo"
    assert _archivos(tmp_path) == ["MOD021KM.A2026342.0215.061.hdf"], "sin temporales sueltos"
    assert sum("plazo total vencido" in d for d in diags) == 1
    assert not fetch._DOWN_DOWNLOAD_HOSTS


def test_servidor_callado_corta_por_plazo_total_antes_que_el_de_lectura(servidor, descarga_local, monkeypatch,
                                                                       tmp_path):
    """Con el plazo de lectura de producción (60 s) y el servidor callado tras las cabeceras, el plazo total acota
    también la espera de cada lectura: el intento corta en el plazo total, no a los 60 s."""
    llamadas, diags = descarga_local
    monkeypatch.setattr(fetch, "_MIN_TIMEOUT", 60.0)
    t0 = time.time()
    with pytest.raises(Exception):
        fetch.download_granules([_Granulo(f"http://{servidor}/callado/x.nc")], tmp_path)
    assert time.time() - t0 < 40, "cada intento debía cortar a ~1,5 s, no esperar al plazo de lectura"
    assert llamadas["n"] == 4
    assert sum("plazo total vencido" in d for d in diags) == 4, diags


def test_goteo_que_se_calla_corta_en_el_plazo_y_no_despues(servidor, descarga_local, monkeypatch, tmp_path):
    """El plazo de socket se acota en cada lectura a lo que queda: un servidor que gotea 2,5 s y se calla corta a los
    3 s del plazo total, no a los 2,5 + 3 s que daría el plazo de socket fijado al hacer la petición."""
    llamadas, diags = descarga_local
    monkeypatch.setattr(fetch, "_MIN_TIMEOUT", 60.0)
    monkeypatch.setattr(fetch, "PLAZO_TOTAL_DESCARGA_S", 3.0)
    with pytest.raises(Exception):
        fetch.download_granules([_Granulo(f"http://{servidor}/goteo-y-calla/x.nc")], tmp_path)
    import re
    tiempos = [float(re.search(r"elapsed=([\d.]+)s", d).group(1)) for d in diags if "plazo total vencido" in d]
    assert len(tiempos) == 4, diags
    assert max(tiempos) < 4.5, f"cada intento debía cortar cerca de los 3 s: {tiempos}"


# ── cada capa del plazo por separado (en el camino real se cubren entre sí) ────────────────────────────────────────

class _Sock:
    def __init__(self):
        self.t = 60.0

    def gettimeout(self):
        return self.t

    def settimeout(self, t):
        self.t = t


def _respuesta_falsa(leer):
    from types import SimpleNamespace
    io_crudo = SimpleNamespace(_sock=_Sock(), readinto=leer)
    return SimpleNamespace(raw=SimpleNamespace(_fp=SimpleNamespace(fp=SimpleNamespace(raw=io_crudo)))), io_crudo


def test_capa_lectura_revisa_el_reloj_antes_de_leer():
    """Con el plazo vencido, la lectura corta sin tocar el socket (no depende de que el socket expire)."""
    leidas = []
    resp, io_crudo = _respuesta_falsa(lambda b: leidas.append(1) or 1)
    p = fetch._PlazoTotal(10.0)
    assert p.vigilar(resp) is True
    assert io_crudo.readinto(bytearray(4)) == 1
    assert 0 < io_crudo._sock.t <= 10.0, "el plazo de socket se acota a lo que queda"
    p.hasta = time.monotonic() - 1
    with pytest.raises(fetch.PlazoTotalVencido):
        io_crudo.readinto(bytearray(4))
    assert leidas == [1] and p.disparado


def test_capa_lectura_anota_el_vencimiento_si_el_socket_expira():
    """Si el socket expira con el plazo ya pasado (el último reintento de tenacity), queda anotado como plazo total."""
    p = fetch._PlazoTotal(10.0)

    def expira(b):
        p.hasta = time.monotonic() - 0.001
        raise TimeoutError("timed out")

    resp, io_crudo = _respuesta_falsa(expira)
    p.vigilar(resp)
    with pytest.raises(TimeoutError):
        io_crudo.readinto(bytearray(4))
    assert p.disparado


def test_capa_peticion_corta_con_el_plazo_vencido_y_anota_su_falla(monkeypatch):
    """La petición nueva con el plazo vencido no sale; una que falla con el plazo pasado queda anotada."""
    p = fetch._PlazoTotal(10.0)
    assert fetch._PlazoTotal(10.0).acotar_timeout(60.0) <= 10.0
    llamadas = []

    def falla(self, method, url, **kw):
        llamadas.append(kw.get("timeout"))
        p.hasta = time.monotonic() - 0.001
        raise requests.ConnectTimeout("connect timed out")

    monkeypatch.setattr(fetch, "_orig_session_request", falla)
    monkeypatch.setattr(fetch, "_PLAZO_ACTIVO", p)
    with pytest.raises(requests.ConnectTimeout):
        requests.Session().get("https://data.laadsdaac.earthdatacloud.nasa.gov/x.nc", stream=True)
    assert p.disparado and llamadas and llamadas[0] <= 10.0
    with pytest.raises(fetch.PlazoTotalVencido):
        requests.Session().get("https://data.laadsdaac.earthdatacloud.nasa.gov/x.nc", stream=True)
    assert len(llamadas) == 1, "con el plazo vencido la petición no debía salir"


def test_control_descarga_normal_no_cambia(servidor, descarga_local, tmp_path):
    """Control: una descarga normal de dos archivos termina al primer intento, completa y sin avisos de plazo."""
    llamadas, diags = descarga_local
    gs = [_Granulo(f"http://{servidor}/normal/MYD021KM.hdf"), _Granulo(f"http://{servidor}/normal/MYD03.hdf")]
    paths = fetch.download_granules(gs, tmp_path)
    assert llamadas["n"] == 1
    assert sorted(p.name for p in paths) == ["MYD021KM.hdf", "MYD03.hdf"]
    assert all(p.stat().st_size == TAM for p in paths)
    assert not any("plazo total" in d for d in diags)
    assert not fetch._DOWN_DOWNLOAD_HOSTS
    assert getattr(fetch, "_PLAZO_ACTIVO", None) is None


def test_corte_entregado_como_connection_error_igual_es_plazo_total(monkeypatch, tmp_path):
    """Si el plazo cortó pero earthaccess entrega la falla con otra forma (aquí el `ConnectionError` que arma requests
    cuando la lectura cortada fue el último reintento de tenacity), se trata como plazo total: se reintenta y no
    marca el host al primer intento (A64), aunque el sondeo TCP falle."""
    from urllib3.exceptions import ReadTimeoutError
    monkeypatch.setattr("time.sleep", lambda *a, **k: None)
    monkeypatch.setattr(fetch, "_probe_download_host", lambda *a, **k: False)
    diags = []
    monkeypatch.setattr(fetch, "_diag", lambda m: diags.append(m))
    fetch._DOWN_DOWNLOAD_HOSTS.clear()
    llamadas = {"n": 0}

    def corta(*a, **k):
        llamadas["n"] += 1
        fetch._PLAZO_ACTIVO.disparado = True
        raise requests.ConnectionError(ReadTimeoutError(None, "/x", "corte"))

    monkeypatch.setattr(fetch.earthaccess, "download", corta)
    host = "data.laadsdaac.earthdatacloud.nasa.gov"
    try:
        with pytest.raises(fetch.PlazoTotalVencido):
            fetch.download_granules([_Granulo(f"https://{host}/x.nc")], tmp_path)
        assert llamadas["n"] == 4
        assert sum("plazo total vencido" in d and "reintentable, A64" in d for d in diags) == 3, diags
        assert host in fetch._DOWN_DOWNLOAD_HOSTS
    finally:
        fetch._DOWN_DOWNLOAD_HOSTS.clear()


def test_fuera_de_una_descarga_no_hay_plazo_total(monkeypatch):
    """Control: una llamada de red fuera de `download_granules` (CMR, login) no recibe el plazo total."""
    vistos = {}

    def registrar(self, method, url, **kwargs):
        vistos[url] = kwargs.get("timeout")
        return None

    monkeypatch.setattr(fetch, "_orig_session_request", registrar)
    url = "https://cmr.earthdata.nasa.gov/search/granules.json"
    requests.Session().get(url)
    assert vistos[url] == 60.0


@pytest.mark.parametrize("valor,esperado", [(None, 240.0), ("0", 0.0), ("90", 90.0), ("nada", 240.0), ("-5", 240.0)])
def test_lectura_del_plazo_desde_el_entorno(valor, esperado):
    """240 s por omisión; `VRP_PLAZO_TOTAL_DESCARGA_S=0` lo apaga; un valor inválido vuelve al de omisión."""
    assert fetch._leer_plazo_total_s(valor) == esperado
