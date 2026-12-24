# -*- coding: utf-8 -*-
"""S235 (auditoría externa con Codex, ronda 18, A-02 y A-04; confirmados por un verificador limpio).

POR QUÉ. La alarma de los preliminares mira data/cobertura/. (A-02) Si un volcán commiteó sus datos pero su
cobertura.json faltaba o venía cortado, el publicador terminaba en verde y ese volcán conservaba la cobertura anterior:
una pasada que no se pudo bajar seguía viéndose como una noche sin anomalía. (A-04) Lo que sale de la ventana de 8 días
sin medirse lo recupera sólo barrido-huecos.yml, un cron semanal de GitHub que nadie vigilaba.

QUÉ EXIGE. (1) Falta o es ilegible la cobertura de un volcán que commiteó: código distinto de 0, el volcán nombrado, y los
demás se publican igual. (2) Un volcán cuyo pipeline cayó se nombra en un aviso, sin cambiar el código (su corrida ya
quedó roja en la sombra). (3) barrido-huecos.yml está en VIGILADOS_CADENCIA con 192 h."""
import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parents[1]
AHORA = "2026-12-24T12:00:00Z"


def _cob(volcan):
    return {"generado_utc": "2026-12-24T11:00:00Z", "fallas": [], "incidencias": [],
            "busquedas": [{"volcan": volcan, "fecha": "2026-12-23", "plataforma": "VIIRS_NOAA20", "ok": False,
                           "utc": "2026-12-24T11:00:00Z"}]}


def _job(volcan, commit="success", correr="success"):
    return json.dumps({"name": f"process ({volcan})", "steps": [{"name": "Correr la sombra", "conclusion": correr},
                                                                {"name": "Commit sombra data", "conclusion": commit}]})


@pytest.fixture()
def correr(tmp_path, capsys):
    raiz, art = tmp_path / "repo", tmp_path / "artefactos"
    for d in ("sombra_34", "cobertura"):
        (raiz / "data" / d).mkdir(parents=True)

    def _correr(contenidos, jobs):
        """contenidos: {volcán: texto del cobertura.json, o None si el artefacto no lo trae}."""
        for v, texto in contenidos.items():
            (raiz / "data" / "sombra_34" / f"{v}.json").write_text('{"records": []}', encoding="utf-8")
            d = art / f"sombra34-{v}-intento-1"
            d.mkdir(parents=True)
            (d / "pipeline.log").write_text("x", encoding="utf-8")
            if texto is not None:
                (d / "cobertura.json").write_text(texto, encoding="utf-8")
        (tmp_path / "jobs.jsonl").write_text("\n".join(jobs) + "\n", encoding="utf-8")
        sys.path.insert(0, str(RAIZ / "scripts"))
        try:
            mod = importlib.reload(importlib.import_module("cobertura_sombra_34"))
        finally:
            sys.path.pop(0)
        rc = mod.main(["--jobs", str(tmp_path / "jobs.jsonl"), "--artefactos", str(art), "--raiz", str(raiz),
                       "--lista", str(tmp_path / "publicados.txt"), "--ahora", AHORA])
        return (rc, capsys.readouterr().out, (tmp_path / "publicados.txt").read_text(encoding="utf-8").split(),
                sorted(p.stem for p in (raiz / "data" / "cobertura").glob("*.json")))
    return _correr


def test_control_todas_legibles_es_verde(correr):
    rc, _, lista, escritos = correr({"Antuco": json.dumps(_cob("Antuco")), "Fui": json.dumps(_cob("Fui"))},
                                    [_job("Antuco"), _job("Fui")])
    assert rc == 0 and lista == escritos == ["Antuco", "Fui"]


@pytest.mark.parametrize("texto", [None, "", '{"generado_utc": "2026-12-24T11:', "[]", "{}", '{"busquedas": null}'],
                         ids=["ausente", "vacio", "cortado", "lista", "sin_claves", "busquedas_nulas"])
def test_commiteado_sin_cobertura_legible_sale_rojo_y_publica_el_resto(correr, texto):
    rc, salida, lista, escritos = correr({"Antuco": texto, "Fui": json.dumps(_cob("Fui"))}, [_job("Antuco"), _job("Fui")])
    assert rc == 1, salida
    assert "Antuco" in salida.splitlines()[-1], salida           # el resumen nombra al que falta
    assert lista == escritos == ["Fui"], (lista, escritos)       # el commit del resto no se pierde


def test_pipeline_caido_se_nombra_sin_cambiar_el_codigo(correr):
    rc, salida, lista, _ = correr({"Antuco": None, "Fui": json.dumps(_cob("Fui"))},
                                  [_job("Antuco", commit="skipped", correr="failure"), _job("Fui")])
    aviso = [ln for ln in salida.splitlines() if ln.startswith("::warning")]
    assert rc == 0 and lista == ["Fui"]
    assert len(aviso) == 1 and "Antuco" in aviso[0] and "Fui" not in aviso[0], salida


def test_el_barrido_semanal_de_huecos_esta_vigilado():
    js = ("const M=require('./scripts/nrt_monitor_decision.js');"
          "const v=M.VIGILADOS_CADENCIA.find(x=>x.wf==='barrido-huecos.yml');"
          "const h=n=>[{event:'schedule',head_branch:'main',status:'completed',conclusion:'success',created_at:"
          "new Date(Date.parse('%s')-n*3.6e6).toISOString()}];"
          "const d=n=>M.decidirCadencia(h(n),Date.parse('%s'),v.maxHoras,v.eventos,undefined,v.conclusiones).accion;"
          "console.log(JSON.stringify([v.maxHoras,d(176),d(193)]))" % (AHORA, AHORA))
    r = subprocess.run(["node", "-e", js], cwd=RAIZ, capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr[-400:]
    # 176 h: el mayor hueco entre corridas programadas hasta el 2026-12-20 fue 175,1 h y no debe avisar.
    assert json.loads(r.stdout) == [192, "ok", "alerta"]
