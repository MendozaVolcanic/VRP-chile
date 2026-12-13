"""S221: asigna fecha a cada barra digitalizada de la Fig. 10 de Layana 2020 y la compara con el piso B de producción.

POR QUÉ: el eje x de la Fig. 10 no es lineal en días (marcas a igual distancia con intervalos de 72 a 112 días): es
una barra por imagen. Si la serie es la de todas las imágenes Landsat de USGS que contienen a Láscar (ETM+ y OLI,
órbitas 232 y 233), las marcas rotuladas tienen que caer cada 6 imágenes. Este script lo comprueba (con y sin la
escena LT08 del 2013-03-10, que es sólo térmica y no tiene SWIR) y, con la serie que cierra, pone fecha a cada barra
y la compara con lo que da el piso B en las escenas OLI corridas.

Entradas (salidas guardadas de los otros scripts de esta carpeta):
- lascar_2012_2013_buscar_salida.txt (lista de escenas de USGS M2M),
- digitalizar_fig10_salida.txt (barras y marcas medidas),
- lascar_2013_correr_salida.txt (piso B de producción por escena).
Uso: python experiments/_s221_piso_b/comparar_fig10.py
"""
import json
import re
from pathlib import Path

AQUI = Path(__file__).resolve().parent
MARCAS_ROTULADAS = ["2012-01-12", "2012-05-03", "2012-07-22", "2012-10-26", "2013-01-30", "2013-04-12",
                    "2013-05-30", "2013-07-17", "2013-09-03", "2013-11-06", "2013-12-24"]


def serie(excluir_lt08):
    ids = []
    for linea in (AQUI / "lascar_2012_2013_buscar_salida.txt").read_text(encoding="utf-8").splitlines():
        if "contiene_volcan=True" in linea:
            did = linea.split()[0]
            if excluir_lt08 and did.startswith("LT08"):
                continue
            ids.append(did)
    ids.sort(key=lambda d: (d.split("_")[3], d))
    return ids


def fecha(did):
    f = did.split("_")[3]
    return f"{f[:4]}-{f[4:6]}-{f[6:]}"


def barras_fig():
    out, panel = {}, None
    for linea in (AQUI / "digitalizar_fig10_salida.txt").read_text(encoding="utf-8").splitlines():
        if linea.startswith("== Fig. 10A"):
            panel = "S1"
        elif linea.startswith("== Fig. 10B"):
            panel = "S2"
        m = re.match(r"barra x=\s*([\d.]+) ancho=\s*\d+ valor=\s*([\d.]+)(.*)", linea)
        if m:
            out.setdefault(panel, []).append((float(m.group(1)), float(m.group(2)), "RECORTADA" in m.group(3)))
        m = re.match(r"marcas del eje x \(px\): \[(.*)\]", linea)
        if m and panel == "S1":
            marcas_s1 = [float(x) for x in m.group(1).split(",")]
    return out, marcas_s1


def piso_b():
    out, actual = {}, None
    for linea in (AQUI / "lascar_2013_correr_salida.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"== (\S+) ", linea)
        if m:
            actual = m.group(1)
            out[actual] = {}
        m = re.match(r"piso B (swir1|swir2): (.*)", linea)
        if m and actual:
            out[actual][m.group(1)] = json.loads(m.group(2))
        m = re.match(r"piso A: n_pix_alerta=(\d+)", linea)
        if m and actual:
            out[actual]["piso_a"] = int(m.group(1))
    return out


def main():
    for excluir in (False, True):
        s = serie(excluir)
        idx = [next((i for i, d in enumerate(s) if fecha(d) == f), None) for f in MARCAS_ROTULADAS]
        difs = [b - a for a, b in zip(idx, idx[1:])] if None not in idx else None
        print(f"serie {'SIN' if excluir else 'CON'} la LT08 del 2013-03-10: {len(s)} imágenes; índice de cada marca "
              f"rotulada {idx}; diferencias {difs}")
    s = serie(True)
    barras, marcas = barras_fig()
    # Marca 0 (2012-01-12) es la primera marca después del borde del marco; paso por imagen con la primera y la
    # última marca medidas en el panel A (la de 2013-12-24 es la 11.ª rotulada, índice 60 en la serie).
    m0, m_ult = marcas[1], marcas[-1]
    paso = (m_ult - m0) / 60.0
    print(f"\nmarca 2012-01-12 en x={m0}, marca 2013-12-24 en x={m_ult}; paso por imagen {paso:.3f} px")
    corrida = piso_b()
    print(f"\n{'fecha':10s} {'escena':42s} {'fig S1':>10s} {'fig S2':>8s} {'pisoA':>6s} {'B S1 (px)':>14s} "
          f"{'B S2 (px)':>14s}  resto de ranura")
    filas = {}
    for banda, lista in barras.items():
        for x, v, rec in lista:
            k = (x - m0) / paso
            i = round(k)
            filas.setdefault(i, {})[banda] = (v, rec, k - i)
    for i in sorted(filas):
        if not (0 <= i < len(s)) or fecha(s[i]) < "2013-03-01" or fecha(s[i]) > "2013-06-30":
            continue
        did = s[i]
        f = filas[i]
        s1 = f.get("S1")
        s2 = f.get("S2")
        t1 = "sin barra" if s1 is None else (f">={s1[0]:.0f} REC" if s1[1] else f"{s1[0]:.1f}")
        t2 = "sin barra" if s2 is None else f"{s2[0]:.1f}"
        resto = max(abs((s1 or (0, 0, 0))[2]), abs((s2 or (0, 0, 0))[2]))
        b = corrida.get(did)
        if b:
            bs1 = f"{b['swir1']['radiancia_w_m2_sr_um']} ({b['swir1']['n_pix']})"
            bs2 = f"{b['swir2']['radiancia_w_m2_sr_um']} ({b['swir2']['n_pix']})"
            pa = str(b["piso_a"])
        else:
            bs1 = bs2 = "no corre (ETM+)" if did.startswith("LE07") else "no corrida"
            pa = "-"
        print(f"{fecha(did):10s} {did:42s} {t1:>10s} {t2:>8s} {pa:>6s} {bs1:>14s} {bs2:>14s}  {resto:.2f}")
    # Ranuras OLI sin barra en ningún panel (valor publicado 0 o ausente).
    for did, b in corrida.items():
        i = s.index(did)
        if i not in filas:
            print(f"{fecha(did):10s} {did:42s} {'sin barra':>10s} {'sin barra':>8s} {b['piso_a']:>6d} "
                  f"{b['swir1']['radiancia_w_m2_sr_um']} ({b['swir1']['n_pix']})  {b['swir2']['radiancia_w_m2_sr_um']} "
                  f"({b['swir2']['n_pix']})")


if __name__ == "__main__":
    main()
