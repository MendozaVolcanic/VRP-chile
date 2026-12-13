# -*- coding: utf-8 -*-
"""S221: el paso 2 del reproceso de la cifra con el valor del archivo (experiments/_s220_cifra_archivo/) inserta sólo
diag_codigo_mirova.vrp_mw_valor_archivo y sólo donde corresponde.

POR QUÉ. Los 32 records VIIRS 375 publicados antes de #1315 con muestras I04 al techo no tienen el campo. Un reproceso
con sobrescritura reemplazaría el record entero con el código de hoy y cambiaría campos que rigen sólo hacia adelante;
por eso el paso 1 (medir_valor_archivo.py, en Actions) mide y el paso 2 (aplicar_valor_archivo.py, con
aplicar-reemplazo.yml) inserta el número. Reproceso aprobado por Nicolás el 2026-12-12. Esta prueba fija, sobre un
árbol sintético con el formato de pipeline/store.py (json indent=2):
  1. se inserta sólo la clave nueva, una línea por record, y nada más del archivo cambia;
  2. es idempotente: una segunda pasada no aplica nada y sale 0;
  3. no se aplica si lo recalculado no coincidió, si la medición no trae cifra, si falta la medición o si el record
     publicado cambió desde la medición (incluidos los contadores de saturación);
  4. sale distinto de 0 sólo si un salto pide revisar (sin medición, publicado cambiado); los saltos legítimos (el
     recálculo no coincidió, sin cifra) no ponen rojo un reintento;
  5. records sin muestras al techo no se seleccionan.
"""
from __future__ import annotations

import copy
import json
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "experiments" / "_s220_cifra_archivo" / "aplicar_valor_archivo.py"
sys.path.insert(0, str(SCRIPT.parent))
from seleccion import CLAVE, firma, llave  # noqa: E402


def _rec(hora, n_techo, vrp=1.5, granule=None):
    return {"datetime_utc": f"2026-12-03T{hora}:00Z", "sensor": "VIIRS_NOAA21", "granule": granule or f"G{hora}.nc",
            "vrp_mw": vrp, "n_anomalous_pixels": 3, "distance_class": "summit", "final_hotspot_lat": -36.86,
            "final_hotspot_lon": -71.38,
            "diag_codigo_mirova": {"px_saturados_al_techo": n_techo, "px_saturados_radio_km": 45.0, "roi": "c13"}}


def _arbol(tmp, records, valores):
    d = tmp / "data" / "mirova_equivalent"
    d.mkdir(parents=True)
    p = d / "Volcan.json"
    p.write_text(json.dumps({"volcano": "Volcan", "records": records}, indent=2), encoding="utf-8", newline="\n")
    v = tmp / "valores.json"
    v.write_text(json.dumps({"records": valores}), encoding="utf-8")
    return p, v


def _medicion(r, cifra=43.663, coincide=True, publicado=None):
    return {"llave": llave("Volcan", r), "estado": "ok", "coincide": coincide, CLAVE: cifra,
            "publicado": publicado if publicado is not None else firma(r)}


def _correr(tmp, v):
    return subprocess.run([sys.executable, str(SCRIPT), "--raiz", str(tmp), "--valores", str(v)],
                          capture_output=True, text=True, encoding="utf-8")


def test_inserta_solo_la_clave_y_es_idempotente(tmp_path):
    a, b, c = _rec("19:42", 2), _rec("20:10", 0), _rec("21:00", 1, vrp=0.0)
    p, v = _arbol(tmp_path, [a, b, c], [_medicion(a), _medicion(c, cifra=0.0)])
    antes = p.read_text(encoding="utf-8")
    r = _correr(tmp_path, v)
    assert r.returncode == 0, r.stdout + r.stderr
    despues = p.read_text(encoding="utf-8")
    assert len(despues.splitlines()) - len(antes.splitlines()) == 2
    d = json.loads(despues)
    assert d["records"][0]["diag_codigo_mirova"][CLAVE] == 43.663
    assert d["records"][2]["diag_codigo_mirova"][CLAVE] == 0.0          # 0,0 es dato, se inserta
    assert CLAVE not in d["records"][1]["diag_codigo_mirova"]           # sin muestras al techo: no se toca
    sin = copy.deepcopy(d)
    for x in sin["records"]:
        x["diag_codigo_mirova"].pop(CLAVE, None)
    assert sin == json.loads(antes)
    r2 = _correr(tmp_path, v)
    assert r2.returncode == 0 and p.read_text(encoding="utf-8") == despues


def test_no_aplica_sin_coincidencia_sin_cifra_o_sin_medicion(tmp_path):
    a, b, c = _rec("19:42", 2), _rec("20:10", 1), _rec("21:00", 1)
    p, v = _arbol(tmp_path, [a, b, c], [_medicion(a, coincide=False), _medicion(b, cifra=None)])
    antes = p.read_text(encoding="utf-8")
    r = _correr(tmp_path, v)
    assert r.returncode != 0                                             # hay uno sin medición: revisar
    assert p.read_text(encoding="utf-8") == antes
    assert "no coincide" in r.stdout and "null" in r.stdout and "sin medicion" in r.stdout


def test_no_aplica_si_el_publicado_cambio_desde_la_medicion(tmp_path):
    a, b = _rec("19:42", 2), _rec("20:10", 2)
    viejo_a = firma(dict(a, vrp_mw=9.9))                                 # se midió otro vrp_mw
    viejo_b = firma(a)
    viejo_b["diag.px_saturados_al_techo"] = 5                            # o con otros contadores de saturación
    p, v = _arbol(tmp_path, [a, b], [_medicion(a, publicado=viejo_a),
                                     _medicion(b, publicado=dict(firma(b), **{"diag.px_saturados_al_techo": 5}))])
    antes = p.read_text(encoding="utf-8")
    r = _correr(tmp_path, v)
    assert r.returncode != 0
    assert p.read_text(encoding="utf-8") == antes
    assert r.stdout.count("cambió desde la medición") == 2


def test_aplica_lo_que_coincide_aunque_otro_se_salte(tmp_path):
    a, b = _rec("19:42", 2), _rec("20:10", 2)
    p, v = _arbol(tmp_path, [a, b], [_medicion(a), _medicion(b, coincide=False)])
    r = _correr(tmp_path, v)
    assert r.returncode == 0
    d = json.loads(p.read_text(encoding="utf-8"))
    assert CLAVE in d["records"][0]["diag_codigo_mirova"] and CLAVE not in d["records"][1]["diag_codigo_mirova"]


def test_saltos_legitimos_no_ponen_rojo_y_el_reintento_sale_0(tmp_path):
    """Verificador de #1318 (C5): con un record cuyo recálculo no coincidió, la primera pasada aplica el resto y la
    segunda no aplica nada; las dos salen 0 (un reintento inocuo no aborta aplicar-reemplazo.yml)."""
    a, b, c = _rec("19:42", 2), _rec("20:10", 2), _rec("21:00", 1)
    p, v = _arbol(tmp_path, [a, b, c], [_medicion(a), _medicion(b, coincide=False), _medicion(c, cifra=None)])
    r1 = _correr(tmp_path, v)
    assert r1.returncode == 0, r1.stdout
    despues = p.read_text(encoding="utf-8")
    r2 = _correr(tmp_path, v)
    assert r2.returncode == 0, r2.stdout
    assert p.read_text(encoding="utf-8") == despues
    assert "aplicadas 0" in r2.stdout
