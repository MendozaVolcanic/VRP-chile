# Análisis de la medición A116 de S217 (sólo lectura): junta las salidas de Actions, parea con MIROVA (tabla, misma
# pasada a 5 min o menos, mismo volcán, VIIRS375; A109) y cuenta cuántas pasadas cambian con y sin saturadas.
import glob, json, sys
from datetime import datetime
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
BASE = r"D:\vrp-trabajo\temporales\s217\saturacion"
VOLCANES = {"Lascar": "Lascar", "Isluga": "Isluga", "Lastarria": "Lastarria", "Copahue": "Copahue", "Llaima": "Llaima",
            "Villarrica": "Villarrica", "Chaiten": "Chaiten", "NevadosDeChillan": "Nevados de Chillan",
            "PlanchonPeteroa": "PlanchonPeteroa", "Tupungatito": "Tupungatito",
            "PuyehueCordonCaulle": "Puyehue-Cordon Caulle"}
ref = pd.read_csv(r"D:\vrp-trabajo\temporales\s217\barrido_magnitud\ref\registro_vrp_consolidado.csv")
ref = ref[(ref.Sensor == "VIIRS375") & (ref.Fecha_Satelite_UTC >= "2026-11-09")].copy()
ref["t"] = pd.to_datetime(ref.Fecha_Satelite_UTC)
ref["VRP_MW"] = pd.to_numeric(ref.VRP_MW, errors="coerce")


def mirova(volc, dt):
    sub = ref[ref.Volcan == VOLCANES[volc]]
    if sub.empty:
        return None
    d = (sub.t - pd.Timestamp(datetime.strptime(dt, "%Y-%m-%d %H:%M"))).abs().dt.total_seconds() / 60
    i = d.idxmin()
    return None if d[i] > 5 else sub.loc[i]


def clave(r):
    return None if r is None else (r["vrp_mw"], r["n"], r["t_max_k"], r["motivo_vacio"])


items = []
for f in sorted(glob.glob(BASE + r"\art_med\*\medicion_*.json")):
    items += json.load(open(f, encoding="utf-8"))
errores = [i for i in items if i.get("error")]
filas = []
for it in items:
    for p in it.get("pasadas", []):
        a, e = p.get("apagado"), p.get("encendido")
        m = mirova(p["volcan"], p["dt"])
        filas.append({"rol": it["rol"], "granule": it["granule"], "l1b_usado": it.get("l1b_usado"), "nota": it.get("nota"),
                      "volcan": p["volcan"], "dt": p["dt"], "publicado": p["vrp_publicado"],
                      "antes": None if a is None else a["vrp_mw"], "despues": None if e is None else e["vrp_mw"],
                      "n_antes": None if a is None else a["n"], "n_despues": None if e is None else e["n"],
                      "al_techo": None if e is None else e["px_saturados_al_techo"],
                      "sat_caja": None if e is None else e["px_saturados_crater"],
                      "sat_075": None if a is None else a["px_saturados_crater"],
                      "cambia": clave(a) != clave(e),
                      "dia": None if a is None or a.get("solar_zenith_deg") is None else a["solar_zenith_deg"] < 90,
                      "mirova": None if m is None else m["VRP_MW"], "mirova_tipo": None if m is None else m["Tipo_Registro"]})
df = pd.DataFrame(filas)
df.to_csv(BASE + r"\medicion_pasadas.csv", index=False)
print("gránulos:", len(items), "| con error:", len(errores), [(i["granule"], i["error"][:120]) for i in errores])
print("pasadas volcán-gránulo medidas:", len(df), "| sin record de la vía (None):", int(df.antes.isna().sum()))
ok = df.dropna(subset=["antes"])
print("antes (flag apagado) = publicado:", int((ok.antes.round(3) == ok.publicado.fillna(0).round(3)).sum()), "de", len(ok),
      "| distinto gránulo que el publicado:", int(ok.nota.notna().sum()))
print("\nPasadas con saturadas en el recorte de 45 km (al_techo > 0):", int((ok.al_techo > 0).sum()))
print("Pasadas sin saturadas en el recorte (al_techo == 0 o None):", int((~(ok.al_techo > 0)).sum()),
      "| de ellas cambian:", int((~(ok.al_techo > 0) & ok.cambia).sum()))
print("Con saturadas en el recorte pero ninguna en la caja (sat_caja == 0):", int(((ok.al_techo > 0) & (ok.sat_caja == 0)).sum()),
      "| de ellas cambian:", int(((ok.al_techo > 0) & (ok.sat_caja == 0) & ok.cambia).sum()))
print("Con saturadas en la caja (sat_caja > 0):", int((ok.sat_caja > 0).sum()), "| cambian:", int(((ok.sat_caja > 0) & ok.cambia).sum()),
      "| el marcador viejo (0,75 km) las veía:", int(((ok.sat_caja > 0) & (ok.sat_075 > 0)).sum()))
print("\nTabla: pasadas que cambian o con saturadas en el recorte")
t = ok[(ok.al_techo > 0) | ok.cambia].sort_values("dt")
for _, r in t.iterrows():
    rz_a = "" if not (r.mirova and r.mirova > 0) else f"{r.antes / r.mirova:.3f}"
    rz_d = "" if not (r.mirova and r.mirova > 0) else f"{r.despues / r.mirova:.3f}"
    print(f"{r.volcan:18s} {r["dt"]} {'dia ' if r.dia else 'noche'} pub {r.publicado} | antes {r.antes} ({r.n_antes} px) | "
          f"despues {r.despues} ({r.n_despues} px) | MIROVA {r.mirova} {r.mirova_tipo} | razon {rz_a} -> {rz_d} | "
          f"al_techo {r.al_techo} caja {r.sat_caja} 0,75km {r.sat_075} | {r.granule}{' | ' + r.nota if r.nota else ''}")
