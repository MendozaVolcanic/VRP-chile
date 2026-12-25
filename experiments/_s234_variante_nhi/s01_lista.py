"""S237. Lista cerrada de tomas del criterio de la variante NHI sin restricción (ENMIENDA_S237.md).

Usa sólo metadatos ya publicados (nubes, sol, conteo v1.5) y el VRP nocturno: no lee ninguna radiancia. Uso:
  python s01_lista.py <carpeta de series> <carpeta con <Volcan>.json de mirova_equivalent> <latest_consolidado.csv>
Escribe lista_tomas.csv y ENTRADAS.sha256 junto a este archivo.
"""
import csv, datetime as dt, hashlib, json, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
from swir.laboratorio_nhi import NOMBRE_TABLA_MIROVA, cenit_solar  # noqa: E402

CONTROL = ["chaiten_domo", "tupungatito_crater", "isluga_crater", "caulle_crater"]
APARTE = ["peteroa_crater"]                        # ya corrida en S234 con 0: se informa, no decide
# Contraste: sólo tomas nunca corridas. Villarrica entera ya se corrió en S234 (2022-09 a 2026-12).
CONTRASTE = {"lascar_crater": "2017-01-01", "chillan_crater": "2025-02-18"}
# VRP Chile parte el 2025-02-15: antes del 18 no hay tres días previos con VRP para comprobar la calma.
DESDE, DIA = "2025-02-18", 86400
seg = lambda s: dt.datetime.fromisoformat(s.replace("Z", "").replace(" ", "T")[:19]).replace(tzinfo=dt.timezone.utc).timestamp()


def vrp_nocturno(area, me, tabla, osf):
    """[(segundos, MW)] de VRP nocturno a 5 km o menos. El archivo OSF de la serie no trae distancia: entra entero."""
    v, out = area["volcan"], []
    for r in json.loads((me / f"{v}.json").read_text(encoding="utf-8"))["records"]:
        mw, d = r.get("vrp_mw") or 0, r.get("final_hotspot_dist_km")
        if mw > 0 and (r.get("solar_zenith_deg") or 0) > 90 and d is not None and d <= 5:
            out.append((seg(r["datetime_utc"]), mw))
    for r in tabla:
        if r["Volcan"] != NOMBRE_TABLA_MIROVA.get(v, v):
            continue
        try:
            mw, d = float(r["VRP_MW"]), float(r["Distancia_km"])
        except ValueError:
            continue
        t = r["Fecha_Satelite_UTC"][:19]
        if mw > 0 and d <= 5 and cenit_solar(dt.datetime.fromisoformat(t), area["lat"], area["lon"]) > 90:
            out.append((seg(t), mw))
    return out + [(seg(x[0]), x[1]) for x in osf]


def main():
    series, me, cons = map(Path, sys.argv[1:4])
    tabla = list(csv.DictReader(open(cons, encoding="utf-8")))
    filas, entradas = [], [cons]
    for a in CONTROL + APARTE + list(CONTRASTE):
        ruta = series / a / "serie.json"
        s = json.loads(ruta.read_text(encoding="utf-8")); area = s["area"]
        entradas += [ruta, me / f"{area['volcan']}.json"]
        vrp = vrp_nocturno(area, me, tabla, s["vrp"].get("mirova_osf", []))
        maximo = lambda t, dias: max([mw for x, mw in vrp if abs(x - t) <= dias * DIA] or [0.0])
        for t in s["tomas"]:
            if t["sensor"] != "S2" or t["n_total"] != 0 or t["fecha_utc"] < CONTRASTE.get(a, DESDE):
                continue
            seg_t = seg(t["fecha_utc"])
            if a in CONTRASTE:
                papel = "contraste"
            elif maximo(seg_t, 3) > 0.5:
                continue
            else:
                papel = "control" if a in CONTROL else "aparte"
            filas.append({"area": a, "papel": papel, "id": t["id"], "producto": t["producto"], "fecha_utc": t["fecha_utc"],
                          "cielo": "nublada" if t["frac_area_brillante"] >= 0.5 else "despejada",
                          "cenit_deg": f"{t['cenit_solar_deg']:.3f}", "sol_alto": int(t["cenit_solar_deg"] < 30),
                          "vrp_max_1d_mw": f"{maximo(seg_t, 1):.4f}" if a in CONTRASTE else ""})
    with open(AQUI / "lista_tomas.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, list(filas[0]), lineterminator="\n"); w.writeheader(); w.writerows(filas)
    h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
    (AQUI / "ENTRADAS.sha256").write_bytes("".join(f"{h(p)}  {'/'.join(Path(p).parts[-2:])}\n" for p in sorted(set(entradas))).encode())
    import collections
    print(collections.Counter((f["papel"], f["area"], f["cielo"]) for f in filas))
    print("sol alto, control:", sum(f["sol_alto"] for f in filas if f["papel"] == "control" and f["cielo"] == "nublada"))
    print("sha256 lista_tomas.csv:", h(AQUI / "lista_tomas.csv"))


if __name__ == "__main__":
    main()
