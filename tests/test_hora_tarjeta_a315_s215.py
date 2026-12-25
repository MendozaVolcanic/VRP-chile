"""A-315 (auditoría S213): la tarjeta de un volcán muestra todas sus horas en hora de Chile.

POR QUÉ. Desde S100 la tarjeta da sus horas visibles en hora de Chile (`fmtLocalCL`, zona America/Santiago, con
«(Chile)») y deja la hora UTC en el texto de ayuda (title). El aviso de S194 «◉ Pasada lejana del ...» se armó con la
hora UTC cruda, así que una misma tarjeta decía «última pasada 06-dic 03:24 (Chile)» y «Pasada lejana del
2026-12-06 05:42 UTC»: el turno tenía que restar 3 h de cabeza para saber si las dos hablaban de la misma noche.
La vista diaria (toda en UTC) y el mosaico («hace N h») tenían su propia convención; desde S217 el mosaico sigue la de
esta tarjeta y la vista diaria ya cumplía (tests/test_tablero_detalles_s217.py).

Se ejecuta en node la función del tablero con un DOM y un módulo de cumbre falsos.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
INDEX = RAIZ / "frontend" / "index.html"

pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="sin node")


def _funcion_js(txt, cabecera):
    """El texto de la función que empieza en `cabecera` hasta su llave de cierre (salta cadenas y comentarios)."""
    i = txt.index(cabecera)
    j = txt.index("{", i)
    prof, k, n = 0, j, len(txt)
    while k < n:
        c = txt[k]
        if c in "\"'`":
            k += 1
            while k < n and txt[k] != c:
                k += 2 if txt[k] == "\\" else 1
        elif txt.startswith("//", k):
            k = txt.index("\n", k)
            continue
        elif c == "{":
            prof += 1
        elif c == "}":
            prof -= 1
            if prof == 0:
                return txt[i:k + 1]
        k += 1
    raise AssertionError("no cierra: " + cabecera)


def _aviso_lejana(dt_utc):
    html = INDEX.read_text(encoding="utf-8")
    js = "\n".join([
        _funcion_js(html, "function fmtLocalCL("), _funcion_js(html, "function horaTarjeta("),
        _funcion_js(html, "function avisoCumbreTarjeta("),
        """
        const el = (tag, clase) => ({ tag, className: clase, textContent: "", title: "" });
        const isValidDetection = () => true, isSensorVisible = () => true, isThermalArtifact = () => false;
        const parseUtcMs = s => Date.parse(String(s).replace(" ", "T") + "Z");
        const DT = JSON.parse(process.argv[1]);
        global.CumbreTablero = {
          ultimaLejanaConCumbre: () => ({ rec: { datetime_utc: DT }, t: parseUtcMs(DT), m: {} }),
          textoCumbre: () => "calor en la cumbre",
          tituloCumbre: () => "detalle de la cumbre",
        };
        const CumbreTablero = global.CumbreTablero;
        const h = avisoCumbreTarjeta("vc-calor-cumbre", { inner_radius_km: 5 }, [], null, 5);
        console.log(JSON.stringify({ texto: h.textContent, ayuda: h.title }));
        """,
    ])
    r = subprocess.run(["node", "-e", js, json.dumps(dt_utc)], capture_output=True, text=True, encoding="utf-8",
                       timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_pasada_lejana_en_hora_de_chile_como_el_resto_de_la_tarjeta():
    out = _aviso_lejana("2026-12-06 05:42")
    # Diciembre: Chile continental en horario de verano, UTC-3 (lo calcula la zona America/Santiago, no un offset fijo).
    assert "UTC" not in out["texto"], out
    assert "02:42" in out["texto"], out   # S239: sin «(Chile)», que se dice una vez en la página
    assert "calor en la cumbre" in out["texto"], out
    # La hora UTC no se pierde: queda en el texto de ayuda, como en las demás líneas de la tarjeta.
    assert "2026-12-06 05:42 UTC" in out["ayuda"] and "detalle de la cumbre" in out["ayuda"], out


def test_invierno_usa_el_otro_desfase():
    # Julio: horario de invierno, UTC-4. Si alguien fija un offset a mano, una de las dos pruebas cae.
    out = _aviso_lejana("2026-07-10 05:42")
    assert "01:42" in out["texto"], out
