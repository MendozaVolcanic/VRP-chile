"""S221: cruce del piso B con MOUNTS en las escenas Sentinel-2 pareadas por S216 (2026-11-09 a 2026-12-09).

POR QUÉ: MOUNTS (Valade et al. 2019) publica cuántos píxeles calientes ve en cada escena Sentinel-2 (S2Pix), con el
mismo algoritmo que el piso A. No mide radiancia, así que la pregunta es de detección: cuando MOUNTS ve calor, ¿el
piso B mide calor? y cuando MOUNTS no ve nada, ¿el piso B da cero? Se usa el CSV de pares de S216 (MOUNTS contra
piso A) y el piso B del registro publicado data/swir/ de la misma escena.

Uso: python experiments/_s221_piso_b/cruce_mounts.py
"""
import csv
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[2]
CSV = RAIZ / "experiments" / "_s216_swir" / "pares_mounts_s2_2026-11-09_a_12-09.csv"


def main():
    regs = {}
    for arch in (RAIZ / "data" / "swir").glob("*/escenas.json"):
        for e in json.loads(arch.read_text(encoding="utf-8"))["escenas"]:
            regs[e["id_escena"]] = e
    tabla = {"MOUNTS>0": {"B>0": 0, "B=0": 0, "B null": 0, "sin registro": 0},
             "MOUNTS=0": {"B>0": 0, "B=0": 0, "B null": 0, "sin registro": 0}}
    detalle = []
    for fila in csv.DictReader(CSV.open(encoding="utf-8")):
        if fila["error"] or fila["mounts_s2pix"] == "":
            continue
        m = int(fila["mounts_s2pix"])
        clave = "MOUNTS>0" if m > 0 else "MOUNTS=0"
        e = regs.get(fila["id_escena"])
        if e is None or not e.get("piso_b"):
            tabla[clave]["sin registro"] += 1
            continue
        b = e["piso_b"]
        n1, n2 = (b["swir1"] or {}).get("n_pix"), (b["swir2"] or {}).get("n_pix")
        if n1 is None or n2 is None:
            tabla[clave]["B null"] += 1
            estado = "null"
        elif n1 or n2:
            tabla[clave]["B>0"] += 1
            estado = f"S1 {n1} px {b['swir1']['radiancia_w_m2_sr_um']} / S2 {n2} px {b['swir2']['radiancia_w_m2_sr_um']}"
        else:
            tabla[clave]["B=0"] += 1
            estado = "0"
        if m > 0 or estado not in ("0",):
            detalle.append(f"  {fila['volcan']:18s} {fila['fecha_utc'][:10]} MOUNTS {m:3d}  piso A "
                           f"{fila['nuestro_n_pix_alerta']:>3s}  piso B {estado}  dudosos {b.get('n_pix_dudosos_planck')}")
    for clave, d in tabla.items():
        print(f"{clave}: {d}")
    print("\nEscenas con MOUNTS > 0 o piso B distinto de cero:")
    print("\n".join(detalle))


if __name__ == "__main__":
    main()
