"""¿Qué lectura del paso 3 de Massimetti 2020 reproduce mejor el S2Pix de MOUNTS? (S216)

POR QUÉ. En la validación del mes (9-nov a 9-dic-2026), el piso A coincide con MOUNTS en las escenas con cúmulos
chicos (9 píxeles o menos, que el paso 3 no toca), pero en Nevados de Chillán, con cúmulos de 20 a 50 píxeles, da
menos píxeles que MOUNTS. Lo único que actúa ahí es el paso 3 (TIflex, Ec. 6 y 7), cuya lectura es decisión propia
(D-A3 de swir/detector_piso_a.py). Este script relee las escenas de Chillán y corre cada variante sobre los mismos
datos (A2: un solo instrumento, sin reprocesar el registro), para que Nicolás decida D-A3 con números.

Uso: python -I experiments/_s216_swir/variantes_paso3.py <escenas.json de Chillán> <csv_mounts> <salida.txt>
Lee las escenas con swir.lector_s2 (red, sin credencial). No escribe en data/.
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from swir import detector_piso_a as A  # noqa: E402
from swir import lector_s2, volcanes  # noqa: E402

VARIANTES = {
    "actual (cuartiles, con signo)": {},
    "cuartiles, con signo, intervalos 0,5": {"paso_flex": 0.5},
    "cuartiles, absoluta": {"medida_flex": "absoluta"},
    "media y sd, con signo": {"normal_flex": "media_sd"},
    "media y sd, absoluta": {"normal_flex": "media_sd", "medida_flex": "absoluta"},
}


def main(escenas_json, csv_mounts, salida):
    sys.stdout.reconfigure(encoding="utf-8")
    v = volcanes.por_nombre("NevadosDeChillan")
    escenas = [e for e in json.loads(Path(escenas_json).read_text(encoding="utf-8"))["escenas"]
               if e["piso_a"] and e["piso_a"]["n_pix_paso1"] > 9]
    mounts = {}
    for f in csv.DictReader(open(csv_mounts, encoding="utf-8")):
        if f["volcano"] == "Nevados de Chillan":
            mounts[f["date"]] = int(round(float(f["value"]))) if f["detection"] == "true" else 0
    items = {i["id_escena"]: i for i in lector_s2.buscar(v, "2026-11-09", "2026-12-09")}
    filas = []
    for e in escenas:
        toma = dt.datetime.strptime(e["id_escena"].split("_")[2], "%Y%m%dT%H%M%S").strftime("%Y-%m-%dT%H:%M:%S")
        esc = lector_s2.leer(items[e["id_escena"]], v)
        fila = {"toma": toma, "mounts": mounts.get(toma), "paso1": e["piso_a"]["n_pix_paso1"]}
        for nombre, kw in VARIANTES.items():
            fila[nombre] = int(A.ejecutar(esc.nir, esc.swir1, esc.swir2, esc.valido, **kw).caliente.sum())
        filas.append(fila)
        print(fila, flush=True)
    with open(salida, "w", encoding="utf-8") as fh:
        for f in filas:
            fh.write(json.dumps(f, ensure_ascii=False) + "\n")
        for nombre in VARIANTES:
            con = [f for f in filas if f["mounts"] is not None]
            iguales = sum(f[nombre] == f["mounts"] for f in con)
            err = sum(abs(f[nombre] - f["mounts"]) for f in con)
            linea = f"{nombre}: {iguales} de {len(con)} iguales a MOUNTS, suma de |diferencia| {err}"
            print(linea)
            fh.write(linea + "\n")


if __name__ == "__main__":
    main(*sys.argv[1:4])
