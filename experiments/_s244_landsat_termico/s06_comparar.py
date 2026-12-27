"""Lo que va al lado del criterio y no entra en él: cuánto varía solo el cráter, qué tan firme es cada veredicto, los controles
nevados de Villarrica y la comparación con el VRP. Escribe data/laboratorio_termico/comparacion.json.

VRP de una toma: el mayor MW de las tres listas de data/laboratorio_nhi/<área>/serie.json (vrp_chile, mirova_tabla y mirova_osf) en la
misma fecha UTC de la toma; para una toma de día, también en la fecha siguiente (la noche que viene). Sin fila publicada cuenta como 0, que
no es lo mismo que haber medido 0: por eso se da también la correlación sólo entre tomas con VRP publicado.
En calma medida: hay VRP publicado a 3 días o menos y todo es menor que 1 MW. Sin dato: no hay ninguna fila a 3 días o menos; no se sabe si había
calma (Nevados de Chillán no está en el archivo histórico de MIROVA). Se define con el VRP y no con la serie térmica, para no elegir lo que
se mide."""
from comun import *
import copy, datetime as dt, json, subprocess
from swir import termico_landsat as tl
D = lambda t: dt.date.fromisoformat(t["fecha_utc"][:10])
def rho(a, b):
    if len(a) < 5: return None
    a, b = tl._rangos(a), tl._rangos(b)
    return round(float(np.corrcoef(a, b)[0, 1]), 2) if a.std() and b.std() else None
def cambios(ts, dias):
    x = [abs(b["senal"] - a["senal"]) for a, b in zip(ts, ts[1:]) if (D(b) - D(a)).days <= dias]
    return {"pares": len(x), "mediana": round(float(np.median(x)), 1), "p95": round(float(np.percentile(x, 95)), 1), "max": round(max(x), 1)} if x else {"pares": 0}
def firmeza(ts):
    """Quitar una toma a la vez (sin exigir el mínimo de 10) y remuestrear 1000 veces: en qué fracción se mantiene el «sí»."""
    if len(ts) < tl.MIN_TOMAS: return None
    m, tl.MIN_TOMAS = tl.MIN_TOMAS, 1; r = np.random.default_rng(0)
    try: return {"si_quitando_una": round(np.mean([tl.veredicto(ts[:k] + ts[k + 1:])["sirve"] == "si" for k in range(len(ts))]).item(), 2),
                 "si_remuestreando": round(np.mean([tl.veredicto([ts[j] for j in r.integers(0, len(ts), len(ts))])["sirve"] == "si" for _ in range(1000)]).item(), 2)}
    finally: tl.MIN_TOMAS = m
sal = {}
for i in IDS:
    s = json.loads((RAIZ / f"data/laboratorio_termico/{i}/serie.json").read_text(encoding="utf-8"))
    n = json.loads(subprocess.run(["git", "show", f"origin/main:data/laboratorio_nhi/{i}/serie.json"], capture_output=True, cwd=RAIZ, check=True).stdout)
    v = {}
    for k in ("vrp_chile", "mirova_tabla", "mirova_osf"):
        for f in n["vrp"].get(k) or []: d = dt.date.fromisoformat(f[0][:10]); v[d] = max(v.get(d, 0), f[1])
    en = lambda t, ds: max((v[D(t) + dt.timedelta(k)] for k in ds if D(t) + dt.timedelta(k) in v), default=None)
    sal[i] = {"vrp_hasta": str(max(v))}
    for m in ("noche", "dia"):
        ts = [t for t in s["tomas"] if t["dia"] == (m == "dia") and t["util"] and t["despejada"]]
        if not ts: continue
        w = [en(t, (0, 1) if m == "dia" else (0,)) for t in ts]; x = [t["senal"] for t in ts]
        cerca = [en(t, range(-3, 4)) for t in ts]
        calma, vacio = [t for t, q in zip(ts, cerca) if q is not None and q < 1], [t for t, q in zip(ts, cerca) if q is None]
        juntas = [t for t, q in zip(ts, cerca) if q is None or q < 1]
        sal[i][m] = {"cambio_entre_tomas": {"noches_seguidas" if m == "noche" else "hasta_9_dias": cambios(ts, 1 if m == "noche" else 9)},
            "calma_medida": {"tomas": len(calma), "cambio_hasta_9_dias": cambios(calma, 9)}, "sin_dato_de_vrp": {"tomas": len(vacio)},
            "calma_o_sin_dato": {"tomas": len(juntas), "cambio_hasta_9_dias": cambios(juntas, 9)},
            "rho_vrp": rho(x, [q or 0 for q in w]), "n_vrp": len(ts), "rho_vrp_solo_publicado": rho([a for a, q in zip(x, w) if q], [q for q in w if q]), "n_publicado": sum(bool(q) for q in w),
            "firmeza": {"12_meses": firmeza([t for t in ts if t["fecha_utc"] >= "2025-12-28"]), "toda": firmeza(ts)}}
        if i[0] == "v":
            q = copy.deepcopy(ts)
            for t in q: t["dif_controles"] = [t["dif_controles"][j] for j in (4, 5, 6)]
            q = [t for t in q if any(c is not None for c in t["dif_controles"])]
            sal[i][m]["solo_controles_5_6_7"] = {p: tl.veredicto([t for t in q if t["fecha_utc"] >= x0]) for p, x0 in (("12_meses", "2025-12-28"), ("toda", DESDE))}
    if i[0] == "v":
        g = geometria(i); K = [g.crater] + g.discos
        F = [[float(tl.bit(np.load(TMP / "dia" / i / f"{t['id']}.npz")["qa"][k], tl.BIT_NIEVE).mean()) for k in K] for t in s["tomas"] if t["dia"] and t["despejada"] and t["fecha_utc"][5:7] in ("02", "03")]
        sal[i]["nieve_feb_mar_crater_y_controles"] = {"tomas": len(F), "fraccion": np.mean(F, 0).round(2).tolist()}
(RAIZ / "data/laboratorio_termico/comparacion.json").write_text(json.dumps(sal, ensure_ascii=False, indent=1, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(sal, ensure_ascii=False))
