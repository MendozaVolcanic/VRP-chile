# -*- coding: utf-8 -*-
"""S255 (hallazgo B-03 de la ronda 20 de Codex): en modo foco la cifra de una pasada de día lleva su marca «☀ de día».

POR QUÉ. De día el satélite recibe también luz del sol reflejada en roca, nieve o nube, así que esos MW pueden no ser sólo calor.
La pantalla de la sala usa el modo foco, que escondía la línea entera del sensor y la hora, y con ella la marca."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

FRONT = Path(__file__).resolve().parents[1] / "frontend"


def _tras_la_linea(diurna):
    """Lo que renderMosaico agrega junto a la cifra, con su código real y un `el` que sólo guarda clase y texto."""
    if not shutil.which("node"):
        pytest.skip("sin node")
    src = (FRONT / "mosaico.html").read_text(encoding="utf-8")
    ini = src.index('if (latestTs) metrics.appendChild(el("div", { className: "mc-actual"')
    js = """const el = (t, a, h = []) => ({clase: a.className || "", texto: (a.textContent || "") + h.map(x => x.texto ?? x).join("")});
const out = [], metrics = {appendChild: x => out.push(x)}, fmtRelativeTime = () => "1 h", nombreSensor = s => s, horaTarjeta = () => "15:42";
const latestTs = "2026-12-03 18:42", latestSensor = "VIIRS_NOAA21", sensorTxt = "VIIRS 375", latestRec = {_diurna: %s};
%s
console.log(JSON.stringify(out));""" % (json.dumps(diurna), src[ini:src.index("lineasDeNoche(titular)", ini)])
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def _display(clase, foco):
    """El último `display` que la hoja le da a esa clase dentro de la tarjeta, en foco o fuera de él."""
    css = re.sub(r"/\*.*?\*/", "", (FRONT / "tarjetas_mosaico.css").read_text(encoding="utf-8"), flags=re.S)
    valor = "visible"
    for selector, cuerpo in re.findall(r"([^{}]+)\{([^{}]*)\}", css):
        en_foco = "body.foco .mini-card" in selector
        if re.search(r"\.%s(?![\w-])" % re.escape(clase), selector) and (foco or not en_foco):
            d = re.search(r"display:\s*([\w-]+)", cuerpo)
            valor = d.group(1) if d else valor
    return valor


def _a_la_vista(diurna, foco):
    return [x["texto"] for x in _tras_la_linea(diurna) if _display(x["clase"], foco) != "none"]


def test_en_foco_solo_la_cifra_de_dia_lleva_la_marca():
    assert _a_la_vista(True, foco=True) == ["☀ de día"]
    assert _a_la_vista(False, foco=True) == []


def test_fuera_de_foco_la_marca_no_se_repite():
    assert _a_la_vista(True, foco=False) == ["VIIRS 375 · 15:42 · ☀ de día"]
    assert _a_la_vista(False, foco=False) == ["VIIRS 375 · 15:42"]
