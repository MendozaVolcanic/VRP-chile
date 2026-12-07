# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, VC-03, CONFIRMADO por el verificador limpio: experiments/_s213_audit/vc/VEREDICTO.md
en loop/activo; reproducción v501_modis_noches.py).

EL FENÓMENO. Aqua pasa de noche sobre Chile cada día (entre las ~07:25 y las 09:05 UTC); el sistema tenía esa pasada
en los 11 Tier A todos los días hasta el 3-dic-2026 y 0 el 4 y el 5-dic (sí 8 y 11 pasadas de día). CMR respondió sin
gránulos nocturnos, la búsqueda quedó «ok» y `scripts/cobertura_publicada.py` cerró el 4 y el 5-dic de MODIS_AQUA como
medidos, con `no_medidas` vacío: en data/cobertura/ una noche sin Aqua quedaba igual que una noche tranquila.

EL ARREGLO (dato, no aviso). data/cobertura/<volcán>.json gana la clave `sin_pasada_nocturna` ({fecha: [plataformas]}):
el día-plataforma CERRADO (buscado entero) sin ningún record de esa plataforma con el sol bajo el horizonte
(`solar_zenith_deg` > 90) ese día UTC. Se recalcula en cada corrida desde los records, así que se apaga solo cuando un
reproceso trae la pasada. `no_medidas` no cambia y el tablero (frontend/cobertura.js, que sólo lee `no_medidas`) no
muestra nada nuevo con eso. (S215: el aviso al operador, decisión 3 del acta de la auditoría S213, ya lo lee
frontend/cobertura.js; lo prueba tests/test_aviso_sin_noche_s215.py.)

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main el caso real no deja marca y la
prueba cae; las mutaciones están en D:/vrp-trabajo/temporales/s214-vigilancia/vc03/. (2) ¿Y si no hubiera nada que
encontrar? Con la pasada nocturna en cada día cerrado, `sin_pasada_nocturna` queda vacío (nulo, A110).
"""
import importlib.util
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("cobertura_publicada_s214", ROOT / "scripts" / "cobertura_publicada.py")
cp = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(cp)

AHORA = datetime(2026, 12, 6, 3, 0, tzinfo=timezone.utc)       # hora del último data/cobertura/Lascar.json citado
DIAS = ("2026-12-03", "2026-12-04", "2026-12-05")
PLATS = ("MODIS_AQUA", "VIIRS_NOAA20", "VIIRS_NOAA20_750", "VIIRS_NOAA21", "VIIRS_NOAA21_750")


def _r(sensor, minuto, sza):
    return {"sensor": sensor, "datetime_utc": minuto, "solar_zenith_deg": sza}


def _estado_cerrado():
    """Como data/cobertura/Lascar.json en origin/main 408b7569d: los tres días cerrados, nada no medido."""
    return {"no_medidas": [], "dias_cerrados": {d: list(PLATS) for d in DIAS}}


def _records_caso_real():
    """Pasadas como las de v501_salida.txt: Aqua de noche el 3-dic y sólo de día el 4 y 5-dic; VIIRS cada noche."""
    regs = [_r("MODIS_AQUA", "2026-12-03 07:25", 106.46), _r("MODIS_AQUA", "2026-12-03 21:05", 58.63),
            _r("MODIS_AQUA", "2026-12-04 21:40", 64.47), _r("MODIS_AQUA", "2026-12-05 20:40", 53.36)]
    for d in DIAS:
        regs += [_r(p, f"{d} 06:00", 115.0) for p in PLATS if p.startswith("VIIRS")]
    return regs


def _act(estado, records, cob=None, ahora=AHORA):
    return cp.actualizar(estado, cob or {"generado_utc": "2026-12-06T03:00:00Z"}, "Lascar", ahora, records=records)


def test_caso_real_aqua_sin_noche_el_4_y_5_dic_queda_marcado():
    e = _act(_estado_cerrado(), _records_caso_real())
    assert e.get("sin_pasada_nocturna") == {"2026-12-04": ["MODIS_AQUA"], "2026-12-05": ["MODIS_AQUA"]}, e
    assert e["no_medidas"] == []                       # sin aviso nuevo al operador (decisión 3 del acta S213)
    assert "MODIS_AQUA" in e["dias_cerrados"]["2026-12-04"]


def test_nulo_con_la_pasada_nocturna_en_cada_dia_no_marca_nada():
    regs = _records_caso_real() + [_r("MODIS_AQUA", "2026-12-04 08:10", 104.2), _r("MODIS_AQUA", "2026-12-05 07:30", 108.9)]
    e = _act(_estado_cerrado(), regs)
    assert e.get("sin_pasada_nocturna") == {}, e


def test_borde_del_horizonte_90_grados_no_es_noche():
    regs = _records_caso_real() + [_r("MODIS_AQUA", "2026-12-04 09:05", 90.0), _r("MODIS_AQUA", "2026-12-05 09:05", 90.54)]
    e = _act(_estado_cerrado(), regs)
    assert e["sin_pasada_nocturna"] == {"2026-12-04": ["MODIS_AQUA"]}, e


def test_un_dia_no_cerrado_no_se_juzga():
    estado = _estado_cerrado()
    estado["dias_cerrados"]["2026-12-05"] = [p for p in PLATS if p != "MODIS_AQUA"]
    e = _act(estado, _records_caso_real())
    assert e["sin_pasada_nocturna"] == {"2026-12-04": ["MODIS_AQUA"]}, e


def test_cada_plataforma_por_separado():
    """Una noche de NOAA-21 750 que falta se marca aunque NOAA-20 750 y la NOAA-21 375 estén."""
    regs = [r for r in _records_caso_real() if not (r["sensor"] == "VIIRS_NOAA21_750" and r["datetime_utc"] >= "2026-12-05")]
    e = _act(_estado_cerrado(), regs)
    assert e["sin_pasada_nocturna"]["2026-12-05"] == ["MODIS_AQUA", "VIIRS_NOAA21_750"], e


def test_se_apaga_cuando_un_reproceso_trae_la_pasada():
    e = _act(_estado_cerrado(), _records_caso_real())
    assert e["sin_pasada_nocturna"]
    e2 = _act(e, _records_caso_real() + [_r("MODIS_AQUA", "2026-12-04 08:10", 104.2),
                                         _r("MODIS_AQUA", "2026-12-05 07:30", 108.9)])
    assert e2["sin_pasada_nocturna"] == {}, e2


def test_sin_records_legibles_conserva_lo_que_habia():
    """Sin records no se puede juzgar: se conserva la marca anterior (no se borra ni se inventa)."""
    e = _act(_estado_cerrado(), _records_caso_real())
    e2 = _act(e, None)
    assert e2["sin_pasada_nocturna"] == e["sin_pasada_nocturna"]
    assert _act(_estado_cerrado(), None).get("sin_pasada_nocturna") == {}


def test_la_cli_lo_escribe_en_data_cobertura(tmp_path):
    ent = tmp_path / "cob.json"
    ent.write_text(json.dumps({"generado_utc": "2026-12-06T03:00:00Z"}), encoding="utf-8")
    rec = tmp_path / "Lascar_records.json"
    rec.write_text(json.dumps({"records": _records_caso_real()}), encoding="utf-8")
    arch = tmp_path / "Lascar.json"
    arch.write_text(json.dumps(_estado_cerrado()), encoding="utf-8")
    assert cp.main(["--entrada", str(ent), "--volcan", "Lascar", "--archivo", str(arch), "--records", str(rec),
                    "--ahora", "2026-12-06T03:00:00Z"]) == 0
    d = json.loads(arch.read_text(encoding="utf-8"))
    assert d["sin_pasada_nocturna"] == {"2026-12-04": ["MODIS_AQUA"], "2026-12-05": ["MODIS_AQUA"]}
    assert d["no_medidas"] == []



# ── verificador limpio de #1206: sólo se juzga lo que los records permiten (mutantes E, F y G) ───────────────────

def test_records_vacios_no_marcan_nada_y_conservan_lo_anterior():
    """Mutante F: con records=[] (archivo legible pero vacío) Láscar quedaba marcado en todos sus días cerrados."""
    assert _act(_estado_cerrado(), []).get("sin_pasada_nocturna") == {}
    e = _act(_estado_cerrado(), _records_caso_real())
    assert _act(e, [])["sin_pasada_nocturna"] == e["sin_pasada_nocturna"]


def test_sin_cenit_solar_no_se_juzga():
    """Mutante G: un record sin `solar_zenith_deg` (o no numérico) pudo ser la pasada nocturna: no se marca."""
    sin_campo = [{k: v for k, v in r.items() if k != "solar_zenith_deg"} for r in _records_caso_real()]
    assert _act(_estado_cerrado(), sin_campo)["sin_pasada_nocturna"] == {}
    regs = _records_caso_real() + [{"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-04 08:10", "solar_zenith_deg": None},
                                   {"sensor": "MODIS_AQUA", "datetime_utc": "2026-12-05 08:10", "solar_zenith_deg": "x"}]
    assert _act(_estado_cerrado(), regs)["sin_pasada_nocturna"] == {}


def test_dia_cerrado_sin_ningun_record_de_la_plataforma_se_marca():
    """La plataforma tiene cenit en otros días: un día cerrado sin ningún record suyo es noche no medida."""
    regs = [r for r in _records_caso_real() if not (r["sensor"] == "VIIRS_NOAA20" and r["datetime_utc"] < "2026-12-04")]
    assert _act(_estado_cerrado(), regs)["sin_pasada_nocturna"]["2026-12-03"] == ["VIIRS_NOAA20"]


def test_marcas_anteriores_fuera_de_la_ventana_se_podan():
    """Mutante E: lo que se conserva sin records también respeta la ventana de 30 días."""
    estado = _estado_cerrado()
    estado["dias_cerrados"]["2026-10-01"] = ["MODIS_AQUA"]
    estado["sin_pasada_nocturna"] = {"2026-10-01": ["MODIS_AQUA"], "2026-12-04": ["MODIS_AQUA"]}
    for regs in (None, []):
        assert _act(estado, regs)["sin_pasada_nocturna"] == {"2026-12-04": ["MODIS_AQUA"]}, regs
