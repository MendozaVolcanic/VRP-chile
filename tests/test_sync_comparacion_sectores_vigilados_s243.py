# -*- coding: utf-8 -*-
"""S243: si la copia de la tabla de MIROVA, la comparación diaria o la serie por sector dejan de actualizarse, alguien
se entera; y un error pasajero al bajar un CSV no bota la corrida.

EL FENÓMENO. El geólogo compara cada pasada nuestra con lo que publicó MIROVA. Si `sync-mirova-csv.yml` se detiene, el
tablero dice «sin publicación de MIROVA» donde sí la hubo, y nada avisaba. `comparacion-via-k.yml` y
`sectores-laboratorio.yml` dejan páginas congeladas del mismo modo. Entre el 2026-12-24 y el 26, cinco corridas de sync
y una de la comparación fallaron por un 503 del servidor al bajar un CSV: `curl` se rendía al primer intento.

DOS PREGUNTAS DEL INSTRUMENTO. (1) Contra la versión anterior estas pruebas caen: los tres no están en la lista y el
primer 503 bota la descarga. (2) Nulo: con los huecos máximos medidos no hay alerta.
La descarga se prueba con el `curl` REAL contra un servidor local que falla a pedido; un envoltorio sólo cambia la
dirección y acorta la espera entre intentos.
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"
WFS = RAIZ / ".github" / "workflows"
CSV = "timestamp,Fecha_Satelite_UTC,Volcan\n" + "".join(f"{i},2026-12-01 05:00:00,Lascar\n" for i in range(200))
VIEJO = "timestamp,Fecha_Satelite_UTC,Volcan\n0,2026-11-30 05:00:00,Lascar\n"
OCR_REL = "data/mirova_reference/mirova_v1_snapshot/registro_vrp_ocr.csv"

# tope (h) y mayor hueco entre corridas verdes (h), medido con `gh run list` el 2026-12-27.
TOPES = {"sync-mirova-csv.yml": (6, 3.5), "comparacion-via-k.yml": (36, 30.4), "sectores-laboratorio.yml": (36, 23.5)}

con_node = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")
con_curl = pytest.mark.skipif(shutil.which("bash") is None or shutil.which("curl") is None, reason="sin bash o curl")


# ── (1) cadencia ────────────────────────────────────────────────────────────────────────────

def _js(expr):
    codigo = "const M = require(%s); console.log(JSON.stringify(%s));" % (json.dumps(str(JS)), expr)
    return json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout)


def _decidir(wf, horas, conclusion="success", evento="workflow_run"):
    """Decisión con una sola corrida, creada hace `horas`."""
    return _js("(() => { const v = M.VIGILADOS_CADENCIA.find((x) => x.wf === %s); const t = Date.parse("
               "'2026-12-27T00:00:00Z'); return M.decidirCadencia([{created_at: new Date(t - %s * 3.6e6).toISOString(), "
               "event: %s, head_branch: 'main', status: 'completed', conclusion: %s}], t, v.maxHoras, v.eventos, "
               "undefined, v.conclusiones).accion; })()" % (json.dumps(wf), horas, json.dumps(evento), json.dumps(conclusion)))


@con_node
@pytest.mark.parametrize("wf", sorted(TOPES))
def test_vigilado_con_su_tope_y_sus_disparos(wf):
    tope, hueco = TOPES[wf]
    vs = [v for v in _js("M.VIGILADOS_CADENCIA") if v["wf"] == wf]
    assert len(vs) == 1, f"{wf} no está vigilado"
    assert vs[0]["maxHoras"] == tope
    assert set(vs[0]["eventos"]) == set(yaml.safe_load((WFS / wf).read_text(encoding="utf-8"))["on"])
    for evento in vs[0]["eventos"]:
        assert _decidir(wf, hueco, evento=evento) == "ok", "el mayor hueco real no es una falla"
    assert _decidir(wf, tope + 0.2) == "alerta"
    # Ninguno abre un issue propio al fallar: una roja no puede contar como «corrió bien».
    assert _decidir(wf, 0.5, conclusion="failure") == "alerta"


# ── (2) descargas ───────────────────────────────────────────────────────────────────────────

class _Servidor(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        nombre = self.path.rsplit("/", 1)[1]
        n = self.server.pedidos[nombre] = self.server.pedidos.get(nombre, 0) + 1
        modos = self.server.modos.get(nombre, ["ok"])
        modo = modos[min(n, len(modos)) - 1]
        cuerpo = (b"<html>Service Unavailable</html>\n" * 300 if modo in ("503", "html") else CSV.encode())
        self.send_response(503 if modo == "503" else 200)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo[:len(cuerpo) // 2] if modo == "cortado" else cuerpo)
        self.close_connection = True

    def log_message(self, *a):
        pass


@pytest.fixture
def servidor():
    s = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Servidor)
    s.pedidos, s.modos = {}, {}
    threading.Thread(target=s.serve_forever, daemon=True).start()
    yield s
    s.shutdown()
    s.server_close()


def _escribir(p, texto):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(texto.encode("utf-8"))


def _bash(tmp_path, servidor, guion, env):
    bin_ = tmp_path / "bin"
    _escribir(bin_ / "curl", '#!/usr/bin/env bash\na=()\nfor x in "$@"; do case "$x" in https://*) '
              f'a+=("http://127.0.0.1:{servidor.server_port}/${{x##*/}}");; *) a+=("$x");; esac; done\n'
              'espera=(); case " $* " in *" --retry-delay "*) espera=(--retry-delay 1);; esac\n'
              'exec "$CURL_REAL" --noproxy "*" "${a[@]}" "${espera[@]}"\n')
    _escribir(bin_ / "python", f'#!/usr/bin/env bash\nexec "{Path(sys.executable).as_posix()}" "$@"\n')
    for f in bin_.iterdir():
        os.chmod(f, 0o755)
    ruta = bin_.as_posix()
    if ruta[1:2] == ":":
        ruta = "/" + ruta[0].lower() + ruta[2:]
    _escribir(tmp_path / "guion.sh", guion.replace("\r\n", "\n"))
    return subprocess.run(
        ["bash", "-c", f'export CURL_REAL="$(command -v curl)" PATH="{ruta}:$PATH"; bash -e ../guion.sh'],
        cwd=tmp_path / "arbol", env=dict(os.environ, **env), capture_output=True, text=True, encoding="utf-8", timeout=120)


def _sync(tmp_path, servidor):
    arbol = tmp_path / "arbol"
    _escribir(arbol / "scripts" / "rebuild_mirova_from_consolidado.py", "")
    _escribir(arbol / "scripts" / "avisar_llaves_perdidas_consolidado.py", "")
    _escribir(arbol / "latest_consolidado.csv", VIEJO)
    _escribir(arbol / OCR_REL, VIEJO)
    out = tmp_path / "salida"
    _escribir(out, "")
    r = _bash(tmp_path, servidor, (RAIZ / "scripts" / "sync_mirova_csv.sh").read_text(encoding="utf-8"),
              {"GITHUB_OUTPUT": out.as_posix()})
    return (r, (arbol / "latest_consolidado.csv").read_text(encoding="utf-8"),
            (arbol / OCR_REL).read_text(encoding="utf-8"), out.read_text(encoding="utf-8"))


def _comparacion(tmp_path, servidor):
    (tmp_path / "arbol").mkdir()
    pasos = yaml.safe_load((WFS / "comparacion-via-k.yml").read_text(encoding="utf-8"))["jobs"]["comparar"]["steps"]
    # S246: la descarga del flujo vive en scripts/bajar_tabla_mirova.sh (la usa también el aviso diario).
    paso = [p["run"] for p in pasos if "bajar_tabla_mirova.sh" in p.get("run", "")]
    assert paso == ['bash scripts/bajar_tabla_mirova.sh "$RUNNER_TEMP/ref"']
    guion = (RAIZ / "scripts" / "bajar_tabla_mirova.sh").read_text(encoding="utf-8")
    return _bash(tmp_path, servidor, f'set -- "{(tmp_path / "ref").as_posix()}"\n' + guion, {"GH_TOKEN": ""})


CONS, OCR = "registro_vrp_consolidado.csv", "registro_vrp_ocr.csv"


@con_curl
@pytest.mark.parametrize("falla", ["503", "cortado"])
def test_sync_se_repone_de_una_falla_pasajera(tmp_path, servidor, falla):
    servidor.modos = {CONS: [falla, "ok"], OCR: [falla, "ok"]}
    r, cons, ocr, out = _sync(tmp_path, servidor)
    assert r.returncode == 0, r.stdout + r.stderr
    assert (cons, ocr) == (CSV, CSV) and "ocr_bad=false" in out, out
    assert servidor.pedidos == {CONS: 2, OCR: 2}


@con_curl
@pytest.mark.parametrize("falla", ["503", "cortado", "html"])
def test_sync_no_acepta_un_consolidado_malo(tmp_path, servidor, falla):
    servidor.modos = {CONS: [falla]}
    r, cons, _, _ = _sync(tmp_path, servidor)
    assert r.returncode != 0 and "::error::" in r.stdout, r.stdout + r.stderr
    assert cons == VIEJO, "la copia vigente no se toca"
    assert servidor.pedidos[CONS] == (1 if falla == "html" else 6), "reintento acotado"


@con_curl
@pytest.mark.parametrize("falla", ["503", "cortado"])
def test_comparacion_se_repone_de_una_falla_pasajera(tmp_path, servidor, falla):
    servidor.modos = {CONS: [falla, "ok"], OCR: [falla, "ok"]}
    r = _comparacion(tmp_path, servidor)
    assert r.returncode == 0, r.stdout + r.stderr
    for f in (CONS, OCR):
        assert (tmp_path / "ref" / f).read_text(encoding="utf-8") == CSV
    assert servidor.pedidos == {CONS: 2, OCR: 2}


@con_curl
@pytest.mark.parametrize("cual,falla", [(CONS, "503"), (CONS, "html"), (OCR, "cortado"), (OCR, "html")])
def test_comparacion_no_sigue_con_un_archivo_malo(tmp_path, servidor, cual, falla):
    api = cual + "?ref=main"                     # S246: la segunda vía, la API de GitHub, también mala
    servidor.modos = {cual: [falla], api: [falla]}
    r = _comparacion(tmp_path, servidor)
    assert r.returncode != 0, r.stdout + r.stderr
    assert servidor.pedidos[cual] == servidor.pedidos[api] == (1 if falla == "html" else 6), "reintento acotado"


def test_todo_curl_lleva_tope_por_intento_y_tope_total():
    """Sin tope, un servidor que acepta y no responde cuelga la corrida (y sync retiene el turno de subida del NRT)."""
    # sync baja cada CSV con su curl; la comparación y el aviso, por dos vías en un bucle.
    for ruta, cuantos in ((RAIZ / "scripts" / "sync_mirova_csv.sh", 2), (RAIZ / "scripts" / "bajar_tabla_mirova.sh", 2)):
        lineas = [l for l in ruta.read_text(encoding="utf-8").splitlines()
                  if "curl -" in l and not l.lstrip().startswith("#")]
        assert len(lineas) == cuantos, lineas
        for l in lineas:
            assert "--max-time 90 " in l and "--retry-max-time 60 " in l, l
