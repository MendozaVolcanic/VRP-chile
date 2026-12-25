# -*- coding: utf-8 -*-
"""S237 (aprobado por Nicolás el 2026-12-25): aviso de pasada no medida más de 30 h para los 11 volcanes con MIROVA.

EL FENÓMENO. En los 11, casi todo lo que pasó de 30 h sin medirse en diciembre de 2026 no era una pérdida: el satélite
pasó de lado, o el volcán quedó en la juntura de dos archivos y lo midió el vecino. Avisar por eso enseña a no leer el
aviso. Y al revés: un insumo ausente, congelado o a medias no puede leerse como «todo medido».
"""
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import vigilar_sombra_34 as VG  # noqa: E402

FMT = "%Y-%m-%dT%H:%M:%SZ"
AHORA = datetime(2026, 12, 20, 23, 30, tzinfo=timezone.utc)
D, P = "2026-12-18", "VIIRS_NOAA21"
M = D + " 06:54"
V = "Llaima"


def _iso(horas):
    return (AHORA - timedelta(hours=horas)).strftime(FMT)


def _falla(minutos=(M,), horas=40, plataforma=P, motivo="pasadas_no_medidas"):
    return {"fecha": D, "plataforma": plataforma, "motivo": motivo, "desde_utc": _iso(horas),
            "pasadas": [{"minuto": m, "etapa": "descarga"} for m in minutos]}


def _sin(motivo, horas=40, minuto=M, plataforma=P):
    return {"minuto": minuto, "plataforma": plataforma, "motivo": motivo, "desde_utc": _iso(horas)}


def _rec(minuto, sensor=P, vacio=None):
    return {"sensor": sensor, "datetime_utc": minuto, "diag_codigo_mirova": {"motivo_vacio": vacio}}


def _armar(tmp, no_medidas=(), sin_record=(), records=(), **cob):
    datos, c = tmp / "mirova_equivalent", tmp / "cobertura"
    datos.mkdir(exist_ok=True); c.mkdir(exist_ok=True)
    (datos / f"{V}.json").write_text(json.dumps({"records": [_rec("2026-12-01 05:00"), *records]}), encoding="utf-8")
    d = {"actualizado_utc": _iso(3), "no_medidas": no_medidas, "sin_record": sin_record, **cob}
    (c / f"{V}.json").write_text(json.dumps({k: v for k, v in d.items() if v != "FALTA"}), encoding="utf-8")
    return datos, c


def _vig(tmp, **k):
    datos, c = _armar(tmp, **k)
    return VG.vigilar_11(datos, [V], AHORA, c)


def _claves(d, cual="perdidas"):
    return [(x["plataforma"], x["fecha"], x["pasadas"]) for x in d[cual]]


# ── qué avisa ───────────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("k", [{"no_medidas": [_falla()]}, {"sin_record": [_sin("otro")]},
                               {"sin_record": [_sin("sin_explicacion")]}])
def test_mas_de_30_h_sin_medir_avisa_y_menos_no(tmp_path, k):
    d = _vig(tmp_path, **k)
    assert d["veredicto"] == "PERDIDA" and _claves(d) == [(P, D, [M])]
    joven = {n: [{**x, "desde_utc": _iso(29)} for x in xs] for n, xs in k.items()}
    d = _vig(tmp_path, **joven)
    assert d["veredicto"] == "OK" and _claves(d, "recientes") == [(P, D, [M])]


@pytest.mark.parametrize("motivo,horas", [("borde", 40), ("borde", 500), ("sin_juicio", 40), ("sin_juicio", 191)])
def test_el_satelite_paso_de_lado_no_avisa(tmp_path, motivo, horas):
    d = _vig(tmp_path, sin_record=[_sin(motivo, horas)])
    assert d["veredicto"] == "OK" and d["recientes"] == []


def test_una_sin_juicio_que_nadie_volvio_a_leer_en_8_dias_avisa(tmp_path):
    """El 2026-12-25 había 34, y 7 ya salían de los 8 días del NRT: las relee el barrido del domingo o avisan."""
    d = _vig(tmp_path, sin_record=[_sin("sin_juicio", 193)])
    assert _claves(d) == [(P, D, [M])] and "sin saber por qué" in d["perdidas"][0]["motivo"]
    assert _vig(tmp_path, sin_record=[_sin("sin_juicio", 193)], records=[_rec(D + " 07:00")])["veredicto"] == "OK"


def test_un_motivo_desconocido_avisa(tmp_path):
    assert _vig(tmp_path, sin_record=[_sin("motivo_nuevo")])["veredicto"] == "PERDIDA"


def test_varias_del_mismo_dia_van_en_una_entrada_con_la_hora_mas_vieja(tmp_path):
    otra = D + " 08:36"
    d = _vig(tmp_path, no_medidas=[_falla(horas=35)], sin_record=[_sin("otro", 50, otra)])
    assert _claves(d) == [(P, D, [M, otra])] and d["perdidas"][0]["desde_utc"] == _iso(50)


def test_cada_pasada_cuenta_sus_30_h_desde_su_propia_hora(tmp_path):
    """Verificador de #1440: la hora de no_medidas es del día; una pasada que falla hoy no hereda la de otra más vieja."""
    otra, k = D + " 08:36", {"no_medidas": [_falla((M, D + " 08:36"), horas=60)]}
    d = _vig(tmp_path, **k, primera_hora={P: {M: _iso(60), otra: _iso(4)}})
    assert _claves(d) == [(P, D, [M])] and _claves(d, "recientes") == [(P, D, [otra])]
    assert _claves(_vig(tmp_path, **k)) == [(P, D, [M, otra])]           # cobertura anterior a S237: la del día
    assert _vig(tmp_path, **k, primera_hora={P: {M: "x"}})["perdidas"][0]["plataforma"] is None


def test_pasados_30_dias_es_vencida(tmp_path):
    d = _vig(tmp_path, sin_record=[_sin("otro", 500, "2026-11-19 06:54")])
    assert d["veredicto"] == "OK" and len(d["vencidas"]) == 1


# ── el gránulo vecino ───────────────────────────────────────────────────────────────────────────────────────────────

FUENTES = [lambda m, p: {"no_medidas": [_falla((m,), plataforma=p)]}, lambda m, p: {"sin_record": [_sin("otro", minuto=m, plataforma=p)]}]


@pytest.mark.parametrize("fuente", FUENTES)
@pytest.mark.parametrize("vecino,sensor,vacio,avisa", [
    (D + " 07:00", P, None, False), (D + " 06:48", P, None, False), (D + " 07:04", P, None, False),
    (D + " 07:05", P, None, True),                        # a 11 minutos ya no es el vecino
    (D + " 07:00", "VIIRS_NOAA20", None, True),           # otro satélite
    (D + " 07:00", P + "_750", None, True),               # el vecino de 750 m no dice nada del de 375
    (D + " 07:00", P, "sunglint", False), (D + " 07:00", P, "escena_invalida", True),
    (D + " 07:00", P, "sin_radiancia_valida", True)])
def test_medida_con_el_granulo_vecino(tmp_path, fuente, vecino, sensor, vacio, avisa):
    d = _vig(tmp_path, **fuente(M, P), records=[_rec(vecino, sensor, vacio)])
    assert (d["veredicto"] == "PERDIDA") is avisa


def test_en_750_el_vecino_vale_solo_si_su_375_vio_el_crater(tmp_path):
    p, m = P + "_750", D + " 07:00"
    k = {"sin_record": [_sin("otro", plataforma=p)]}
    assert _vig(tmp_path, **k, records=[_rec(m, p)])["veredicto"] == "PERDIDA"
    assert _vig(tmp_path, **k, records=[_rec(m, p), _rec(m, P)])["veredicto"] == "OK"


@pytest.mark.parametrize("plataforma,marcado", [(P, P), (P + "_750", P), (P + "_750", P + "_750")])
def test_un_vecino_que_vio_solo_parte_del_crater_no_excusa(tmp_path, plataforma, marcado):
    """Verificador de #1442: el píxel más cercano al cráter cae en la orilla del vecino; la pasada perdida era la que lo
    veía entero (real: Villarrica 2026-09-20 12:15 excusaba la de 12:10)."""
    m = D + " 07:00"
    recs = [_rec(m, s) for s in {P, plataforma}]
    k = {"sin_record": [_sin("otro", plataforma=plataforma)]}
    assert _vig(tmp_path, **k, records=recs)["veredicto"] == "OK"
    for r in recs:
        r["diag_codigo_mirova"]["crater_sin_posicion"] = r["sensor"] == marcado
    assert _vig(tmp_path, **k, records=recs)["veredicto"] == "PERDIDA"


def test_cada_pasada_lleva_su_propio_motivo_aunque_sean_del_mismo_dia(tmp_path):
    d = _vig(tmp_path, sin_record=[_sin("sin_explicacion"), _sin("otro", 5, D + " 08:36")])
    lineas = VG.componer_aviso(d, None, False, "RUN")["cuerpo"].split("\n")
    vieja, nueva = (next(x for x in lineas if h in x) for h in ("06:54", "08:36"))
    assert "no quedó rastro" in vieja and "no dejó record" in nueva


def test_solo_se_quita_la_pasada_que_midio_el_vecino(tmp_path):
    otra = D + " 08:36"
    d = _vig(tmp_path, no_medidas=[_falla((M, otra))], records=[_rec(D + " 07:00")])
    assert _claves(d) == [(P, D, [otra])]


def test_el_vecino_no_tapa_una_busqueda_que_nunca_respondio(tmp_path):
    """Verificador de #1442: medir una pasada no contesta la búsqueda del día, que pudo tener otras."""
    d = _vig(tmp_path, no_medidas=[_falla(motivo="busqueda_fallida")], records=[_rec(D + " 07:00")])
    assert _claves(d) == [(P, D, [])] and "búsqueda" in d["perdidas"][0]["motivo"]


def test_busqueda_caida_o_falla_sin_minuto_avisan(tmp_path):
    assert _claves(_vig(tmp_path, no_medidas=[_falla((), motivo="busqueda_fallida")])) == [(P, D, [])]
    assert _claves(_vig(tmp_path, no_medidas=[_falla((None,))])) == [(P, D, [None])]


# ── ¿qué diría con su insumo vacío, congelado o incompleto? Nunca «todo medido» ─────────────────────────────────────

@pytest.mark.parametrize("cob", [
    {"sin_record": "FALTA"}, {"sin_record": None}, {"no_medidas": "FALTA"}, {"actualizado_utc": "FALTA"},
    {"actualizado_utc": "ayer"}, {"actualizado_utc": _iso(49)}, {"sin_record": [{"minuto": M}]},
    {"sin_record": [{**_sin("otro"), "desde_utc": None}]}, {"sin_record": [{**_sin("otro"), "minuto": "x"}]}])
def test_cobertura_a_medias_o_congelada_avisa(tmp_path, cob):
    d = _vig(tmp_path, **cob)
    assert d["veredicto"] == "PERDIDA" and d["perdidas"][0]["plataforma"] is None


def test_control_cobertura_sana_y_al_dia(tmp_path):
    assert _vig(tmp_path)["veredicto"] == "OK" and _vig(tmp_path, actualizado_utc=_iso(47))["veredicto"] == "OK"


@pytest.mark.parametrize("cual,texto", [(c, t) for c in (0, 1) for t in (None, "", "{", "[]", "null", "{}")] + [(0, '{"records": []}')])
def test_archivo_ausente_vacio_o_cortado_avisa(tmp_path, cual, texto):
    datos, c = _armar(tmp_path)
    ruta = (datos, c)[cual] / f"{V}.json"
    ruta.unlink() if texto is None else ruta.write_text(texto, encoding="utf-8")
    d = VG.vigilar_11(datos, [V], AHORA, c)
    assert d["veredicto"] == "PERDIDA" and d["perdidas"][0]["volcano"] == V


def test_sin_volcanes_avisa(tmp_path):
    datos, c = _armar(tmp_path)
    d = VG.vigilar_11(datos, [], AHORA, c)
    assert d["veredicto"] == "PERDIDA" and "nrt.yml" in VG.componer_aviso(d, None, False, "RUN")["cuerpo"]


def test_un_insumo_que_se_rompe_no_cierra_el_aviso(tmp_path):
    previo = VG.componer_aviso(_vig(tmp_path, sin_record=[_sin("otro")]), None, False, "RUN")["cuerpo"]
    a = VG.componer_aviso(_vig(tmp_path, sin_record=[_sin("otro")], actualizado_utc=_iso(60)), previo, True, "RUN")
    assert a["accion"] == "refrescar" and f"{V} {P} {D}" in a["cuerpo"]
    a = VG.componer_aviso(_vig(tmp_path, sin_record=[_sin("borde")]), previo, True, "RUN")
    assert a["accion"] == "cerrar" and "Medidas, o de borde, desde el aviso anterior: 1" in a["comentario"]


# ── el texto y el flujo real ────────────────────────────────────────────────────────────────────────────────────────

def test_el_texto_dice_de_quien_habla(tmp_path):
    c = VG.componer_aviso(_vig(tmp_path, sin_record=[_sin("sin_explicacion")]), None, False, "RUN")["cuerpo"]
    assert "11 volcanes con MIROVA" in c and "sombra" not in c and "NASA la ofreció y no quedó rastro" in c and "06:54" in c


def _trabajo():
    return yaml.safe_load((ROOT / ".github/workflows/vigilancia-sombra-34.yml").read_text(encoding="utf-8"))["jobs"]["vigilar-11"]


def _paso(nombre):
    return next(p for p in _trabajo()["steps"] if p.get("name") == nombre)


def test_el_trabajo_no_depende_del_otro_y_mira_los_11():
    assert "needs" not in _trabajo() and _paso("Vigilancia de los 11")["continue-on-error"] is True
    assert _paso("Open issue")["if"] == "always()"
    assert len(VG.volcanes_de_la_matriz(ROOT / ".github/workflows/nrt.yml")) == 11
    run = _paso("Vigilancia de los 11")["run"]
    for x in ("--grupo 11", "--dir data/mirova_equivalent", "--cobertura data/cobertura", ".github/workflows/nrt.yml"):
        assert x in run


def test_main_con_el_grupo_11(tmp_path, capsys):
    datos, c = _armar(tmp_path, sin_record=[_sin("otro")])
    wf, sal = tmp_path / "m.yml", tmp_path / "v.json"
    wf.write_text(json.dumps({"jobs": {"process": {"strategy": {"matrix": {"volcano": [V]}}}}}), encoding="utf-8")
    args = ["--grupo", "11", "--dir", str(datos), "--cobertura", str(c), "--workflow", str(wf), "--ahora", AHORA.strftime(FMT),
            "--salida", str(sal)]
    assert VG.main(args) == 1 and json.loads(sal.read_text(encoding="utf-8"))["grupo"] == "11"
    assert "PERDIDA: 1 volcanes con MIROVA" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        VG.main(["--grupo", "11", "--dir", str(datos), "--workflow", str(wf)])


_GH = """#!/usr/bin/env bash
case "$1 $2" in
  "issue list") if [ -f "$GH_DIR/abierto.md" ]; then case "$PREFIJO" in "Los 11 con MIROVA: pasadas sin medir") echo 7;; esac; fi ;;
  "issue view") cat "$GH_DIR/abierto.md" ;;
  *) echo "$1 $2 $3 $4" >> "$GH_DIR/log"
     while [ $# -gt 0 ]; do case "$1" in --body-file) cp "$2" "$GH_DIR/nuevo.md";; esac; shift; done ;;
esac
"""


def _correr(tmp, veredicto, abierto=None):
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("sin bash")
    gh, bin_, rt = tmp / "gh", tmp / "bin", tmp / "rt"
    for x in (gh, bin_, rt):
        shutil.rmtree(x, ignore_errors=True); x.mkdir()
    (bin_ / "gh").write_text(_GH, encoding="utf-8", newline="\n"); os.chmod(bin_ / "gh", 0o755)
    if abierto is not None:
        (gh / "abierto.md").write_text(abierto, encoding="utf-8")
    if veredicto is not None:
        (rt / "veredicto.json").write_text(json.dumps(veredicto), encoding="utf-8")
    (tmp / "issue.sh").write_text(_paso("Open issue")["run"], encoding="utf-8", newline="\n")
    env = dict(os.environ, RUNNER_TEMP=rt.as_posix(), GH_DIR=gh.as_posix(), GITHUB_SERVER_URL="https://x",
               GITHUB_REPOSITORY="o/r", GITHUB_RUN_ID="1", PYTHONIOENCODING="utf-8",
               PATH=os.pathsep.join([str(bin_), os.path.dirname(sys.executable), os.environ.get("PATH", "")]))
    r = subprocess.run([bash, "-e", (tmp / "issue.sh").as_posix()], cwd=ROOT, env=env, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    leer = lambda n: (gh / n).read_text(encoding="utf-8") if (gh / n).exists() else ""
    return [x[:52] for x in leer("log").split("\n")[:-1]], leer("nuevo.md")


def test_paso_real_crea_refresca_cierra_y_dice_si_no_corrio(tmp_path):
    v = _vig(tmp_path, sin_record=[_sin("otro")])
    log, cuerpo = _correr(tmp_path, v)
    assert log == ["issue create --title Los 11 con MIROVA: pasadas sin medir"[:52]] and "06:54" in cuerpo
    assert _correr(tmp_path, v, cuerpo)[0] == ["issue edit 7 --body-file"]
    sano = _vig(tmp_path)
    assert _correr(tmp_path, sano, cuerpo)[0] == ["issue close 7 --comment"]
    assert _correr(tmp_path, sano)[0] == []
    assert _correr(tmp_path, None)[0] == ["issue create --title Los 11 con MIROVA: la vigilancia de pasadas fallo"[:52]]
