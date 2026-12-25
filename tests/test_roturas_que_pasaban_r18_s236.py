# -*- coding: utf-8 -*-
"""S236: roturas que pasaban con todas las pruebas en verde (auditoría externa con Codex, ronda 18, A-10, A-11 y B-17).

POR QUÉ. Cada prueba de este archivo existe porque un verificador rompió el código a propósito y ninguna prueba cayó.
No hay defecto en producción: son cambios futuros que entrarían con el CI en verde.

1. Tope del trabajo del NRT: bajado de 80 a 40 min cortaría a los volcanes lentos, que no publicarían su noche.
2. Login vacío admitido como disparador externo: un despacho sin usuario identificado cerraba el aviso.
3. `branch: 'main'` comentado en el monitor: la prueba de S231 busca el texto, y un comentario lo conserva.
4. Holgura de la revisión del sitio en 0 s: la prueba de S231 se escribe con la misma constante.
5. Mínimo del recuento de la sombra: sin amarre a la matriz real, se podía bajar o quedar corto al crecer la matriz.
6. Ficha nocturna mirando sólo el primer control: el cráter «supera al terreno» cuando no lo supera (falsa luz).
7. Serie MIROVA 2026 con la clave mal escrita: MIROVA parece no haber visto nada.
8. Filtro «sólo con píxeles» que pide más de 10: esconde las detecciones chicas.
9. `|| true` en el paso de frescura del laboratorio: con datos congelados el flujo nunca queda rojo.
"""
import json
import math
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

from test_lab_nhi_visor_no_mezcla_r18_s235 import _node as _visor
from test_lab_noche_landsat_s234 import GEO, _estado

RAIZ = Path(__file__).resolve().parents[1]
FLUJOS = RAIZ / ".github" / "workflows"
JS = RAIZ / "scripts" / "nrt_monitor_decision.js"


def _flujo(nombre):
    return yaml.safe_load((FLUJOS / nombre).read_text(encoding="utf-8"))


def _js(codigo):
    if not shutil.which("node"):
        pytest.skip("sin node")
    r = subprocess.run(["node", "-"], input=codigo, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


# ── 1. tope del trabajo del NRT ─────────────────────────────────────────────────────────────────────────────────

def test_el_trabajo_del_nrt_cabe_su_peor_caso_con_margen():
    """De dónde sale 73: el comentario de `timeout-minutes` en nrt.yml anota 56 min como peor trabajo observado
    (Villarrica 2026-09-02) y A15 pide al menos 1,3 veces eso: 56 x 1,3 = 72,8. La suma de los topes de los pasos que
    corre el cron (pipeline 50, grillas 3) no alcanza como piso: instalar, subir y publicar no tienen tope propio. El
    paso experimental (50) sólo corre a mano y no se suma."""
    trabajo = _flujo("nrt.yml")["jobs"]["process"]
    topes = {p.get("id") or p.get("name"): p["timeout-minutes"] for p in trabajo["steps"] if "timeout-minutes" in p}
    del_cron = sum(v for k, v in topes.items() if k != "Run VRP pipeline \u2014 experimental profile")
    assert trabajo["timeout-minutes"] >= 73
    assert trabajo["timeout-minutes"] > del_cron


# ── 2. login vacío ──────────────────────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("login,accion", [("MendozaVolcanic", "ok"), ("", "alerta")], ids=["control", "vacio"])
def test_un_despacho_con_login_vacio_no_prueba_que_el_disparador_viva(login, accion):
    actor = {"login": login, "type": "User"}
    run = {"created_at": "2026-12-21T12:10:17Z", "event": "workflow_dispatch", "head_branch": "main",
           "actor": actor, "triggering_actor": actor}
    codigo = "const m = require(%s); console.log(JSON.stringify(m.decidirDisparador(%s, Date.parse(%s))));" % (
        json.dumps(JS.as_posix()), json.dumps([run]), json.dumps("2026-12-21T13:30:00Z"))
    assert _js(codigo)["accion"] == accion


# ── 3. la rama que el monitor le pide a la API ──────────────────────────────────────────────────────────────────

def test_el_monitor_pide_solo_main_en_cada_consulta_del_nrt():
    """Corre los pasos reales con una API falsa que anota los argumentos: un comentario no pasa por aquí."""
    pasos = [p["with"]["script"] for p in _flujo("nrt-monitor.yml")["jobs"]["check"]["steps"]
             if "workflow_id: 'nrt.yml'" in str((p.get("with") or {}).get("script"))]
    assert len(pasos) == 2, "fallas seguidas y disparador externo"
    codigo = """
process.env.GITHUB_WORKSPACE = %s;
const AsyncFunction = Object.getPrototypeOf(async () => {}).constructor, pedidos = [];
const github = { rest: { actions: { listWorkflowRuns: async (a) => { pedidos.push(a); return { data: { workflow_runs: [] } }; } },
  issues: { listForRepo: async () => ({ data: [] }), create: async () => ({ data: { number: 1 } }),
            createComment: async () => ({}), update: async () => ({}) } } };
const core = { setFailed: (m) => { throw new Error(m); } }, context = { repo: { owner: "o", repo: "r" } };
(async () => {
  for (const s of %s) await new AsyncFunction("github", "context", "core", "require", "console", s)(github, context, core, require, { log() {} });
  console.log(JSON.stringify(pedidos));
})().catch((e) => { console.error(e); process.exit(1); });
""" % (json.dumps(RAIZ.as_posix()), json.dumps(pasos))
    pedidos = _js(codigo)
    assert [(p["workflow_id"], p.get("branch")) for p in pedidos] == [("nrt.yml", "main")] * 2


# ── 4. holgura de la revisión del sitio ─────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("segundos,se_compara", [(60, True), (61, False)])
def test_la_holgura_tras_el_despliegue_es_de_60_segundos(segundos, se_compara):
    """Números escritos a propósito: una réplica que sincroniza hasta 60 s después del fin del despliegue sigue siendo
    del despliegue revisado y su largo distinto es un problema."""
    import sys
    sys.path.insert(0, str(RAIZ / "scripts"))
    import vigilar_pages_servido as V
    fin = 1797934809.0
    esperado = V.huella(b'{"records": []}', "no_vacio")
    r = {"status": 200, "largo": 300, "largo_real": 10, "modificado": fin + segundos, "error": None}
    assert bool(V.revisar(esperado, r, fin)) is se_compara


# ── 5. mínimo del recuento de la sombra de los 34 ───────────────────────────────────────────────────────────────

def test_el_recuento_minimo_de_la_sombra_sigue_a_la_matriz():
    """Una corrida roja sólo cuenta si la lista de trabajos cubre al menos el 70 % de la matriz real (hoy 30 de 42, que
    es la constante vigente). Si la matriz crece o alguien baja el mínimo, esta prueba obliga a revisarlo."""
    matriz = len(_flujo("sombra-34.yml")["jobs"]["process"]["strategy"]["matrix"]["volcano"])
    piso = math.ceil(0.7 * matriz)
    codigo = """
const M = require(%s);
const acepta = (total) => M.decidirSombra34([{ created_at: "2026-12-23T11:01:20Z", conclusion: "failure", status: "completed",
  event: "schedule", head_branch: "main", trabajos: { total, caidos: 0 } }], Date.parse("2026-12-23T12:30:00Z"),
  "2026-11-03T00:00:00Z").accion === "ok";
console.log(JSON.stringify([acepta(%d), acepta(%d)]));
""" % (json.dumps(JS.as_posix()), piso - 1, matriz)
    assert _js(codigo) == [False, True], f"matriz de {matriz}: {piso - 1} listados no bastan y {matriz} sí"


# ── 6. los 21 controles nocturnos ───────────────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("k", range(21))
def test_cualquiera_de_los_controles_puede_decidir(k):
    x, y = GEO.controles[k]
    assert _estado([(0, 0, 0.2)]) == "luz", "control: sin terreno brillante el cráter sí es luz"
    assert _estado([(0, 0, 0.2), (x - GEO.cx, y - GEO.cy, 0.3)]) == "sin_luz"


# ── 7 y 8. el visor NHI, con el nhi.js real ─────────────────────────────────────────────────────────────────────

def test_cada_fuente_de_vrp_llega_a_su_serie():
    """Las claves son las que escribe swir/laboratorio_nhi.py en serie.json."""
    r = _visor('series.b.vrp = { vrp_chile: [["2026-12-10 05:00", 1.5]], mirova_tabla: [["2026-12-11 05:00", 2.5]], '
               'mirova_osf: [["2026-12-12 05:00", 3.5]] }; await elegir("b"); '
               'return graficos["g-vrp"].data.datasets.map((d) => [d.label, d.data.map((p) => p.y)]);')
    assert [y for _, y in r] == [[1.5], [2.5], [3.5]], r
    assert "tabla del sitio (2026)" in r[1][0] and "OSF" in r[2][0]


def test_el_filtro_solo_con_pixeles_deja_toda_toma_con_al_menos_uno():
    r = _visor('series.b.tomas = [0, 1, 10, 11].map((n) => toma("b" + n, `2026-12-${10 + n}T14:00:00Z`, n, 0)); '
               'els["chk-solo-nhi"].checked = true; await elegir("b"); return [fichas(), els["tit-mosaico"].textContent];')
    assert [f.split()[1] for f in r[0]] == ["11", "10", "1"], r[0]
    assert r[1] == "Recortes por fecha, 3 con calor", r[1]   # S239: el total de tomas va sólo en la línea de estado


# ── 9. el paso de frescura del laboratorio ──────────────────────────────────────────────────────────────────────

def test_la_frescura_del_laboratorio_puede_dejar_rojo_el_trabajo():
    """La línea exacta: cualquier agregado (`|| true`, `; exit 0`, continue-on-error) apaga la única señal de una serie
    congelada."""
    trabajo = _flujo("laboratorio-nhi.yml")["jobs"]["serie"]
    pasos = [p for p in trabajo["steps"] if "swir.frescura_nhi" in p.get("run", "")]
    assert [p["run"].strip() for p in pasos] == ['python -m swir.frescura_nhi --volcan "$VOLCAN"']
    assert "continue-on-error" not in pasos[0] and "if" not in pasos[0] and "shell" not in pasos[0]
    assert "continue-on-error" not in trabajo
