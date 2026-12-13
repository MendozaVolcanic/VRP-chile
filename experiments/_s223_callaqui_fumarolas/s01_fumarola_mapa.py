# -*- coding: utf-8 -*-
"""S223 Callaqui, paso 1: posición de la fumarola del mapa geológico de Moreno y Lahsen (1986), Fig. 2.

POR QUÉ. Ningún texto accesible da coordenadas de las fumarolas de Callaqui. El único documento con posición es el
mapa geológico simplificado de Moreno y Lahsen (1986, Rev. Asoc. Geol. Argentina XLI (1-2): 1-8, Fig. 2, p. 4), que
trae un símbolo de fumarola en la cumbre, etiquetas geográficas en el marco y una grilla interna de 5 km. Aquí se
georreferencia ese símbolo de dos maneras independientes y con los dos datum posibles, para que la incertidumbre sea
la dispersión entre variantes y no una cifra elegida.

Entrada: fuentes/dl3/raga_793.pdf (descargado de revista.geologica.org.ar/raga/article/download/793/836/2611).
Mapa rotado: el norte apunta a la IZQUIERDA de la página (flecha de la Fig. 2), así que x de página = latitud
(crece hacia el sur) e y de página = longitud (crece hacia el oeste).

Calibraciones (en píxeles de la página renderizada a 110 dpi, que es la resolución nativa del escaneo, ~105 dpi):
  G (etiquetas geográficas): centro de las etiquetas 55' y 38°00' (marco superior) y 20', 25', 30', 35' (marco
    izquierdo), medidas por columnas/filas oscuras junto al marco.
  U (grilla interna): líneas largas detectadas (fracción oscura máxima por fila y columna); separación ~171 px = 5 km.
    Su valor redondo (N 5.800.000 y 5.795.000; E 280.000, 285.000 y 290.000) se identifica con la calibración G
    (diferencias < 300 m, la grilla es de 5 km, sin ambigüedad).
Datum: el artículo no lo declara. Cartografía chilena de 1986: lo habitual era PSAD56; se dan las dos hipótesis
(PSAD56 / UTM 19S, EPSG:24879, y WGS84, EPSG:32719 / EPSG:4326).
Salida: salidas/fumarola_mapa.csv y salidas/s01_salida.txt
"""
import csv, io, os, sys
import fitz
import numpy as np
from PIL import Image
from pyproj import Transformer

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
PDF = os.path.join(BASE, "fuentes", "dl3", "raga_793.pdf")
OUT = os.path.join(BASE, "salidas")
os.makedirs(OUT, exist_ok=True)
DPI = 110
UMBRAL = 110  # gris < 110 = trazo


def pagina():
    d = fitz.open(PDF)
    pm = d[3].get_pixmap(dpi=DPI)
    return np.array(Image.frombytes("RGB", (pm.width, pm.height), pm.samples).convert("L"))


def lineas_largas(a):
    oscuro = a < 120
    fr = oscuro[155:1080, 155:800].mean(axis=1)
    fc = oscuro[155:1080, 155:800].mean(axis=0)
    # agrupa filas/columnas contiguas con fracción > 0,35 y devuelve el centro de cada grupo
    def grupos(v, off):
        idx = np.where(v > 0.35)[0] + off
        out, act = [], []
        for i in idx:
            if act and i - act[-1] > 2:
                out.append(float(np.mean(act))); act = []
            act.append(i)
        if act:
            out.append(float(np.mean(act)))
        return out
    # Las tramas de las unidades geológicas también dan filas oscuras (series cada ~6 px). La grilla es un retículo
    # regular: se busca el paso s (168-175 px) y el origen (una candidata) que alinean más candidatas a ±1,5 px de
    # origen + k·s; en empate, el de menor residuo. Sólo esas candidatas son grilla.
    def de_grilla(v):
        v = np.array(v); mejor = (0, 1e9, [])
        for s in np.arange(168, 175.01, 0.25):
            for o in v:
                k = np.round((v - o) / s); res = np.abs(v - (o + k * s)); m = res <= 1.5
                cand = (int(m.sum()), float(res[m].sum()), list(v[m]))
                if cand[0] > mejor[0] or (cand[0] == mejor[0] and cand[1] < mejor[1]):
                    mejor = cand
        return [float(x) for x in mejor[2]]
    return de_grilla(grupos(fr, 155)), de_grilla(grupos(fc, 155))


def centroide_simbolo(a):
    """Símbolo sólido de la cumbre: componente oscura en la ventana x 432-452, y 563-578 (fuera de la línea de grilla
    de las filas 567-569 se toma tal cual; la línea cruza el símbolo, así que se excluyen esas filas del centroide)."""
    sub = a[563:579, 432:452] < UMBRAL
    ys, xs = np.nonzero(sub)
    ys = ys + 563; xs = xs + 432
    m = ~np.isin(ys, [567, 568, 569])
    return float(xs[m].mean()), float(ys[m].mean()), int(m.sum())


def main():
    a = pagina()
    filas, cols = lineas_largas(a)
    xs, ys, npx = centroide_simbolo(a)
    lin = [f"filas largas (y, longitud constante): {[round(f,1) for f in filas]}",
           f"columnas largas (x, latitud constante): {[round(c,1) for c in cols]}",
           f"centroide del símbolo: x={xs:.1f} y={ys:.1f} ({npx} px)"]

    # --- calibración G: etiquetas geográficas (centros medidos en S223, ver docstring) ---
    LAT_ETQ = {(37, 55): 393.0, (38, 0): 710.0}          # x de página
    LON_ETQ = {20: 227.0, 25: 483.0, 30: 737.0, 35: 991.0}  # y de página, minutos de 71°
    px_lat = (LAT_ETQ[(38, 0)] - LAT_ETQ[(37, 55)]) / 5.0   # px por minuto de latitud
    yl = np.array(list(LON_ETQ.values())); ml = np.array(list(LON_ETQ.keys()), float)
    b, c0 = np.polyfit(yl, ml, 1)                            # minuto = b*y + c0
    lat_g = -(37 + (55 + (xs - LAT_ETQ[(37, 55)]) / px_lat) / 60)
    lon_g = -(71 + (b * ys + c0) / 60)
    lin.append(f"G: {px_lat:.1f} px/min lat, {1/b:.1f} px/min lon; símbolo lat {lat_g:.5f} lon {lon_g:.5f} (datum del mapa)")

    # --- calibración U: grilla de 5 km ---
    # columnas (x) = N constante; filas (y) = E constante. Se emparejan con su valor redondo vía la calibración G.
    t_w = Transformer.from_crs(4326, 32719, always_xy=True)
    def g_ll(x, y):
        return -(37 + (55 + (x - LAT_ETQ[(37, 55)]) / px_lat) / 60), -(71 + (b * y + c0) / 60)
    cn, cnv, fe, fev = [], [], [], []
    for x in cols:
        la, lo = g_ll(x, 567.0); E, N = t_w.transform(lo, la)
        cn.append(x); cnv.append(round(N / 5000) * 5000)
        lin.append(f"  columna x={x:.1f}: N(G)={N:.0f} -> {cnv[-1]} (dif {N - cnv[-1]:+.0f} m)")
    for y in filas:
        la, lo = g_ll(500.0, y); E, N = t_w.transform(lo, la)
        fe.append(y); fev.append(round(E / 5000) * 5000)
        lin.append(f"  fila y={y:.1f}: E(G)={E:.0f} -> {fev[-1]} (dif {E - fev[-1]:+.0f} m)")
    kn, n0 = np.polyfit(cn, cnv, 1); ke, e0 = np.polyfit(fe, fev, 1)
    N_s = kn * xs + n0; E_s = ke * ys + e0
    res_n = np.array(cnv) - (kn * np.array(cn) + n0); res_e = np.array(fev) - (ke * np.array(fe) + e0)
    lin.append(f"U: {abs(5000/kn/5000*5000/1):.0f}; escala N {abs(kn):.2f} m/px, E {abs(ke):.2f} m/px; residuos N {np.round(res_n,0)}, E {np.round(res_e,0)}")
    lin.append(f"U: símbolo E={E_s:.0f} N={N_s:.0f} (UTM 19S, datum del mapa)")

    # --- variantes en WGS84 ---
    p56_utm = Transformer.from_crs(24879, 4326, always_xy=True)   # PSAD56 / UTM 19S -> WGS84
    p56_geo = Transformer.from_crs(4248, 4326, always_xy=True)    # PSAD56 geográficas -> WGS84
    w_utm = Transformer.from_crs(32719, 4326, always_xy=True)
    var = {}
    lo, la = p56_utm.transform(E_s, N_s); var["U_PSAD56"] = (la, lo)
    lo, la = w_utm.transform(E_s, N_s); var["U_WGS84"] = (la, lo)
    lo, la = p56_geo.transform(lon_g, lat_g); var["G_PSAD56"] = (la, lo)
    var["G_WGS84"] = (lat_g, lon_g)
    la_m = float(np.mean([v[0] for v in var.values()])); lo_m = float(np.mean([v[1] for v in var.values()]))

    def km(a1, o1, a2, o2):
        r = np.pi / 180
        x = np.sin((a2 - a1) * r / 2) ** 2 + np.cos(a1 * r) * np.cos(a2 * r) * np.sin((o2 - o1) * r / 2) ** 2
        return 2 * 6371.0 * np.arcsin(np.sqrt(x))
    with open(os.path.join(OUT, "fumarola_mapa.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["variante", "lat_wgs84", "lon_wgs84", "dist_a_media_km"])
        for k, (la, lo) in var.items():
            d = km(la, lo, la_m, lo_m)
            w.writerow([k, round(la, 5), round(lo, 5), round(float(d), 3)])
            lin.append(f"{k}: {la:.5f} {lo:.5f} (a {d:.3f} km de la media)")
        w.writerow(["media", round(la_m, 5), round(lo_m, 5), 0])
    disp = max(km(v[0], v[1], la_m, lo_m) for v in var.values())
    lin.append(f"media de las 4 variantes: {la_m:.5f} {lo_m:.5f}; dispersión máxima {disp:.3f} km")
    lin.append(f"distancia de la media al punto de GVP (-37.92, -71.45): {km(la_m, lo_m, -37.92, -71.45):.3f} km")
    lin.append(f"distancia de la media al punto de volcanoes.yaml (ficha RNVV, S190) y centro de grilla (-37.93, -71.45): {km(la_m, lo_m, -37.93, -71.45):.3f} km")
    txt = "\n".join(lin)
    open(os.path.join(OUT, "s01_salida.txt"), "w", encoding="utf-8").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
