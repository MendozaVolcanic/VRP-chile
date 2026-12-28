# -*- coding: utf-8 -*-
"""S235 (auditoría externa con Codex, ronda 18, B-01 a B-04; confirmados por un verificador limpio).

POR QUÉ. El visor NHI es de laboratorio, pero alguien de turno puede mirarlo. Cuatro formas de leer algo que no se midió:
un cero con medio cráter tapado se veía igual que un cero despejado (B-01); si la serie de un volcán no cargaba, el
selector decía ese volcán y las cifras eran del anterior (B-02); lo mismo si dos respuestas llegaban en desorden (B-03);
y si un recorte no cargaba, el detalle dejaba la imagen de otra toma (B-04). Además, el eje se cortaba en la última toma visible y escondía el VRP nocturno posterior (V18-B2-702), «90 días»
contaba desde la última toma (B-08) y el portal decía «sin detección» donde no había datos (B-11 y B-12).

CÓMO. Corre el nhi.js real en Node con un DOM mínimo; sólo se simulan la red, las imágenes y Chart."""
import json
import shutil
import subprocess
from pathlib import Path

import pytest

EXP = Path(__file__).resolve().parents[1] / "frontend" / "experimental"

ARNES = r"""
const fs = require("fs"), vm = require("vm");
const els = {}, graficos = {};
function el(id) {
  const e = { id, style: {}, hidden: false, value: "", checked: false, textContent: "", _h: "", hijos: [], width: 0, height: 0, dibujos: [],
    classList: { add() {}, remove() {} }, options: [], selectedOptions: [{ textContent: "x" }],
    set innerHTML(v) { this._h = v; this.hijos = []; }, get innerHTML() { return this._h; },
    insertAdjacentHTML(_, h) { this._h += h; }, appendChild(h) { this.hijos.push(h); },
    getContext() { const c = this; return new Proxy({}, { get: (_, k) => (k === "drawImage" ? (i) => c.dibujos.push(i.src) : () => {}), set: () => true }); } };
  return e;
}
const areas = [{ id: "a", nombre: "Volcán A", volcan: "A", n_tomas: 2 }, { id: "b", nombre: "Volcán B", volcan: "B", n_tomas: 1 }];
const toma = (id, f, n, frac) => ({ id, fecha_utc: f, sensor: "S2", plataforma: "S2A", tesela: "T", pixel_m: 20, n_total: n, n_alta: n, n_media_baja: 0,
  n_extrema: 0, n_pix_area: 80, frac_area_brillante: frac, nubes_escena_pct: 10, suma_b1600: 0, suma_b2200: 0, centro_px: [10, 10], png_sin_pintar: false });
const area = (n) => ({ nombre: n, forma: "circulo", radio_m: 100, tesela: "T", lat: -39, lon: -71 });
const series = { a: { area: area("Volcán A"), tomas: [toma("a1", "2026-12-01T14:00:00Z", 0, 0), toma("a2", "2026-12-05T14:00:00Z", 0, 0.49),
                      toma("a3", "2026-12-09T14:00:00Z", 0, 0.5), toma("a4", "2026-12-12T14:00:00Z", 3, 0.2)] },
                 b: { area: area("Volcán B"), tomas: [toma("b1", "2026-12-03T14:00:00Z", 5, 0)] } };
series.a.vrp = { vrp_chile: [["2026-12-02 05:00", 0.4, "VIIRS_SNPP", "summit"], ["2026-12-23 06:00", 9.2, "VIIRS_SNPP", "summit"]] };
const AHORA = Date.parse("2026-12-24T12:00:00Z");
class Reloj extends Date { constructor(...a) { super(...(a.length ? a : [AHORA])); } static now() { return AHORA; } }
const red = { falla: {}, espera: {}, cuerpo: {}, img: {}, imgEspera: {} };
const dormir = (ms) => new Promise((r) => setTimeout(r, ms));
const ctx = { console, URLSearchParams, Date: Reloj, Math, Object, Promise, JSON, Error, Number, setTimeout,
  location: { search: "?area=a" }, history: { replaceState() {} },
  document: { getElementById: (id) => (els[id] = els[id] || el(id)), createElement: () => el(), addEventListener() {} },
  Chart: class { constructor(c, o) { graficos[c.id] = o; this.options = o.options; } destroy() {} update() {} },
  Image: class { set src(v) { this._s = v; this.width = this.height = 20; const id = v.split("/").pop();
      setTimeout(() => (red.img[id] ? this.onerror(new Error("404")) : this.onload()), red.imgEspera[id] || 0); } get src() { return this._s; } },
  fetch: async (u) => { const id = u.includes("indice") ? "indice" : u.split("/").slice(-2)[0];
    await dormir(red.espera[id] || 0);
    if (red.falla[id]) return { ok: false, status: 503 };
    return { ok: true, json: async () => (id === "indice" ? { areas } : id in red.cuerpo ? red.cuerpo[id] : series[id]) }; } };
ctx.window = ctx; ctx.globalThis = ctx; vm.createContext(ctx);
el("x"); ctx.document.getElementById("sel-periodo").value = "0"; ctx.document.getElementById("sel-area").value = "a";
for (const f of ["nhi_extra.js", "nhi.js"]) vm.runInContext(fs.readFileSync(DIR + "/" + f, "utf-8"), ctx);
const E = () => vm.runInContext("({area: estado.area, serie: estado.serie && estado.serie.area.nombre})", ctx);
const fichas = () => els.mosaico.hijos.map((d) => d._h.replace(/<[^>]*>/g, " ").replace(/\s+/g, " ").trim());
const elegir = (id) => { els["sel-area"].value = id; return els["sel-area"].onchange(); };
(async () => { for (let i = 0; i < 500 && !E().serie; i++) await dormir(10); await dormir(10); const R = await (async () => { PRUEBA })(); console.log(JSON.stringify(R)); })().catch((e) => { console.error(e); process.exit(1); });
"""


def _node(prueba):
    if not shutil.which("node"):
        pytest.skip("sin node")
    js = ("const DIR = %s;\n" % json.dumps(str(EXP).replace("\\", "/"))) + ARNES.replace("PRUEBA", prueba)
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-1500:]
    return json.loads(r.stdout)


def test_control_cambiar_de_area_muestra_la_pedida():
    r = _node('const antes = E(); await elegir("b"); return [antes, E(), els["estado"].textContent];')
    assert r[0] == {"area": "a", "serie": "Volcán A"} and r[1] == {"area": "b", "serie": "Volcán B"}
    assert r[2] == "1 tomas Sentinel-2 (última toma hace 20 días) y 0 tomas Landsat (sin tomas todavía)"


@pytest.mark.parametrize("falla", ["red.falla.b = true", "red.cuerpo.b = {}", "red.cuerpo.b = null"], ids=["http", "vacio", "nulo"])
def test_si_la_serie_no_carga_el_selector_vuelve_y_se_dice(falla):
    r = _node(f'{falla}; await elegir("b"); return [E(), els["sel-area"].value, els["estado"].textContent];')
    assert r[0] == {"area": "a", "serie": "Volcán A"} and r[1] == "a", "selector, datos y rutas de imagen son del mismo volcán"
    assert "No se pudo" in r[2] and "Volcán B" in r[2] and "Volcán A" in r[2], r[2]


def test_si_falla_la_primera_carga_se_dice():
    r = _node('red.falla.a = true; vm.runInContext("estado.serie = null; iniciar()", ctx); await dormir(30); return els["estado"].textContent;')
    assert r.startswith("No se pudieron leer los datos del laboratorio NHI")


def test_dos_cambios_en_desorden_gana_el_ultimo_pedido():
    r = _node('red.espera.b = 60; const p = elegir("b"); await dormir(5); await elegir("a"); await p; await dormir(80); '
              'return [E(), els["sel-area"].value];')
    assert r == [{"area": "a", "serie": "Volcán A"}, "a"]


def test_una_falla_vieja_no_pisa_lo_que_se_pidio_despues():
    r = _node('red.falla.b = true; red.espera.b = 60; const p = elegir("b"); await dormir(5); await elegir("a"); await p; '
              'return [E(), els["estado"].textContent];')
    assert r[0]["area"] == "a" and "No se pudo" not in r[1]


def test_un_recorte_que_no_carga_no_deja_la_imagen_de_otra_toma():
    r = _node('const A = (i) => vm.runInContext(`abrir(${i})`, ctx); await A(0); const c = els["m-canvas"], ok = [c.width > 0, els["m-det"]._h];'
              'red.img["a2.png"] = true; await A(1); return [ok[0], ok[1].includes("No se pudo"), c.width, els["m-det"]._h];')
    assert r[0] is True and r[1] is False, "control: el recorte que carga se dibuja y no avisa"
    assert r[2] == 0 and "No se pudo cargar el recorte" in r[3] and "2026-12-05" in r[3]


def test_un_recorte_lento_no_se_dibuja_sobre_la_toma_siguiente():
    r = _node('red.imgEspera["a1.png"] = 60; const A = (i) => vm.runInContext(`abrir(${i})`, ctx); const p = A(0); await dormir(5); await A(1); await p;'
              'return [els["m-canvas"].dibujos.pop(), els["m-det"]._h];')
    assert r[0].endswith("a2.png") and "2026-12-05" in r[1]


def test_el_mosaico_dice_que_un_recorte_no_esta():
    r = _node('red.img["b1.png"] = true; await elegir("b"); await dormir(10); return fichas();')
    assert "recorte no disponible" in r[0], r


def test_el_cero_con_parte_tapada_se_distingue_del_despejado():
    r = _node('const d = graficos["g-pix"].data.datasets.map((x) => [x.label, x.data.map((p) => new Date(p.x).toISOString().slice(0, 10))]);'
              'return [fichas(), d];')
    a4, a3, a2, a1 = r[0]                                   # lo más nuevo arriba
    assert "tapado" not in a1 and "0 px" in a1
    assert "0 px" in a2 and "49 % tapado" in a2
    assert "nube o nieve" in a3 and "px" not in a3
    assert "3 px" in a4 and "20 % tapado" in a4
    con_parte = [x for lab, x in r[1] if "parte del área tapada" in lab]
    assert con_parte == [["2026-12-05"]], r[1]


def test_la_pagina_dice_desde_cuanto_se_marca_no_observable():
    html = " ".join((EXP / "nhi.html").read_text(encoding="utf-8").split())
    assert "la mitad o más del área tapada" in html and "% tapado" in html


RANGO = """const rango = () => ["g-pix", "g-rad", "g-vrp"].map((g) => { const x = graficos[g].options.scales.x; return [x.min, x.max].map((v) => new Date(v).toISOString().slice(0, 10)); });
const vrp = () => graficos["g-vrp"].data.datasets[0].data.map((p) => p.y);
"""


@pytest.mark.parametrize("solo", ["false", "true"])
def test_el_vrp_posterior_a_la_ultima_toma_queda_dentro_del_eje(solo):
    r = _node(RANGO + f'els["chk-solo-nhi"].checked = {solo}; vm.runInContext("filtrar()", ctx); return [rango(), vrp()];')
    assert r[0] == [["2026-12-01", "2026-12-24"]] * 3, "los tres gráficos comparten eje y llegan a hoy, con o sin filtro"
    assert r[1] == [0.4, 9.2]


def test_90_dias_son_los_ultimos_90_no_los_previos_a_la_ultima_toma():
    r = _node(RANGO + 'series.b.tomas = [toma("b0", "2026-05-01T14:00:00Z", 2, 0), toma("b1", "2026-06-01T14:00:00Z", 5, 0)];'
              'els["sel-periodo"].value = "90"; await elegir("b"); return [rango()[0], els["mosaico"]._h, els["estado"].textContent];')
    assert r[0] == ["2026-09-25", "2026-12-24"] and "Sin tomas en este período" in r[1]
    assert "última toma hace 205 días" in r[2]


def test_el_eje_del_tiempo_dice_el_anio():
    r = _node('return graficos["g-vrp"].options.scales.x.time.displayFormats;')
    assert all("yy" in v for v in r.values()), r


def test_la_radiancia_tambien_marca_lo_no_observable():
    r = _node('return graficos["g-rad"].data.datasets.filter((d) => d.label === "no observable").map((d) => d.data.length);')
    assert r == [1]


def _portal(prueba):
    html = (EXP / "serie-detenida.html").read_text(encoding="utf-8")
    funciones = "".join(html[html.index(ini):html.index("\n}\n", html.index(ini)) + 3]
                        for ini in ("async function fetchJSON(", "async function loadVolcano(", "function latestVRP(", "function textoTarjeta("))
    if not shutil.which("node"):
        pytest.skip("sin node")
    js = f"const BASE_PATH = '', allData = {{}}; {funciones} (async () => {{ {prueba} }})().then((x) => console.log(JSON.stringify(x)));"
    r = subprocess.run(["node", "-"], input=js, capture_output=True, text=True, encoding="utf-8", timeout=30)
    assert r.returncode == 0, r.stderr[-800:]
    return json.loads(r.stdout)


def test_el_portal_no_dice_sin_deteccion_donde_no_hay_datos():
    """Parte de los records, como la tarjeta: una pasada sin calor en 48 h es «sin detección»; ninguna pasada, no."""
    r = _portal('const h = (n) => new Date(Date.now() - n * 3.6e6).toISOString(), t = (records, extra) => textoTarjeta({ records, ...extra }, latestVRP(records));'
                'return [t([{ datetime_utc: h(5), sensor: "MODIS_AQUA", vrp_mw: 0 }]), t([{ datetime_utc: h(5), sensor: "VIIRS_NOAA20" }]),'
                't([{ datetime_utc: h(60), sensor: "MODIS_AQUA", vrp_mw: 0 }]), t([]), t([], { loadFailed: true }),'
                't([{ datetime_utc: h(5), sensor: "MODIS_AQUA", vrp_mw: 3 }])];')
    assert r == ["sin detección", "sin detección", "sin datos en 48 h", "sin datos en 48 h", "no se pudo leer", "MW (48h max)"]


def test_un_json_cortado_del_portal_cuenta_como_falla_de_carga():
    assert _portal('globalThis.fetch = async () => ({ ok: true, json: async () => JSON.parse("{\\"records\\": [") });'
                   'await loadVolcano({ name: "X" }); return allData.X.loadFailed;') is True


def test_el_refresco_del_portal_pone_al_dia_el_aviso():
    html = (EXP / "serie-detenida.html").read_text(encoding="utf-8")
    assert "reportDataAvailability();" in html[html.index("setInterval(async () => {\n    await Promise.all(VOLCANOES"):][:300]


def test_cambiar_de_volcan_cancela_el_detalle_que_venia_en_camino():
    """Clic en una toma con recorte lento y cambio de volcán: el detalle del anterior no se abre sobre el nuevo."""
    r = _node('red.imgEspera["a1.png"] = 60; const p = vm.runInContext("abrir(0)", ctx); await dormir(5); await elegir("b"); await p; await dormir(80);'
              'return [E().area, els["modal"] ? els["modal"].style.display || "" : "", els["m-det"] ? els["m-det"]._h : ""];')
    assert r[0] == "b" and r[1] != "flex" and "2026-12-01" not in r[2], r


def test_un_detalle_abierto_mientras_carga_el_otro_volcan_se_cierra():
    r = _node('red.espera.b = 60; const p = elegir("b"); await dormir(5); await vm.runInContext("abrir(0)", ctx); const antes = els["modal"].style.display;'
              'await p; return [antes, els["modal"].style.display];')
    assert r == ["flex", "none"]


def test_si_no_hay_nada_cargado_y_falla_el_segundo_pedido_se_dice():
    r = _node('vm.runInContext("estado.serie = null", ctx); red.espera.a = 60; const p = vm.runInContext(\'cargarArea("a")\', ctx); await dormir(5);'
              'red.falla.b = true; let escapo = false; try { await elegir("b"); } catch (e) { escapo = true; } const texto = els["estado"].textContent; await p;'
              'return [escapo, texto, els["estado"].textContent];')
    assert r[0] is False and r[1] == r[2] and r[1].startswith("No se pudieron leer los datos"), r


@pytest.mark.parametrize("frac,texto", [(0.4999, "49 % tapado"), (0.495, "49 % tapado"), (0.004, "1 % tapado"), (0.2, "20 % tapado")])
def test_el_porcentaje_no_se_redondea_a_la_mitad_ni_a_cero(frac, texto):
    r = _node(f'series.b.tomas = [toma("b1", "2026-12-03T14:00:00Z", 0, {frac})]; await elegir("b");'
              'return [fichas()[0], graficos["g-pix"].data.datasets.find((d) => d.label.includes("parte del área")).data.length];')
    assert texto in r[0] and r[1] == 1, r
