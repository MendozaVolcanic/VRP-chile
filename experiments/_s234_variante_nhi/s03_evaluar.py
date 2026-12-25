"""S237. Evalúa la variante NHI sin restricción contra ENMIENDA_S237.md. Se corre UNA vez.

  python s03_evaluar.py --ensayo <carpeta npz de S234>     comprueba el clasificador en tomas ya vistas
  python s03_evaluar.py <carpeta de radiancias>            corrida única: escribe resultado.json, resultado_tomas.csv e imagenes/
"""
import csv, hashlib, json, sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
from swir import laboratorio_nhi as lab, nhi  # noqa: E402

# Umbrales de ENMIENDA_S237.md, aprobados por Nicolás el 2026-12-25. No se tocan después de correr.
MAX_NUBLADAS, MAX_SOL_ALTO, MAX_DESPEJADAS = 6, 2, 1
MAX_PCT_VOLCAN, MIN_TOMAS_VOLCAN = 3.0, 2
CONTRASTE_MW, CONTRASTE_PCT, CONTRASTE_PUNTOS, CONTRASTE_MIN = 1.0, 80.0, 40.0, 10


def clases_sin_restriccion(rad):
    """NHI Tool v1.5 sin b800 > 10 en la clase alta ni b703 < 70 en la extrema, en todo píxel."""
    b703, b800, b1600, b2200 = (np.asarray(rad[k], dtype=np.float64) for k in ("b703", "b800", "b1600", "b2200"))
    swir, swnir, miss = nhi._nd(b2200, b1600), nhi._nd(b1600, b800), nhi._nd(b2200, b800)
    with np.errstate(invalid="ignore"):
        alta = (swnir > 0) & (b2200 > 2) & (b703 < 70) & (miss > -0.3)
        media = (swir > 0) & ~alta & (b2200 > 2) & (b703 < 90) & (miss > -0.6)
        extrema = ~alta & ~media & (b1600 >= 70)
    return media, alta, extrema


def contar(rad, mascara):
    """(píxeles v1.5, píxeles de la variante, máscara de la variante) en el área, sobre píxeles con las cuatro bandas."""
    ok = np.all([np.isfinite(rad[k]) for k in ("b703", "b800", "b1600", "b2200")], axis=0) & mascara
    v15 = np.any(nhi.clases_nhi_s2(rad["b703"], rad["b800"], rad["b1600"], rad["b2200"]), axis=0) & ok
    var = np.any(clases_sin_restriccion(rad), axis=0) & ok
    return int(v15.sum()), int(var.sum()), var, bool(ok[mascara].all())


def prueba_maximo(marcadas, sin_leer, maximo):
    """Una toma sin leer cuenta como si pudiera estar marcada: sólo pasa si pasaría igual con todas ellas en contra."""
    return "no pasa" if marcadas > maximo else "pasa" if marcadas + sin_leer <= maximo else "no concluyente"


def decidir(filas):
    """filas: dicts con area, papel, cielo, sol_alto, leida, marcada, vrp_max_1d_mw. Devuelve el resultado por prueba."""
    n = lambda fs: {"tomas": len(fs), "marcadas": sum(f["leida"] and f["marcada"] for f in fs), "sin_leer": sum(not f["leida"] for f in fs)}
    con = [f for f in filas if f["papel"] == "control"]
    nub = [f for f in con if f["cielo"] == "nublada"]
    out = {}
    for nombre, fs, m in (("nubladas_total", nub, MAX_NUBLADAS), ("nubladas_sol_alto", [f for f in nub if f["sol_alto"]], MAX_SOL_ALTO),
                          ("despejadas", [f for f in con if f["cielo"] == "despejada"], MAX_DESPEJADAS)):
        c = n(fs); out[nombre] = {**c, "maximo": m, "resultado": prueba_maximo(c["marcadas"], c["sin_leer"], m)}
    out["por_volcan"] = {}
    for a in sorted({f["area"] for f in nub}):
        c = n([f for f in nub if f["area"] == a])
        m = max(MIN_TOMAS_VOLCAN - 1, int(MAX_PCT_VOLCAN * c["tomas"] / 100 + 1e-9))
        out["por_volcan"][a] = {**c, "maximo": m, "resultado": prueba_maximo(c["marcadas"], c["sin_leer"], m)}
    for a, cielo in sorted({(f["area"], f["cielo"]) for f in filas if f["papel"] != "contraste"}):
        out.setdefault("informativo", {})[f"{a} {cielo}"] = n([f for f in filas if (f["area"], f["cielo"]) == (a, cielo)])
    # Contraste: acierto de las tomas marcadas contra el de las tomas en cero del mismo volcán, ponderado por marcadas.
    k = [f for f in filas if f["papel"] == "contraste" and f["leida"]]
    vrp = lambda fs: sum(float(f["vrp_max_1d_mw"]) > CONTRASTE_MW for f in fs)
    por, azar = {}, 0.0
    for a in sorted({f["area"] for f in k}):
        m, z = [f for f in k if f["area"] == a and f["marcada"]], [f for f in k if f["area"] == a and not f["marcada"]]
        tasa = 100 * vrp(z) / len(z) if z else 0.0
        por[a] = {"marcadas": len(m), "con_vrp": vrp(m), "en_cero": len(z), "en_cero_con_vrp_pct": round(tasa, 1)}
        azar += tasa * len(m)
    m = sum(x["marcadas"] for x in por.values()); aciertos = sum(x["con_vrp"] for x in por.values())
    c = {"marcadas": m, "con_vrp": aciertos, "sin_leer": sum(f["papel"] == "contraste" and not f["leida"] for f in filas), "por_volcan": por}
    if m < CONTRASTE_MIN:
        c["resultado"] = "no concluyente"
    else:
        c["pct"], c["pct_en_cero"] = round(100 * aciertos / m, 1), round(azar / m, 1)
        c["resultado"] = "pasa" if 100 * aciertos / m >= CONTRASTE_PCT and 100 * aciertos / m - azar / m >= CONTRASTE_PUNTOS else "no pasa"
    out["contraste"] = c
    todas = [out[x]["resultado"] for x in ("nubladas_total", "nubladas_sol_alto", "despejadas", "contraste")] + [x["resultado"] for x in out["por_volcan"].values()]
    out["veredicto"] = "no pasa" if "no pasa" in todas else "no concluyente" if "no concluyente" in todas else "pasa"
    return out


def imagen(rad, var, mascara, ruta, lado=560):
    """Falso color del laboratorio, sin pintar y con lo marcado en verde y el borde del área en blanco, lado a lado."""
    base = lab.imagen_falso_color(rad["b800"], rad["b1600"], rad["b2200"])
    borde = mascara & ~(np.roll(mascara, 1, 0) & np.roll(mascara, -1, 0) & np.roll(mascara, 1, 1) & np.roll(mascara, -1, 1))
    pint = base.copy(); pint[borde] = (255, 255, 255); pint[var] = (0, 255, 0)
    e = max(1, lado // base.shape[0]); sep = np.zeros((base.shape[0] * e, 8, 3), np.uint8)
    g = lambda x: np.repeat(np.repeat(x, e, 0), e, 1)
    ruta.parent.mkdir(exist_ok=True); ruta.write_bytes(lab.png_rgb(np.hstack([g(base), sep, g(pint)])))


def ensayo(base):
    """Las 950 tomas de S234: el verificador de entonces contó 471 píxeles agregados en 99 tomas de C, y 0 en A y B."""
    for s, r in (("A", 150), ("B", 100), ("C", 100)):
        px = tomas = 0
        for p in sorted(Path(base, s).glob("*.npz")):
            z = np.load(p); m = json.loads(str(z["meta"])); rad = {}
            for n, k in (("b703", "b705"), ("b800", "b800"), ("b1600", "b1600"), ("b2200", "b2200")):
                rad[n] = nhi.radiancia_toa_s2(z[k], m["off"][k], m["Q"], m["esun"][k], m["U"], m["zen"])
            x0, y0, d = m["geo"]; h, w = z["b705"].shape
            x, y = np.meshgrid(x0 + (np.arange(w) + .5) * d, y0 - (np.arange(h) + .5) * d)
            a, b, _, _ = contar(rad, np.hypot(x - m["x"], y - m["y"]) <= r)
            px += b - a; tomas += b > a
        print(s, "píxeles agregados", px, "en", tomas, "tomas")


def main():
    if sys.argv[1] == "--ensayo":
        return ensayo(sys.argv[2])
    if (AQUI / "resultado.json").exists():
        sys.exit("ya se corrió: el criterio admite una sola corrida")
    sello = (AQUI / "LISTA.sha256").read_text().split()[0]
    if hashlib.sha256((AQUI / "lista_tomas.csv").read_bytes()).hexdigest() != sello:
        sys.exit("la lista no es la sellada")
    areas = {a["id"]: a for a in lab.cargar_areas()}
    filas = list(csv.DictReader(open(AQUI / "lista_tomas.csv", encoding="utf-8")))
    for f in filas:
        f.update(sol_alto=f["sol_alto"] == "1", leida=False, marcada=False, px_variante="", nota="")
        p = Path(sys.argv[1]) / f["area"] / f"{f['id']}.npz"
        if not p.exists():
            f["nota"] = "sin radiancias"; continue
        z = np.load(p); m = json.loads(str(z["meta"])); a = areas[f["area"]]
        rad = {k: z[k] for k in ("b703", "b800", "b1600", "b2200")}
        mas = nhi.mascara_circulo(rad["b2200"].shape, m["transform"], m["crs"], a["lat"], a["lon"], a["radio_m"])
        v15, n, var, completa = contar(rad, mas)
        # La lista exige v1.5 en 0 y área completa: si al releer no se cumple, no es la misma medición y queda sin leer.
        if v15 or not completa:
            f["nota"] = f"no reproduce la serie (v1.5 {v15}, completa {completa})"; continue
        f.update(leida=True, marcada=n > 0, px_variante=n)
        if n:
            imagen(rad, var, mas, AQUI / "imagenes" / f"{f['area']}__{f['id']}.png")
    r = decidir(filas)
    with open(AQUI / "resultado_tomas.csv", "w", encoding="utf-8", newline="") as g:
        w = csv.DictWriter(g, list(filas[0]), lineterminator="\n"); w.writeheader(); w.writerows(filas)
    (AQUI / "resultado.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(json.dumps(r, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
