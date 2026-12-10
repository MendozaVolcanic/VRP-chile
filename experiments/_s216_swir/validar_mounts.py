"""Validación del piso A de la capa SWIR contra MOUNTS (S216).

POR QUÉ. MOUNTS corre el mismo algoritmo de Massimetti et al. 2020 sobre Sentinel-2 (el paper lo dice, p. 4) y
publica `S2Pix` por escena. Es la única vara externa por escena que tenemos para el piso A: misma escena, mismo
algoritmo, así que el conteo debería coincidir o la diferencia tiene que tener explicación (caja, decisiones propias
D-A1 a D-A11, baseline del producto). Se usa SÓLO la salida publicada de MOUNTS-Chile
(https://raw.githubusercontent.com/MendozaVolcanic/MOUNTS-Chile/main/csv/all_thermal.csv), nunca su carpeta local.

En MOUNTS, `detection=false` viene con `value=0.1` (marcador de «sin detección» para su gráfico logarítmico): aquí se
lee como 0 píxeles.

Uso: python -I experiments/_s216_swir/validar_mounts.py <csv_mounts> <base_data_swir> [salida.csv]
"""
import csv
import datetime as dt
import json
import sys
from pathlib import Path

NOMBRES = {"Villarrica": "Villarrica", "Copahue": "Copahue", "PlanchonPeteroa": "Planchon-Peteroa",
           "NevadosDeChillan": "Nevados de Chillan", "Lascar": "Lascar", "Llaima": "Llaima"}
TOLERANCIA_S = 2
# POR QUÉ: MOUNTS fecha cada escena con el INICIO DE LA TOMA de Sentinel-2 (el que va en el nombre del producto,
# S2C_MSIL1C_<AAAAMMDDTHHMMSS>_...), y nuestro registro guarda en fecha_utc la hora de paso sobre la tesela (la del
# STAC de Earth Search), que en el sur de Chile llega unos 16 minutos después. Se compara el inicio de la toma.


def _inicio_toma(id_escena):
    return dt.datetime.strptime(id_escena.split("_")[2], "%Y%m%dT%H%M%S").replace(tzinfo=dt.timezone.utc)


def _t(texto):
    return dt.datetime.fromisoformat(texto.replace("Z", "")).replace(tzinfo=dt.timezone.utc)


def pares(csv_mounts, base):
    filas = list(csv.DictReader(open(csv_mounts, encoding="utf-8")))
    salida = []
    for nuestro, suyo in NOMBRES.items():
        p = Path(base) / nuestro / "escenas.json"
        if not p.exists():
            continue
        escenas = [e for e in json.loads(p.read_text(encoding="utf-8"))["escenas"] if e["sensor"] == "MSI"]
        mounts = [f for f in filas if f["volcano"] == suyo and f["sensor"] == "Sentinel-2"]
        for e in escenas:
            te = _inicio_toma(e["id_escena"])
            cerca = [f for f in mounts if abs((_t(f["date"]) - te).total_seconds()) <= TOLERANCIA_S]
            m = None
            if cerca:
                f = min(cerca, key=lambda f: abs((_t(f["date"]) - te).total_seconds()))
                m = int(round(float(f["value"]))) if f["detection"] == "true" else 0
            a = e["piso_a"]
            salida.append({"volcan": nuestro, "fecha_utc": e["fecha_utc"], "id_escena": e["id_escena"],
                           "mounts_s2pix": m, "nuestro_n_pix_alerta": None if a is None else a["n_pix_alerta"],
                           "nuestro_n_pix_paso1": None if a is None else a.get("n_pix_paso1"),
                           "frac_nube_caja": e["calidad"].get("frac_nube_caja"), "error": e["error"]})
    return salida


def resumen(ps):
    con = [p for p in ps if p["mounts_s2pix"] is not None and p["nuestro_n_pix_alerta"] is not None]
    r = {"escenas_nuestras": len(ps), "pareadas_con_mounts": len(con),
         "iguales": sum(p["mounts_s2pix"] == p["nuestro_n_pix_alerta"] for p in con),
         "ambos_detectan": sum(p["mounts_s2pix"] > 0 and p["nuestro_n_pix_alerta"] > 0 for p in con),
         "ambos_cero": sum(p["mounts_s2pix"] == 0 and p["nuestro_n_pix_alerta"] == 0 for p in con),
         "solo_mounts": sum(p["mounts_s2pix"] > 0 and p["nuestro_n_pix_alerta"] == 0 for p in con),
         "solo_nosotros": sum(p["mounts_s2pix"] == 0 and p["nuestro_n_pix_alerta"] > 0 for p in con)}
    return r


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ps = pares(sys.argv[1], sys.argv[2])
    if len(sys.argv) > 3:
        with open(sys.argv[3], "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(ps[0].keys()) if ps else ["volcan"])
            w.writeheader()
            w.writerows(ps)
    for p in ps:
        print(p["volcan"], p["fecha_utc"], "MOUNTS", p["mounts_s2pix"], "nuestro", p["nuestro_n_pix_alerta"],
              "paso1", p["nuestro_n_pix_paso1"], "nube", p["frac_nube_caja"], p["error"] or "")
    print(json.dumps(resumen(ps), ensure_ascii=False))
