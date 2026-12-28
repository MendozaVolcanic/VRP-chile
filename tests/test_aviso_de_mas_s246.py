# -*- coding: utf-8 -*-
"""S246 (aprobado por Nicolás el 2026-12-28): aviso diario cuando publicamos 0,5 MW o más donde MIROVA miró y no vio nada.

EL FENÓMENO. Un cráter que el tablero muestra caliente y MIROVA muestra frío en la misma pasada es una de dos cosas: calor
real que MIROVA no alertó, o un reflejo o una nube que nos engañó. Para quien usa el tablero en turno las dos importan, y hasta
S246 sólo avisaba el caso contrario (MIROVA alertó y nosotros no).

QUÉ VIGILA.
  B1 la regla: 0,5 MW o más, MIROVA listó ESA pasada en 0, y no alertó ni vio calor lejano ese día en ese sensor;
  B2 cada pasada avisa una sola vez, aunque el flujo corra dos veces al día; si el issue no sale, vuelve a intentarlo;
  B3 el issue dice qué mirar; de punta a punta, sembrada avisa y sin sembrar no;
  B4 el aviso anterior (MIROVA alertó y no publicamos) no cambia.
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
for _p in (str(RAIZ), str(RAIZ / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import aviso_protegidas as ap  # noqa: E402
import vigilancia_guardia_modis as vg  # noqa: E402

HOY = "2026-12-20"


def fila(hora="06:06:00", tipo="RUTINA", mw=0.0, b="VIIRS375", dia="2026-12-19", source="CONS", vol="Villarrica"):
    return {"tipo": tipo, "fecha_utc": f"{dia} {hora}", "volcano": vol, "sensor_bucket": b, "vrp_mw": mw,
            "source": source, "dist_km": 0.2 if mw else 0.0, "volcan": vol}


def record(mw=0.8, pub=1, b="VIIRS375", dia="2026-12-19", hora=(6, 6), vol="Villarrica", dist=0.4):
    y, m, d = map(int, dia.split("-"))
    return {"vol": vol, "b": b, "sensor": "VIIRS_NOAA20", "dt": datetime(y, m, d, *hora, tzinfo=timezone.utc),
            "noche": dia, "luz": "noche", "pub": pub, "disp": mw, "d_mc": dist}


# ── B1: la regla ──
@pytest.mark.parametrize("filas,rec,avisa", [
    ([fila()], record(0.8), True),
    ([fila()], record(0.5), True),                                              # el borde entra
    ([fila()], record(0.499), False),
    ([fila()], record(0.8, pub=0), False),                                      # el tablero no lo muestra
    ([], record(0.8), False),                                                   # MIROVA no listó la pasada: no se sabe
    ([fila("06:10:00")], record(0.8), False),                                   # listó otra pasada, a 4 minutos
    ([fila(b="MODIS")], record(0.8), False),                                    # listó en 0 otro sensor
    ([fila(), fila("05:12:00", "ALERTA_TERMICA", 2.0)], record(0.8), False),    # alertó antes esa noche: ya lo sabe
    ([fila(), fila("05:12:00", "FALSO_POSITIVO", 2.0)], record(0.8), False),    # vio calor lejano ese día
    ([fila(), fila("05:12:00", "ALERTA_TERMICA", 0.04)], record(0.8), True),    # 0,05 o menos no es alerta (D-9)
    ([fila(), fila("05:12:00", "ALERTA_TERMICA", 9.0, b="MODIS")], record(0.8), True),  # otro sensor sí alertó: igual avisa
    ([fila(tipo="ALERTA_TERMICA", mw=3.0)], record(0.8), False),
    ([fila(source="OCR", tipo="ALERTA_TERMICA_OCR", mw=3.0), fila()], record(0.8), False),
])
def test_b1_cada_caso(filas, rec, avisa):
    assert bool(ap.de_mas(filas, [rec], HOY)) is avisa


def test_b1_solo_los_ultimos_dias_y_sin_tocar_los_records():
    viejo = record(dia="2026-12-16")
    assert ap.de_mas([fila(dia="2026-12-16")], [viejo], HOY) == []
    justo = record(dia="2026-12-17")
    antes = dict(justo)
    assert len(ap.de_mas([fila(dia="2026-12-17")], [justo], HOY)) == 1
    assert justo == antes


def test_b1_dice_lo_necesario():
    p = ap.de_mas([fila()], [record(0.8)], HOY)[0]
    assert p == {"volcano": "Villarrica", "sensor": "VIIRS375", "satelite": "VIIRS_NOAA20", "fecha_utc": "2026-12-19 06:06",
                 "vrp_mw": 0.8, "luz": "noche", "dist_km": 0.4}


# ── B2 y B3: de punta a punta ──
@pytest.fixture
def mundo(monkeypatch, tmp_path):
    crudo = {"datetime_utc": "2026-12-19 06:06", "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True,
             "processed_utc": "2026-11-11T12:00:00Z", "regimen": {"perfil": "mirova_equivalent"}}
    est = {"filas": [fila()], "prod": [record(0.8)], "llamadas": [], "falla": False}
    monkeypatch.setattr(ap, "leer_crudos", lambda: {"Villarrica": [crudo]})
    monkeypatch.setattr(ap, "LATEST", str(tmp_path / "latest.json"))
    monkeypatch.setattr(ap, "HISTORY", str(tmp_path / "history.jsonl"))
    monkeypatch.setattr(ap.vs, "_diurna_por_defecto", lambda: (lambda *a: False))
    monkeypatch.setattr(vg, "flag_produccion_encendido", lambda b: True)

    def cargar(win, encs):
        return est["filas"], [dict(r, via=True, caida_k=None) for r in est["prod"]]

    def abrir(lista, hoy, gh=None):
        est["llamadas"].append([t for t, _ in lista if t == ap.PREFIJO_DE_MAS])
        est["cuerpos"] = {t: c for t, c in lista}
        if est["falla"]:
            raise SystemExit("502")
    monkeypatch.setattr(ap, "cargar", cargar)
    monkeypatch.setattr(ap, "abrir_issues", abrir)
    est["leer"] = lambda: json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    est["historia"] = lambda: [json.loads(x) for x in (tmp_path / "history.jsonl").read_text(encoding="utf-8").splitlines()]
    return est


def corrida():
    ap.main(["--hoy", HOY])
    ap.main(["--abrir-issues"])


def test_b2_avisa_una_sola_vez(mundo):
    corrida()
    corrida()
    assert mundo["llamadas"] == [[ap.PREFIJO_DE_MAS], []]
    assert mundo["historia"]()[0]["de_mas"] == 1
    mundo["prod"].append(record(2.0, dia="2026-12-20", hora=(5, 30)))
    mundo["filas"].append(fila("05:30:00", dia="2026-12-20"))
    corrida()
    assert mundo["llamadas"][2] == [ap.PREFIJO_DE_MAS]
    cuerpo = mundo["cuerpos"][ap.PREFIJO_DE_MAS]
    assert "2026-12-20 05:30" in cuerpo and "2026-12-19 06:06" not in cuerpo, "sólo la nueva"


def test_b2_si_el_issue_no_sale_lo_reintenta(mundo):
    mundo["falla"] = True
    ap.main(["--hoy", HOY])
    with pytest.raises(SystemExit):
        ap.main(["--abrir-issues"])
    mundo["falla"] = False
    corrida()
    corrida()
    assert mundo["llamadas"] == [[ap.PREFIJO_DE_MAS], [ap.PREFIJO_DE_MAS], []]


def test_b3_sin_sembrar_no_avisa_y_el_cuerpo_dice_que_mirar(mundo):
    corrida()
    c = mundo["cuerpos"][ap.PREFIJO_DE_MAS]
    for x in ("Villarrica VIIRS 375 2026-12-19 06:06 UTC", "0,8 MW", "de noche", "imagen de MIROVA", "nube", "reflejo"):
        assert x in c, x
    mundo["prod"][0]["disp"] = 0.2
    mundo["filas"][:] = [fila()]
    corrida()
    assert mundo["llamadas"][-1] == [] and mundo["leer"]()["de_mas"]["pasadas"] == []


def test_b2_un_latest_anterior_sin_la_clave_o_roto_no_bota_el_aviso(mundo, tmp_path):
    (tmp_path / "latest.json").write_text("{no es json", encoding="utf-8")
    corrida()
    (tmp_path / "latest.json").write_text('{"hoy": "2026-12-19", "sensores": {}}', encoding="utf-8")
    corrida()
    assert mundo["llamadas"] == [[ap.PREFIJO_DE_MAS]] * 2


def test_b4_si_la_regla_nueva_se_cae_el_aviso_principal_sale_igual(mundo, monkeypatch):
    corrida()
    buena = ap.de_mas
    monkeypatch.setattr(ap, "de_mas", lambda *a: 1 / 0)
    mundo["filas"][:] = [fila(tipo="ALERTA_TERMICA", mw=3.0)]
    mundo["prod"][0].update(pub=0, disp=0)
    corrida()
    assert ap.PREFIJO_DE_MAS_CIEGO in mundo["cuerpos"] and f"{ap.PREFIJO}: VIIRS 375" in mundo["cuerpos"]
    monkeypatch.setattr(ap, "de_mas", buena)
    mundo["filas"][:], mundo["prod"][:] = [fila()], [record(0.8)]
    corrida()
    assert mundo["llamadas"] == [[ap.PREFIJO_DE_MAS], [], []], "la caída no borra lo ya avisado"


# ── B4 ──
def test_b4_el_aviso_anterior_no_cambia(mundo):
    mundo["filas"][:] = [fila(tipo="ALERTA_TERMICA", mw=3.0)]
    mundo["prod"][0].update(pub=0, disp=0)
    ap.main(["--hoy", HOY])
    d = mundo["leer"]()
    assert d["sensores"]["VIIRS375"]["veredicto"] == "SIN_PUBLICAR" and d["de_mas"]["pasadas"] == []
