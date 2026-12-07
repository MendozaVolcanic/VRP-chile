# S214: ¿procesamos el mismo gránulo que MIROVA? Compara el ángulo de vista (cenit del sensor) de nuestros records MODIS
# de Nevados de Chillán con el «ZEN» que MIROVA imprime bajo cada miniatura de su imagen «Latest» (Mirova-v1,
# monitoreo_satelital/imagenes_satelitales/Nevados_de_Chillan/<fecha>/<hora>_..._MODIS_Latest.png), leído a mano de las
# imágenes y transcrito abajo con la imagen de origen.
# Las dos preguntas del instrumento: (1) ¿puede dar distinto de 0? Sí: un gránulo vecino (5 min antes o después) o la
# otra plataforma da un cenit muy distinto. (2) ¿mide lo que dice? Sólo el cenit en el píxel más cercano al centro de la
# grilla (lo que guarda el record) contra el ZEN de MIROVA, redondeado a 1°.
# Uso: python angulos_vs_mirova.py <NevadosDeChillan.json>
import json
import sys

# ZEN de MIROVA (grados) leído de las imágenes del 2026-11-13 12:55 y del 2026-11-30 20:50 (cada una trae 10 pasadas)
ZEN_MIROVA = {
    "2026-11-13 12:55": 3, "2026-11-13 07:55": 23, "2026-11-13 01:55": 23, "2026-11-12 20:55": 7,
    "2026-11-12 12:15": 54, "2026-11-12 08:55": 62, "2026-11-12 07:15": 63, "2026-11-12 01:15": 43,
    "2026-11-11 20:15": 58, "2026-11-11 13:15": 37,
    "2026-11-30 20:50": 23, "2026-11-30 12:30": 37, "2026-11-30 08:50": 56, "2026-11-30 01:30": 20,
    "2026-11-29 21:50": 61, "2026-11-29 20:10": 64, "2026-11-29 13:30": 54, "2026-11-29 08:10": 4,
    "2026-11-29 02:25": 62, "2026-11-29 00:50": 63,
}


def main(ruta):
    recs = json.load(open(ruta, encoding="utf-8"))["records"]
    por = {}
    for r in recs:
        if "MODIS" in r["sensor"]:
            por.setdefault(r["datetime_utc"][:16], []).append(r)
    print("pasada | MIROVA ZEN | nuestro cenit sensor | cenit solar | granulo | n_pix | vrp_mw | margen")
    for k in sorted(ZEN_MIROVA):
        for r in por.get(k, [None]):
            if r is None:
                print(f"{k} | {ZEN_MIROVA[k]} | SIN RECORD")
                continue
            cd = ((r.get("diag_codigo_mirova") or {}).get("s1") or {}).get("celda_decisiva") or {}
            print(f"{k} | {ZEN_MIROVA[k]} | {r.get('sensor_zenith_deg')} | {r.get('solar_zenith_deg')} | "
                  f"{r['granule'][:40]} | {r['n_anomalous_pixels']} | {r['vrp_mw']} | {cd.get('margen')}")


if __name__ == "__main__":
    main(sys.argv[1])
