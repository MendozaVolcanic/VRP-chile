# -*- coding: utf-8 -*-
"""S210 (auditoría de Codex, ronda 10, R10FX-110; CONFIRMADO por el verificador Claude limpio en gravedad 1,
D:\\codex-vrp\\_salida\\ronda10\\fx_r10_verificacion\\VEREDICTO.md; acta de la ronda 10, decisión 3).

EL FENÓMENO. La sombra de los 34 volcanes corre una vez al día; su vigilancia (`scripts/vigilar_sombra_34.py`) abre un
issue si un volcán pasa más de 48 h sin record nuevo de la vía: una corrida diaria que llega con horas de atraso no
dispara, dos días sin datos sí. Si la ventana se alargara, un día perdido entero pasaría sin aviso.

EL HUECO DE PRUEBAS. Las pruebas de tests/test_sombra_34_s172.py usan un record de hace 10 h y otro de hace 60 h: cualquier
ventana entre 11 y 59 h las pasa (el verificador movió 48 a 49 y quedaron verdes). Esta prueba fija el borde de 48 h en
la función y en el valor por defecto de la línea de comandos que usa el workflow.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Con 49 h o 47 h en la función o en el valor por
defecto, cae (mutaciones en D:\\vrp-trabajo\\temporales\\s210\\r10fx110\\). (2) ¿Y si no hubiera nada que encontrar? El
record justo dentro de la ventana da OK.
"""
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import vigilar_sombra_34 as VG  # noqa: E402

AHORA = datetime(2026, 11, 20, 23, 30, tzinfo=timezone.utc)


def _escribir(tmp_path, nombre, t):
    # S214 (F-801): la ventana se mide sobre la hora de la PASADA y por familia VIIRS (375 y 750)
    regs = [{"via_codigo_mirova": True, "regimen": {"perfil": "sombra_34"}, "sensor": s,
             "datetime_utc": t.strftime("%Y-%m-%d %H:%M:%S"), "processed_utc": t.strftime("%Y-%m-%dT%H:%M:%SZ")}
            for s in ("VIIRS_NOAA21", "VIIRS_NOAA21_750")]
    (tmp_path / f"{nombre}.json").write_text(json.dumps({"records": regs}), encoding="utf-8")


def test_borde_de_48_horas_en_la_funcion(tmp_path):
    _escribir(tmp_path, "Dentro", AHORA - timedelta(hours=47, minutes=59))
    _escribir(tmp_path, "Fuera", AHORA - timedelta(hours=48, minutes=1))
    assert VG.vigilar(tmp_path, ["Dentro"], AHORA)["veredicto"] == "OK"
    d = VG.vigilar(tmp_path, ["Dentro", "Fuera"], AHORA)
    # S214: un record por familia VIIRS, así que el volcán atrasado sale una vez por familia
    assert d["veredicto"] == "CIEGA" and sorted((c["volcano"], c["familia"]) for c in d["ciegos"]) == [
        ("Fuera", "VIIRS375"), ("Fuera", "VIIRS750")], d
    assert d["horas"] == 48


def test_borde_de_48_horas_en_la_linea_de_comandos_del_workflow(tmp_path, monkeypatch):
    """El workflow llama al script sin --horas: el valor por defecto es la ventana que rige en producción."""
    datos = tmp_path / "datos"
    datos.mkdir()
    _escribir(datos, "Fuera", AHORA - timedelta(hours=48, minutes=1))
    monkeypatch.setattr(VG, "volcanes_de_la_matriz", lambda ruta: ["Fuera"])
    salida = tmp_path / "v.json"
    codigo = VG.main(["--dir", str(datos), "--ahora", AHORA.strftime("%Y-%m-%dT%H:%M:%SZ"), "--salida", str(salida)])
    v = json.loads(salida.read_text(encoding="utf-8"))
    assert codigo == 1 and v["veredicto"] == "CIEGA" and v["horas"] == 48, (codigo, v)
    _escribir(datos, "Fuera", AHORA - timedelta(hours=47, minutes=59))
    assert VG.main(["--dir", str(datos), "--ahora", AHORA.strftime("%Y-%m-%dT%H:%M:%SZ")]) == 0


def test_el_workflow_no_cambia_la_ventana():
    wf = (ROOT / ".github" / "workflows" / "vigilancia-sombra-34.yml").read_text(encoding="utf-8")
    assert "vigilar_sombra_34.py" in wf and "--horas" not in wf
