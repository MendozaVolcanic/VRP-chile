"""Mide la cifra «Energía emitida en el período (VRE)» que muestra el tablero y la compara con otros métodos.

POR QUÉ. La cifra se lee de la página ya dibujada (texto del elemento .vc-energia), no de una réplica en Python:
así entran los mismos filtros que ve quien mira. Los métodos alternativos se calculan dentro de la misma página,
con las mismas funciones de publicación (isValidDetection, isSensorVisible, mirovaEqVrpDisplay, isThermalArtifact).
El script comprueba que su suma «por pasada x 6 h» reproduce el texto de la página de origin/main («antes») y que «promedio de la noche x 24 h» reproduce el de la página
del árbol de trabajo («después»); si no, los demás números no valen.

Uso, desde la raíz del repositorio (levanta su propio servidor):
    python experiments/_s254_vre/medir_vre.py [--salida experiments/_s254_vre/medicion.json]
"""
import argparse
import functools
import http.server
import json
import subprocess
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
PERIODOS = [30, 365, 0]

MEDIR = r"""
async (periodos) => {
  const MS_DIA = 86400000;
  const lunes = t => { const d = new Date(t); const k = (d.getUTCDay() + 6) % 7;
    return Date.UTC(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate()) - k * MS_DIA; };
  const agrupar = (xs, clave) => { const m = new Map();
    for (const x of xs) { const k = clave(x); if (!m.has(k)) m.set(k, []); m.get(k).push(x); } return m; };
  const media = a => a.reduce((s, x) => s + x, 0) / a.length;
  const salida = [];
  for (const v of VOLCANOES.filter(v => v.hasMirova)) {
    await loadVolcano(v, { full: true });
    const d = allData[v.name];
    if (!d || d.falla) throw new Error("sin datos: " + v.name);
    const innerKm = v.inner_radius_km ?? 10;
    for (const dias of periodos) {
      currentVolcano = v; currentPeriodo = { dias }; detailSensor = "COMB"; includeFarDistance = false;
      const ahora = Date.now();
      renderDetail();
      const texto = document.querySelector(".vc-energia").textContent;
      const noche = Periodo.filtrar(d.records, currentPeriodo, ahora)
        .filter(r => r._diurna !== true && isSensorVisible(r));
      const pasadas = noche.map(r => {
        const v_mw = !isValidDetection(r) || isThermalArtifact(r, innerKm) ? 0 : mirovaEqVrpDisplay(r, innerKm, false);
        const t = parseUtcMs(r.datetime_utc);
        return { t, fecha: new Date(t).toISOString().slice(0, 10), v: v_mw > 0 ? v_mw : 0, sensor: sensorGroup(r.sensor),
                 medida: v_mw > 0 || !(r.diag_codigo_mirova && r.diag_codigo_mirova.motivo_vacio) };
      }).sort((a, b) => a.t - b.t);
      const porNoche = xs => [...agrupar(xs.filter(p => p.medida), p => p.fecha).values()]
        .reduce((s, ps) => s + media(ps.map(p => p.v)) * 24 * 3.6, 0);
      const noches = agrupar(pasadas, p => p.fecha);
      const semanas = agrupar(pasadas, p => lunes(p.t));
      const t0 = dias ? ahora - dias * MS_DIA : (pasadas.length ? pasadas[0].t : ahora);
      // días de la semana que caen dentro de la ventana y ya transcurrieron: evita cobrar 7 días a una semana cortada
      const diasSemana = l => Math.max(0, Math.min(7, Math.ceil((Math.min(l + 7 * MS_DIA, ahora) - Math.max(l, t0)) / MS_DIA)));
      const GJ = 3.6;   // MW x h -> GJ
      let porPasada = 0, nocheDet = 0, semTodas = 0, semDet = 0, trapecios = 0, maxHoras = 0, maxDet = 0;
      let nochesDet = 0;
      for (const p of pasadas) porPasada += p.v * 6 * GJ;
      for (const ps of noches.values()) {
        const det = ps.filter(p => p.v > 0).map(p => p.v);
        if (det.length) { nocheDet += media(det) * 24 * GJ; nochesDet++; }
        maxDet = Math.max(maxDet, det.length); maxHoras = Math.max(maxHoras, det.length * 6);
      }
      for (const [l, ps] of semanas) {
        const det = ps.filter(p => p.v > 0).map(p => p.v), h = diasSemana(l) * 24;
        semTodas += media(ps.map(p => p.v)) * h * GJ;
        if (det.length) semDet += media(det) * h * GJ;
      }
      for (let i = 1; i < pasadas.length; i++)
        trapecios += (pasadas[i].v + pasadas[i - 1].v) / 2 * (pasadas[i].t - pasadas[i - 1].t) / 3600000 * GJ;
      salida.push({ volcan: v.name, dias, texto_tablero: texto, por_pasada_6h: porPasada,
        noche_todas_24h: porNoche(pasadas), noche_solo_v375: porNoche(pasadas.filter(p => p.sensor === "VIIRS375")), noche_detecciones_24h: nocheDet, semana_todas_7d: semTodas,
        semana_detecciones_7d: semDet, trapecios, pasadas: pasadas.length,
        pasadas_con_deteccion: pasadas.filter(p => p.v > 0).length, noches: noches.size,
        noches_con_deteccion: nochesDet, max_detecciones_una_noche: maxDet, max_horas_una_noche: maxHoras });
    }
  }
  return salida;
}
"""


class Silencioso(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):
        pass


def texto_esperado(gj):
    return "Energía emitida en el período (VRE): " + (f"{gj:.1f}".replace(".", ",") + " GJ" if gj > 0 else "sin detecciones")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--salida", default="experiments/_s254_vre/medicion.json")
    ap.add_argument("--capturas", help="carpeta donde guardar una captura de Láscar antes y después")
    a = ap.parse_args()
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Silencioso, directory=str(RAIZ)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    antes_html = subprocess.check_output(["git", "show", "origin/main:frontend/index.html"], cwd=RAIZ)
    res = {}
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for nombre in ("antes", "despues"):
            pag = nav.new_page(viewport={"width": 1400, "height": 1000})
            errores = []
            pag.on("pageerror", lambda e: errores.append(str(e)))
            if nombre == "antes":
                pag.route("**/frontend/index.html*", lambda ruta: ruta.fulfill(body=antes_html, content_type="text/html; charset=utf-8"))
            pag.goto(f"http://127.0.0.1:{srv.server_port}/frontend/index.html?volcano=Lascar&dias=365", wait_until="load")
            pag.wait_for_function("typeof allData === 'object' && Object.keys(allData).length >= 11", timeout=300000)
            res[nombre] = pag.evaluate(MEDIR, PERIODOS)
            if a.capturas:
                pag.evaluate("""async () => { currentVolcano = VOLCANOES.find(v => v.name === "Lascar"); currentPeriodo = { dias: 365 };
                    detailChartTab = 3; renderDetail(); await new Promise(r => setTimeout(r, 1500)); }""")
                pag.locator(".detail-panel").screenshot(path=str(Path(a.capturas) / f"vre_{nombre}.png"))
            if errores:
                raise SystemExit(f"errores de la página ({nombre}): {errores}")
            pag.close()
        nav.close()
    srv.shutdown()
    clave = {"antes": "por_pasada_6h", "despues": "noche_todas_24h"}
    malas = [(n, f) for n in res for f in res[n] if f["texto_tablero"] != texto_esperado(f[clave[n]])]
    filas = res["antes"]
    for f, g in zip(filas, res["despues"]):
        assert (f["volcan"], f["dias"]) == (g["volcan"], g["dias"])
        f["texto_tablero_despues"] = g["texto_tablero"]
    commit = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=RAIZ, text=True).strip()
    Path(RAIZ / a.salida).write_text(json.dumps({"commit": commit, "filas": filas}, ensure_ascii=False, indent=1),
                                     encoding="utf-8")
    cols = ["por_pasada_6h", "noche_todas_24h", "noche_detecciones_24h", "semana_todas_7d",
            "semana_detecciones_7d", "trapecios", "noche_solo_v375"]
    for dias in PERIODOS:
        print(f"\n== dias={dias} (GJ)\nvolcan | " + " | ".join(cols) + " | max_det_noche")
        for f in filas:
            if f["dias"] == dias:
                print(f["volcan"], "|", " | ".join(f"{f[c]:.1f}" for c in cols), "|", f["max_detecciones_una_noche"])
    print("\nfilas:", len(filas), "x 2 versiones | texto del tablero distinto de la réplica:", len(malas))
    for n, f in malas:
        print("  ", n, f["volcan"], f["dias"], f["texto_tablero"], f[clave[n]])


if __name__ == "__main__":
    main()
