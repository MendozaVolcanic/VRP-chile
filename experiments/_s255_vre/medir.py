"""Cuánto cambia la energía radiada del tablero (VRE) con los arreglos de S255, en los 11 volcanes.

POR QUÉ. Se lee el texto de la página ya dibujada, antes (origin/main) y después (este árbol), con los mismos datos y el
mismo reloj: así entran los filtros reales. Los archivos de data/ se sirven desde origin/main con git, sin bajarlos al árbol.

Uso, desde la raíz:  python experiments/_s255_vre/medir.py --ahora 2027-01-01T09:00:00Z
"""
import argparse
import json
import mimetypes
import re
import subprocess
from pathlib import Path
from urllib.parse import unquote, urlparse

from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[2]
BASE = "http://vre.test/"
MEDIR = r"""async () => {
  const out = [];
  for (const v of VOLCANOES.filter(v => v.hasMirova)) {
    await loadVolcano(v, { full: true });
    const d = allData[v.name];
    if (!d || d.falla) throw new Error("sin datos: " + v.name);
    for (const dias of [1, 30, 365]) {
      currentVolcano = v; currentPeriodo = { dias }; detailSensor = "COMB"; includeFarDistance = false;
      renderDetail();
      const rec = Periodo.filtrar(d.records, currentPeriodo).filter(r => r._diurna !== true && isSensorVisible(r));
      const km = v.inner_radius_km ?? 10;
      const mw = r => !isValidDetection(r) || isThermalArtifact(r, km) ? 0 : mirovaEqVrpDisplay(r, km, false);
      const noMedido = r => CraterNoMedido.esNoMedido(CraterNoMedido.craterNoMedido(r));
      out.push({ volcan: v.name, dias, texto: document.querySelector(".vc-energia").textContent.split(": ")[1],
        ciegas_en_cero: rec.filter(r => !(mw(r) > 0) && !r.diag_codigo_mirova?.motivo_vacio && noMedido(r)).length,
        con_calor_y_hueco: rec.filter(r => mw(r) > 0 && noMedido(r)).length });
    }
  }
  return out;
}"""


def de_main(ruta):
    r = subprocess.run(["git", "show", "origin/main:" + ruta], cwd=RAIZ, capture_output=True)
    return r.stdout if r.returncode == 0 else None


def servir(antes):
    def f(ruta):
        p = unquote(urlparse(ruta.request.url).path).lstrip("/")
        local = RAIZ / p
        cuerpo = de_main(p) if antes or p.startswith("data/") else (local.read_bytes() if local.is_file() else None)
        if cuerpo is None:
            return ruta.fulfill(status=404, body="")
        ruta.fulfill(body=cuerpo, content_type=(mimetypes.guess_type(p)[0] or "text/plain") + "; charset=utf-8")
    return f


def gj(t):
    m = re.match(r"([\d]+,\d) GJ", t)
    return float(m[1].replace(",", ".")) if m else 0.0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ahora", required=True)
    a = ap.parse_args()
    res = {}
    with sync_playwright() as p:
        nav = p.chromium.launch()
        for nombre in ("antes", "despues"):
            pag = nav.new_page(viewport={"width": 1400, "height": 1000})
            pag.clock.set_fixed_time(a.ahora)
            errores = []
            pag.on("pageerror", lambda e: errores.append(str(e)))
            pag.route(BASE + "**", servir(nombre == "antes"))
            pag.goto(BASE + "frontend/index.html?volcano=Lascar", wait_until="load", timeout=120000)
            pag.wait_for_function("typeof allData === 'object' && Object.keys(allData).length >= 11", timeout=300000)
            res[nombre] = pag.evaluate(MEDIR)
            if errores:
                raise SystemExit(f"errores de la página ({nombre}): {errores}")
            pag.close()
        nav.close()
    filas = []
    for x, y in zip(res["antes"], res["despues"]):
        assert (x["volcan"], x["dias"]) == (y["volcan"], y["dias"])
        g, h = gj(x["texto"]), gj(y["texto"])
        filas.append({**y, "texto": None, "antes": x["texto"], "despues": y["texto"], "cambio_pct": round(100 * (h / g - 1), 3) if g else 0.0})
        filas[-1].pop("texto")
        print(" | ".join(str(filas[-1][k]) for k in ("dias", "volcan", "antes", "despues", "cambio_pct", "ciegas_en_cero", "con_calor_y_hueco")))
    datos = subprocess.check_output(["git", "rev-parse", "origin/main"], cwd=RAIZ, text=True).strip()
    (Path(__file__).parent / "medicion.json").write_text(
        json.dumps({"datos_de": datos, "ahora": a.ahora, "filas": filas}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
