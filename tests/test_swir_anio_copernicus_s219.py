"""El año de la frase de Copernicus sigue a las escenas Sentinel-2 que muestra la capa SWIR.

POR QUÉ: el aviso legal de Copernicus pide «Contains modified Copernicus Sentinel data [Year]», con el año de los datos.
`frontend/swir.html` lo traía fijo en 2026 (#1276); desde enero de 2027 la capa mostraría escenas de 2027 con el año
2026 (seguimiento del bloque S219, §f.e). Ahora `swir.js` calcula el año con las escenas MSI del volcán que se está
viendo y el HTML conserva un año escrito para quien lea la página sin JavaScript.

Línea base roja (S219): sin `aniosCopernicus` en la API ni el `<span id="anio-copernicus">`, las tres pruebas fallan.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
JS = RAIZ / "frontend" / "swir.js"
HTML = RAIZ / "frontend" / "swir.html"

NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node no disponible")


def _anios(escenas):
    prog = (f"const S = require({json.dumps(JS.as_posix())});\n"
            f"process.stdout.write(JSON.stringify(S.aniosCopernicus({json.dumps(escenas)})));")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _e(sensor, fecha):
    return {"sensor": sensor, "fecha_utc": fecha}


@NODE
def test_un_anio_dos_anios_y_rango():
    assert _anios([_e("MSI", "2026-11-10T14:00:00Z"), _e("MSI", "2026-12-01T14:00:00Z")]) == "2026"
    assert _anios([_e("MSI", "2026-12-28T14:00:00Z"), _e("MSI", "2027-01-03T14:00:00Z")]) == "2026-2027"
    assert _anios([_e("MSI", "2024-03-01T14:00:00Z"), _e("MSI", "2026-01-03T14:00:00Z")]) == "2024-2026"


@NODE
def test_landsat_no_cuenta_y_sin_msi_no_hay_anio():
    # Landsat no es dato Copernicus: su año no entra a la frase. Sin escenas MSI, null (el HTML deja su año escrito).
    assert _anios([_e("OLI", "2027-01-05T14:00:00Z"), _e("MSI", "2026-12-20T14:00:00Z")]) == "2026"
    assert _anios([_e("OLI", "2027-01-05T14:00:00Z")]) is None
    assert _anios([]) is None
    assert _anios([_e("MSI", None)]) is None


def test_el_html_marca_el_anio_para_que_el_script_lo_reemplace():
    s = HTML.read_text(encoding="utf-8")
    assert re.search(r'Contains modified Copernicus Sentinel data <span id="anio-copernicus">\d{4}</span>', s)
    js = JS.read_text(encoding="utf-8")
    assert re.search(r'\$\("anio-copernicus"\)', js), "pintarDoc debe actualizar el año"


@NODE
def test_sin_msi_vuelve_al_anio_del_html_y_nunca_null():
    # Verificador de #1287: un volcán sin MSI (o con 404, o sin red) dejaba el año del volcán anterior.
    prog = (f"const S = require({json.dumps(JS.as_posix())});\n"
            "process.stdout.write(JSON.stringify([S.textoAnioCopernicus([], '2026'),"
            " S.textoAnioCopernicus([{sensor: 'OLI', fecha_utc: '2027-01-05T14:00:00Z'}], '2026'),"
            " S.textoAnioCopernicus([{sensor: 'MSI', fecha_utc: '2027-01-05T14:00:00Z'}], '2026')]));")
    r = subprocess.run(["node", "-e", prog], capture_output=True, text=True, encoding="utf-8", timeout=120)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == ["2026", "2026", "2027"]


def test_cargar_repone_el_anio_antes_de_leer_el_volcan():
    js = JS.read_text(encoding="utf-8")
    cuerpo = js[js.index("async function cargar(v)"):js.index("async function cargarChillan")]
    assert cuerpo.index('$("anio-copernicus").textContent = ANIO_HTML') < cuerpo.index("await fetch"), \
        "cargar debe reponer el año del HTML antes del fetch (404 y red caída no pasan por pintarDoc)"
    assert re.search(r'ANIO_HTML = \$\("anio-copernicus"\)\.textContent', js), "init debe guardar el año del HTML"
