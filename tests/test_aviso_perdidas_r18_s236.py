# -*- coding: utf-8 -*-
"""S236: el aviso de pasadas perdidas de los preliminares no se cierra con algo sin medir.

EL FENÓMENO. Una pasada que NASA cortó sigue siendo un hueco aunque la sombra ya no la reintente: el barrido de los
domingos mira hasta 30 días atrás. Antes, al día 8 el aviso se cerraba y la pasada podía quedar sin medir en silencio
(auditoría de Codex, ronda 18: A-04, V18-A1-701, V18-A3-701 y V18-A3-702). Aprobado por Nicolás el 2026-12-24.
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
import cobertura_publicada  # noqa: E402
import vigilar_sombra_34 as VG  # noqa: E402

FMT = "%Y-%m-%dT%H:%M:%SZ"
AHORA = datetime(2026, 12, 23, 23, 30, tzinfo=timezone.utc)
RUN = "https://x/o/r/actions/runs/1"
VOLC = ("Hudson", "Lanin")


def _entrada(fecha, horas=None, plataforma="VIIRS_NOAA20", minutos=("07:12",), ahora=AHORA, desde=None):
    desde = desde or (ahora - timedelta(hours=horas))
    return {"fecha": fecha, "plataforma": plataforma, "motivo": "pasadas_no_medidas", "desde_utc": desde.strftime(FMT),
            "pasadas": [{"minuto": f"{fecha} {m}", "etapa": "descarga"} for m in minutos]}


def _armar(tmp_path, entradas=None, dias=None, ahora=AHORA):
    """Datos con las dos familias VIIRS todos los días desde el 1-nov (salvo `dias` ausentes) y la cobertura pedida."""
    datos, cob = tmp_path / "sombra_34", tmp_path / "cobertura"
    datos.mkdir(exist_ok=True); cob.mkdir(exist_ok=True)
    for v in VOLC:
        regs, d = [], datetime(2026, 11, 3, 6, 30)
        while d <= ahora.replace(tzinfo=None):
            if (v, d.date().isoformat()) not in (dias or ()):
                regs += [{"via_codigo_mirova": True, "regimen": {"perfil": "sombra_34"}, "sensor": s,
                          "datetime_utc": d.strftime("%Y-%m-%d %H:%M")}
                         for s in ("MODIS_AQUA", "VIIRS_NOAA20", "VIIRS_NOAA20_750")]
            d += timedelta(days=1)
        (datos / f"{v}.json").write_text(json.dumps({"records": regs}), encoding="utf-8")
        (cob / f"{v}.json").write_text(json.dumps({"no_medidas": (entradas or {}).get(v, []), "sin_record": []}), encoding="utf-8")
    return datos, cob


def _vigilar(tmp_path, ahora=AHORA, **k):
    return VG.vigilar(*_armar(tmp_path, ahora=ahora, **k)[:1], list(VOLC), ahora, dir_cobertura=tmp_path / "cobertura")


# ------------------------------------------------------------------------------------------ qué es pérdida
@pytest.mark.parametrize("fecha", ["2026-12-15", "2026-12-01", "2026-11-23"])
def test_lo_que_salio_de_los_8_dias_sigue_siendo_perdida_hasta_30(tmp_path, fecha):
    d = _vigilar(tmp_path, entradas={"Hudson": [_entrada(fecha, 200)]})
    assert d["veredicto"] == "PERDIDA" and [p["fecha"] for p in d["perdidas"]] == [fecha]


def test_pasados_los_30_dias_ya_no_es_pendiente(tmp_path):
    d = _vigilar(tmp_path, entradas={"Hudson": [_entrada("2026-11-22", 700)]})
    assert d["veredicto"] == "OK" and d["perdidas"] == [] and [p["fecha"] for p in d["vencidas"]] == ["2026-11-22"]


def test_anotada_con_poco_plazo_en_los_8_dias_termina_avisando(tmp_path):
    """V18-A3-701: anotada cuando al día le quedaban pocas horas en la sombra; 31 h después avisa igual."""
    d = _vigilar(tmp_path, entradas={"Hudson": [_entrada("2026-12-15", desde=AHORA - timedelta(hours=31))]})
    assert d["veredicto"] == "PERDIDA"


def test_anotada_cuando_no_alcanzara_a_cumplir_30_h_avisa_de_inmediato(tmp_path):
    """El 23-nov deja de publicarse al empezar el 24-dic: faltan 0,5 h y no habrá otra ocasión de avisar."""
    d = _vigilar(tmp_path, entradas={"Hudson": [_entrada("2026-11-23", 2)]})
    assert d["veredicto"] == "PERDIDA"
    d = _vigilar(tmp_path, entradas={"Hudson": [_entrada("2026-12-22", 2)]})
    assert d["veredicto"] == "OK" and [p["fecha"] for p in d["recientes"]] == ["2026-12-22"]


@pytest.mark.parametrize("dia,veredicto", [("2026-12-15", "PERDIDA"), ("2026-11-23", "PERDIDA"), ("2026-11-22", "OK")])
def test_un_dia_sin_viirs_no_envejece_en_silencio(tmp_path, dia, veredicto):
    assert _vigilar(tmp_path, dias={("Hudson", dia)})["veredicto"] == veredicto


def test_la_ventana_de_seguimiento_es_la_de_la_cobertura():
    assert VG.DIAS_SEGUIMIENTO == cobertura_publicada.VENTANA_DIAS


# ------------------------------------------------------------------------------------------ el aviso
def _aviso(tmp_path, previo=None, abierto=None, ahora=AHORA, **k):
    d = _vigilar(tmp_path, ahora=ahora, **k)
    return VG.componer_aviso(d, previo, previo is not None if abierto is None else abierto, RUN)


E1 = {"Hudson": [_entrada("2026-12-20", 60)]}
E2 = {"Hudson": [_entrada("2026-12-20", 60)], "Lanin": [_entrada("2026-12-21", 40)]}


def test_primer_aviso_se_crea_con_la_perdida_como_nueva(tmp_path):
    a = _aviso(tmp_path, entradas=E1)
    assert a["accion"] == "crear" and "Pérdidas nuevas: 1" in a["cuerpo"] and "Hudson" in a["cuerpo"]
    assert RUN in a["cuerpo"] and a["comentario"] is None


def test_lo_que_sigue_igual_refresca_sin_comentar(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    a = _aviso(tmp_path, previo, entradas=E1)
    assert a["accion"] == "refrescar" and a["comentario"] is None
    assert "Pérdidas nuevas: 0" in a["cuerpo"] and "Siguen pendientes: 1" in a["cuerpo"]


def test_una_perdida_nueva_comenta_solo_la_nueva(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    a = _aviso(tmp_path, previo, entradas=E2)
    assert a["accion"] == "refrescar" and "Lanin" in a["comentario"] and "Hudson" not in a["comentario"]
    assert "Pérdidas nuevas: 1" in a["cuerpo"] and "Siguen pendientes: 1" in a["cuerpo"]


def test_una_pasada_nueva_del_mismo_dia_tambien_es_nueva(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    a = _aviso(tmp_path, previo, entradas={"Hudson": [_entrada("2026-12-20", 60, minutos=("07:12", "08:54"))]})
    assert "08:54" in a["comentario"]


def test_no_se_cierra_con_una_entrada_reciente_pendiente(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    a = _aviso(tmp_path, previo, entradas={"Lanin": [_entrada("2026-12-23", 3)]})
    assert a["accion"] == "refrescar" and a["comentario"] is None and "Lanin" in a["cuerpo"]
    assert _aviso(tmp_path, entradas={"Lanin": [_entrada("2026-12-23", 3)]})["accion"] == "nada"


def test_se_cierra_al_medirse(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    a = _aviso(tmp_path, previo)
    assert a["accion"] == "cerrar" and "Medidas, o de borde, desde el aviso anterior: 1" in a["comentario"]
    assert "sin medir para siempre: 0" in a["comentario"]


def test_al_cerrar_por_30_dias_dice_que_quedo_sin_medir(tmp_path):
    """Se acumula: lo que venció antes, mientras había otras pendientes, también sale en el comentario de cierre."""
    e = {"Hudson": [_entrada("2026-11-23", 500)], "Lanin": [_entrada("2026-11-24", 500, "MODIS_AQUA")]}
    a = _aviso(tmp_path, entradas=e)
    uno = _aviso(tmp_path, a["cuerpo"], ahora=AHORA + timedelta(days=1), entradas=e)
    assert uno["accion"] == "refrescar" and "Hudson" in uno["comentario"] and "para siempre: 1" in uno["cuerpo"]
    dos = _aviso(tmp_path, uno["cuerpo"], ahora=AHORA + timedelta(days=2), entradas=e)
    assert dos["accion"] == "cerrar" and "para siempre: 2" in dos["comentario"]
    assert "Hudson VIIRS_NOAA20 2026-11-23" in dos["comentario"] and "Lanin MODIS_AQUA 2026-11-24" in dos["comentario"]


def test_un_volcan_que_no_se_puede_leer_no_cuenta_como_medido(tmp_path):
    previo = _aviso(tmp_path, dias={("Hudson", "2026-12-15")})["cuerpo"]
    datos, cob = _armar(tmp_path, dias={("Hudson", "2026-12-15")})
    (datos / "Hudson.json").write_text("{", encoding="utf-8")
    d = VG.vigilar(datos, list(VOLC), AHORA, dir_cobertura=cob)
    a = VG.componer_aviso(d, previo, True, RUN)
    assert d["veredicto"] == "CIEGA" and a["accion"] == "refrescar" and "2026-12-15" in a["cuerpo"]


def test_el_cuerpo_cabe_en_un_issue_y_recuerda_todo(tmp_path):
    """V18-A3-702: corte de 30 días en 42 volcanes. El texto se recorta y enlaza la corrida; el estado no se pierde."""
    plats = ("MODIS_AQUA", "MODIS_TERRA", "VIIRS_NOAA20", "VIIRS_NOAA20_750", "VIIRS_NOAA21", "VIIRS_NOAA21_750", "X")
    perd = [{"volcano": f"Volcan{v}", "plataforma": p, "fecha": f"2026-12-{f:02d}", "motivo": "pasadas_no_medidas",
             "pasadas": [f"2026-12-{f:02d} 0{h}:{v:02d}" for h in range(4)], "desde_utc": "2026-12-01T00:00:00Z"}
            for v in range(42) for p in plats for f in range(1, 23)]
    d = {"veredicto": "PERDIDA", "ahora": AHORA.strftime(FMT), "perdidas": perd, "recientes": [], "vencidas": [],
         "sin_comprobar": []}
    a = VG.componer_aviso(d, None, False, RUN)
    assert len(a["cuerpo"]) <= 60000 and RUN in a["cuerpo"] and "más" in a["cuerpo"]
    b = VG.componer_aviso(d, a["cuerpo"], True, RUN)
    assert b["comentario"] is None and f"Siguen pendientes: {len(perd)}" in b["cuerpo"] and len(b["cuerpo"]) <= 60000


# ------------------------------------------------------------------------------------------ el paso real
_GH = """#!/usr/bin/env bash
case "$1 $2" in
  "issue list") if [ -f "$GH_DIR/abierto.md" ]; then case "$*" in *"pasadas perdidas"*) echo 7;; esac; fi ;;
  "issue view") cat "$GH_DIR/abierto.md" ;;
  *) echo "$1 $2 $3" >> "$GH_DIR/log"
     while [ $# -gt 0 ]; do
       case "$1" in
         --body-file) cp "$2" "$GH_DIR/nuevo.md"; shift ;;
         --body|--comment) printf '%s' "$2" > "$GH_DIR/texto.md"; shift ;;
       esac
       shift
     done ;;
esac
"""


def _paso_real(tmp_path, veredicto, abierto=None):
    bash = shutil.which("bash")
    if bash is None:
        pytest.skip("sin bash")
    pasos = yaml.safe_load((ROOT / ".github/workflows/vigilancia-sombra-34.yml").read_text(encoding="utf-8"))
    run = next(p for p in pasos["jobs"]["vigilar"]["steps"] if p.get("name") == "Open issue")["run"]
    gh, bin_, rt = tmp_path / "gh", tmp_path / "bin", tmp_path / "rt"
    for x in (gh, bin_, rt):
        shutil.rmtree(x, ignore_errors=True); x.mkdir()
    (bin_ / "gh").write_text(_GH, encoding="utf-8", newline="\n")
    os.chmod(bin_ / "gh", 0o755)
    if abierto is not None:
        (gh / "abierto.md").write_text(abierto, encoding="utf-8")
    (rt / "veredicto.json").write_text(json.dumps(veredicto), encoding="utf-8")
    (rt / "detalle.txt").write_text("x" * 90000, encoding="utf-8")
    (tmp_path / "issue.sh").write_text(run, encoding="utf-8", newline="\n")
    env = dict(os.environ, RUNNER_TEMP=rt.as_posix(), GH_DIR=gh.as_posix(), GITHUB_SERVER_URL="https://x",
               GITHUB_REPOSITORY="o/r", GITHUB_RUN_ID="1", PYTHONIOENCODING="utf-8", OUTCOME="failure",
               PATH=os.pathsep.join([str(bin_), os.path.dirname(sys.executable), os.environ.get("PATH", "")]))
    r = subprocess.run([bash, "-e", (tmp_path / "issue.sh").as_posix()], cwd=ROOT, env=env, capture_output=True,
                       text=True, encoding="utf-8")
    assert r.returncode == 0, r.stdout + r.stderr
    leer = lambda n: (gh / n).read_text(encoding="utf-8") if (gh / n).exists() else ""
    return leer("log").split("\n")[:-1], leer("nuevo.md"), leer("texto.md")


def test_paso_real_crea_refresca_comenta_y_cierra(tmp_path):
    (tmp_path / "v").mkdir()
    v1 = _vigilar(tmp_path / "v", entradas=E1)
    log, cuerpo, _ = _paso_real(tmp_path, v1)
    assert log == ["issue create --title"] and "Hudson" in cuerpo
    log, cuerpo2, _ = _paso_real(tmp_path, v1, abierto=cuerpo)
    assert log == ["issue edit 7"] and "Siguen pendientes: 1" in cuerpo2
    log, _, texto = _paso_real(tmp_path, _vigilar(tmp_path / "v", entradas=E2), abierto=cuerpo)
    assert log == ["issue comment 7", "issue edit 7"] and "Lanin" in texto   # el comentario va primero (H6)
    log, _, texto = _paso_real(tmp_path, _vigilar(tmp_path / "v"), abierto=cuerpo)
    assert log == ["issue close 7"] and "para siempre" in texto


def test_paso_real_la_vigilancia_ciega_no_tapa_una_perdida(tmp_path):
    (tmp_path / "v").mkdir()
    v = _vigilar(tmp_path / "v", entradas=E1)
    v["veredicto"] = "CIEGA"
    log, _, _ = _paso_real(tmp_path, v)
    assert log == ["issue create --title", "issue create --title"]


def test_paso_real_la_vigilancia_ciega_recorta_su_cuerpo(tmp_path):
    (tmp_path / "v").mkdir()
    v = _vigilar(tmp_path / "v")
    v["veredicto"] = "CIEGA"
    log, _, texto = _paso_real(tmp_path, v)
    assert log == ["issue create --title"] and len(texto) <= 60000 and "actions/runs/1" in texto


# ------------------------------------------------------------------------------------------ propuestas del verificador
@pytest.mark.parametrize("muda,otra", [("VIIRS_NOAA20", "VIIRS750"), ("VIIRS_NOAA20_750", "VIIRS375")])
def test_los_dias_de_una_familia_muda_los_dice_la_vigilancia_ciega_y_no_este_aviso(tmp_path, muda, otra):
    """Una familia callada hace 5 días ya abre el issue de vigilancia ciega; aquí sólo cuenta el día de la otra familia."""
    datos, cob = _armar(tmp_path)
    p = datos / "Hudson.json"
    regs = [r for r in json.loads(p.read_text(encoding="utf-8"))["records"]
            if not (r["sensor"] == muda and r["datetime_utc"] >= "2026-12-19")
            and not (r["sensor"] != muda and r["datetime_utc"].startswith("2026-12-10"))]
    p.write_text(json.dumps({"records": regs}), encoding="utf-8")
    d = VG.vigilar(datos, list(VOLC), AHORA, dir_cobertura=cob)
    assert d["veredicto"] == "CIEGA"
    assert [(x["plataforma"], x["fecha"]) for x in d["perdidas"]] == [(otra, "2026-12-10")]
    assert d["sin_comprobar"] == [["Hudson", VG.familia(muda)]]


def test_una_cobertura_ilegible_no_cuenta_como_medida(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    datos, cob = _armar(tmp_path, entradas=E1)
    (cob / "Hudson.json").write_text("{", encoding="utf-8")
    a = VG.componer_aviso(VG.vigilar(datos, list(VOLC), AHORA, dir_cobertura=cob), previo, True, RUN)
    assert a["accion"] == "refrescar" and "Hudson VIIRS_NOAA20 2026-12-20" in a["cuerpo"]
    assert _aviso(tmp_path, a["cuerpo"], entradas=E1)["comentario"] is None      # al volver a leerse no es «nueva»


def test_una_matriz_ilegible_no_cierra_el_aviso(tmp_path):
    previo = _aviso(tmp_path, entradas=E1)["cuerpo"]
    datos, cob = _armar(tmp_path, entradas=E1)
    a = VG.componer_aviso(VG.vigilar(datos, [], AHORA, dir_cobertura=cob), previo, True, RUN)
    assert a["accion"] == "refrescar" and "2026-12-20" in a["cuerpo"]


def test_una_pasada_sin_minuto_no_tumba_la_vigilancia(tmp_path, capsys):
    """cobertura_publicada publica `minuto: null` cuando la falla es agregada (sin_geolocalizacion, «N de M L1B»)."""
    datos, cob = _armar(tmp_path, entradas=E1)
    e = E1["Hudson"][0]
    (cob / "Hudson.json").write_text(json.dumps({"no_medidas": [{**e, "pasadas": [{"minuto": None, "etapa": "x"}]}], "sin_record": []}),
                                     encoding="utf-8")
    wf = tmp_path / "m.yml"
    wf.write_text(json.dumps({"jobs": {"process": {"strategy": {"matrix": {"volcano": list(VOLC)}}}}}), encoding="utf-8")
    sal = tmp_path / "v.json"
    assert VG.main(["--dir", str(datos), "--cobertura", str(cob), "--workflow", str(wf), "--ahora", AHORA.strftime(FMT),
                    "--salida", str(sal)]) == 1
    assert json.loads(sal.read_text(encoding="utf-8"))["veredicto"] == "PERDIDA"


def test_dos_dias_ciegos_seguidos_no_cierran_ni_olvidan(tmp_path):
    falta = {("Hudson", "2026-12-15")}
    cuerpo = _aviso(tmp_path, dias=falta)["cuerpo"]
    datos, cob = _armar(tmp_path, dias=falta)
    (datos / "Hudson.json").write_text("{", encoding="utf-8")
    for _ in range(3):
        a = VG.componer_aviso(VG.vigilar(datos, list(VOLC), AHORA, dir_cobertura=cob), cuerpo, True, RUN)
        assert a["accion"] == "refrescar" and "2026-12-15" in a["cuerpo"]
        cuerpo = a["cuerpo"]


def test_medida_en_su_dia_30_se_dice_medida(tmp_path):
    previo = _aviso(tmp_path, entradas={"Hudson": [_entrada("2026-11-23", 500)]})["cuerpo"]
    a = _aviso(tmp_path, previo)
    assert a["accion"] == "cerrar" and "Medidas, o de borde, desde el aviso anterior: 1" in a["comentario"]
