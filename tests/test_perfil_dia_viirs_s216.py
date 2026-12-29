# -*- coding: utf-8 -*-
"""S216 D-10: el día de VIIRS (375 y 750) encendido en producción, y sólo ahí (decisión de Nicolás del 2026-12-09:
encender 375 y 750; issue #813).

POR QUÉ. MIROVA procesa VIIRS de día (Campus et al. 2022, Sensors 22:1713, p. 16 §5 y p. 17 Tabla 4) y publica alertas
diurnas que la réplica perdía por construcción. El A/B diurno sobre la vía (PR #1084, experiments/_s190_diurno/) encendió
en S193 sólo MODIS; VIIRS quedó apagado hasta mirar en imagen 24 casos. Esa revisión (S216,
D:/vrp-trabajo/temporales/s216/diavii/INFORME.md) concluyó encender VIIRS 375 tal cual y 750 con el mismo flag: la vía
ya ejecuta la rama diurna literal del .m de MIROVA (dayflag por cenit, K1 -0,5, C2 15, pisos 0,02 y rechazo de reflejo
especular bajo 12°), sin ajuste nuevo.

QUÉ FIJA. (1) Producción resuelve los dos días abiertos (MODIS y VIIRS) con la vía en los tres sensores. (2) Las cuatro
compuertas del día abren para VIIRS 375 y 750 con producción (la trampa de S92: un flag que abre una sola compuerta mide
cero): filtro previo a la descarga y salto del gránulo (misma función, `diurno.aplica_filtro_nocturno`), umbrales del
procesador (`diurno.umbrales_viirs` vía `viirs_diurno_habilitado`) y rechazo de store (`store._reject_daytime`). (3) Todo
perfil que hereda de producción declara `enable_daytime_viirs` en `paths` (A117, A118: el flag llega a todos sus
consumidores), y sólo los brazos diurnos de los A/B lo declaran encendido; los perfiles vivos que no son producción
(guardias K, experimentales, sombras, laboratorio) resuelven el día de VIIRS apagado. (4) El barrido de huecos tiene la
fecha de encendido de VIIRS (scripts/corte_dia_barrido.py), para que no rellene días de VIIRS anteriores al encendido.
Se comprueba resolviendo pipeline.profile, no leyendo el YAML (A89). Contra origin/main antes de S216 falla (1), (2),
(3) y (4).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRODUCCION = "mirova_equivalent"
# Perfiles vivos que heredan de producción y NO deben abrir el día de VIIRS: nadie los midió de día en VIIRS.
SIN_DIA = ("guardia_k_modis", "guardia_k_viirs", "experimental", "experimental_lowT", "experimental_ndc_focus",
           "sombra_34", "sombra_codigo_mirova", "laboratorio")
# Brazos que declaran el día de VIIRS encendido a propósito (brazos diurnos de los A/B S151, S154 y S190).
CON_DIA_VIIRS = {"_s172_retro_s248", "_s172_retro_s250", "_s172_retro_s251", "_s151_ab_diurno_on", "_s154_ab_diurno_k_on", "_s190_ab_diurno_via_on"}

_RESOLVER = """
import importlib, json, os, sys
out = {}
for n in sys.argv[1:]:
    os.environ["VRP_PROFILE"] = n
    import pipeline.profile as p
    p = importlib.reload(p)
    out[n] = {"modis": p.ENABLE_DAYTIME_MODIS, "viirs": p.ENABLE_DAYTIME_VIIRS,
              "via": [p.ENABLE_MODIS_CODIGO_MIROVA, p.ENABLE_V375_CODIGO_MIROVA, p.ENABLE_V750_CODIGO_MIROVA]}
print("@@" + json.dumps(out))
"""


def _correr(codigo, *args):
    r = subprocess.run([sys.executable, "-c", codigo, *args], capture_output=True, text=True, cwd=ROOT,
                       env=dict(os.environ, PYTHONIOENCODING="utf-8"), check=True)
    return json.loads([l for l in r.stdout.splitlines() if l.startswith("@@")][0][2:])


def test_produccion_abre_el_dia_de_viirs_y_de_modis_con_la_via():
    p = _correr(_RESOLVER, PRODUCCION)[PRODUCCION]
    assert p == {"modis": True, "viirs": True, "via": [True, True, True]}, p


def test_las_cuatro_compuertas_del_dia_abren_para_viirs_375_y_750():
    codigo = """
import json, os
os.environ["VRP_PROFILE"] = "mirova_equivalent"
from pipeline import diurno, store
import pipeline.profile as p
V = ("VIIRS_NOAA20", "VIIRS_NOAA21", "VIIRS_NOAA20_750", "VIIRS_NOAA21_750")
noche = {"marca": "noche"}
print("@@" + json.dumps({
  "filtro": [diurno.aplica_filtro_nocturno(True, x) for x in V],
  "procesador": [diurno.viirs_diurno_habilitado(x) for x in V],
  "umbrales_dia_no_son_los_de_noche": diurno.umbrales_viirs(True, diurno.viirs_diurno_habilitado("VIIRS_NOAA20"),
                                                             noche) is not noche,
  "rechazo": [store._reject_daytime(x, 30.0, p.ENABLE_DAYTIME_MODIS, p.ENABLE_DAYTIME_VIIRS) for x in V],
  "noche_sigue_igual": [diurno.aplica_filtro_nocturno(False, x) for x in V],
}))
"""
    d = _correr(codigo)
    assert d == {"filtro": [False] * 4, "procesador": [True] * 4, "umbrales_dia_no_son_los_de_noche": True,
                 "rechazo": [False] * 4, "noche_sigue_igual": [False] * 4}, d


def test_los_perfiles_vivos_que_no_son_produccion_quedan_sin_dia_de_viirs():
    res = _correr(_RESOLVER, *SIN_DIA)
    assert {n: v["viirs"] for n, v in res.items()} == {n: False for n in SIN_DIA}
    # el día de MODIS tampoco se les abrió (S193): este cambio no lo toca
    assert not any(v["modis"] for v in res.values())


def _derivados():
    import yaml
    out = {}
    for f in sorted((ROOT / "pipeline" / "profiles").glob("*.yaml")):
        cfg = yaml.safe_load(f.read_text(encoding="utf-8"))
        if isinstance(cfg, dict) and cfg.get("extends") == PRODUCCION:
            out[f.stem] = cfg
    return out


def _sin_flag(cfg):
    """True si el YAML propio del perfil no declara el flag en `paths`, la sección donde lo lee pipeline/profile.py."""
    return "enable_daytime_viirs" not in (cfg.get("paths") or {})


def test_todo_perfil_derivado_declara_el_dia_de_viirs():
    """A117: un perfil que hereda de producción declara el flag, así el encendido de producción no se le filtra en
    silencio. Los brazos históricos se midieron con VIIRS sólo de noche y lo declaran apagado; sólo los brazos diurnos
    de los A/B lo declaran encendido. También lo que resuelve el código (A89)."""
    der = _derivados()
    assert len(der) >= 80
    sin = sorted(n for n, c in der.items() if _sin_flag(c))
    assert sin == [], f"perfiles derivados que heredarían el día de VIIRS de producción: {sin}"
    encendidos = {n for n, c in der.items() if c["paths"]["enable_daytime_viirs"] is True}
    assert encendidos == CON_DIA_VIIRS, encendidos
    res = _correr(_RESOLVER, *sorted(der))
    assert {n for n, v in res.items() if v["viirs"]} == CON_DIA_VIIRS


def test_control_negativo_el_guard_ve_un_derivado_sin_el_flag():
    assert _sin_flag({"extends": PRODUCCION, "paths": {"enable_daytime_modis": False}})
    assert _sin_flag({"extends": PRODUCCION, "thresholds": {"enable_daytime_viirs": False}})  # sección equivocada
    assert not _sin_flag({"extends": PRODUCCION, "paths": {"enable_daytime_viirs": False}})


def test_el_barrido_de_huecos_tiene_la_fecha_de_encendido_de_viirs():
    """Sin fecha, el barrido no rellena día de VIIRS (seguro), pero su prueba (4) de
    tests/test_corte_dia_barrido_s214.py exige la fecha de todo sensor encendido. Con fecha, el barrido no rellena
    pasadas VIIRS diurnas anteriores al encendido: la historia no se reprocesa de día (como MODIS en S193)."""
    sys.path.insert(0, str(ROOT / "scripts"))
    import corte_dia_barrido as corte
    desde = corte.DIA_DESDE[(PRODUCCION, "VIIRS")]
    assert desde >= date(2026, 12, 9)
    assert corte.dia_permitido("VIIRS_NOAA20", desde, PRODUCCION) is True
    assert corte.dia_permitido("VIIRS_NOAA21_750", date(2026, 12, 1), PRODUCCION) is False
    # MODIS no cambia y ningún otro perfil gana fecha de VIIRS
    assert corte.DIA_DESDE[(PRODUCCION, "MODIS")] == date(2026, 11, 21)
    assert {k for k in corte.DIA_DESDE if k[1] == "VIIRS"} == {(PRODUCCION, "VIIRS")}


# ── la auditoría cuenta el día de VIIRS desde la frontera de los datos (patrón S193 de MODIS) ──────────────────────
# POR QUÉ: la historia no se reprocesa de día; sin frontera, cada alerta VIIRS diurna de MIROVA anterior al encendido
# contaría como una pasada que miramos y no vimos (auditoría semanal, banco de paridad, vigilancias, evaluador común).

def _aa(monkeypatch):
    sys.path.insert(0, str(ROOT))
    import scripts.auto_audit_weekly as aa
    monkeypatch.setattr(aa, "_INICIO_DIA_VIIRS", {})
    monkeypatch.setattr(aa, "_INICIO_DIA_MODIS", {})
    return aa


def _utc(s):
    from datetime import datetime, timezone
    return datetime.fromisoformat(s).replace(tzinfo=timezone.utc)


def test_la_frontera_de_viirs_es_el_primer_record_viirs_diurno_de_la_serie(tmp_path, monkeypatch):
    aa = _aa(monkeypatch)
    # Chillán: 18:00 UTC es de día y 05:00 UTC de noche. El MODIS diurno más temprano y la noche VIIRS no cuentan.
    (tmp_path / "NevadosDeChillan.json").write_text(json.dumps({"records": [
        {"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-08 05:00"},
        {"sensor": "MODIS_TERRA", "datetime_utc": "2026-11-22 14:00"},
        {"sensor": "VIIRS_NOAA21_750", "datetime_utc": "2026-12-10 18:00"},
        {"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-09 18:30"},
    ]}), encoding="utf-8")
    assert aa.inicio_dia_viirs(str(tmp_path)) == _utc("2026-12-09T18:30:00")
    assert aa.inicio_dia_modis(str(tmp_path)) == _utc("2026-11-22T14:00:00")   # la de MODIS no cambia


def test_el_dia_de_viirs_cuenta_solo_desde_la_frontera(monkeypatch):
    from unittest.mock import patch
    import pipeline.profile as prof
    aa = _aa(monkeypatch)
    lat, lon = aa._coords_por_volcan()["NevadosDeChillan"]
    aa.fijar_inicio_dia_viirs(_utc("2026-12-09T00:00:00"))
    with patch.object(prof, "ENABLE_DAYTIME_VIIRS", True):
        for b in ("VIIRS375", "VIIRS750"):
            # alerta diurna de MIROVA de la erupción de Chillán (2026-10-27 18:54), anterior al encendido: no nos evalúa
            assert aa.es_pasada_diurna_descartada(b, lat, lon, _utc("2026-10-27T18:54:00")) is True
            # la misma hora después de la frontera sí nos evalúa (también sin zona, leída como UTC)
            assert aa.es_pasada_diurna_descartada(b, lat, lon, _utc("2026-12-10T18:54:00")) is False
            assert aa.es_pasada_diurna_descartada(b, lat, lon, _utc("2026-12-10T18:54:00").replace(tzinfo=None)) is False
            # la noche nunca se descarta
            assert aa.es_pasada_diurna_descartada(b, lat, lon, _utc("2026-10-27T05:00:00")) is False
        aa.fijar_inicio_dia_viirs(None)   # sin ningún record diurno, todo el día de VIIRS se descarta
        assert aa.es_pasada_diurna_descartada("VIIRS375", lat, lon, _utc("2026-12-10T18:54:00")) is True
    aa.fijar_inicio_dia_viirs(_utc("2026-01-01T00:00:00"))
    with patch.object(prof, "ENABLE_DAYTIME_VIIRS", False):   # con el flag apagado la frontera no abre nada
        assert aa.es_pasada_diurna_descartada("VIIRS375", lat, lon, _utc("2026-12-10T18:54:00")) is True


def test_borde_la_pasada_en_el_instante_de_la_frontera_ya_cuenta(monkeypatch):
    """Verificador de #1254 (mutante M10, `>=` por `>`): la pasada del primer record diurno es la frontera misma y
    nos evalúa."""
    from unittest.mock import patch
    import pipeline.profile as prof
    aa = _aa(monkeypatch)
    lat, lon = aa._coords_por_volcan()["NevadosDeChillan"]
    aa.fijar_inicio_dia_viirs(_utc("2026-12-10T18:54:00"))
    with patch.object(prof, "ENABLE_DAYTIME_VIIRS", True):
        assert aa.es_pasada_diurna_descartada("VIIRS375", lat, lon, _utc("2026-12-10T18:54:00")) is False
        assert aa.es_pasada_diurna_descartada("VIIRS375", lat, lon, _utc("2026-12-10T18:53:00")) is True


# ── verificador de #1254, D2 (zombi A87): con el día de VIIRS encendido, una ventana sin ningún record VIIRS diurno
# se avisa; si no, la frontera queda en None y todo el VIIRS diurno de MIROVA se descarta en silencio. ──────────────

def _recs_chillan(*filas):
    return {"NevadosDeChillan": [{"sensor": s, "datetime_utc": f} for s, f in filas]}


def test_aviso_dia_viirs_sin_records_por_sensor(monkeypatch):
    from datetime import date
    aa = _aa(monkeypatch)
    coords = {"NevadosDeChillan": aa._coords_por_volcan()["NevadosDeChillan"]}
    win, hoy, desde = ("2026-11-20", "2026-12-20"), date(2026, 12, 20), date(2026, 12, 9)
    solo_noche = _recs_chillan(("VIIRS_NOAA20", "2026-12-15 05:00"), ("VIIRS_NOAA20_750", "2026-12-15 05:00"))
    av = aa.avisos_dia_viirs_sin_records(solo_noche, win, hoy, coords, flag=True, desde=desde)
    assert len(av) == 2 and any("VIIRS375" in a for a in av) and any("VIIRS750" in a for a in av), av
    # con un record diurno de 375 (18:30 UTC en Chillán es de día), sólo queda el aviso de 750
    con_375 = _recs_chillan(("VIIRS_NOAA20", "2026-12-15 18:30"), ("VIIRS_NOAA20_750", "2026-12-15 05:00"))
    av = aa.avisos_dia_viirs_sin_records(con_375, win, hoy, coords, flag=True, desde=desde)
    assert len(av) == 1 and "VIIRS750" in av[0], av
    # un record diurno FUERA de la ventana no cuenta
    fuera = _recs_chillan(("VIIRS_NOAA20", "2026-11-01 18:30"), ("VIIRS_NOAA20_750", "2026-11-01 18:30"))
    assert len(aa.avisos_dia_viirs_sin_records(fuera, win, hoy, coords, flag=True, desde=desde)) == 2
    # con los dos sensores con día, nada
    ambos = _recs_chillan(("VIIRS_NOAA20", "2026-12-15 18:30"), ("VIIRS_NOAA21_750", "2026-12-16 18:10"))
    assert aa.avisos_dia_viirs_sin_records(ambos, win, hoy, coords, flag=True, desde=desde) == []
    # flag apagado: nada que vigilar
    assert aa.avisos_dia_viirs_sin_records(solo_noche, win, hoy, coords, flag=False, desde=desde) == []
    # los dos primeros días desde el encendido son de gracia (el NRT todavía no corrió); al tercero ya avisa
    assert aa.avisos_dia_viirs_sin_records(solo_noche, win, date(2026, 12, 10), coords, flag=True, desde=desde) == []
    assert len(aa.avisos_dia_viirs_sin_records(solo_noche, win, date(2026, 12, 11), coords, flag=True,
                                               desde=desde)) == 2


def test_el_aviso_entra_a_la_cobertura_del_audit():
    """main() lo suma a los avisos de cobertura (degradan el veredicto, como la cola sin datos)."""
    import inspect
    sys.path.insert(0, str(ROOT))
    import scripts.auto_audit_weekly as aa
    src = inspect.getsource(aa.main)
    assert "cobertura_avisos.extend(avisos_dia_viirs_sin_records(records_por_volcan, win, today" in src


# ── verificador de #1254, D1: ningún texto que el operador lee en el tablero dice que VIIRS es sólo nocturno ─────────
import re as _re

_FALSO_NOCTURNO = _re.compile(r"VIIRS[^.\n]{0,40}\b(?:sólo|solo)\s+(?:de noche|pasadas de noche|nocturn)"
                              r"|r[ée]plica es s[óo]lo nocturna|VIIRS sigue s[óo]lo de", _re.IGNORECASE)


def _lineas_visibles(texto):
    """Líneas del archivo sin los comentarios de código (`//`, `<!-- -->`, `*`), que pueden citar el texto anterior
    (marcas A113)."""
    texto = _re.sub(r"<!--.*?-->", "", texto, flags=_re.DOTALL)
    for n, l in enumerate(texto.splitlines(), 1):
        s = l.strip()
        if s.startswith(("//", "*", "/*")):
            continue
        yield n, _re.sub(r"\s//\s.*$", "", l)


def _hallazgos():
    out = []
    for f in sorted((ROOT / "frontend").glob("*.htm*")) + sorted((ROOT / "frontend").glob("*.js")):
        for n, l in _lineas_visibles(f.read_text(encoding="utf-8")):
            if _FALSO_NOCTURNO.search(l):
                out.append(f"{f.name}:{n}: {l.strip()[:120]}")
    return out


def test_ningun_texto_visible_del_tablero_dice_viirs_solo_de_noche():
    assert _hallazgos() == []


def test_control_el_guard_ve_las_frases_viejas_y_no_los_comentarios():
    for frase in ("VIIRS: sólo pasadas de noche. MODIS: también de día", "(VIIRS sigue sólo de\n  noche)",
                  "nuestra réplica es sólo nocturna; disco lleno", "así que VIIRS se procesa sólo de noche"):
        assert any(_FALSO_NOCTURNO.search(l) for _, l in _lineas_visibles(frase)), frase
    assert not any(_FALSO_NOCTURNO.search(l) for _, l in _lineas_visibles("// VIIRS sigue sólo de noche\n"
                                                                            "<!-- VIIRS: sólo pasadas de noche -->"))


def test_la_ayuda_no_fija_el_dia_de_viirs_al_9_dic():
    """Verificador de #1254, D3: el NRT rellena 7 días hacia atrás al encender, así que los records VIIRS diurnos
    empiezan antes del 9 dic; la ayuda no puede decir «desde el 9 dic»."""
    src = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8")
    i = src.index("<li><b>El día.</b>")
    li = src[i:src.index("</li>", i)]
    assert "VIIRS desde el 9 dic" not in li and "7 días anteriores" in li, li
