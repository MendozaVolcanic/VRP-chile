# Mapa del piloto de la búsqueda ciega (Cordón Caulle): celdas candidatas (375 m) sobre imagen Esri, puntos conocidos,
# borde del recorte y del conjunto nulo. Lee ciega_resumen.json y ciega_celdas.npz; escribe mapa_ciega.html y PNG.
import json, os, numpy as np
from playwright.sync_api import sync_playwright
AQUI = os.path.dirname(os.path.abspath(__file__))
r = json.load(open(os.path.join(AQUI, "ciega_resumen.json"), encoding="utf-8"))
z = np.load(os.path.join(AQUI, "ciega_celdas.npz"))
h = 0.375 / 2 / 111.2; hl = h / np.cos(np.radians(-40.5))
cand = [[float(a), float(b), float(m)] for a, b, m, c in zip(z["lat"], z["lon"], z["m"], z["cand"]) if c]
casi = [[float(a), float(b), float(m)] for a, b, m, ok, c, mA, mB in zip(z["lat"], z["lon"], z["m"], z["ok"], z["cand"], z["mA"], z["mB"])
        if ok and not c and mA > 0.9 * r["umbral_A"] and mB > 0.9 * r["umbral_B"]]
conocidos = [["Cráter 2011", -40.525499, -72.146137], ["El Azufral", -40.5456, -72.1710], ["Las Sopas", -40.495410, -72.160323],
             ["Los Venados", -40.47244, -72.19473], ["Trahuilco", -40.45212, -72.2547], ["Los Baños", -40.53585, -72.14927],
             ["Volcán Puyehue (punto del catálogo)", -40.59, -72.117]]
D = {"cand": cand, "casi": casi, "conocidos": conocidos, "sitios": r["sitios"], "h": h, "hl": hl,
     "caja": [[-40.495410 - 12 / 111.2, -72.160323 - 12 / 111.2 / np.cos(np.radians(-40.5))], [-40.495410 + 12 / 111.2, -72.160323 + 12 / 111.2 / np.cos(np.radians(-40.5))]]}
html = """<!DOCTYPE html><html lang="es"><head><meta charset="utf-8"><title>Búsqueda ciega, piloto Cordón Caulle</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"><script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<style>html,body,#m{height:100%;margin:0}.ley{background:#fff;padding:6px 9px;font:13px sans-serif;line-height:1.5;max-width:360px}
.leaflet-tooltip.etq{font:12px sans-serif;font-weight:bold;padding:1px 4px}</style></head><body><div id="m"></div><script>
const D = __D__; const mapa = L.map('m');
L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}', {maxZoom: 19, attribution: 'Imágenes: Esri, Maxar, Earthstar Geographics'}).addTo(mapa);
L.rectangle(D.caja, {color: '#fff', weight: 1.5, fill: false, dashArray: '6 4'}).addTo(mapa).bindTooltip('Recorte de ±12 km (etapa 2b)');
D.casi.forEach(c => L.rectangle([[c[0]-D.h, c[1]-D.hl], [c[0]+D.h, c[1]+D.hl]], {color: '#ffa500', weight: 1, fillOpacity: 0.15}).addTo(mapa).bindTooltip('Casi: sobre el 90 % de ambos umbrales; m ' + c[2].toFixed(2) + ' K'));
D.cand.forEach(c => L.rectangle([[c[0]-D.h, c[1]-D.hl], [c[0]+D.h, c[1]+D.hl]], {color: '#ff00ff', weight: 2, fillOpacity: 0.35}).addTo(mapa).bindTooltip('Candidata: m ' + c[2].toFixed(2) + ' K'));
D.conocidos.forEach(([n, la, lo]) => L.circleMarker([la, lo], {radius: 5, color: '#000', weight: 1, fillColor: '#00e5ff', fillOpacity: 1}).addTo(mapa).bindTooltip(n, {permanent: true, direction: 'right', className: 'etq'}));
D.sitios.filter(s => s.en_nulo).forEach((s, i) => L.marker([s.lat, s.lon]).addTo(mapa).bindTooltip('Sitio nuevo ' + (i + 1) + ': m ' + s.m_K.toFixed(2) + ' K, ' + s.celdas + ' celdas, ' + s.alt_m + ' m' + (s.bosque ? ', en bosque' : ''), {permanent: true, direction: 'left', className: 'etq'}));
const ley = L.control({position: 'bottomleft'}); ley.onAdd = () => { const d = L.DomUtil.create('div', 'ley'); d.innerHTML =
 '<b>Búsqueda ciega, piloto Cordón Caulle</b><br>VIIRS 375, I04 menos I05, 504 pasadas de verano y otoño (2025-12-15 a 2026-05-31)<br>' +
 '<span style="color:#ff00ff">■</span> celda candidata (replica en noches pares e impares sobre el percentil 99,5 del nulo, positiva en ≥ 60 % de las pasadas)<br>' +
 '<span style="color:#ffa500">■</span> casi candidata (sobre el 90 % de ambos umbrales)<br><span style="color:#00e5ff">●</span> calor conocido (Dorsch 2003, cráter 2011)'; return d; }; ley.addTo(mapa);
mapa.fitBounds(D.caja);
</script></body></html>"""
open(os.path.join(AQUI, "mapa_ciega.html"), "w", encoding="utf-8").write(html.replace("__D__", json.dumps(D, ensure_ascii=False)))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1300, "height": 1050})
    pg.goto("file:///" + os.path.join(AQUI, "mapa_ciega.html").replace("\\", "/"), wait_until="networkidle", timeout=120000)
    pg.wait_for_timeout(4000); pg.screenshot(path=os.path.join(AQUI, "mapa_ciega.png"))
    pg.evaluate("mapa.setView([-40.5915,-72.15],14)"); pg.wait_for_timeout(4000); pg.screenshot(path=os.path.join(AQUI, "mapa_ciega_sitios_nuevos.png"))
    b.close()
print(len(cand), "candidatas,", len(casi), "casi")
