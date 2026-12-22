# -*- coding: utf-8 -*-
"""S231 (auditoría de Codex, ronda 17, C-06, confirmado por el verificador limpio A3 de la ronda).

EL FENÓMENO. La revisión del sitio (scripts/vigilar_pages_servido.py) pide sólo la cabecera de cada JSON del tablero
y exigía que el largo fuera distinto de 0. Nunca comparaba ese largo con el del artefacto: un JSON cortado a 10 bytes,
una versión vieja de otro tamaño o una página HTML de error servida con 200 pasaban como buenos. Si eso le pasara a
`data/mirova_equivalent/<V>_recent.json`, el operador vería detecciones atrasadas o un tablero roto sin aviso.
Además, el HEAD se pide con `Accept-Encoding: gzip` y entonces `Content-Length` es el comprimido (Fui.json: 365 con
gzip, 4255 sin), así que no se puede comparar con el artefacto: hace falta el largo sin comprimir.

EL ARREGLO. Si la respuesta viene comprimida, se pide una segunda cabecera con `Accept-Encoding: identity` y se
compara su `Content-Length` con el largo del archivo en el artefacto; si no viene comprimida, se compara la misma.
La primera cabecera (gzip, lo que ve el navegador) sigue revisando que no llegue vacía. No atrapa un contenido
distinto del mismo largo (eso exigiría bajar cientos de JSON de hasta 15 MB por pasada).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra origin/main sin el arreglo, las pruebas de corte, versión de otro tamaño
y página de error dan «ok»: caen. (2) Con el sitio sano (largo igual, servido con y sin gzip) sigue dando «ok».
"""
import gzip
import io
import sys
import tarfile
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ / "scripts"))

import vigilar_pages_servido as V  # noqa: E402

JSON = "data/mirova_equivalent/Lascar_recent.json"
DATOS = b'{"records": [' + b'{"vrp_mw": 1.25, "fecha": "2026-12-21T03:00:00Z"}, ' * 40 + b'{}]}'
ESPERADO = {"bytes": len(DATOS), "sha256": None, "tipo": "no_vacio"}


# ── revisar: la regla ─────────────────────────────────────────────────────────────────────────────────────────

def test_control_largo_igual_es_bueno():
    assert V.revisar(ESPERADO, {"status": 200, "largo": 300, "largo_real": len(DATOS), "error": None}) is None


def test_json_cortado_es_problema():
    p = V.revisar(ESPERADO, {"status": 200, "largo": 10, "largo_real": 10, "error": None})
    assert p and "largo" in p and str(len(DATOS)) in p


def test_version_de_otro_tamano_es_problema():
    assert V.revisar(ESPERADO, {"status": 200, "largo": 200, "largo_real": len(DATOS) - 48, "error": None})


def test_cuerpo_bajado_entero_tambien_compara_largo():
    """Sin Content-Length el script baja el cuerpo (GET): el largo descomprimido también se compara."""
    assert V.revisar(ESPERADO, {"status": 200, "cuerpo": DATOS, "error": None}) is None
    assert V.revisar(ESPERADO, {"status": 200, "cuerpo": DATOS[:10], "error": None})


def test_vacio_sigue_siendo_problema_aunque_el_largo_real_coincida():
    """El navegador recibe la variante gzip: si esa llega vacía, falla aunque la sin comprimir esté bien."""
    p = V.revisar(ESPERADO, {"status": 200, "largo": 0, "largo_real": len(DATOS), "error": None})
    assert p and "0 bytes" in p


# ── bajar_de_la_red contra un servidor local que imita a Pages (Vary: Accept-Encoding) ───────────────────────────

class _Pages(BaseHTTPRequestHandler):
    cuerpo = DATOS

    def _responder(self, con_cuerpo):
        datos = type(self).cuerpo
        gz = "gzip" in (self.headers.get("Accept-Encoding") or "")
        envio = gzip.compress(datos) if gz else datos
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        if gz:
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(envio)))
        self.end_headers()
        if con_cuerpo:
            self.wfile.write(envio)

    def do_HEAD(self):  # noqa: N802
        self._responder(False)

    def do_GET(self):  # noqa: N802
        self._responder(True)

    def log_message(self, *a):
        pass


@pytest.fixture()
def sitio():
    srv = HTTPServer(("127.0.0.1", 0), _Pages)
    hilo = threading.Thread(target=srv.serve_forever, daemon=True)
    hilo.start()
    yield "http://127.0.0.1:%d/" % srv.server_address[1]
    srv.shutdown()
    _Pages.cuerpo = DATOS


def _revisar_red(base):
    r = V.bajar_de_la_red(base, timeout_s=10)(JSON, "no_vacio", 0)
    return V.revisar(ESPERADO, r), r


def test_red_control_sitio_sano_con_gzip_es_bueno(sitio):
    problema, r = _revisar_red(sitio)
    assert problema is None, r
    assert r["largo_real"] == len(DATOS) and r["largo"] != len(DATOS), "el HEAD gzip trae el largo comprimido"


@pytest.mark.parametrize("servido", [DATOS[:10], DATOS[:-48],
                                     b"<html><body>Error 500: Pages no pudo servir el archivo</body></html>"],
                         ids=["cortado", "version_mas_corta", "pagina_de_error"])
def test_red_json_distinto_no_vacio_es_problema(sitio, servido):
    _Pages.cuerpo = servido
    problema, r = _revisar_red(sitio)
    assert problema and "largo" in problema, r


def test_vigilar_completo_con_json_cortado_alerta(sitio, tmp_path):
    """El recorrido entero (manifiesto desde el tar, pasadas, veredicto) con un JSON cortado en el sitio."""
    ruta = tmp_path / "artifact.tar"
    with tarfile.open(ruta, "w") as t:
        for nombre, datos in {"./index.html": b"<html></html>", "./periodo.js": b"var a;", "./" + JSON: DATOS}.items():
            info = tarfile.TarInfo(nombre)
            info.size = len(datos)
            t.addfile(info, io.BytesIO(datos))
    man = V.manifiesto_desde_tar(str(ruta))
    _Pages.cuerpo = DATOS[:10]
    red = V.bajar_de_la_red(sitio, timeout_s=10)

    def bajar(nombre, tipo, intento):
        if nombre == JSON:
            return red(nombre, tipo, intento)
        return {"status": 200, "cuerpo": {"index.html": b"<html></html>", "periodo.js": b"var a;"}[nombre],
                "error": None}

    r = V.vigilar(man, bajar, intentos=3, espera_s=0, dormir=lambda s: None, log=lambda *_: None)
    assert r["estado"] == "mal" and [p["archivo"] for p in r["problemas"]] == [JSON], r


# ── despliegue posterior durante la revisión (verificador de #1406, H1) ────────────────────────────────────────────
# Los JSON cambian con cada commit del NRT y hay despliegues cada pocos minutos: en 21 de 62 revisiones verdes llegó
# otro mientras corrían. Un JSON servido con Last-Modified posterior al fin del job deploy revisado es de ese
# despliegue nuevo: su largo distinto es legítimo y no puede volver «mal» la revisión. Uno modificado antes o igual,
# sí se compara.
FIN_DEPLOY = 1797934809.0   # 2026-12-22T10:20:09Z, job deploy de la corrida 51031891801


def test_json_de_un_despliegue_posterior_no_es_problema():
    r = {"status": 200, "largo": 300, "largo_real": len(DATOS) + 500, "modificado": FIN_DEPLOY + 180, "error": None}
    assert V.revisar(ESPERADO, r, FIN_DEPLOY) is None


def test_json_del_despliegue_revisado_con_otro_largo_es_problema():
    r = {"status": 200, "largo": 300, "largo_real": 10, "modificado": FIN_DEPLOY - 9, "error": None}
    assert V.revisar(ESPERADO, r, FIN_DEPLOY)


def test_json_viejo_de_otro_largo_es_problema():
    r = {"status": 200, "largo": 300, "largo_real": len(DATOS) - 48, "modificado": FIN_DEPLOY - 3600, "error": None}
    assert V.revisar(ESPERADO, r, FIN_DEPLOY)


def test_json_posterior_vacio_sigue_siendo_problema():
    r = {"status": 200, "largo": 0, "largo_real": 0, "modificado": FIN_DEPLOY + 180, "error": None}
    assert "0 bytes" in V.revisar(ESPERADO, r, FIN_DEPLOY)


def test_sin_fin_de_despliegue_se_compara_todo():
    r = {"status": 200, "largo": 300, "largo_real": 10, "modificado": FIN_DEPLOY + 180, "error": None}
    assert V.revisar(ESPERADO, r, None)


def test_epoch_lee_last_modified_y_iso():
    assert V._epoch("Tue, 22 Dec 2026 10:20:09 GMT") == FIN_DEPLOY
    assert V._epoch("2026-12-22T10:20:09Z") == FIN_DEPLOY
    assert V._epoch("") is None and V._epoch("basura") is None


def test_vigilar_pasa_el_fin_del_despliegue_a_revisar():
    man = {"index.html": V.huella(b"<html></html>"), "periodo.js": V.huella(b"var a;"), JSON: ESPERADO}
    resp = {"index.html": {"status": 200, "cuerpo": b"<html></html>", "error": None},
            "periodo.js": {"status": 200, "cuerpo": b"var a;", "error": None},
            JSON: {"status": 200, "largo": 300, "largo_real": 99, "modificado": FIN_DEPLOY + 180, "error": None}}
    bajar = lambda n, t, i: resp[n]  # noqa: E731
    kw = dict(intentos=3, espera_s=0, dormir=lambda s: None, log=lambda *_: None)
    assert V.vigilar(man, bajar, desplegado_hasta=FIN_DEPLOY, **kw)["estado"] == "ok"
    assert V.vigilar(man, bajar, **kw)["estado"] == "mal"


def test_workflow_pasa_el_fin_del_job_deploy():
    import yaml
    wf = (RAIZ / ".github" / "workflows" / "vigilancia-pages.yml").read_text(encoding="utf-8")
    pasos = yaml.safe_load(wf)["jobs"]["revisar"]["steps"]
    art = next(p for p in pasos if p.get("id") == "art")["run"]
    cmp_ = next(p for p in pasos if p.get("id") == "cmp")
    assert 'select(.name == "deploy")' in art and "completed_at" in art and "desplegado_hasta=" in art
    assert "--desplegado-hasta" in cmp_["run"] and "desplegado_hasta" in cmp_["env"]["DESPLEGADO_HASTA"]


# ── segunda verificación de #1406: holgura, registro del salto y saneo del fin del despliegue ─────────────────────

def test_dentro_de_la_holgura_se_compara():
    """Una réplica que sincroniza unos segundos después del fin del job deploy sigue siendo del despliegue revisado."""
    r = {"status": 200, "largo": 300, "largo_real": 10, "modificado": FIN_DEPLOY + V.HOLGURA_POSTERIOR_S, "error": None}
    assert V.revisar(ESPERADO, r, FIN_DEPLOY)


def test_el_resultado_cuenta_los_json_saltados():
    man = {"index.html": V.huella(b"<html></html>"), "periodo.js": V.huella(b"var a;"), JSON: ESPERADO}
    resp = {"index.html": {"status": 200, "cuerpo": b"<html></html>", "error": None},
            "periodo.js": {"status": 200, "cuerpo": b"var a;", "error": None},
            JSON: {"status": 200, "largo": 300, "largo_real": 99, "modificado": FIN_DEPLOY + 180, "error": None}}
    r = V.vigilar(man, lambda n, t, i: resp[n], intentos=3, espera_s=0, dormir=lambda s: None, log=lambda *_: None,
                  desplegado_hasta=FIN_DEPLOY)
    assert r["estado"] == "ok" and r["json_posteriores"] == 1


def test_workflow_sanea_el_fin_del_despliegue():
    wf = (RAIZ / ".github" / "workflows" / "vigilancia-pages.yml").read_text(encoding="utf-8")
    assert '|| HASTA=""' in wf and 'case "$HASTA" in *[!0-9TZ:-]*) HASTA="";; esac' in wf
