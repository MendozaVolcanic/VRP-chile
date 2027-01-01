"""S254: pruebas de alta resolución con los lectores del repo. Lo bajado va fuera del repo (S254_TMP).

Uso: python experiments/_s254_ideas/correr.py s2
     python experiments/_s254_ideas/correr.py termico <area> <desde> <hasta>
"""
import os, sys, json, runpy, tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
TMP = Path(os.environ.get("S254_TMP") or Path(tempfile.gettempdir()) / "s254_ideas")
sys.path[:0] = [str(RAIZ), str(RAIZ / "experiments" / "_s244_landsat_termico")]


def s2():
    from swir import laboratorio_nhi as lab
    area = dict(next(a for a in lab.cargar_areas() if a["id"] == "chillan_crater"), desde="2016-01-01")
    serie, errores, n = lab.correr_area(area, "2016-01-01", "2018-03-31", raiz=TMP / "s2", hilos=6)
    print("intentadas", n, "tomas", len(serie["tomas"]), "errores", len(errores))


def termico(area, desde, hasta):
    os.environ["S244_TMP"] = str(TMP / f"termico_{area}")
    import yaml, numpy as np, comun
    todas = yaml.safe_load((RAIZ / "config/laboratorio_nhi.yaml").read_text(encoding="utf-8"))["areas"]
    comun.IDS, comun.DESDE, comun.HASTA = (area,), desde, hasta
    comun.AREAS = {a["id"]: a for a in todas if a["id"] == area}
    comun.EPSG[area] = 32619
    base = RAIZ / "experiments" / "_s244_landsat_termico"
    runpy.run_path(str(base / "s01_relieve.py"))
    sys.argv = ["s02", "1500"]
    runpy.run_path(str(base / "s02_dia.py"))
    from swir.lector_landsat import temperatura_brillo
    from swir.termico_landsat import medir, veredicto, radiancia_trad
    geo, tomas = comun.geometria(area), []
    for f in sorted((comun.TMP / "dia" / area).glob("*.npz")):
        a = np.load(f)
        tb = temperatura_brillo(radiancia_trad(a["trad"]), *a["k"]) - 273.15
        tomas.append(dict(id=f.stem, fecha=str(a["t"])[:10], **medir(tb, geo, True, a["qa"], tuple(a["sol"]))))
    tomas.sort(key=lambda t: t["fecha"])
    sal = RAIZ / "experiments" / "_s254_ideas" / f"termico_{area}.json"
    sal.write_text(json.dumps(dict(area=area, desde=desde, hasta=hasta, veredicto=veredicto(tomas), tomas=tomas), ensure_ascii=False), encoding="utf-8")
    print(area, "tomas", len(tomas), "veredicto", veredicto(tomas))


if __name__ == "__main__":
    s2() if sys.argv[1] == "s2" else termico(*sys.argv[2:])
