# -*- coding: utf-8 -*-
"""S241 (aprobado por Nicolás el 2026-12-26): la guardia K se apaga y el aviso «MIROVA alertó 1 MW o más y nosotros no»
queda solo, comparando producción con MIROVA.

EL FENÓMENO. Que MIROVA vea un cráter caliente y el tablero no lo muestre es la falla más grave para el turno. El riesgo de
apagar la guardia es que ese aviso se apague con ella, o que cambie de criterio sin que nadie lo note.

QUÉ VIGILA.
  A1 el criterio es el de antes: la lista nueva es la unión de las listas de la vigilancia retirada, haga lo que haga K;
  A2 cada caso por separado (callada, sin record antes y después de 24 h, bajo 1 MW, juzgada, juzgada que MIROVA subió);
  A3 de punta a punta: una alerta sembrada en una copia de datos avisa, y sin sembrar no avisa;
  A4 el issue: uno por sensor, comenta el abierto en vez de repetir, y si gh falla en uno sigue con los demás;
  A5 el flujo corre solo, tras los preliminares y con respaldo, y no pide credenciales de NASA;
  A6 las cuatro corridas de la guardia no vuelven a dispararse, y sus datos y perfiles siguen ahí.
"""
import itertools
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows"
for _p in (str(RAIZ), str(RAIZ / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import aviso_protegidas as ap  # noqa: E402
import vigilancia_guardia_modis as vg  # noqa: E402

RETIRADOS = ("guardia-k-modis.yml", "guardia-k-viirs.yml", "vigilancia-guardia-modis.yml", "vigilancia-guardia-viirs.yml")
LISTAS_VIEJAS = ("reversion", "fuera_de_plazo", "protegidas_calladas_por_k_de_produccion", "borde_del_encendido",
                 "protegidas_sin_record_produccion", "protegidas_sin_publicar_sin_aviso")
AHORA = "2026-12-20 12:05:00"


def pasada(instante, mw=5.0, prod=False, vol="Villarrica", b="MODIS", **kw):
    return dict({"volcano": vol, "sensor": b, "fecha_utc": instante[:16], "instante_utc": instante, "vrp_mirova_mw": mw,
                 "protegida": mw >= 1.0, "minima": False, "referencia_sospechosa": False, "prod_pub": prod}, **kw)


# ── A1 y A2: el criterio ──
def test_a1_la_lista_nueva_es_la_union_de_las_viejas_haga_lo_que_haga_k():
    """Todas las combinaciones de producción, K, record de la vía, antes o después del encendido y edad."""
    casos = list(itertools.product((True, False, None), (True, False, None), (True, False, None), (0.6, 1.0, 9.0),
                                   ("2026-10-30 05:00:00", "2026-11-20 05:00:00", "2026-12-20 05:00:00")))
    distintos = 0
    for prod, k, via, mw, t in casos:
        if (prod is None) != (via is None):
            continue                                    # sin record no hay marca de la vía, y al revés
        p = pasada(t, mw, prod)
        viejo = vg.disparadores([dict(p, guardia_pub=k, prod_via=via, prod_caida_k=None)], [], [], AHORA[:10],
                                encendido="2026-11-02 20:11:43", ahora=AHORA)
        union = {vg.vs._clave(x) for lista in LISTAS_VIEJAS for x in viejo[lista]}
        nuevo = {vg.vs._clave(x) for x in ap.sin_publicar([p], AHORA, {})}
        assert nuevo == union, (prod, k, via, mw, t)
        distintos += bool(nuevo)
    assert 0 < distintos < len(casos), "control: el barrido trae casos que avisan y casos que no"


@pytest.mark.parametrize("p,avisa", [
    (pasada("2026-12-20 05:00:00"), True),                                  # la miramos y callamos: el mismo día
    (pasada("2026-12-20 05:00:00", prod=True), False),
    (pasada("2026-12-20 05:00:00", prod=None), False),                      # 7 h sin record: puede ser atraso de NASA
    (pasada("2026-12-19 12:05:00", prod=None), True),                       # 24 h exactas
    (pasada("2026-12-19 12:05:01", prod=None), False),
    (pasada("2026-12-20 05:00:00", mw=0.99), False),
    (pasada("2026-12-20 05:00:00", mw=1.0), True)])
def test_a2_cada_caso(p, avisa):
    assert bool(ap.sin_publicar([p], AHORA, {})) is avisa


def test_a2_la_juzgada_calla_hasta_que_mirova_sube():
    p = pasada("2026-12-20 05:00:00", mw=2.0)
    j = {vg.vs._clave(p): {"vrp_mirova_mw": 2.0, "protegida": True}}
    assert ap.sin_publicar([p], AHORA, j) == []
    assert ap.sin_publicar([dict(p, vrp_mirova_mw=50.0)], AHORA, j) != []


# ── A3: de punta a punta, con lo que se lee de disco reemplazado ──
def _correr(monkeypatch, tmp_path, publica, filas_mw=3.0, con_record=True):
    t = datetime(2026, 12, 19, 6, 6, tzinfo=timezone.utc)
    crudo = {"datetime_utc": "2026-12-19 06:06", "sensor": "VIIRS_NOAA20", "via_codigo_mirova": True,
             "processed_utc": "2026-11-11T12:00:00Z", "regimen": {"perfil": "mirova_equivalent"}}
    filas = [{"tipo": "ALERTA_TERMICA", "fecha_utc": "2026-12-19 06:06:00", "volcano": "Villarrica",
              "sensor_bucket": "VIIRS375", "vrp_mw": filas_mw, "source": "CONS", "dist_km": 0.2,
              "volcan": "Villarrica"}]
    prod = [{"vol": "Villarrica", "b": "VIIRS375", "sensor": "VIIRS_NOAA20", "dt": t, "noche": "2026-12-19",
             "pub": publica}] if con_record else []
    monkeypatch.setattr(ap, "leer_crudos", lambda: {"Villarrica": [crudo]})
    monkeypatch.setattr(ap, "LATEST", str(tmp_path / "latest.json"))
    monkeypatch.setattr(ap, "HISTORY", str(tmp_path / "history.jsonl"))
    monkeypatch.setattr(ap.vs, "_diurna_por_defecto", lambda: (lambda *a: False))
    monkeypatch.setattr(vg, "flag_produccion_encendido", lambda b: True)

    def cargar(win, encs):
        for r in prod:
            r["via"], r["caida_k"] = True, None
        return filas, prod
    monkeypatch.setattr(ap, "cargar", cargar)
    ap.main(["--hoy", "2026-12-20"])
    return json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))["sensores"]


def test_a3_la_alerta_callada_avisa_y_la_publicada_no(monkeypatch, tmp_path):
    d = _correr(monkeypatch, tmp_path, publica=False)
    assert d["VIIRS375"]["veredicto"] == "SIN_PUBLICAR" and d["VIIRS375"]["sin_publicar"][0]["vrp_mirova_mw"] == 3.0
    assert d["MODIS"]["sin_publicar"] == [] and d["VIIRS750"]["sin_publicar"] == [], "sólo en su sensor"
    assert _correr(monkeypatch, tmp_path, publica=True)["VIIRS375"]["sin_publicar"] == []
    assert _correr(monkeypatch, tmp_path, publica=False, filas_mw=0.9)["VIIRS375"]["sin_publicar"] == []
    assert _correr(monkeypatch, tmp_path, publica=False, con_record=False)["VIIRS375"]["sin_publicar"] != []
    assert len((tmp_path / "history.jsonl").read_text(encoding="utf-8").splitlines()) == 4


def test_a3_sin_datos_frescos_no_da_verde(monkeypatch, tmp_path):
    d = _correr(monkeypatch, tmp_path, publica=True)
    assert d["MODIS"]["veredicto"] == "CIEGO", "ninguna fila ni record de MODIS: no se puede decir que todo está bien"
    assert any("Láscar" in a or "Lascar" in a for a in d["VIIRS375"]["avisos"]), "el volcán sin records se nombra"


# ── A4: los issues ──
def _out(**sens):
    base = {"sin_publicar": [], "avisos": [], "juzgadas_saltadas": []}
    return {"hoy": "2026-12-20", "sensores": {b: dict(base, **sens.get(b, {})) for b in ap.SENSORES}}


def test_a4_un_issue_por_sensor_y_por_clase_con_lo_necesario_para_actuar():
    lista = ap.issues(_out(MODIS={"sin_publicar": [pasada("2026-12-20 05:00:00")]},
                           VIIRS750={"avisos": ["la tabla está detenida"], "juzgadas_saltadas": ["mala"]}))
    assert [t for t, _ in lista] == ["MIROVA alertó y no publicamos: MODIS", "Aviso contra MIROVA ciego: VIIRS 750",
                                     "Pasada juzgada mal escrita: VIIRS 750"]
    cuerpo = lista[0][1]
    assert "Villarrica MODIS 2026-12-20 05:00 UTC, MIROVA 5.0 MW: producción no la publica" in cuerpo
    assert "experiments/_s171_modd_adopcion/sombra_pasadas_juzgadas_modis.json" in cuerpo
    assert ap.issues(_out()) == []


def test_a4_comenta_el_abierto_crea_el_que_falta_y_no_se_detiene_en_una_falla():
    llamadas = []

    def gh(*a):
        llamadas.append(a)
        if a[1] == "list":
            return json.dumps([{"number": 8, "title": "Aviso A: VIIRS 3750: otro"},
                               {"number": 7, "title": "Aviso A: VIIRS 375: 2026-12-01"}])
        if "Aviso roto" in " ".join(a):
            raise RuntimeError("502")
        return ""
    with pytest.raises(SystemExit, match="Aviso roto"):
        ap.abrir_issues([("Aviso roto", "x"), ("Aviso A: VIIRS 375", "c1"), ("Aviso B", "c2")], "2026-12-20", gh=gh)
    hechas = [a for a in llamadas if a[1] != "list"]
    assert hechas[1][:3] == ("issue", "comment", "7") and hechas[2][:4] == ("issue", "create", "--title",
                                                                           "Aviso B: 2026-12-20")


# ── A5 y A6: los flujos ──
def _wf(ruta):
    d = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    assert "on" in d and True not in d, "'on' entre comillas (A43)"
    return d


def test_a5_el_flujo_corre_solo_y_no_pide_credenciales_de_nasa():
    ruta = WF / "aviso-protegidas.yml"
    d, texto = _wf(ruta), ruta.read_text(encoding="utf-8")
    sombra = _wf(WF / "sombra-34.yml")["name"]
    for nombre in ("aviso-protegidas.yml", "comparacion-via-k.yml"):
        w = _wf(WF / nombre)
        assert w["on"]["workflow_run"] == {"workflows": [sombra], "types": ["completed"], "branches": ["main"]}, nombre
        assert w["on"]["schedule"], nombre
        cond = next(iter(w["jobs"].values()))["if"]
        assert cond == ("${{ github.event_name != 'workflow_run' || "
                        "!contains(github.event.workflow_run.display_title, 'PARCIAL') }}"), nombre
        assert "'-parcial'" in w["concurrency"]["group"], nombre
    assert "secrets." not in texto
    pasos = d["jobs"]["avisar"]["steps"]
    corre = [i for i, p in enumerate(pasos) if "aviso_protegidas.py" in p.get("run", "") and "abrir" not in p["run"]]
    abre = [i for i, p in enumerate(pasos) if "--abrir-issues" in p.get("run", "")]
    sube = [i for i, p in enumerate(pasos) if "git push" in p.get("run", "")]
    assert corre < abre < sube, "el aviso sale aunque falle el push"
    assert next(p for p in pasos if p.get("name") == "Falla en voz alta")["if"] == "failure()"
    assert d["permissions"] == {"contents": "write", "issues": "write"}


def test_a6_la_guardia_no_vuelve_a_correr_y_no_se_borro_nada():
    for nombre in RETIRADOS:
        assert not (WF / nombre).exists(), nombre
        assert "# RETIRADO (S241, 2026-12-26, aprobado por Nicolas el 2026-12-26" in \
            (WF / "_archive" / nombre).read_text(encoding="utf-8"), nombre
    corren = [p.name for p in WF.glob("*.yml")
              if any(x in "\n".join(l for l in p.read_text(encoding="utf-8").splitlines() if not l.lstrip().startswith("#"))
                     for x in ("--profile guardia_k", "vigilancia_guardia_modis.py", "vigilancia_guardia_viirs.py"))]
    assert corren == [], corren
    for perfil in ("guardia_k_modis", "guardia_k_viirs"):
        assert (RAIZ / "pipeline" / "profiles" / f"{perfil}.yaml").exists(), perfil
        assert len(list((RAIZ / "data" / perfil).glob("*.json"))) == 11, perfil


def test_a6_nadie_escucha_a_un_flujo_retirado():
    nombres = {yaml.safe_load(p.read_text(encoding="utf-8")).get("name") for p in WF.glob("*.yml")}
    for p in WF.glob("*.yml"):
        wr = ((yaml.safe_load(p.read_text(encoding="utf-8")).get("on") or {}))
        wr = wr.get("workflow_run") if isinstance(wr, dict) else None
        for w in (wr or {}).get("workflows", []):
            assert w in nombres, (p.name, w)


def test_el_cli_corre_sin_node_para_abrir_issues(tmp_path):
    """El paso que abre issues sólo lee el JSON guardado: no recalcula ni necesita la referencia."""
    r = subprocess.run([sys.executable, "scripts/aviso_protegidas.py", "--help"], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8")
    assert r.returncode == 0 and "--abrir-issues" in r.stdout
