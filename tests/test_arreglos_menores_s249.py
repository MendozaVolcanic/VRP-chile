# -*- coding: utf-8 -*-
"""S249: tres arreglos chicos, cada uno con la falla que evita.

POR QUÉ. (1) Con el almacenamiento del navegador bloqueado, solo leer `sessionStorage` lanza un error: la vista diaria se
quedaba a medias. (2) El aviso de alertas de 1 MW o más daba VERDE hasta 7 días con la tabla de MIROVA detenida. (3) La
auditoría semanal y la vigilancia de la sombra bajaban la tabla por una sola vía.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml

import scripts.aviso_protegidas as ap

RAIZ = Path(__file__).resolve().parents[1]

# Un objeto que acepta cualquier cosa, en lugar del navegador: aquí solo se mide si el guion de la página llega al final.
ARNES = """
const vm = require("vm");
const todo = () => new Proxy(function () {}, {
  get: (t, k) => k === Symbol.toPrimitive ? () => "" : k === "then" ? undefined : k in t && k !== "name" && k !== "length" ? t[k]
    : (t[k] = todo()), apply: () => todo(), construct: () => todo() });
const clics = {}, recargas = [];
const boton = id => new Proxy({ style: {}, classList: todo(), addEventListener: (e, f) => { clics[id] = f; } },
  { get: (t, k) => k in t ? t[k] : (t[k] = todo()) });
const ctx = { console, URLSearchParams, setTimeout, Date, Math, JSON, Object, Array, Set, Map, Promise, Number, String,
  document: { getElementById: boton, querySelector: () => todo(), querySelectorAll: () => [], createElement: () => todo(),
              addEventListener: () => {} },
  location: { search: "", pathname: "/frontend/diario.html", reload: () => recargas.push(1) }, fetch: () => new Promise(() => {}), Chart: todo() };
ctx.window = ctx; ctx.window.addEventListener = () => {};
for (const n of ["Periodo", "Diurno", "EtiquetaSensor", "DiarioLectura", "LeyendaComun", "CoberturaTablero", "AguaTablero"])
  ctx[n] = todo();
const roto = process.argv[2] === "bloqueado";
if (roto) Object.defineProperty(ctx, "sessionStorage", { get: () => { throw new Error("SecurityError"); } });
else ctx.sessionStorage = { getItem: () => null, setItem: () => {}, removeItem: () => {} };
vm.createContext(ctx);
vm.runInContext(SRC, ctx);
clics["btn-include-far"]();
process.stdout.write(JSON.stringify({ clicables: Object.keys(clics), recargas: recargas.length }));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="falta node")
@pytest.mark.parametrize("almacen", ["normal", "bloqueado"])
def test_la_vista_diaria_termina_de_cargar_con_el_almacenamiento_bloqueado(tmp_path, almacen):
    html = (RAIZ / "frontend" / "diario.html").read_text(encoding="utf-8")
    guion = re.findall(r"^<script>\n(.*?)^</script>", html, re.M | re.S)
    assert len(guion) == 1
    js = tmp_path / "a.js"
    js.write_text("const SRC = " + json.dumps(guion[0]) + ";\n" + ARNES, encoding="utf-8")
    r = subprocess.run(["node", str(js), almacen], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, r.stderr[-800:]
    out = json.loads(r.stdout)
    # el botón de la escala se registra después del conmutador de lejanas: prueba que el guion siguió de largo
    assert {"btn-include-far", "btn-summit-only", "btn-scale"} <= set(out["clicables"]) and out["recargas"] == 1


# ── La tabla de MIROVA detenida ──
def _filas(ultima, sensores=("MODIS", "VIIRS375", "VIIRS750")):
    return [{"fecha_utc": ultima + " 05:00:00", "sensor_bucket": b} for b in sensores]


@pytest.mark.parametrize("ultima,avisa", [("2026-12-20", False), ("2026-12-19", False), ("2026-12-18", True),
                                          ("2026-12-13", True), ("2026-12-12", False)])
def test_la_tabla_detenida_se_dice_antes_de_los_7_dias(ultima, avisa):
    """Ni hoy ni ayer: no se pudo comparar. Con más de 7 días ya lo dice el aviso de referencia y no se repite."""
    out = ap.avisos_tabla_detenida(_filas(ultima), "2026-12-20", "MODIS")
    assert bool(out) is avisa
    if avisa:
        assert "No se pudo comparar" in out[0] and ultima in out[0] and "MODIS" in out[0]


def test_la_tabla_detenida_es_por_sensor():
    filas = _filas("2026-12-20", ("VIIRS375",)) + _filas("2026-12-17", ("MODIS",))
    assert ap.avisos_tabla_detenida(filas, "2026-12-20", "VIIRS375") == []
    assert ap.avisos_tabla_detenida(filas, "2026-12-20", "MODIS")
    assert ap.avisos_tabla_detenida(filas, "2026-12-20", "VIIRS750") == [], "sin ninguna fila lo dice el otro aviso"


def test_con_la_tabla_detenida_el_sensor_no_sale_verde(monkeypatch, tmp_path):
    monkeypatch.setattr(ap, "leer_crudos", lambda: {})
    monkeypatch.setattr(ap, "cargar", lambda win, encs: (
        [{"tipo": "RUTINA", "volcano": v, "volcan": v, "sensor_bucket": b, "fecha_utc": "2026-12-17 05:00:00"}
         for v in ap.aa.VOLS for b in ap.SENSORES], []))
    monkeypatch.setattr(ap.vs, "_diurna_por_defecto", lambda: (lambda *a: False))
    for d in ap.evaluar("2026-12-20", "2026-12-20 12:00:00")["sensores"].values():
        assert d["veredicto"] == "CIEGO" and any("No se pudo comparar" in a for a in d["avisos"])


# ── La segunda vía de la tabla ──
@pytest.mark.parametrize("wf", ["audit-weekly.yml", "vigilancia-sombra.yml"])
def test_bajan_la_tabla_con_la_segunda_via(wf):
    d = yaml.safe_load((RAIZ / ".github" / "workflows" / wf).read_text(encoding="utf-8"))
    pasos = next(iter(d["jobs"].values()))["steps"]
    p = [x for x in pasos if 'bash scripts/bajar_tabla_mirova.sh "$RUNNER_TEMP/ref"' in x.get("run", "")]
    assert len(p) == 1 and p[0]["env"] == {"GH_TOKEN": "${{ github.token }}"}
    assert not any("raw.githubusercontent.com/MendozaVolcanic/Mirova-v1" in x.get("run", "") for x in pasos)
