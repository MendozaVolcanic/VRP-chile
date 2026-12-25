# -*- coding: utf-8 -*-
"""S214 (auditoría integral S213, hallazgo F-805, CONFIRMADO por el verificador VF): los 42 preliminares también muestran
las pasadas que el sistema no pudo medir.

QUÉ PASABA. Desde S199 (F6-112) la tarjeta y el detalle de index.html dicen «no medido» cuando NASA no respondió o una
pasada no se pudo bajar o leer, para que una caída de NASA no se lea como un volcán tranquilo. Pero las dos llamadas a
`CoberturaTablero` tenían la condición `!esPreliminar(v)`, y la sombra de los 42 (sombra-34.yml) guardaba su
`cobertura.json` sólo como artefacto de Actions, sin escribir data/cobertura/<volcán>.json. En los 42 una pasada no
medida se veía como noche sin anomalía. Contradice la decisión de Nicolás de S180 (index.html: los 45 volcanes con la
misma funcionalidad). Evidencia: experiments/_s213_audit/vf/VEREDICTO.md (F-805), f/m1_cobertura_sombra34.py.

QUÉ CAMBIA. (1) index.html pinta la cobertura en la tarjeta y en el detalle de todos los volcanes. (2) Un workflow
nuevo, cobertura-sombra-34.yml, corre al terminar cada corrida de sombra-34.yml: baja el `cobertura.json` de cada
volcán (el artefacto que ya se guardaba, con el token tachado) y lo pasa por el mismo scripts/cobertura_publicada.py del
NRT, con los records de data/sombra_34/. Sólo publica los volcanes cuyo paso «Commit sombra data» terminó bien (una
corrida de medición, `medir`, no escribe records y no puede cerrar días). Va aparte de sombra-34.yml para no tocar el
molde de la sombra (tests/test_sombra_34_s172.py exige que siga paso a paso al de la sombra de los 11). (3) Los 42
archivos salen de la corrida 47702347540 (2026-12-06), para que al mergear ningún preliminar diga «cobertura no
disponible» mientras espera su primera corrida.

Sólo display: ninguna potencia, nivel, clase ni detección cambia.

LAS DOS PREGUNTAS DEL INSTRUMENTO. (1) ¿Fallaría con el código mal? Contra origin/main (420146b57) caen la tarjeta y el
detalle del preliminar (la condición los salta), el script y el workflow (no existen) y los 42 archivos (no existen).
Cada prueba trae su control: el Tier A sigue mostrando su aviso; el volcán de una corrida `medir` no se publica; el
intento más viejo no gana. Las mutaciones van en la descripción del PR. (2) ¿Y si la carga muriera? El arnés de la
página exige returncode 0 y 53 tarjetas sin errores de script; el del script exige que escriba al menos un archivo.
"""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest
import yaml

import test_tablero_falla_de_carga_r4fef as arnes  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
WF = RAIZ / ".github" / "workflows" / "cobertura-sombra-34.yml"
WF_SOMBRA = RAIZ / ".github" / "workflows" / "sombra-34.yml"
SCRIPT = RAIZ / "scripts" / "cobertura_sombra_34.py"

# Un día-satélite sin búsqueda dentro de las 48 h del arnés (ahora = 2026-11-25T07:00:00Z).
NO_MEDIDA = [{"fecha": "2026-11-24", "plataforma": "VIIRS_NOAA20", "motivo": "busqueda_fallida"}]


# ── (1) el tablero ──────────────────────────────────────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def pagina():
    if shutil.which("node") is None:
        pytest.skip("el tablero se prueba con node")
    return arnes._correr({
        "antuco": arnes._index(cobertura={"Antuco": NO_MEDIDA}, detalle="Antuco"),
        "llaima": arnes._index(cobertura={"Llaima": NO_MEDIDA}, detalle="Llaima"),
        "sano": arnes._index(detalle="Antuco"),
    })


def test_control_la_pagina_monta(pagina):
    for k, c in pagina.items():
        assert c["rechazo"] is None and not c["errores"], (k, c["rechazo"], c["errores"])
        assert c["tarjetas"] == 53 and c["porGrilla"] == [11, 42], (k, c["porGrilla"])


def test_tarjeta_del_preliminar_dice_no_medido(pagina):
    t = pagina["antuco"]["porVolcan"]["Antuco"]
    assert "no medido" in t and "sin búsqueda (NASA no respondió)" in t, t
    assert "no medido" not in pagina["antuco"]["porVolcan"]["Villarrica"]


def test_detalle_del_preliminar_lista_lo_no_medido(pagina):
    d = pagina["antuco"]["detalle"]
    assert "No medido en el período" in d and "2026-11-24 · VIIRS 375 NOAA-20" in d, d[:400]


def test_control_tier_a_sigue_igual_y_sin_hueco_no_hay_aviso(pagina):
    assert "no medido" in pagina["llaima"]["porVolcan"]["Llaima"]
    assert "No medido en el período" in pagina["llaima"]["detalle"]
    assert "no medido" not in pagina["sano"]["porVolcan"]["Antuco"]
    assert "No medido en el período" not in pagina["sano"]["detalle"]
    assert pagina["sano"]["semaforo"] == "Sistema Operativo"


def test_index_no_salta_la_cobertura_de_los_preliminares():
    src = (RAIZ / "frontend" / "index.html").read_text(encoding="utf-8")
    llamadas = [ln for ln in src.splitlines() if "CoberturaTablero.pintar(" in ln]
    assert len(llamadas) == 2, len(llamadas)
    for ln in llamadas:
        assert "!esPreliminar" not in ln, ln
        assert "reintento: esPreliminar(v) ? CoberturaTablero.REINTENTO_SOMBRA" in ln, ln   # el tooltip no les promete el NRT


# ── (2) el script que publica ───────────────────────────────────────────────────────────────────────────────────────

def _cobertura(volcan, fecha="2026-12-05", plataforma="VIIRS_NOAA20"):
    return {"generado_utc": "2026-12-06T21:00:00Z", "fallas": [], "incidencias": [],
            "busquedas": [{"volcan": volcan, "fecha": fecha, "plataforma": plataforma, "ok": False,
                           "utc": "2026-12-06T21:00:00Z"}]}


def _job(volcan, commit="success"):
    return json.dumps({"name": "process (" + volcan + ")",
                       "steps": [{"name": "Run VRP pipeline, perfil sombra_34", "conclusion": "success"},
                                 {"name": "Commit sombra data", "conclusion": commit}]})


@pytest.fixture()
def escenario(tmp_path):
    raiz = tmp_path / "repo"
    (raiz / "data" / "sombra_34").mkdir(parents=True)
    (raiz / "data" / "cobertura").mkdir(parents=True)
    for v in ("Antuco", "Osorno", "Hudson", "Fui"):
        (raiz / "data" / "sombra_34" / (v + ".json")).write_text('{"records": []}', encoding="utf-8")
    art = tmp_path / "artefactos"
    def poner(nombre, cob):
        (art / nombre).mkdir(parents=True)
        (art / nombre / "cobertura.json").write_text(json.dumps(cob), encoding="utf-8")
    poner("sombra34-Antuco-intento-1", _cobertura("Antuco"))
    # Osorno se reintentó: gana el intento 2 (otra plataforma), no el 1.
    poner("sombra34-Osorno-intento-1", _cobertura("Osorno", plataforma="MODIS_AQUA"))
    poner("sombra34-Osorno-intento-2", _cobertura("Osorno", plataforma="VIIRS_NOAA21"))
    poner("sombra34-Hudson-intento-1", _cobertura("Hudson"))       # corrida `medir`: el commit se saltó
    poner("sombra34-Fui-intento-1", _cobertura("Fui"))             # job sin paso de commit exitoso (falló)
    poner("sombra34-..-intento-1", _cobertura(".."))               # nombre que no es un volcán
    jobs = tmp_path / "jobs.jsonl"
    jobs.write_text("\n".join([_job("Antuco"), _job("Osorno"), _job("Hudson", "skipped"), _job("Fui", "failure"),
                               _job("..")]) + "\n", encoding="utf-8")
    return raiz, art, jobs


def _correr_script(raiz, art, jobs):
    sys.path.insert(0, str(RAIZ / "scripts"))
    try:
        import importlib
        mod = importlib.import_module("cobertura_sombra_34")
        importlib.reload(mod)
    finally:
        sys.path.pop(0)
    return mod.main(["--jobs", str(jobs), "--artefactos", str(art), "--raiz", str(raiz),
                     "--ahora", "2026-12-06T22:00:00Z"])


def test_script_publica_solo_los_volcanes_que_commitearon(escenario):
    raiz, art, jobs = escenario
    assert _correr_script(raiz, art, jobs) == 0
    escritos = sorted(p.name for p in (raiz / "data" / "cobertura").glob("*.json"))
    # S235: Fui no commiteó sus datos (su job falló), pero sí se publica lo que dijo que no midió; ningún día se cierra.
    # Hudson fue una corrida `medir` (commit saltado sin falla): sigue sin publicarse.
    assert escritos == ["Antuco.json", "Fui.json", "Osorno.json"], escritos
    fui = json.loads((raiz / "data" / "cobertura" / "Fui.json").read_text(encoding="utf-8"))
    assert fui["dias_cerrados"] == {} and len(fui["no_medidas"]) == 1, fui
    a = json.loads((raiz / "data" / "cobertura" / "Antuco.json").read_text(encoding="utf-8"))
    assert a["volcan"] == "Antuco"
    assert [(x["fecha"], x["plataforma"], x["motivo"]) for x in a["no_medidas"]] == \
        [("2026-12-05", "VIIRS_NOAA20", "busqueda_fallida")], a["no_medidas"]


def test_script_anota_la_lista_que_lee_el_commit(escenario, tmp_path):
    """La lista la lee el paso de commit con `read -r`: un nombre por línea, sin \\r (en Windows salía con \\r\\n)."""
    raiz, art, jobs = escenario
    sys.path.insert(0, str(RAIZ / "scripts"))
    try:
        import importlib
        mod = importlib.reload(importlib.import_module("cobertura_sombra_34"))
    finally:
        sys.path.pop(0)
    lista = tmp_path / "publicados.txt"
    mod.main(["--jobs", str(jobs), "--artefactos", str(art), "--raiz", str(raiz), "--lista", str(lista),
              "--ahora", "2026-12-06T22:00:00Z"])
    assert lista.read_bytes() == b"Antuco\nFui\nOsorno\n", lista.read_bytes()


def test_script_toma_el_ultimo_intento(escenario):
    raiz, art, jobs = escenario
    _correr_script(raiz, art, jobs)
    o = json.loads((raiz / "data" / "cobertura" / "Osorno.json").read_text(encoding="utf-8"))
    assert [x["plataforma"] for x in o["no_medidas"]] == ["VIIRS_NOAA21"], o["no_medidas"]


def test_script_quita_lo_que_la_sombra_ya_midio(escenario):
    """La pasada pendiente con record en data/sombra_34/ (no en data/mirova_equivalent/) sale de la lista."""
    raiz, art, jobs = escenario
    cob = _cobertura("Antuco")
    cob["busquedas"][0]["ok"] = True
    cob["fallas"] = [{"volcan": "Antuco", "fecha": "2026-12-05", "plataforma": "VIIRS_NOAA20",
                      "pasada": "2026-12-05 06:00", "etapa": "descarga"},
                     {"volcan": "Antuco", "fecha": "2026-12-05", "plataforma": "VIIRS_NOAA20",
                      "pasada": "2026-12-05 07:40", "etapa": "descarga"}]
    (art / "sombra34-Antuco-intento-1" / "cobertura.json").write_text(json.dumps(cob), encoding="utf-8")
    (raiz / "data" / "sombra_34" / "Antuco.json").write_text(json.dumps(
        {"records": [{"sensor": "VIIRS_NOAA20", "datetime_utc": "2026-12-05 06:00"}]}), encoding="utf-8")
    _correr_script(raiz, art, jobs)
    a = json.loads((raiz / "data" / "cobertura" / "Antuco.json").read_text(encoding="utf-8"))
    pas = [p["minuto"] for x in a["no_medidas"] for p in x.get("pasadas", [])]
    assert pas == ["2026-12-05 07:40"], a["no_medidas"]


# ── (3) el workflow y los archivos de arranque ──────────────────────────────────────────────────────────────────────

def _wf():
    assert WF.exists(), "falta .github/workflows/cobertura-sombra-34.yml"
    return yaml.safe_load(WF.read_text(encoding="utf-8"))


def test_workflow_corre_al_terminar_la_sombra():
    d = _wf()
    assert "on" in d, "A43: \"on\" entre comillas"
    nombre_sombra = yaml.safe_load(WF_SOMBRA.read_text(encoding="utf-8"))["name"]
    wr = d["on"]["workflow_run"]
    assert wr["workflows"] == [nombre_sombra] and wr["types"] == ["completed"], wr
    assert "workflow_dispatch" in d["on"]
    job = d["jobs"]["publicar"]
    assert job["permissions"] == {"contents": "write", "actions": "read"}, job["permissions"]
    assert "secrets.EARTHDATA" not in WF.read_text(encoding="utf-8"), "no baja nada de NASA: no lleva token (A71)"


def test_workflow_publica_con_el_script_y_sube_cada_archivo():
    pasos = {p.get("name"): p for p in _wf()["jobs"]["publicar"]["steps"]}
    run = "\n".join(p.get("run") or "" for p in pasos.values())
    assert "--pattern 'sombra34-*'" in run and "gh run download" in run
    assert "python scripts/cobertura_sombra_34.py" in run
    commit = pasos["Commit de la cobertura"]["run"]
    assert 'git add "data/cobertura/$V.json"' in commit
    # Verificador limpio de #1207 (M17): la lista que escribe el script es la que lee el commit. Con nombres distintos el
    # workflow no publicaría nada y quedaría verde.
    escrita = re.findall(r"--lista\s+(\S+)", run)
    leida = re.findall(r"done\s*<\s*(\S+)", commit)
    assert len(escrita) == 1 and len(leida) == 1 and escrita == leida, (escrita, leida)
    # M6 y M7 del mismo verificador: el commit corre aunque el script falle en un volcán, y el rebase no se traba.
    assert pasos["Commit de la cobertura"]["if"] == "${{ !cancelled() && steps.bajar.outcome == 'success' }}"
    assert "git fetch --no-tags --depth=1 origin main" in commit   # S238: sólo la punta
    assert "git rebase -X theirs --onto FETCH_HEAD" in commit and "for attempt in" in commit   # G4: reintento propio
    assert "data/sombra_34" not in commit and "mirova_equivalent" not in commit


def _matriz_sombra():
    return yaml.safe_load(WF_SOMBRA.read_text(encoding="utf-8"))["jobs"]["process"]["strategy"]["matrix"]["volcano"]


def test_cada_preliminar_tiene_su_archivo_de_cobertura():
    """Sin archivo, el tablero diría «cobertura no disponible» en los 42 y el encabezado «Archivos sin leer» hasta la
    primera corrida de la sombra (R4FEF-106: un 404 también es no poder leer)."""
    faltan, malos = [], []
    for v in _matriz_sombra():
        p = RAIZ / "data" / "cobertura" / (v + ".json")
        if not p.exists():
            faltan.append(v)
            continue
        d = json.loads(p.read_text(encoding="utf-8"))
        if d.get("volcan") != v or not isinstance(d.get("no_medidas"), list):
            malos.append(v)
    assert len(_matriz_sombra()) == 42
    assert not faltan and not malos, (faltan, malos)


def test_comentario_de_cobertura_js_al_dia():
    src = (RAIZ / "frontend" / "cobertura.js").read_text(encoding="utf-8")
    assert "sólo para los volcanes del NRT" not in src
    assert re.search(r"cobertura-sombra-34\.yml", src)


def test_tooltip_de_los_preliminares_no_promete_el_nrt():
    """El title del aviso dice cómo se recupera lo no medido: para los 11, el NRT cada hora y el barrido; para los
    preliminares, la sombra una vez al día durante 8 días y, desde #1215 (S214, decisión 8 del acta S213), el barrido
    de los domingos, de 9 a 30 días atrás (job `sombra` de barrido-huecos.yml). S216 (R12FZ-107, ronda 12 de Codex): el texto
    decía «no tienen barrido de huecos», un plazo de recuperación falso para el operador."""
    if shutil.which("node") is None:
        pytest.skip("node no disponible")
    import subprocess
    js = ("const C = require(" + json.dumps(str(RAIZ / "frontend" / "cobertura.js")) + ");\n"
          "const it = " + json.dumps(NO_MEDIDA) + ";\n"
          "process.stdout.write(JSON.stringify({nrt: C.titulo(it), sombra: C.titulo(it, C.REINTENTO_SOMBRA)}));")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr
    t = json.loads(r.stdout)
    assert "El NRT vuelve a intentar cada hora" in t["nrt"] and "barrido de los domingos" in t["nrt"]
    assert "una vez al día durante 8 días" in t["sombra"], t["sombra"]
    # Verificador limpio de #1247: «del día 9 al 30» se lee como días del mes; la ventana es relativa a hoy.
    assert "barrido de los domingos, de 9 a 30 días atrás" in t["sombra"], t["sombra"]
    assert not re.search(r"del día \d+ al \d+", t["sombra"]), t["sombra"]
    assert "no tienen barrido" not in t["sombra"] and "sin barrido" not in t["sombra"], t["sombra"]
    assert "El NRT vuelve a intentar" not in t["sombra"], t["sombra"]


def test_el_barrido_de_la_sombra_existe_y_cubre_los_dias_que_dice_el_tooltip():
    """Control de que el texto nuevo es verdad: barrido-huecos.yml tiene el job `sombra`, semanal en domingo, con el
    perfil de los preliminares y la ventana --barrido de scripts/ventana_sombra.py (días 9 a 30)."""
    wf = yaml.safe_load((RAIZ / ".github" / "workflows" / "barrido-huecos.yml").read_text(encoding="utf-8"))
    crons = [c["cron"] for c in wf.get("on", wf.get(True))["schedule"]]
    assert crons and all(c.split()[4] == "0" for c in crons), crons   # día de la semana 0: domingo
    pasos = " ".join(str(p.get("run") or "") for p in wf["jobs"]["sombra"]["steps"])
    assert "ventana_sombra.py --barrido" in pasos and "sombra_34" in pasos
    sys.path.insert(0, str(RAIZ / "scripts"))
    import ventana_sombra
    assert (ventana_sombra.BARRIDO_HASTA_DIAS, ventana_sombra.BARRIDO_DESDE_DIAS) == (9, 30)


@pytest.mark.parametrize("ruta", ["frontend/cobertura.js", "scripts/cobertura_sombra_34.py"])
def test_ningun_texto_dice_que_los_preliminares_no_tienen_barrido(ruta):
    src = (RAIZ / ruta).read_text(encoding="utf-8")
    for viejo in ("no tienen barrido", "no hay barrido de huecos", "no tienen el NRT ni el barrido"):
        assert viejo not in src, f"{ruta}: «{viejo}» es falso desde #1215"
    assert "de 9 a 30 días atrás" in src, f"{ruta}: debe decir la ventana del barrido relativa a hoy"
    assert not re.search(r"d[ií]as? 9 a(l)? 30(?! días atrás)", src), f"{ruta}: ventana ambigua (¿días del mes?)"
