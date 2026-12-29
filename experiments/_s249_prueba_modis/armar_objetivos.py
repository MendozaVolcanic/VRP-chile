"""Arma objetivos.json. Usa sólo la tabla de MIROVA, su archivo público (OSF), la hora de nuestras pasadas y las listas de pasadas ya usadas: ninguna potencia nuestra.
Uso: python armar_objetivos.py TABLA.csv OSF.csv CARPETA_RECORDS"""
import collections as C
import csv
import datetime as dt
import hashlib
import json
import random
import sys
from pathlib import Path

import pandas as pd
from pyproj import Transformer

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI.parents[1]))
import pipeline.mirova_v750_codigo as MV  # noqa: E402

SEMILLA, HASTA = 249, "2026-12-27"
QUIETAS = {"Tn": 600, "An": 300, "Td": 200, "Ad": 200}   # pasadas quietas al azar por turno (T Terra, A Aqua, n noche, d día)
QUIETAS_CAJA = 360        # noches quietas, como mínimo, de cada volcán candidato a la caja de 7 x 7
DENTRO = 60               # detecciones del archivo dentro del 5 x 5, por volcán candidato, para ver que la caja mayor no rompe nada
CAJA7 = ("Chaiten", "Copahue")
ONCE = ("Chaiten", "Copahue", "Isluga", "Lascar", "Lastarria", "Llaima", "NevadosDeChillan", "PlanchonPeteroa", "PuyehueCordonCaulle", "Tupungatito", "Villarrica")
NOM = {"Nevados de Chillan": "NevadosDeChillan", "Puyehue-Cordon Caulle": "PuyehueCordonCaulle"}
NOSF = (("Chait", "Chaiten"), ("Chill", "NevadosDeChillan"), ("Puyehue", "PuyehueCordonCaulle"), ("Planch", "PlanchonPeteroa"), ("Copahue", "Copahue"), ("Isluga", "Isluga"), ("Lastarria", "Lastarria"),
        ("Llaima", "Llaima"), ("Villarrica", "Villarrica"), ("Tupungatito", "Tupungatito"), ("L", "Lascar"))   # por el comienzo: las tildes del archivo varían
PROD = {"T": "MOD021KM", "A": "MYD021KM"}


def turno_de(hora):
    """De la hora UTC de la tabla: Terra pasa de noche entre las 0 y las 4 y de día entre las 11 y las 15; Aqua, entre las 5 y las 10 y desde las 17."""
    h = int(hora[11:13])
    return "Tn" if h < 5 else "An" if h < 11 else "Td" if h < 17 else "Ad"


def clave(turno, hora):
    t = dt.datetime.strptime(hora[:16], "%Y-%m-%d %H:%M")
    return f"{PROD[turno[0]]}.A{t:%Y%j}.{t:%H%M}"


def obj(grupo, estrato, v, hora, turno, mw, **k):
    return dict(grupo=grupo, estrato=estrato, volcan=v, sensor="MODIS_TERRA" if turno[0] == "T" else "MODIS_AQUA", turno=turno, hora_utc=hora[:16], granule=clave(turno, hora), mirova_mw=mw, **k)


def main():
    tabla, osf, records = sys.argv[1:4]
    azar = random.Random(SEMILLA)
    lee = lambda f: json.loads((AQUI.parent / f).read_text(encoding="utf-8"))  # noqa: E731
    usadas = {(o["volcan"], o["hora_utc"][:16]) for f in ("_s247_bowtie_modis/objetivos.json", "_s248_modis_completo/objetivos.json", "_s248_fondo_modis/objetivos.json") for o in lee(f)}
    usadas |= {tuple(x) for x in lee("_s249_prueba_modis/usadas_s162.json")}
    out, ya = [], set()

    def suma(o):
        k = (o["volcan"], o["hora_utc"])
        if k in ya:
            return False
        ya.add(k)
        out.append(o)
        return True

    # ---- grupo A: la tabla de MIROVA de 2026. Todas las pasadas con potencia que no se han usado y quietas al azar.
    T, vistas = {}, set()
    for r in csv.DictReader(open(tabla, encoding="utf-8")):
        h, v = r["Fecha_Satelite_UTC"], NOM.get(r["Volcan"], r["Volcan"])
        if r["Sensor"] != "MODIS" or v not in ONCE or h[:10] > HASTA or (v, h[:16]) in vistas:
            continue
        vistas.add((v, h[:16]))
        T[v, h[:16]] = (float(r["VRP_MW"] or 0), float(r["Distancia_km"] or 0), r["Tipo_Registro"])
    libres = sorted(k for k in T if k not in usadas)
    for v, h in libres:
        w, d, tipo = T[v, h]
        if w > 0:
            suma(obj("A", "calor", v, h, turno_de(h), w, dist_km=d, tipo=tipo))
    pob = {}
    for tu, n in QUIETAS.items():
        P = [k for k in libres if T[k][0] == 0 and turno_de(k[1]) == tu]
        pob[tu] = len(P)
        for v, h in azar.sample(P, n):
            suma(obj("A", "quieta", v, h, tu, 0.0))
    # las otras pasadas quietas que traen esos mismos gránulos: no cuestan otra bajada. Sirven para la caja por volcán; no entran en la cota de la banda 32.
    gran = {(o["turno"], o["hora_utc"]) for o in out}
    for v, h in libres:
        if T[v, h][0] == 0 and (turno_de(h), h) in gran:
            suma(obj("A", "quieta_gratis", v, h, turno_de(h), 0.0))
    for v in CAJA7:   # noches quietas hasta completar el mínimo en los candidatos a la caja
        hay = sum(o["volcan"] == v and o["turno"][1] == "n" and o["mirova_mw"] == 0 for o in out)
        P = [k for k in libres if k[0] == v and T[k][0] == 0 and turno_de(k[1])[1] == "n" and k not in ya]
        for v2, h in azar.sample(P, max(0, min(QUIETAS_CAJA - hay, len(P)))):
            suma(obj("A", "quieta_caja", v2, h, turno_de(h), 0.0))
    # ---- reflejo solar: las pasadas MODIS que la vía anuló por reflejo en lo publicado (motivo sunglint)
    for v in ONCE:
        for r in json.load(open(f"{records}/{v}.json", encoding="utf-8"))["records"]:
            h = r["datetime_utc"].replace("T", " ")[:16]
            if r["sensor"].startswith("MODIS") and (r.get("diag_codigo_mirova") or {}).get("motivo_vacio") == "sunglint" and (v, h) not in usadas and h[:10] <= HASTA:
                w, d, tipo = T.get((v, h), (0.0, 0.0, "SIN_FILA"))
                tu = ("T" if "TERRA" in r["sensor"] else "A") + "d"
                if not suma(obj("A", "reflejo", v, h, tu, w, dist_km=d, tipo=tipo)):
                    next(o for o in out if (o["volcan"], o["hora_utc"]) == (v, h))["reflejo_publicado"] = True
    # ---- grupo B: el archivo público de MIROVA, que trae celdas, radiancia y fondo de cada detección, pero no las pasadas en cero
    d = pd.read_csv(osf, encoding="latin-1")
    d = d[(d.Resolution == 1000) & d.Volc_LAT.between(-43.5, -17) & d.Volc_LON.between(-74, -66.5)].copy()
    d["t"] = pd.to_datetime(d.timeUTC, format="%d/%m/%Y %H:%M", errors="coerce")
    d = d[d.t.notna() & (d.t >= "2016-01-01")].sort_values(["t", "Volc_Name"])
    B, tr = [], {}
    for r in d.itertuples():
        v = next((b for a, b in NOSF if r.Volc_Name.startswith(a)), None)
        if v not in ONCE or r.Satellite not in (1, 2):
            continue
        h = r.t.strftime("%Y-%m-%d %H:%M")
        if (v, h) in usadas:
            continue
        g = MV.grilla_del_volcan(v, paso_m=1000.0, clave_roi="roi_modis")
        if v not in tr:
            tr[v] = Transformer.from_crs("EPSG:4326", f"EPSG:{g['epsg']}", always_xy=True)
        x, y = tr[v].transform(r.LON, r.LAT)
        dx, dy = (x - g["x0"]) / 1000.0, (y - g["y0"]) / 1000.0
        tu = ("T" if r.Satellite == 1 else "A") + ("n" if r.Dayflag == 0 else "d")
        B.append(obj("B", "", v, h, tu, r.VRP / 1e6, mirova_npix=int(r.Npix), mirova_l_hot=r.Tot_Lmir_hot, mirova_l_bk=r.Tot_Lmir_bk, dist_km=r.Max_Dist / 1000,
                     dx=round(dx, 2), dy=round(dy, 2), grilla_actual=abs(dx - round(dx)) < 0.02 and abs(dy - round(dy)) < 0.02, anio=r.t.year))
    cheb = lambda o: max(abs(round(o["dx"])), abs(round(o["dy"])))  # noqa: E731
    for o in B:   # deciden la banda 32: Terra de noche de 2022 a 2025. Informan: Aqua de noche de 2024 y 2025 y todo el día de 2024 y 2025
        if (o["turno"] == "Tn" and o["anio"] >= 2022) or (o["anio"] >= 2024):
            suma(dict(o, estrato="archivo"))
    for o in B:   # alertas del archivo a 3 a 7 celdas del centro, de cualquier volcán y año con la grilla actual: dicen dónde rige una caja mayor
        if o["grilla_actual"] and o["turno"][1] == "n" and 3 <= cheb(o) <= 7:
            suma(dict(o, estrato="caja_borde"))
    for v in CAJA7:
        P = [o for o in B if o["volcan"] == v and o["grilla_actual"] and o["turno"][1] == "n" and cheb(o) <= 2 and (o["volcan"], o["hora_utc"]) not in ya]
        for o in azar.sample(P, min(DENTRO, len(P))):
            suma(dict(o, estrato="caja_dentro"))
    filas = {(o["volcan"], o["hora_utc"]) for o in B}
    sin = []
    for v in ONCE:   # noches de Terra de 2025 en que publicamos y el archivo no trae fila: quietas para MIROVA. Sólo se informa.
        for r in json.load(open(f"{records}/{v}.json", encoding="utf-8"))["records"]:
            h = r["datetime_utc"].replace("T", " ")[:16]
            if r["sensor"] == "MODIS_TERRA" and "2025-03-01" <= h < "2026" and int(h[11:13]) < 6 and (v, h) not in filas and (v, h) not in usadas:
                sin.append((v, h))
    for v, h in azar.sample(sorted(set(sin)), 150):
        suma(obj("B", "sin_fila", v, h, "Tn", 0.0, anio=2025))
    # ---- pasadas ya usadas que vuelven sólo para leer la marca Día o Noche del archivo de NASA y para la costura. No entran en ninguna decisión.
    for v, h, sat, w in lee("_s249_prueba_modis/marca_dia_noche.json"):
        ya.discard((v, h))
        suma(obj("M", "marca", v, h, sat[0] + "d", w))
    ya.discard(("Villarrica", "2026-09-25 08:05"))
    suma(obj("M", "costura", "Villarrica", "2026-09-25 08:05", "An", 0.9, dist_km=0.0, granule_antes=clave("An", "2026-09-25 08:00")))
    for i, o in enumerate(out):
        o["id"] = i
    (AQUI / "objetivos.json").write_text("[\n" + ",\n".join(json.dumps(o, ensure_ascii=False) for o in out) + "\n]\n", encoding="utf-8")
    sha = {Path(f).name: hashlib.sha256(open(f, "rb").read()).hexdigest()[:16] for f in (tabla, osf)}
    (AQUI / "poblacion.json").write_text(json.dumps({"quietas_total": pob, "quietas_muestra": QUIETAS, "insumos_sha256": sha, "semilla": SEMILLA, "hasta": HASTA}, indent=1), encoding="utf-8")
    gr = {o["granule"] for o in out} | {o["granule_antes"] for o in out if "granule_antes" in o}
    L = [f"objetivos {len(out)}, gránulos {len(gr)}, quietas libres en la tabla por turno {pob}", "", "grupo estrato: Terra noche, Aqua noche, Terra día, Aqua día"]
    c = C.Counter((o["grupo"], o["estrato"], o["turno"]) for o in out)
    L += [f"{g} {e}: " + ", ".join(str(c[g, e, t]) for t in ("Tn", "An", "Td", "Ad")) for g, e in sorted({k[:2] for k in c})]
    L += ["", "archivo, Terra de noche por año: " + ", ".join(f"{a} {sum(o['estrato'] == 'archivo' and o['turno'] == 'Tn' and o['anio'] == a for o in out)}" for a in (2022, 2023, 2024, 2025))]
    L += ["", "volcán: A calor, A quietas de noche (todas), A quietas de día, reflejo, archivo, caja_borde, caja_dentro"]
    for v in ONCE:
        S = [o for o in out if o["volcan"] == v]
        q = lambda f: sum(1 for o in S if f(o))  # noqa: E731
        L.append(f"{v}: " + ", ".join(str(x) for x in (q(lambda o: o["estrato"] == "calor"), q(lambda o: o["grupo"] == "A" and o["estrato"].startswith("quieta") and o["turno"][1] == "n"),
                                                         q(lambda o: o["grupo"] == "A" and o["estrato"].startswith("quieta") and o["turno"][1] == "d"), q(lambda o: o["estrato"] == "reflejo"),
                                                         q(lambda o: o["estrato"] == "archivo"), q(lambda o: o["estrato"] == "caja_borde"), q(lambda o: o["estrato"] == "caja_dentro"))))
    a = [o for o in out if o["estrato"] in ("calor", "archivo")]
    L += ["", f"con calor de 1 MW o más: Terra noche {sum(o['mirova_mw'] >= 1 and o['turno'] == 'Tn' for o in a)}, Aqua noche {sum(o['mirova_mw'] >= 1 and o['turno'] == 'An' for o in a)}, día {sum(o['mirova_mw'] >= 1 and o['turno'][1] == 'd' for o in a)}"]
    (AQUI / "conteos.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))


if __name__ == "__main__":
    main()
