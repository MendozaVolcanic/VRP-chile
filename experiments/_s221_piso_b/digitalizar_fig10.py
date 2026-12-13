"""S221: digitaliza las barras de la Fig. 10A y 10B de Layana et al. 2020 (Láscar, SWIR1 y SWIR2, 2012 a 2013).

POR QUÉ: el texto (p. 24) da dos valores con fecha (372 en SWIR1 el 2013-04-28 y 193 en SWIR2 el 2013-05-14), pero
la figura tiene una barra por imagen y sirve para comparar las demás fechas. Leer barras a ojo no es un número
trazable (regla del proyecto): aquí se miden con el color de cada barra en la página renderizada (A95).

Método: renderiza la página 26 a 400 dpi, recorta cada panel, ubica el eje (fila oscura más larga abajo) y la línea
de 250 (borde superior del marco), detecta columnas con el color de la barra (azul en A, rojo en B), las agrupa en
barras y convierte la altura a W m-2 sr-1 um-1 con la escala lineal 0 a 250. Las marcas del eje x se buscan como
segmentos oscuros cortos que suben desde el eje dentro del marco. Una barra que toca el marco superior está recortada (valor >= 250).

Uso: python experiments/_s221_piso_b/digitalizar_fig10.py RUTA_PDF
"""
import sys

import fitz
import numpy as np


def panel(pdf, y0f, y1f):
    p = fitz.open(pdf)[25]
    r = p.rect
    pix = p.get_pixmap(dpi=400, clip=fitz.Rect(r.width * 0.12, r.height * y0f, r.width * 0.42, r.height * y1f))
    return np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)[:, :, :3].astype(int)


def medir(img, color):
    R, G, B = img[:, :, 0], img[:, :, 1], img[:, :, 2]
    oscuro = (R < 110) & (G < 110) & (B < 110)
    filas = oscuro.sum(axis=1)
    # Eje x: la fila oscura más larga de la mitad inferior; marco superior: la más larga de la mitad superior.
    h = img.shape[0]
    y_eje = int(np.argmax(filas[h // 2:]) + h // 2)
    y_top = int(np.argmax(filas[: h // 2]))
    if color == "azul":
        barra = (B > 150) & (R < 80) & (G > 80) & (G < 170)
    else:
        barra = (R > 200) & (G < 80) & (B < 80)
    barra[: y_top + 1] = False
    barra[y_eje:] = False
    cols = barra.sum(axis=0) > 0
    barras, x = [], 0
    while x < len(cols):
        if cols[x]:
            x1 = x
            while x1 < len(cols) and cols[x1]:
                x1 += 1
            col = barra[:, x:x1].any(axis=1)
            y_alto = int(np.argmax(col))
            valor = 250.0 * (y_eje - y_alto) / (y_eje - y_top)
            recortada = y_alto <= y_top + 2
            barras.append(((x + x1 - 1) / 2.0, x1 - x, round(valor, 1), recortada))
            x = x1
        else:
            x += 1
    # Marcas del eje: segmentos oscuros cortos que suben desde el eje, dentro del marco (filas y_eje-12 a y_eje-3).
    franja = oscuro[y_eje - 12: y_eje - 2, :]
    marcas_col = np.where(franja.sum(axis=0) >= 6)[0]
    marcas = []
    for c in marcas_col:
        if not marcas or c - marcas[-1][-1] > 2:
            marcas.append([c])
        else:
            marcas[-1].append(c)
    return y_eje, y_top, barras, [round(float(np.mean(m)), 1) for m in marcas]


def main():
    pdf = sys.argv[1]
    for nombre, (y0, y1), color in (("10A SWIR1", (0.13, 0.27), "azul"), ("10B SWIR2", (0.28, 0.42), "rojo")):
        img = panel(pdf, y0, y1)
        y_eje, y_top, barras, marcas = medir(img, color)
        print(f"\n== Fig. {nombre}: eje y={y_eje}, línea 250 y={y_top}")
        print(f"marcas del eje x (px): {marcas}")
        if len(marcas) > 1:
            print(f"separación entre marcas (px): {np.round(np.diff(marcas), 1).tolist()}")
        for xc, ancho, v, rec in barras:
            print(f"barra x={xc:7.1f} ancho={ancho:3d} valor={v:6.1f}{'  RECORTADA (>=250)' if rec else ''}")


if __name__ == "__main__":
    main()
