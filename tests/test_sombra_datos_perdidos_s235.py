# -*- coding: utf-8 -*-
"""S235: la alarma de la sombra de los 34 mira datos perdidos, no el color de la corrida.

EL FENÓMENO. La sombra mide 42 volcanes en trabajos separados. Si a uno se le corta una descarga de NASA, su trabajo
queda rojo y con él la corrida entera, aunque los otros 41 midieran. Del 20 al 23-dic-2026 hubo cinco corridas rojas
seguidas (1 a 9 volcanes de 42) y el aviso «sin corrida verde en 26 h» (#1396) quedó abierto, pero cada pasada
pendiente se midió en la corrida siguiente: del 6 al 23-dic ninguna duró más de 20 h publicada como no medida.

LA REGLA. (a) nrt-monitor: la corrida diaria cuenta si terminó verde o si terminó roja con menos de la mitad de sus
volcanes caídos. Media matriz caída es una causa común (token, dependencia, NASA) y sigue alertando a las 26 h.
(b) vigilancia-sombra-34: una pasada publicada como no medida (data/cobertura/<volcán>.json, `desde_utc`) hace más de
30 h ya resistió al menos un reintento: abre el issue de pasadas perdidas.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main caen las pruebas de las dos
partes. (2) ¿Y si no hubiera nada que encontrar? Con las corridas reales del 20 al 23-dic y sin pendientes viejos, no avisa.
"""
import json
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import vigilar_sombra_34 as VG  # noqa: E402

JS = ROOT / "scripts" / "nrt_monitor_decision.js"
WF = ROOT / ".github" / "workflows" / "sombra-34.yml"
FMT = "%Y-%m-%dT%H:%M:%SZ"
NOMBRE = "Sombra de los 34"
ALTA = "2026-11-03T00:00:00Z"
AHORA = datetime(2026, 12, 23, 12, 30, tzinfo=timezone.utc)


# ------------------------------------------------------------------------------------------ (a) el monitor
def _decidir(runs, ahora=AHORA):
    codigo = "const M = require(%s); console.log(JSON.stringify(M.decidirSombra34(%s, Date.parse(%s), %s)));" % (
        json.dumps(str(JS)), json.dumps(runs), json.dumps(ahora.strftime(FMT)), json.dumps(ALTA))
    return json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True, encoding="utf-8").stdout)


def _run(creada, conclusion, caidos=None, total=42, **k):
    r = {"created_at": creada, "conclusion": conclusion, "event": "workflow_dispatch", "status": "completed",
         "head_branch": "main", "display_title": NOMBRE, "nombre_workflow": NOMBRE}
    if caidos is not None:
        r["trabajos"] = {"total": total, "caidos": caidos}
    r.update(k)
    return r


# Las cinco corridas reales, con sus volcanes caídos (API de GitHub, 2026-12-23).
REALES = [_run("2026-12-23T11:01:20Z", "failure", 2), _run("2026-12-22T19:52:14Z", "failure", 4, event="schedule"),
          _run("2026-12-22T11:01:17Z", "failure", 3), _run("2026-12-21T21:37:25Z", "failure", 9, event="schedule"),
          _run("2026-12-21T11:01:23Z", "failure", 1)]


def test_las_corridas_rojas_reales_no_alertan():
    assert _decidir(REALES)["accion"] == "ok"


@pytest.mark.parametrize("caidos,accion", [(0, "ok"), (20, "ok"), (21, "alerta"), (42, "alerta")])
def test_media_matriz_caida_sigue_alertando(caidos, accion):
    assert _decidir([_run("2026-12-23T11:01:20Z", "failure", caidos)])["accion"] == accion


@pytest.mark.parametrize("trabajos", [None, {}, {"total": 0, "caidos": 0}, {"total": 42}, {"total": 5, "caidos": 0}])
def test_roja_sin_recuento_completo_no_cuenta(trabajos):
    """Sin dato no es sano: si la API no dijo cuántos volcanes cayeron, o la matriz salió corta, la roja no cuenta."""
    assert _decidir([_run("2026-12-23T11:01:20Z", "failure", trabajos=trabajos)])["accion"] == "alerta"


@pytest.mark.parametrize("cambio", [{"conclusion": "cancelled"}, {"conclusion": "timed_out"},
                                    {"head_branch": "otra"}, {"display_title": NOMBRE + " PARCIAL"},
                                    {"created_at": "2026-12-22T10:00:00Z"}])
def test_lo_que_no_es_la_corrida_diaria_reciente_no_cuenta(cambio):
    assert _decidir([{**_run("2026-12-23T11:01:20Z", "failure", 1), **cambio}])["accion"] == "alerta"


def test_sin_corridas_alerta_y_la_verde_basta():
    assert _decidir([])["accion"] == "alerta"
    assert _decidir([_run("2026-12-23T11:01:20Z", "success")])["accion"] == "ok"


def test_en_curso_queda_pendiente():
    assert _decidir([_run("2026-12-23T11:01:20Z", None, status="in_progress")])["accion"] == "pendiente"


def test_contar_trabajos_solo_mira_la_matriz():
    """Un volcán caído es cualquier trabajo de la matriz que no terminó bien, también cancelado o sin conclusión."""
    jobs = [{"name": "process (Hudson)", "conclusion": "success"}, {"name": "process (Lanin)", "conclusion": "failure"},
            {"name": "process (Fui)", "conclusion": "cancelled"}, {"name": "process (Maipo)", "conclusion": None},
            {"name": "otro", "conclusion": "failure"}]
    codigo = "const M = require(%s); console.log(JSON.stringify(M.contarTrabajos(%s)));" % (json.dumps(str(JS)), json.dumps(jobs))
    out = subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True).stdout
    assert json.loads(out) == {"total": 4, "caidos": 3}


def _correr_monitor(runs, jobs, abiertos=()):
    """Corre el paso REAL del monitor con una API de GitHub falsa; devuelve los issues que crea y cierra."""
    y = yaml.safe_load((ROOT / ".github/workflows/nrt-monitor.yml").read_text(encoding="utf-8"))
    paso = [p for p in y["jobs"]["check"]["steps"] if "decidirSombra34" in str((p.get("with") or {}).get("script"))]
    assert len(paso) == 1, "el monitor no llama a decidirSombra34"
    arnes = """
const RUNS=%s, JOBS=%s, ABIERTOS=%s, ahora=Date.parse(%s); Date.now=()=>ahora;
process.env.GITHUB_WORKSPACE=%s; const log={creados:[],cerrados:[],jobsPedidos:[],rojo:[]};
const verde=[{created_at:new Date(ahora-3.6e6).toISOString(),conclusion:'success',event:'schedule',status:'completed',head_branch:'main',html_url:'u'}];
const github={paginate:async(f,a)=>{const r=await f(a);return r.data.jobs||r.data;},rest:{actions:{
 getWorkflow:async()=>({data:{name:%s,created_at:%s}}),
 listWorkflowRuns:async(a)=>({data:{workflow_runs:a.workflow_id==='sombra-34.yml'?RUNS:verde}}),
 listJobsForWorkflowRun:async(a)=>{log.jobsPedidos.push(a.run_id);if(JOBS==='error')throw new Error('api');return {data:{jobs:JOBS}};}},
 issues:{listForRepo:async()=>({data:ABIERTOS}),create:async(a)=>{log.creados.push(a);return {data:{number:1}};},
 createComment:async()=>({}),update:async(a)=>{if(a.state==='closed')log.cerrados.push(a.issue_number);return {};}}}};
const core={setFailed:(m)=>log.rojo.push(m),warning:()=>{}}; const context={repo:{owner:'o',repo:'r'}}; const console0=console;
(async()=>{ await (async(console)=>{%s})({log(){},warn(){}}); console0.log(JSON.stringify(log)); })().catch(e=>{console0.error(e);process.exit(1)});
""" % (json.dumps(runs), json.dumps(jobs), json.dumps(list(abiertos)), json.dumps(AHORA.strftime(FMT)), json.dumps(ROOT.as_posix()),
       json.dumps(NOMBRE), json.dumps(ALTA), paso[0]["with"]["script"])
    r = subprocess.run(["node", "-e", arnes], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _jobs(caidos):
    return [{"name": f"process (V{i})", "conclusion": "failure" if i < caidos else "success"} for i in range(42)]


def _roja():
    return [{**_run("2026-12-23T11:01:20Z", "failure"), "id": 7, "html_url": "u"}]


def test_paso_real_del_monitor():
    assert _correr_monitor(_roja(), _jobs(2))["creados"] == []
    creado = _correr_monitor(_roja(), _jobs(30))["creados"]
    assert len(creado) == 1 and creado[0]["title"].startswith("Sombra de los 34: "), creado
    assert "30 de 42" in creado[0]["body"]


def test_paso_real_cierra_el_issue_al_recuperarse():
    titulo = _correr_monitor(_roja(), _jobs(30))["creados"][0]["title"]
    log = _correr_monitor(_roja(), _jobs(2), [{"number": 1396, "title": titulo}])
    assert log["cerrados"] == [1396] and log["creados"] == []


def test_paso_real_si_la_api_de_trabajos_falla_queda_rojo_y_no_decide():
    log = _correr_monitor(_roja(), "error", [{"number": 1396, "title": "x"}])
    assert log["rojo"] and log["creados"] == [] and log["cerrados"] == []


# ------------------------------------------------------------------------------------------ (b) pasadas perdidas
def _cobertura(d, volcan, horas, fecha="2026-12-22", motivo="pasadas_no_medidas", plataforma="VIIRS_NOAA20"):
    e = {"fecha": fecha, "plataforma": plataforma, "motivo": motivo, "desde_utc": (AHORA - timedelta(hours=horas)).strftime(FMT)}
    if motivo == "pasadas_no_medidas":
        e["pasadas"] = [{"minuto": fecha + " 07:12", "etapa": "descarga"}]
    (d / f"{volcan}.json").write_text(json.dumps({"volcan": volcan, "no_medidas": [e]}), encoding="utf-8")


def _armar(tmp_path, volcanes=("Hudson", "Lanin")):
    datos, cob = tmp_path / "sombra_34", tmp_path / "cobertura"
    datos.mkdir(); cob.mkdir()
    t = (AHORA - timedelta(hours=6)).strftime("%Y-%m-%d %H:%M")
    for v in volcanes:
        regs = [{"via_codigo_mirova": True, "regimen": {"perfil": "sombra_34"}, "sensor": s, "datetime_utc": t}
                for s in ("MODIS_AQUA", "VIIRS_NOAA20", "VIIRS_NOAA20_750")]
        (datos / f"{v}.json").write_text(json.dumps({"records": regs}), encoding="utf-8")
        (cob / f"{v}.json").write_text(json.dumps({"volcan": v, "no_medidas": []}), encoding="utf-8")
    return datos, cob


def _vigilar(datos, cob, volcanes=("Hudson", "Lanin")):
    return VG.vigilar(datos, list(volcanes), AHORA, dir_cobertura=cob)


def test_nada_pendiente_es_ok(tmp_path):
    d = _vigilar(*_armar(tmp_path))
    assert d["veredicto"] == "OK" and d["perdidas"] == []


@pytest.mark.parametrize("horas,veredicto", [(19.9, "OK"), (29.9, "OK"), (30.1, "PERDIDA"), (100, "PERDIDA")])
def test_umbral_de_30_horas(tmp_path, horas, veredicto):
    datos, cob = _armar(tmp_path)
    _cobertura(cob, "Hudson", horas)
    d = _vigilar(datos, cob)
    assert d["veredicto"] == veredicto
    assert [p["volcano"] for p in d["perdidas"]] == (["Hudson"] if veredicto == "PERDIDA" else [])


def test_busqueda_caida_tambien_cuenta_y_modis_tambien(tmp_path):
    datos, cob = _armar(tmp_path)
    _cobertura(cob, "Hudson", 40, motivo="busqueda_fallida")
    _cobertura(cob, "Lanin", 40, plataforma="MODIS_AQUA")
    assert {p["plataforma"] for p in _vigilar(datos, cob)["perdidas"]} == {"VIIRS_NOAA20", "MODIS_AQUA"}


def test_perdida_vieja_se_avisa_mientras_la_sombra_la_reintenta(tmp_path):
    """La ventana de la sombra es de 8 días; lo más viejo ya es del barrido semanal y no debe dejar el issue 30 días."""
    datos, cob = _armar(tmp_path)
    _cobertura(cob, "Hudson", 150, fecha="2026-12-16")
    assert _vigilar(datos, cob)["veredicto"] == "PERDIDA"
    _cobertura(cob, "Hudson", 200, fecha="2026-12-15")
    assert _vigilar(datos, cob)["veredicto"] == "OK"


@pytest.mark.parametrize("contenido", [None, "{", "[]", '{"no_medidas": 3}', '{"no_medidas": [{"fecha": "2026-12-22"}]}'])
def test_cobertura_ausente_o_ilegible_avisa(tmp_path, contenido):
    """Un vigilante que no puede leer su insumo no puede decir OK."""
    datos, cob = _armar(tmp_path)
    (cob / "Hudson.json").unlink()
    if contenido is not None:
        (cob / "Hudson.json").write_text(contenido, encoding="utf-8")
    d = _vigilar(datos, cob)
    assert d["veredicto"] == "PERDIDA" and d["perdidas"][0]["volcano"] == "Hudson"


def test_ciega_manda_sobre_perdida_y_conserva_las_dos(tmp_path):
    datos, cob = _armar(tmp_path)
    _cobertura(cob, "Hudson", 40)
    (datos / "Lanin.json").unlink()
    d = _vigilar(datos, cob)
    assert d["veredicto"] == "CIEGA" and d["perdidas"]


def test_el_paso_real_abre_y_cierra_su_issue():
    pasos = yaml.safe_load((ROOT / ".github/workflows/vigilancia-sombra-34.yml").read_text(encoding="utf-8"))["jobs"]["vigilar"]["steps"]
    correr = next(p for p in pasos if p.get("id") == "vigilancia")["run"]
    issue = next(p for p in pasos if p.get("name") == "Open issue")["run"]
    assert "--cobertura data/cobertura" in correr
    assert "Sombra de los 34: pasadas perdidas" in issue and "gh issue close" in issue


def test_la_salida_del_script_nombra_volcan_pasada_y_codigo_1(tmp_path):
    datos, cob = _armar(tmp_path)
    _cobertura(cob, "Hudson", 40)
    wf = tmp_path / "wf.yml"
    wf.write_text(yaml.safe_dump({"jobs": {"process": {"strategy": {"matrix": {"volcano": ["Hudson", "Lanin"]}}}}}), encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "scripts/vigilar_sombra_34.py"), "--dir", str(datos), "--cobertura", str(cob),
                        "--workflow", str(wf), "--ahora", AHORA.strftime(FMT)], capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 1 and "PERDIDA" in r.stdout and "Hudson" in r.stdout and "2026-12-22 07:12" in r.stdout, r.stdout + r.stderr


# ------------------------------------------------------------------- (c) hallazgos del verificador limpio de #1418
def _dias(datos, volcan, dias, sensores=("VIIRS_NOAA20", "VIIRS_NOAA20_750")):
    regs = [{"via_codigo_mirova": True, "regimen": {"perfil": "sombra_34"}, "sensor": s, "datetime_utc": f"2026-12-{d:02d} 06:30"}
            for d in dias for s in sensores]
    (datos / f"{volcan}.json").write_text(json.dumps({"records": regs}), encoding="utf-8")


def test_un_dia_sin_viirs_avisa_aunque_la_cobertura_este_limpia(tmp_path):
    """Un catálogo vacío o un procesamiento sin record no dejan entrada no medida; antes sólo lo decía el color."""
    datos, cob = _armar(tmp_path)
    _dias(datos, "Hudson", range(10, 24))
    assert _vigilar(datos, cob)["veredicto"] == "OK"
    _dias(datos, "Hudson", [d for d in range(10, 24) if d != 20])
    d = _vigilar(datos, cob)
    assert d["veredicto"] == "PERDIDA"
    assert {(p["fecha"], p["plataforma"]) for p in d["perdidas"]} == {("2026-12-20", "VIIRS375"), ("2026-12-20", "VIIRS750")}


def test_una_sola_familia_viirs_ausente_tambien_avisa(tmp_path):
    datos, cob = _armar(tmp_path)
    _dias(datos, "Hudson", range(10, 24), ("VIIRS_NOAA20",))
    regs = json.loads((datos / "Hudson.json").read_text(encoding="utf-8"))["records"]
    regs += [{**r, "sensor": "VIIRS_NOAA20_750"} for r in regs if "12-19" not in r["datetime_utc"]]
    (datos / "Hudson.json").write_text(json.dumps({"records": regs}), encoding="utf-8")
    assert [(p["fecha"], p["plataforma"]) for p in _vigilar(datos, cob)["perdidas"]] == [("2026-12-19", "VIIRS750")]


@pytest.mark.parametrize("falta,veredicto", [(23, "OK"), (22, "OK"), (21, "PERDIDA"), (16, "PERDIDA"), (15, "OK")])
def test_el_dia_se_juzga_30_h_despues_de_su_noche_y_dentro_de_la_ventana(tmp_path, falta, veredicto):
    """La noche del día d cierra a las 12 UTC (revisar_sombra.py). El 23 a las 12:30, el 22 recién lleva 24,5 h."""
    datos, cob = _armar(tmp_path)
    _dias(datos, "Hudson", [d for d in range(10, 24) if d != falta])
    assert _vigilar(datos, cob)["veredicto"] == veredicto


def test_un_volcan_recien_agregado_no_avisa_por_los_dias_anteriores(tmp_path):
    datos, cob = _armar(tmp_path)
    _dias(datos, "Hudson", [22, 23])
    assert _vigilar(datos, cob)["veredicto"] == "OK"


def test_un_dia_sin_modis_no_avisa_por_esta_via(tmp_path):
    """Aqua tiene noches sin pasada en el borde de su franja y huecos de NASA: si eso abre aviso, es otra decisión."""
    datos, cob = _armar(tmp_path)
    _dias(datos, "Hudson", range(10, 24))
    assert _vigilar(datos, cob)["perdidas"] == []


def test_lo_que_sale_de_la_ventana_no_se_llama_medido(tmp_path):
    datos, cob = _armar(tmp_path)
    _cobertura(cob, "Hudson", 200, fecha="2026-12-14")
    d = _vigilar(datos, cob)
    assert d["veredicto"] == "OK" and [v["fecha"] for v in d["vencidas"]] == ["2026-12-14"]
    issue = next(p for p in yaml.safe_load((ROOT / ".github/workflows/vigilancia-sombra-34.yml").read_text(encoding="utf-8"))
                 ["jobs"]["vigilar"]["steps"] if p.get("name") == "Open issue")["run"]
    cierre = next(ln for ln in issue.splitlines() if "gh issue close" in ln)
    assert "detalle.txt" in cierre and "se midieron o salieron" in cierre


def test_el_publicador_de_la_cobertura_tiene_vigilante():
    """Si deja de publicar, data/cobertura queda congelada y esta vigilancia diría OK."""
    codigo = "const M = require(%s); console.log(JSON.stringify(M.VIGILADOS_CADENCIA));" % json.dumps(str(JS))
    v = json.loads(subprocess.run(["node", "-e", codigo], capture_output=True, text=True, check=True, encoding="utf-8").stdout)
    c = [x for x in v if x["wf"] == "cobertura-sombra-34.yml"]
    assert len(c) == 1 and c[0]["conclusiones"] == ["success"] and c[0]["maxHoras"] == 36
    assert set(c[0]["eventos"]) == {"workflow_run", "workflow_dispatch"}


def test_sin_artefactos_la_publicacion_queda_roja():
    pasos = yaml.safe_load((ROOT / ".github/workflows/cobertura-sombra-34.yml").read_text(encoding="utf-8"))["jobs"]["publicar"]["steps"]
    run = next(p for p in pasos if p.get("id") == "bajar")["run"]
    linea = next(ln for ln in run.splitlines() if "gh run download" in ln)
    assert "exit 1" in linea and "::warning::" not in linea
