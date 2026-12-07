# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, F-801, CONFIRMADO EN PARTE por el verificador limpio:
experiments/_s213_audit/vf/VEREDICTO.md en loop/activo).

EL FENÓMENO. La vigilancia de la sombra de los 42 (`scripts/vigilar_sombra_34.py`, cron diario de
vigilancia-sombra-34.yml) decía «fresco» si algún record de la vía se había ESCRITO en las últimas 48 h, de cualquier
sensor. Dos cosas quedaban fuera:
  1. Escribir no es ver. pipeline/store.py reescribe `processed_utc` cuando el producto Standard reemplaza al NRT,
     días después de la pasada (en la base de la auditoría, 1.009 de 1.268 records escritos en 48 h tenían la pasada
     de más de 48 h, mediana 3,2 días). Un volcán sin pasadas nuevas pero con Standard llegando seguía «fresco».
  2. Un sensor callado no se veía si otro hablaba. El 4 y el 5 de diciembre de 2026 hubo 0 pasadas MODIS en los 42
     (hueco de Aqua en NASA, Terra retirada) y la vigilancia dijo `OK: 42 volcanes`.
Ahora mide la hora de la PASADA (`datetime_utc`) y por familia de sensor (MODIS, VIIRS 375, VIIRS 750). VIIRS 375 y
VIIRS 750 mantienen el umbral de 48 h y su falta abre issue; MODIS se mide igual pero sólo avisa (en el log y en el
JSON del veredicto), porque abrir issue por un hueco de NASA en Aqua es decisión de Nicolás (VEREDICTO F-801).

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main caen los escenarios del caso
real (MODIS callado, Standard que reescribe, una familia VIIRS sola atrasada); las mutaciones están en
D:/vrp-trabajo/temporales/s214-vigilancia/f801/. (2) ¿Y si no hubiera nada que encontrar? Con las tres familias al
día da OK sin avisos (nulo, A110); en los 42 JSON reales de la base el mayor hueco entre pasadas VIIRS fue 23,7 h
(huecos_por_familia_salida.txt), la mitad del umbral.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import vigilar_sombra_34 as VG  # noqa: E402

WF = ROOT / ".github" / "workflows" / "sombra-34.yml"
FMT = "%Y-%m-%dT%H:%M:%SZ"
# Hora de la vigilancia del 5 de diciembre (cron 23:27 UTC de vigilancia-sombra-34.yml).
AHORA = datetime(2026, 12, 5, 23, 27, tzinfo=timezone.utc)


def _rec(sensor, pasada, escrito=None):
    return {"via_codigo_mirova": True, "regimen": {"perfil": "sombra_34"}, "sensor": sensor,
            "datetime_utc": pasada.strftime("%Y-%m-%d %H:%M"),
            "processed_utc": (escrito or pasada + timedelta(hours=14)).strftime(FMT)}


def _volcan(tmp_path, nombre, modis, v375, v750, escrito=None):
    regs = []
    for sensores, t in ((("MODIS_AQUA",), modis), (("VIIRS_NOAA20", "VIIRS_NOAA21"), v375),
                        (("VIIRS_NOAA20_750", "VIIRS_NOAA21_750"), v750)):
        if t is not None:
            regs += [_rec(s, t, escrito) for s in sensores]
    (tmp_path / f"{nombre}.json").write_text(json.dumps({"records": regs}), encoding="utf-8")


def _matriz():
    return list(yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["process"]["strategy"]["matrix"]["volcano"])


# Pasadas del caso real (f801_modis_silencio_salida.txt): MODIS por última vez el 3-dic, VIIRS cada noche.
MODIS_3DIC = datetime(2026, 12, 3, 5, 12, tzinfo=timezone.utc)
VIIRS_5DIC = datetime(2026, 12, 5, 6, 30, tzinfo=timezone.utc)


def test_caso_real_los_42_sin_modis_el_4_y_5_dic_avisa_modis_sin_issue(tmp_path):
    volcanes = _matriz()
    assert len(volcanes) == 42
    for v in volcanes:
        _volcan(tmp_path, v, MODIS_3DIC, VIIRS_5DIC, VIIRS_5DIC)
    d = VG.vigilar(tmp_path, volcanes, AHORA)
    assert d["veredicto"] == "OK", d                      # MODIS sólo avisa: el umbral MODIS lo decide Nicolás
    avisos = d.get("avisos") or []
    assert sorted(a["volcano"] for a in avisos) == sorted(volcanes), avisos
    assert {a["familia"] for a in avisos} == {"MODIS"}
    assert {a["ultimo"] for a in avisos} == {MODIS_3DIC.strftime(FMT)}


def test_standard_que_reescribe_no_es_pasada_nueva(tmp_path):
    """Pasadas de hace 3,2 días (mediana medida) reescritas hace 1 h por el reemplazo NRT a Standard."""
    viejo = AHORA - timedelta(days=3.2)
    _volcan(tmp_path, "Antuco", viejo, viejo, viejo, escrito=AHORA - timedelta(hours=1))
    d = VG.vigilar(tmp_path, ["Antuco"], AHORA)
    assert d["veredicto"] == "CIEGA", d
    assert sorted(c["familia"] for c in d["ciegos"]) == ["VIIRS375", "VIIRS750"], d


def test_una_familia_viirs_atrasada_aunque_la_otra_hable(tmp_path):
    _volcan(tmp_path, "Hudson", MODIS_3DIC + timedelta(days=2), VIIRS_5DIC, AHORA - timedelta(hours=48, minutes=1))
    d = VG.vigilar(tmp_path, ["Hudson"], AHORA)
    assert d["veredicto"] == "CIEGA" and [(c["volcano"], c["familia"]) for c in d["ciegos"]] == [("Hudson", "VIIRS750")], d
    _volcan(tmp_path, "Hudson", MODIS_3DIC + timedelta(days=2), None, VIIRS_5DIC)
    d = VG.vigilar(tmp_path, ["Hudson"], AHORA)
    assert [(c["volcano"], c["familia"]) for c in d["ciegos"]] == [("Hudson", "VIIRS375")], d


def test_nulo_las_tres_familias_al_dia_da_ok_sin_avisos(tmp_path):
    for v in _matriz():
        _volcan(tmp_path, v, AHORA - timedelta(hours=18), VIIRS_5DIC, VIIRS_5DIC)
    d = VG.vigilar(tmp_path, _matriz(), AHORA)
    assert d["veredicto"] == "OK" and d["ciegos"] == [] and d.get("avisos") == [], d


def test_borde_de_48_horas_por_hora_de_pasada(tmp_path):
    dentro, fuera = AHORA - timedelta(hours=47, minutes=59), AHORA - timedelta(hours=48, minutes=1)
    _volcan(tmp_path, "Dentro", dentro, dentro, dentro, escrito=AHORA - timedelta(days=5))
    _volcan(tmp_path, "Fuera", fuera, fuera, fuera, escrito=AHORA - timedelta(minutes=5))
    d = VG.vigilar(tmp_path, ["Dentro", "Fuera"], AHORA)
    assert d["veredicto"] == "CIEGA" and {c["volcano"] for c in d["ciegos"]} == {"Fuera"}, d
    assert [a["volcano"] for a in d["avisos"]] == ["Fuera"], d


def test_la_linea_de_comandos_imprime_el_aviso_modis(tmp_path, monkeypatch, capsys):
    for v in ("A", "B"):
        _volcan(tmp_path, v, MODIS_3DIC, VIIRS_5DIC, VIIRS_5DIC)
    monkeypatch.setattr(VG, "volcanes_de_la_matriz", lambda ruta: ["A", "B"])
    salida = tmp_path / "v.json"
    assert VG.main(["--dir", str(tmp_path), "--ahora", AHORA.strftime(FMT), "--salida", str(salida)]) == 0
    texto = capsys.readouterr().out
    assert texto.startswith("OK:") and "AVISO MODIS: 2 de 2 volcanes" in texto, texto
    assert len(json.loads(salida.read_text(encoding="utf-8"))["avisos"]) == 2


def test_familia_es_la_de_revisar_sombra():
    """La vigilancia lleva su copia de `familia` porque la prueba de pasos reales copia sólo este script; la copia
    tiene que clasificar igual que scripts/revisar_sombra.py (A102)."""
    import revisar_sombra as RS
    for s in ("MODIS_AQUA", "MODIS_TERRA", "VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_SNPP", "VIIRS_NOAA20_750",
              "VIIRS_NOAA21_750", "OTRO", None, ""):
        assert VG.familia(s) == RS.familia(s), s


def test_con_varias_pasadas_por_familia_manda_la_mas_reciente(tmp_path):
    """Verificador limpio de #1204 (mutante M1, «tomar la más vieja»): los JSON reales tienen cientos de pasadas por
    familia; con la más vieja los 42 darían CIEGA. Pasadas viejas y nuevas, desordenadas, en las tres familias."""
    viejo, nuevo = AHORA - timedelta(days=20), VIIRS_5DIC
    regs = []
    for s in ("VIIRS_NOAA21_750", "MODIS_AQUA", "VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_NOAA20_750"):
        regs += [_rec(s, viejo + timedelta(hours=7)), _rec(s, nuevo), _rec(s, viejo)]
    (tmp_path / "Antuco.json").write_text(json.dumps({"records": regs}), encoding="utf-8")
    d = VG.vigilar(tmp_path, ["Antuco"], AHORA)
    assert d["veredicto"] == "OK" and d["ciegos"] == [] and d["avisos"] == [], d


def test_un_volcan_sin_archivo_sale_una_sola_vez(tmp_path):
    """Verificador limpio de #1204 (mutante M4): sin archivo es un solo ciego, no uno por familia."""
    d = VG.vigilar(tmp_path, ["NoExiste"], AHORA)
    assert [(c["volcano"], c["familia"], c["motivo"]) for c in d["ciegos"]] == [("NoExiste", None, "sin archivo")], d
    assert d["avisos"] == []
