# -*- coding: utf-8 -*-
"""S241 (A2, aprobado por Nicolás el 2026-12-26): el número de la portada es la mayor detección de la noche.

POR QUÉ. El 2026-12-26 Nevados de Chillán dio 101,8 MW a las 06:06 UTC y 12,2 a las 08:50, y la portada decía sólo 12,2.
Fija: (1) manda la mayor de la noche de la última detección y no la de otra noche; (2) la última va al lado sólo si es
otra; (3) la otra banda VIIRS se nombra si queda en otro nivel y bajo la mitad, con cautela sólo si no vio nada; (4) una
banda que no midió no se nombra; (5) index y mosaico usan el módulo en todas las vistas que muestran ese número.
"""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

F = Path(__file__).resolve().parents[1] / "frontend"
IDX, MOS = ((F / n).read_text(encoding="utf-8") for n in ("index.html", "mosaico.html"))
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="se prueba con node")
CHILLAN = [("2026-12-25 06:24", "VIIRS_NOAA20_750", 300), ("2026-12-26 05:12", "VIIRS_NOAA21_750", 20.5), ("2026-12-26 06:06", "VIIRS_NOAA20", 10.4),
           ("2026-12-26 06:06", "VIIRS_NOAA20_750", 101.8), ("2026-12-26 08:50", "MODIS_AQUA", 12.2)]


def _titular(filas, no_midio=()):
    recs = [{"datetime_utc": t, "sensor": s, "v": v, "mal": s in no_midio} for t, s, v in filas]
    js = "const M=require(" + json.dumps(str(F / "mayor_noche.js")) + "),R=" + json.dumps(recs) + """;
const det=r=>r.v>0?{vrp:r.v,rec:r}:null, parse=t=>Date.parse(t.replace(" ","T")+"Z");
const con=R.map(det).filter(Boolean), u=con.sort((a,b)=>parse(b.rec.datetime_utc)-parse(a.rec.datetime_utc))[0]||null;
const t=M.titular(u,R,det,{parse,vrp:d=>d.vrp,nivel:x=>x<=0?"nd":x<1?"vlow":x<10?"low":x<100?"mod":"high",noMidio:r=>r.mal});
console.log(JSON.stringify(t&&{vrp:t.vrp,ultima:t.ultima&&t.ultima.vrp,banda:t.otraBanda,txt:t.otraBanda&&M.textoOtraBanda(t.otraBanda,x=>x+" MW")}));"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def test_manda_la_mayor_de_esa_noche_y_no_la_de_otra():
    t = _titular(CHILLAN)
    assert t["vrp"] == 101.8 and t["ultima"] == 12.2
    assert t["banda"] == {"nombre": "VIIRS 375 m", "vrp": 10.4} and t["txt"]["cautela"] is False and "10.4 MW" in t["txt"]["texto"]


def test_si_la_ultima_es_la_mayor_no_se_repite():
    t = _titular([("2026-12-26 05:12", "VIIRS_NOAA21", 2), ("2026-12-26 08:50", "MODIS_AQUA", 3)])
    assert (t["vrp"], t["ultima"], t["banda"]) == (3, None, None)
    assert _titular([("2026-12-26 05:12", "VIIRS_NOAA21", 0)]) is None


def test_en_la_manana_cuenta_la_tarde_de_ayer_y_no_la_anteanoche():
    assert _titular([("2026-06-25 19:00", "VIIRS_SNPP", 9), ("2026-06-26 06:00", "MODIS_AQUA", 1)])["vrp"] == 9
    assert _titular([("2026-06-25 06:00", "VIIRS_SNPP", 9), ("2026-06-26 06:00", "MODIS_AQUA", 1)])["vrp"] == 1
    assert _titular([("2026-06-25 06:00", "VIIRS_SNPP", 9), ("2026-06-25 19:00", "VIIRS_SNPP", 2), ("2026-06-26 06:00", "MODIS_AQUA", 1)])["vrp"] == 2


def test_en_la_tarde_cuenta_la_noche_y_el_dia_y_no_la_tarde_de_ayer():
    assert _titular([("2026-06-26 06:00", "MODIS_AQUA", 9), ("2026-06-26 19:00", "VIIRS_SNPP", 1)])["vrp"] == 9
    assert _titular([("2026-06-25 19:00", "VIIRS_SNPP", 9), ("2026-06-26 19:00", "MODIS_AQUA", 1)])["vrp"] == 1


def test_una_tarde_no_se_parte_en_dos():
    """S255 (Codex ronda 20, V20-B-701). Con el corte a las 18 UTC las pasadas de día quedaban repartidas y la tarjeta
    callaba la mayor: Nevados de Chillán, 2026-12-02, mostraba 3,5 MW y había habido 14,4 unos 50 minutos antes."""
    t = _titular([("2026-12-02 05:42", "VIIRS_NOAA20", 2.0), ("2026-12-02 17:36", "VIIRS_NOAA21_750", 14.4),
                  ("2026-12-02 18:24", "VIIRS_NOAA20_750", 3.5)])
    assert t["vrp"] == 14.4 and t["ultima"] == 3.5


@pytest.mark.parametrize("mayor,otra,no_midio,espera", [
    (22.7, 0, (), "cautela"), (22.7, 0, ("VIIRS_NOAA21",), None), (0.6, 0, (), None), (12, 7, (), None), (40, 11, (), None), (12, 5, (), "nombra")])
def test_cuando_se_nombra_la_otra_banda(mayor, otra, no_midio, espera):
    t = _titular([("2026-12-26 05:12", "VIIRS_NOAA21_750", mayor), ("2026-12-26 05:12", "VIIRS_NOAA21", otra)], no_midio)
    assert (None if t["banda"] is None else "cautela" if t["txt"]["cautela"] else "nombra") == espera


# Codex ronda 19 (V19-B1-701): Láscar, 2025-12-22 05:24. La otra banda vio píxeles calientes junto al cráter, pero su foco
# mayor quedó a más de 20 km: no publica en la cumbre y la tarjeta decía «no vio calor en el cráter», que era falso.
OTRA_CON_CUMBRE = {"datetime_utc": "2026-12-26 05:12", "sensor": "VIIRS_NOAA21", "v": 0, "via_codigo_mirova": True, "distance_class": "far",
                   "anomaly_pixels": [{"dist_km": 21.0}, {"dist_km": 0.56}]}


@pytest.mark.parametrize("pagina", ["index", "mosaico"])
@pytest.mark.parametrize("cerca,cautela", [(0.56, False), (9.0, True)])
def test_si_la_otra_banda_vio_calor_en_la_cumbre_no_se_dice_que_no(pagina, cerca, cautela):
    otra = dict(OTRA_CON_CUMBRE, anomaly_pixels=[{"dist_km": 21.0}, {"dist_km": cerca}])
    recs = [{"datetime_utc": "2026-12-26 05:12", "sensor": "VIIRS_NOAA21_750", "v": 22.7, "distance_class": "summit"}, otra]
    src, fs = (IDX, ("latestDetection", "deteccionTitular")) if pagina == "index" else (MOS, ("latestVRP", "titularVRP"))
    js = "globalThis.MayorNoche=require(" + json.dumps(str(F / "mayor_noche.js")) + ");globalThis.CumbreTablero=require(" + json.dumps(str(F / "cumbre.js")) + "); const R=" + json.dumps(recs) + """;
Date.now=()=>Date.UTC(2026,11,26,12);
const parseUtcMs=t=>Date.parse(t.replace(' ','T')+'Z'),isSummitDetection=r=>r.distance_class==='summit',isValidDetection=()=>true,isThermalArtifact=()=>false,esAnclaHonesta=()=>false;
const isSensorVisible=()=>true,mirovaEqVrpDisplay=r=>r.v,eqVrpDisplay=r=>r.v,getLevel=x=>({key:x<=0?'nd':x<1?'vlow':x<10?'low':x<100?'mod':'high'});
""" + "".join(_funcion(src, f) for f in fs) + ("const a=deteccionTitular(R,false,5);" if pagina == "index" else "const a=titularVRP(R,5);") + """
console.log(JSON.stringify(MayorNoche.textoOtraBanda(a.otraBanda,x=>x+' MW')));"""
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    t = json.loads(r.stdout)
    assert t["cautela"] is cautela and ("no vio calor" in t["texto"]) is cautela, t
    if not cautela:
        assert t["texto"] == "VIIRS 375 m también vio calor en la cumbre; su foco mayor está lejos" and "no dice cuánto" in t["titulo"]


def test_las_vistas_usan_el_modulo():
    for txt in (IDX, MOS):
        assert '<script src="mayor_noche.js"></script>' in txt
    # lo único que sigue leyendo la última a secas es el propio envoltorio
    assert IDX.count("latestDetection((allData") == 0 and MOS.count("latestVRP((allData") == 0
    assert IDX.count("lineasDeNoche(det, ") == 3 and MOS.count("lineasDeNoche(titular)") == 1
    assert "no la mayor" not in (F / "anoche.js").read_text(encoding="utf-8")


def _funcion(src, nombre):
    i = src.index("function " + nombre + "(")
    return src[i:src.index("\n}\n", i) + 3]


@pytest.mark.parametrize("pagina", ["index", "mosaico"])
def test_la_noche_no_se_parte_a_las_48_h_y_un_sensor_apagado_no_es_sin_calor(pagina):
    """Corre las funciones reales de cada página a las 47 h de la última pasada: la mayor ya cumplió más de 48 h."""
    recs = [{"datetime_utc": t, "sensor": s, "v": v} for t, s, v in CHILLAN]
    comun = "globalThis.MayorNoche=require(" + json.dumps(str(F / "mayor_noche.js")) + "); const R=" + json.dumps(recs) + """;
Date.now=()=>Date.UTC(2026,11,28,7,50); let apagado='';
const parseUtcMs=t=>Date.parse(t.replace(' ','T')+'Z'),isSummitDetection=()=>true,isValidDetection=()=>true,isThermalArtifact=()=>false,esAnclaHonesta=()=>false;
const isSensorVisible=r=>r.sensor!==apagado,mirovaEqVrpDisplay=r=>r.v,eqVrpDisplay=r=>r.v,getLevel=x=>({key:x<=0?'nd':x<1?'vlow':x<10?'low':x<100?'mod':'high'});
"""
    if pagina == "index":
        js = comun + _funcion(IDX, "latestDetection") + _funcion(IDX, "deteccionTitular") + """
const a=deteccionTitular(R,false,5); apagado='VIIRS_NOAA20'; const b=deteccionTitular(R,false,5);
console.log(JSON.stringify([a.vrp,a.ultima&&a.ultima.vrp,a.otraBanda,b.vrp,b.otraBanda]));"""
        espera = [101.8, 12.2, {"nombre": "VIIRS 375 m", "vrp": 10.4}, 101.8, None]
    else:
        js = comun + _funcion(MOS, "latestVRP") + _funcion(MOS, "titularVRP") + "const a=titularVRP(R,5);console.log(JSON.stringify([a.max,a.ultima&&a.ultima.max,a.otraBanda]));"
        espera = [101.8, 12.2, {"nombre": "VIIRS 375 m", "vrp": 10.4}]
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    assert json.loads(r.stdout) == espera
