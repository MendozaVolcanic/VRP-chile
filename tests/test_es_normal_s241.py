# -*- coding: utf-8 -*-
"""S241 (A3, aprobado por Nicolás el 2026-12-26): «¿es normal para este volcán?» va al comienzo de su página.

POR QUÉ. El nivel de MIROVA mide a todos los volcanes con la misma vara. Para el turno importa si un volcán se sale de su
propia costumbre, y esa frase estaba plegada al final. Fija: (1) se compara la mayor de cada noche con la mayor de esta, no
con todas las pasadas; (2) la noche en curso, el día y lo anterior a 90 días no entran; (3) con menos de 10 noches no se
afirma nada; (4) la frase va antes de las pestañas y la energía emitida baja al plegado.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

IDX = (Path(__file__).resolve().parents[1] / "frontend" / "index.html").read_text(encoding="utf-8")
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")


def _frase(base, vrp, extra=()):
    """base: MW de cada noche anterior. extra: (días antes, hora UTC, MW, de día)."""
    i = IDX.index("function anomaliaRelativa(")
    codigo = re.search(r"function mwEvol[^\n]*\n", IDX).group(0) + IDX[i:IDX.index("\n}\n", IDX.index("function fraseNormal("))] + "\n}\n"
    js = """const includeFarDistance=false,isValidDetection=()=>true,isSensorVisible=()=>true,isThermalArtifact=()=>false,mirovaEqVrpDisplay=r=>r.v,parseUtcMs=s=>s;
""" + codigo + """
const D=864e5,T=Date.UTC(2026,11,26,6),B=%s,X=%s,R=[];
B.forEach((v,i)=>{R.push({datetime_utc:T-(i+1)*D,v});R.push({datetime_utc:T-(i+1)*D+36e5,v:v/100})});
X.forEach(([d,h,v,dia])=>R.push({datetime_utc:T-d*D+h*36e5,v,_diurna:dia}));
const det={vrp:%s,ts:T},ar=anomaliaRelativa(R,det,5);console.log(JSON.stringify({ar,t:fraseNormal(det,ar)}));""" % (json.dumps(base), json.dumps(extra), vrp)
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_compara_noche_con_noche():
    o = _frase([10, 12, 14] * 5, 101.8)
    assert o["ar"]["n"] == 15 and o["ar"]["mediana"] == 12 and o["ar"]["esLaMayor"]
    assert "102 MW" in o["t"] and "la más alta de los últimos 15 días" in o["t"] and "12 MW (15 noches con calor)" in o["t"]
    assert "dentro de lo habitual" in _frase([10, 12, 14] * 5, 12.5)["t"]
    assert "de las más bajas" in _frase([10, 12, 14] * 5, 1)["t"]


def test_no_entran_la_noche_en_curso_ni_el_dia_ni_lo_viejo():
    o = _frase([10] * 12, 20, [[0, -1, 500, False], [5, 9, 500, True], [91, 0, 500, False]])
    assert o["ar"]["n"] == 12 and o["ar"]["esLaMayor"]


def test_pocas_noches_no_afirma_nada():
    t = _frase([10] * 9, 20)["t"]
    assert "muy pocas noches" in t and "lo más común" not in t


def test_lugar_en_la_pagina():
    r = IDX[IDX.index("function renderDetail("):]
    assert 0 < r.index('n.id = "es-normal"') < r.index('el("div", "sensor-tabs")')
    assert 'addStat("Energía emitida' not in IDX and 'el("div", "vc-energia")' in r


def test_los_dias_son_los_que_hay_y_la_mediana_par_promedia():
    o = _frase([10, 20] * 6, 15)
    assert o["ar"]["dias"] == 12 and o["ar"]["mediana"] == 15 and "últimos 12 días" in o["t"]
    assert "dentro de lo habitual" in _frase([10] * 12, 10)["t"], "un empate no es «de las más bajas»"


@pytest.mark.parametrize("p,espera", [({"estado": "nada", "dia": False, "h": 5}, True), ({"estado": "nada", "dia": True, "h": 5}, False),
                                      ({"estado": "nada", "dia": False, "h": 60}, False), ({"estado": "fuera", "dia": False, "h": 5}, False)])
def test_cubierto_solo_para_una_pasada_de_noche_reciente_sin_deteccion(p, espera):
    i = IDX.index("  _pintarNubeUltima = () => {")
    js = ("let _pintarNubeUltima; const caja={},v={name:'X'},d={records:[]},ult={clave:'nd',texto:'U · sin anomalía'},pasadasQueMidieron=x=>x,tituloNube=()=>'';"
          "const NubesTablero={cubiertoEn48:()=>({n:1})},P=" + json.dumps(p) + ",ultima={p:{...P,t:Date.now()-P.h*36e5}};"
          + IDX[i:IDX.index("  _pintarNubeUltima();", i)] + "_pintarNubeUltima();console.log(JSON.stringify(caja.textContent||null));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    assert ("cielo cubierto" in (json.loads(r.stdout) or "")) is espera
