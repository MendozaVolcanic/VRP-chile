# -*- coding: utf-8 -*-
"""Mapa de la búsqueda ciega v2 de un volcán: celdas candidatas (375 m) sobre imagen Esri, calor conocido, controles
positivos y celdas no analizables. Lee ciega2_<Volcan>_resumen.json y ciega2_<Volcan>_celdas.npz.
Uso: python mapa2.py <Volcan> [umbral_posthoc_K]  -> mapa2_<Volcan>.html, mapa2_<Volcan>.png (grilla) y mapa2_<Volcan>_sitio<k>.png
(zoom a cada sitio del nulo)."""
import importlib.util, json, os, sys
import numpy as np
from playwright.sync_api import sync_playwright

AQUI = os.path.dirname(os.path.abspath(__file__))
V = sys.argv[1]
spec = importlib.util.spec_from_file_location("c2", os.path.join(AQUI, "ciega2.py"))
c2 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(c2)
C = c2.CONF[V]
r = json.load(open(os.path.join(AQUI, f"ciega2_{V}_resumen.json"), encoding="utf-8"))
z = np.load(os.path.join(AQUI, f"ciega2_{V}_celdas.npz"))
lat0 = float(np.mean(z["lat"]))
h = 0.375 / 2 / 111.2
hl = h / np.cos(np.radians(lat0))
T = r["umbral_T"]


def celdas(mask, extra=None):
    return [[round(float(a), 5), round(float(b), 5), round(float(s), 3), round(float(q), 3)]
            for a, b, s, q in zip(z["lat"][mask], z["lon"][mask], z["S"][mask], z["R"][mask])]


cand = celdas(z["cand"])
U = float(sys.argv[2]) if len(sys.argv) > 2 else None   # capa POST HOC: celdas con S >= U y R > 0 (no candidatas)
post = celdas(z["analiz"] & ~z["agua"] & (z["S"] >= U) & (z["R"] > 0) & ~z["cand"]) if U is not None else []
casi = celdas(z["analiz"] & ~z["cand"] & (z["S"] > 0.8 * T) & ~z["agua"])
noan = [[round(float(a), 5), round(float(b), 5)] for a, b in zip(z["lat"][z["sin_ctrl"] | z["pocas"]], z["lon"][z["sin_ctrl"] | z["pocas"]])]
conocidos = [[nm, la, lo, rr] for nm, la, lo, rr in C["conocidos"]] + [[C["crater"][0], C["crater"][1], C["crater"][2], C["crater"][3]]]
D = {"post": post, "U": U, "cand": cand, "casi": casi, "noan": noan, "conocidos": conocidos, "sitios": r["sitios"], "h": h, "hl": hl,
     "lim": [[float(z["lat"].min()), float(z["lon"].min())], [float(z["lat"].max()), float(z["lon"].max())]], "T": T, "V": V,
     "np": r["n_pasadas"]}
html = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Búsqueda ciega v2: __V__</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#m{height:100%;margin:0}.ley{background:#fff;padding:6px 9px;font:13px sans-serif;line-height:1.5;max-width:380px}
.leaflet-tooltip.etq{font:12px sans-serif;font-weight:bold;padding:1px 4px}</style></head><body><div id="m"></div><script>
const D = __D__; const mapa = L.map('m');
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {maxZoom: 19, attribution: 'Imágenes: Esri, Maxar, Earthstar Geographics'}).addTo(mapa);
L.rectangle(D.lim, {color: '#fff', weight: 1.5, fill: false, dashArray: '6 4'}).addTo(mapa).bindTooltip('Grilla de la vía, 51 x 51 km');
D.noan.forEach(c => L.rectangle([[c[0]-D.h, c[1]-D.hl], [c[0]+D.h, c[1]+D.hl]], {color: '#888', weight: 0, fillOpacity: 0.35}).addTo(mapa));
D.casi.forEach(c => L.rectangle([[c[0]-D.h, c[1]-D.hl], [c[0]+D.h, c[1]+D.hl]], {color: '#ffa500', weight: 1, fillOpacity: 0.15}).addTo(mapa).bindTooltip('S ' + c[2].toFixed(2) + ' K, R ' + c[3].toFixed(2)));
D.post.forEach(c => L.rectangle([[c[0]-D.h, c[1]-D.hl], [c[0]+D.h, c[1]+D.hl]], {color: '#ffff00', weight: 2, fillOpacity: 0.25}).addTo(mapa).bindTooltip('POST HOC (no candidata): S ' + c[2].toFixed(2) + ' K, R ' + c[3].toFixed(2)));
D.cand.forEach(c => L.rectangle([[c[0]-D.h, c[1]-D.hl], [c[0]+D.h, c[1]+D.hl]], {color: '#ff00ff', weight: 2, fillOpacity: 0.35}).addTo(mapa).bindTooltip('Candidata: S ' + c[2].toFixed(2) + ' K, R ' + c[3].toFixed(2)));
D.conocidos.forEach(([n, la, lo, rr]) => { L.circle([la, lo], {radius: rr * 1000, color: '#00e5ff', weight: 1, fill: false}).addTo(mapa);
  L.circleMarker([la, lo], {radius: 4, color: '#000', weight: 1, fillColor: '#00e5ff', fillOpacity: 1}).addTo(mapa).bindTooltip(n, {permanent: true, direction: 'right', className: 'etq'}); });
D.sitios.filter(s => s.en_nulo).forEach((s, i) => L.marker([s.lat, s.lon]).addTo(mapa).bindTooltip('Sitio ' + (i + 1) + ' (nulo): S ' + s.S.toFixed(2) + ' K, ' + s.celdas + ' celdas, ' + s.alt_m + ' m' + (s.bosque ? ', bosque' : ''), {permanent: true, direction: 'left', className: 'etq'}));
const ley = L.control({position: 'bottomleft'}); ley.onAdd = () => { const d = L.DomUtil.create('div', 'ley'); d.innerHTML =
 '<b>Búsqueda ciega v2: ' + D.V + '</b><br>VIIRS 375, ' + D.np + ' pasadas nocturnas de verano y otoño (2025-12-15 a 2026-05-31)<br>' +
 '<span style="color:#ff00ff">■</span> candidata: suben I04 e I05 (S = mín(I04 menos I05, I05) &gt; ' + D.T.toFixed(2) + ' K) y el exceso es mayor con cenit bajo<br>' +
 '<span style="color:#ffa500">■</span> S sobre el 80 % del umbral, no candidata<br>' + (D.U !== null ? '<span style="color:#ffff00">■</span> POST HOC, no candidata: S ≥ ' + D.U.toFixed(2) + ' K y R &gt; 0 (umbral que dejaría salir al campo de control)<br>' : '') + '<span style="color:#888">■</span> no analizable (sin controles o pocas pasadas)<br>' +
 '<span style="color:#00e5ff">○</span> calor conocido con su radio'; return d; }; ley.addTo(mapa);
mapa.fitBounds(D.lim);
</script></body></html>"""
ruta = os.path.join(AQUI, f"mapa2_{V}.html")
open(ruta, "w", encoding="utf-8").write(html.replace("__D__", json.dumps(D, ensure_ascii=False)).replace("__V__", V))
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page(viewport={"width": 1300, "height": 1100})
    pg.goto("file:///" + ruta.replace("\\", "/"), wait_until="networkidle", timeout=120000)
    pg.wait_for_timeout(5000)
    pg.screenshot(path=os.path.join(AQUI, f"mapa2_{V}.png"))
    if U is not None:
        from scipy import ndimage
        n = int(z["n"])
        m = (z["analiz"] & ~z["agua"] & (z["S"] >= U) & (z["R"] > 0) & z["nulo"]).reshape(n, n)
        lab, nl = ndimage.label(m, structure=np.ones((3, 3), int))
        for kk in range(1, nl + 1):
            ii = np.flatnonzero(lab.ravel() == kk)
            pk = ii[np.argmax(z["S"][ii])]
            pg.evaluate(f"mapa.setView([{z['lat'][pk]},{z['lon'][pk]}],14)")
            pg.wait_for_timeout(4000)
            pg.screenshot(path=os.path.join(AQUI, f"mapa2_{V}_posthoc{kk}.png"))
            print(f"posthoc {kk}: {z['lat'][pk]:.5f}, {z['lon'][pk]:.5f} S {z['S'][pk]:+.3f} R {z['R'][pk]:+.3f} M4 {z['M4'][pk]:+.3f} M5 {z['M5'][pk]:+.3f} "
                  f"elev {z['elev'][pk]:.0f} pend {z['pend'][pk]:.1f} orient {z['orient'][pk]:.0f} celdas {len(ii)}")
    for i, s in enumerate([s for s in r["sitios"] if s["en_nulo"]], 1):
        pg.evaluate(f"mapa.setView([{s['lat']},{s['lon']}],14)")
        pg.wait_for_timeout(4000)
        pg.screenshot(path=os.path.join(AQUI, f"mapa2_{V}_sitio{i}.png"))
    for nm, (la, lo) in C["positivos"].items():
        pg.evaluate(f"mapa.setView([{la},{lo}],14)")
        pg.wait_for_timeout(4000)
        pg.screenshot(path=os.path.join(AQUI, f"mapa2_{V}_control_{nm}.png"))
    b.close()
print(V, len(cand), "candidatas,", len(casi), "casi,", len(noan), "no analizables")
