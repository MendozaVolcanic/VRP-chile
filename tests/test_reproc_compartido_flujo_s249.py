# -*- coding: utf-8 -*-
"""S249: el reparto, la unión y el flujo del reproceso que comparte imágenes (.github/workflows/reproc-compartido.yml).

POR QUÉ. Un trabajo trae ahora muchos volcanes y puede traer días buenos y malos a la vez. Lo que se une a la historia son
sólo los días completos; los demás tienen que salir en una lista, también los de un trabajo que murió sin dejar nada."""
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
for p in ("_s249_compartida", "_s180_reemplazo_via"):
    sys.path.insert(0, str(ROOT / "experiments" / p))
import plan_compartido as PC  # noqa: E402
import plan_trozos as PT  # noqa: E402
import separar_trozos as ST  # noqa: E402
import unir_trozos as UT  # noqa: E402

PERFIL = "_s172_retro_paquete"
WF = ROOT / ".github" / "workflows" / "reproc-compartido.yml"


# ── reparto ───────────────────────────────────────────────────────────────────────────────────────────────────────
def test_reparte_por_dias_con_todos_los_volcanes_en_cada_trabajo():
    jobs = PC.planificar(PERFIL, "Calbuco,Osorno,Hudson", "2026-04-01:2026-04-07", 3)
    assert [(j["start"], j["end"]) for j in jobs] == [("2026-04-01", "2026-04-03"), ("2026-04-04", "2026-04-06"),
                                                      ("2026-04-07", "2026-04-07")]
    assert {j["vols"] for j in jobs} == {"Calbuco,Osorno,Hudson"} and [j["idx"] for j in jobs] == [1, 2, 3]
    assert {j["minimo"] for j in jobs} == {"1.0"}


def test_chillan_y_tupungatito_van_con_los_demas():
    """El reparto por volcán les da trozos propios; aquí tienen que caer en las mismas ventanas o no comparten imagen."""
    jobs = PC.planificar(PERFIL, ",".join(PT.TIER_A), "2025-03-01:2025-03-06", 3)
    assert len(jobs) == 2 and all(len(j["vols"].split(",")) == 11 and j["minimo"] == "0.90" for j in jobs)


def test_relanza_dias_distintos_para_volcanes_distintos():
    jobs = PC.planificar(PERFIL, "Calbuco,Osorno", "Calbuco@2026-04-01:2026-04-01,Osorno@2026-04-05:2026-04-05", 3)
    assert [(j["vols"], j["tramos"]) for j in jobs] == [("Calbuco", "2026-04-01:2026-04-01"), ("Osorno", "2026-04-05:2026-04-05")]


def test_la_etapa_de_los_42_cabe_en_una_matriz_y_el_tope_sigue_vigente():
    vols = ",".join(PC.PH.LOS_34)
    assert len(PC.planificar(PERFIL, vols, "2025-02-15:2025-12-31,2026-01-01:2026-01-31", 3)) <= 256
    tope = PT.MAX_JOBS
    with pytest.raises(SystemExit):
        PC.planificar(PERFIL, "Calbuco", "2024-01-01:2025-12-31", 1)
    assert PT.MAX_JOBS == tope == 256


def test_rehusa_lo_mismo_que_el_reparto_de_hoy():
    for perfil, vols in (("mirova_equivalent", "Lascar"), (PERFIL, "Calbuco,Lascar"), (PERFIL, "Etna")):
        with pytest.raises(SystemExit):
            PC.planificar(perfil, vols, "2026-04-01:2026-04-02", 3)


# ── unión ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _trabajo(base, idx, a, b, intento, estados, perfil=PERFIL):
    """Un archivo de la corrida: resumen.json y un JSON por volcán con un record por día (también los incompletos)."""
    d = Path(base) / f"compartido-{idx}-{a}_{b}-intento-{intento}"
    d.mkdir(parents=True)
    res = {"perfil": perfil, "terminado": True, "volcanes": {
        v: {dia: {"estado": e, "motivos": [] if e == "completo" else ["x"]} for dia, e in ds.items()} for v, ds in estados.items()}}
    (d / "resumen.json").write_text(json.dumps(res), encoding="utf-8")
    for v, ds in estados.items():
        (d / f"{v}.json").write_text(json.dumps({"volcano": v, "updated": "", "records": [
            {"datetime_utc": f"{dia} 05:30", "sensor": "VIIRS_SNPP_750", "intento": intento, "regimen": {"perfil": perfil},
             "via_codigo_mirova": True} for dia, e in ds.items() if e != "sin_intentar"]}), encoding="utf-8")


C, I = "completo", "incompleto"


def test_unir_trozos_lee_lo_separado_y_solo_entran_los_dias_completos(tmp_path):
    run = tmp_path / "run1"
    _trabajo(run, 1, "2026-04-01", "2026-04-03", 1, {"Calbuco": {"2026-04-01": C, "2026-04-02": I, "2026-04-03": C},
                                                    "Osorno": {"2026-04-01": C, "2026-04-02": C, "2026-04-03": C}})
    faltan = ST.separar([run], tmp_path / "sep", PERFIL, "Calbuco,Osorno", "2026-04-01:2026-04-03")
    assert faltan == {"Calbuco": ["2026-04-02"]}
    stores, inf = UT.unir([tmp_path / "sep"])
    assert [r["datetime_utc"][:10] for r in stores["Calbuco"]["records"]] == ["2026-04-01", "2026-04-03"]
    assert len(stores["Osorno"]["records"]) == 3
    assert inf["volcanes"]["Calbuco"]["huecos"] == ["2026-04-02"] and inf["volcanes"]["Osorno"]["trozos"] == 1


def test_gana_el_ultimo_intento_en_que_el_dia_salio_completo(tmp_path):
    run = tmp_path / "run1"
    _trabajo(run, 1, "2026-04-01", "2026-04-03", 1, {"Calbuco": {"2026-04-01": C, "2026-04-02": I, "2026-04-03": C}})
    _trabajo(run, 1, "2026-04-01", "2026-04-03", 2, {"Calbuco": {"2026-04-01": I, "2026-04-02": C, "2026-04-03": C}})
    assert ST.separar([run], tmp_path / "sep", PERFIL, "Calbuco", "2026-04-01:2026-04-03") == {}
    r = UT.unir([tmp_path / "sep"])[0]["Calbuco"]["records"]
    assert [(x["datetime_utc"][:10], x["intento"]) for x in r] == [("2026-04-01", 1), ("2026-04-02", 2), ("2026-04-03", 2)]


def test_un_trabajo_que_murio_sin_dejar_nada_sale_como_faltante(tmp_path):
    run = tmp_path / "run1"
    _trabajo(run, 1, "2026-04-01", "2026-04-01", 1, {"Calbuco": {"2026-04-01": C}})
    assert ST.separar([run], tmp_path / "sep", PERFIL, "Calbuco,Osorno", "2026-04-01:2026-04-02") == {
        "Calbuco": ["2026-04-02"], "Osorno": ["2026-04-01", "2026-04-02"]}


@pytest.mark.parametrize("dano", ["", "{", "{}", "[]"])
def test_un_resumen_ilegible_deja_ese_trabajo_incompleto_y_sigue_con_los_demas(tmp_path, capsys, dano):
    run = tmp_path / "run1"
    _trabajo(run, 1, "2026-04-01", "2026-04-01", 1, {"Calbuco": {"2026-04-01": C}})
    _trabajo(run, 2, "2026-04-02", "2026-04-02", 1, {"Calbuco": {"2026-04-02": C}})
    (run / "compartido-1-2026-04-01_2026-04-01-intento-1" / "resumen.json").write_text(dano, encoding="utf-8")
    assert ST.separar([run], tmp_path / "sep", PERFIL, "Calbuco", "2026-04-01:2026-04-02") == {"Calbuco": ["2026-04-01"]}
    assert "compartido-1-2026-04-01" in capsys.readouterr().out


@pytest.mark.parametrize("dano", [None, "{", '{"volcano": "Calbuco", "records": []}'])
def test_un_dia_completo_sin_sus_records_en_el_archivo_no_entra(tmp_path, capsys, dano):
    """Disco lleno al copiar: el resumen llega y el archivo del volcán no, o llega cortado."""
    run = tmp_path / "run1"
    _trabajo(run, 1, "2026-04-01", "2026-04-01", 1, {"Calbuco": {"2026-04-01": C}, "Osorno": {"2026-04-01": C}})
    f = run / "compartido-1-2026-04-01_2026-04-01-intento-1" / "Calbuco.json"
    f.unlink() if dano is None else f.write_text(dano, encoding="utf-8")
    assert ST.separar([run], tmp_path / "sep", PERFIL, "Calbuco,Osorno", "2026-04-01:2026-04-01") == {"Calbuco": ["2026-04-01"]}
    assert "Calbuco" in capsys.readouterr().out


def test_rehusa_el_mismo_dia_completo_en_dos_corridas_y_un_perfil_ajeno(tmp_path):
    for r in ("run1", "run2"):
        _trabajo(tmp_path / r, 1, "2026-04-01", "2026-04-01", 1, {"Calbuco": {"2026-04-01": C}})
    with pytest.raises(ST.Rehusado, match="dos corridas"):
        ST.separar([tmp_path / "run1", tmp_path / "run2"], tmp_path / "s", PERFIL, "Calbuco", "2026-04-01:2026-04-01")
    with pytest.raises(ST.Rehusado, match="perfil"):
        ST.separar([tmp_path / "run1"], tmp_path / "s2", "_s172_retro_s248", "Calbuco", "2026-04-01:2026-04-01")


def test_rehusa_una_carpeta_de_salida_con_contenido(tmp_path):
    _trabajo(tmp_path / "run1", 1, "2026-04-01", "2026-04-01", 1, {"Calbuco": {"2026-04-01": C}})
    (tmp_path / "sep").mkdir()
    (tmp_path / "sep" / "viejo").mkdir()
    with pytest.raises(ST.Rehusado, match="vacía"):
        ST.separar([tmp_path / "run1"], tmp_path / "sep", PERFIL, "Calbuco", "2026-04-01:2026-04-01")


def test_lo_que_falta_se_puede_relanzar_con_el_mismo_reparto():
    faltan = {"Calbuco": ["2026-04-02", "2026-04-03", "2026-04-09"], "Osorno": ["2026-04-02"]}
    vols, vent = ST.para_relanzar(faltan)
    jobs = PC.planificar(PERFIL, vols, vent, 3)
    pedidos = {(v, d) for j in jobs for v in j["vols"].split(",") for t in j["tramos"].split() for d in UT._dias(*t.split(":"))}
    assert pedidos == {(v, d) for v, ds in faltan.items() for d in ds}


def test_el_comparador_del_piloto_ve_un_campo_distinto_y_una_pasada_que_falta():
    import comparar_piloto as CP
    r = {"datetime_utc": "2026-04-01 05:30", "sensor": "X", "vrp_mw": 1.0, "processed_utc": "a", "d": {"x": [1.0, 2.0]}}
    otra_hora = {**r, "processed_utc": "b"}
    assert CP.comparar([r], [otra_hora]) == {"iguales": 1, "distintas": {}, "solo_a": [], "solo_b": []}
    c = CP.comparar([r], [{**otra_hora, "d": {"x": [1.0, 2.5]}}])
    assert c["iguales"] == 0 and c["distintas"] == {"2026-04-01 05:30 X": {"d.x[1]": (2.0, 2.5)}}
    assert CP.comparar([r], [])["solo_a"] == ["2026-04-01 05:30 X"]


# ── flujo ─────────────────────────────────────────────────────────────────────────────────────────────────────────
def _pasos():
    return yaml.safe_load(WF.read_text(encoding="utf-8"))["jobs"]["reproc"]["steps"]


def _i(texto):
    return next(i for i, p in enumerate(_pasos()) if texto in json.dumps(p, ensure_ascii=False))


def test_solo_a_pedido_sin_permiso_de_escritura_y_sin_push():
    d = yaml.safe_load(WF.read_text(encoding="utf-8"))
    assert list(d["on"]) == ["workflow_dispatch"] and d["permissions"] == {"contents": "read"}
    assert not re.search(r"git (push|commit)", WF.read_text(encoding="utf-8"))
    assert d["jobs"]["reproc"]["strategy"]["max-parallel"] <= 6 and d["jobs"]["reproc"]["strategy"]["fail-fast"] is False


def test_nada_se_sube_sin_haber_tachado_el_token_en_todo_lo_que_se_sube():
    pasos = _pasos()
    tachar, subidas = _i("tachar_secreto_log.py"), [i for i, p in enumerate(pasos) if "upload-artifact" in p.get("uses", "")]
    # tres: el log, lo reprocesado y los recortes. Los recortes no se tachan porque sólo traen números de la imagen de NASA
    # (tests/test_recortes_via_s250.py lo exige); los demás sí llevan texto.
    assert len(subidas) == 3 and min(subidas) > tachar
    assert [pasos[i]["with"]["path"].split()[0] for i in subidas] == ["pipeline.log", "entrega/", "recortes/"]
    assert all("steps.tachar.outcome == 'success'" in pasos[i]["if"] for i in subidas)
    for archivo in ("pipeline.log", "cobertura/*.json", "resumen.json", 'data/"${{ github.event.inputs.profile }}"/*.json'):
        assert archivo in pasos[tachar]["run"], archivo


def test_un_trabajo_en_rojo_igual_entrega_sus_dias_completos_con_el_resumen():
    p = _pasos()[_i("compartido-${{")]
    assert "always()" in p["if"]
    junta = _pasos()[_i("mkdir -p entrega")]["run"]
    assert "resumen.json" in junta and "always()" in _pasos()[_i("mkdir -p entrega")]["if"]


def test_si_un_archivo_no_se_puede_juntar_el_paso_lo_dice():
    junta = _pasos()[_i("mkdir -p entrega")]["run"]
    assert "|| true" not in junta and "\\;" not in junta                    # find con \\; sale 0 aunque la copia falle


def test_el_plan_se_rehusa_antes_de_repartir_si_hay_otro_reproceso():
    d = yaml.safe_load(WF.read_text(encoding="utf-8"))
    pasos = d["jobs"]["plan"]["steps"]
    i = next(i for i, p in enumerate(pasos) if "otra_corrida.py" in p.get("run", ""))
    assert i < next(i for i, p in enumerate(pasos) if p.get("id") == "split") and "if" not in pasos[i]
    assert d["jobs"]["plan"]["permissions"] == {"contents": "read", "actions": "read"} and "GH_TOKEN" in pasos[i]["env"]
    assert "${{" not in d["concurrency"]["group"]                           # tampoco dos de éste con perfiles distintos


@pytest.mark.parametrize("estado,codigo", [("completed", 0), ("in_progress", 1), ("queued", 1), ("waiting", 1)])
def test_otra_corrida_activa(estado, codigo):
    import otra_corrida as OC
    pedidos = []

    def gh(cmd, **k):
        pedidos.append(cmd)
        return json.dumps([{"databaseId": 7, "status": "completed"}, {"databaseId": 8, "status": estado}])
    assert OC.main("a/b", ejecutar=gh) == codigo
    assert any("reproc-historia-via.yml" in c for c in pedidos)


def test_si_no_se_puede_consultar_tambien_se_rehusa():
    import otra_corrida as OC

    def gh(cmd, **k):
        raise OC.subprocess.CalledProcessError(1, cmd)
    assert OC.main("a/b", ejecutar=gh) == 1


def test_el_minimo_del_reparto_llega_a_la_orden():
    p = _pasos()[_i("scripts/reproc_compartido.py")]
    assert '--minimo "$MINIMO"' in p["run"] and p["env"]["MINIMO"] == "${{ matrix.job.minimo }}"


def test_la_orden_corre_con_corte_propio_antes_que_el_del_paso():
    p = _pasos()[_i("scripts/reproc_compartido.py")]
    minutos = int(re.search(r"--minutos-max (\d+)", p["run"]).group(1))
    assert minutos + 10 <= p["timeout-minutes"] and "set -o pipefail" in p["run"] and '-z "$EARTHDATA_TOKEN"' in p["run"]


@pytest.mark.parametrize("nombradas,estado,trabajos,minutos,codigo", [
    ("7", "queued", 0, 60, 0), ("7,9", "queued", 0, 60, 0),
    ("", "queued", 0, 60, 1), ("9", "queued", 0, 60, 1),                    # hay que nombrarla
    ("7", "queued", 2, 60, 1), ("7", "in_progress", 0, 60, 1), ("7", "queued", 0, 5, 1)])
def test_una_corrida_muerta_se_ignora_solo_si_se_nombra_y_de_verdad_lo_esta(nombradas, estado, trabajos, minutos, codigo):
    """S250: GitHub dejó una corrida en cola sin trabajos que no se podía cancelar, y bloqueaba todo recálculo."""
    from datetime import datetime, timedelta, timezone

    import otra_corrida as OC
    creada = (datetime.now(timezone.utc) - timedelta(minutes=minutos)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def gh(cmd, text):
        if cmd[1] == "run":
            return json.dumps([{"databaseId": 7, "status": estado}] if "reproc-historia-via.yml" in cmd else [])
        return json.dumps({"total_count": trabajos} if cmd[2].endswith("/jobs") else {"status": estado, "created_at": creada})
    assert OC.main("a/b", nombradas, ejecutar=gh) == codigo


def test_si_no_se_puede_comprobar_que_esta_muerta_no_se_parte():
    import otra_corrida as OC

    def gh(cmd, text):
        if cmd[1] == "run":
            return json.dumps([{"databaseId": 7, "status": "queued"}])
        raise OC.subprocess.CalledProcessError(1, cmd)
    assert OC.main("a/b", "7", ejecutar=gh) == 1
