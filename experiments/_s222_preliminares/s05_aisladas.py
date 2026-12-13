# -*- coding: utf-8 -*-
"""S222 preliminares, paso 5: como son las publicadas "d-aislada" frente a la disponibilidad de pasadas y frente a las
"a" y al control Llaima (Tier A sin fuente fija en este periodo).

Mide, para cada clase, la tasa de publicacion por pasada valida nocturna segun: cenit del sensor (rangos), hora UTC
(primeras pasadas de la noche, con roca aun tibia, contra las de madrugada), mes y familia; y las firmas S190 (borde de
barrido, escena incompleta, nieve). Tasa = publicadas de la clase / pasadas validas nocturnas de los volcanes que la
tienen. Descriptivo: no decide clases.
Salida: salidas/s05_salida.txt
"""
import os, sys, io
import pandas as pd

sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "salidas")


def main():
    d = pd.read_csv(os.path.join(OUT, "det_publicadas_clasificadas.csv"))
    P = pd.read_csv(os.path.join(OUT, "pasadas.csv"), low_memory=False,
                    usecols=["grupo", "volcan", "sensor", "familia", "datetime_utc", "dayflag", "valida", "cenit_sensor", "publicada"])
    P = P[(P.dayflag == 0) & (P.valida == 1)].copy()
    P["hora"] = P.datetime_utc.str[11:13].astype(int)
    P["mes"] = P.datetime_utc.str[5:7].astype(int)
    d["hora"] = d.datetime_utc.str[11:13].astype(int)
    d["cenit_sensor"] = d["cenit"]
    lin = []
    prel = P[P.grupo == "preliminar"]
    lin.append(f"pasadas validas nocturnas de preliminares: {len(prel)}; publicadas: {int(prel.publicada.sum())}")
    cb = [0, 20, 40, 55, 75]
    hb = [0, 4, 6, 8, 12]
    for nombre, col, bins in [("cenit", "cenit_sensor", cb), ("hora UTC", "hora", hb)]:
        lin.append(f"\nTASA POR {nombre} (publicadas de la clase por 1000 pasadas validas de todos los preliminares)")
        den = pd.cut(prel[col], bins).value_counts().sort_index()
        for c in ["a", "d-fija", "c-agua", "d-aislada"]:
            num = pd.cut(d[d.clase == c][col], bins).value_counts().sort_index()
            lin.append(f"{c:10s} " + "  ".join(f"{str(k)}: {int(num[k])}/{int(den[k])} = {1000 * num[k] / den[k]:.2f}" for k in den.index))
        ll = P[(P.grupo == "control") & (P.volcan == "Llaima")]
        denl = pd.cut(ll[col], bins).value_counts().sort_index()
        numl = pd.cut(ll[ll.publicada == 1][col], bins).value_counts().sort_index()
        lin.append(f"{'Llaima':10s} " + "  ".join(f"{str(k)}: {int(numl[k])}/{int(denl[k])} = {1000 * numl[k] / max(1, denl[k]):.2f}" for k in denl.index))
    lin.append("\nTASA POR MES, d-aislada (por 1000 pasadas validas de preliminares)")
    den = prel.mes.value_counts().sort_index(); num = d[d.clase == "d-aislada"].mes.value_counts().reindex(den.index, fill_value=0)
    lin.append("  ".join(f"{m}: {int(num[m])}/{int(den[m])} = {1000 * num[m] / den[m]:.2f}" for m in den.index))
    lin.append("\nFAMILIA, d-aislada (por 1000 pasadas validas de la familia)")
    den = prel.familia.value_counts(); num = d[d.clase == "d-aislada"].familia.value_counts().reindex(den.index, fill_value=0)
    lin.append("  ".join(f"{f}: {int(num[f])}/{int(den[f])} = {1000 * num[f] / den[f]:.2f}" for f in den.index))
    lin.append("\nFORMA Y FIRMAS POR CLASE")
    g = d.groupby("clase").agg(n=("vrp_mw", "size"), vrp_mediana=("vrp_mw", "median"), vrp_p90=("vrp_mw", lambda s: s.quantile(0.9)),
                               vrp_max=("vrp_mw", "max"), frac_1pix=("n_pix", lambda s: (s == 1).mean()),
                               dT_mediana=("dT_pico_k", "median"), dist_mediana_km=("pc_dist_km", "median"),
                               frac_ge_1MW=("vrp_mw", lambda s: (s >= 1).mean()),
                               borde=("f_borde", "mean"), incompleta=("f_incompleta", "mean"), nieve=("f_nieve", "mean"),
                               con_rep_ind=("n_ind_rep", lambda s: (s > 0).mean()), con_rep_banda=("n_banda_rep", lambda s: (s > 0).mean()))
    with pd.option_context("display.width", 250, "display.max_columns", 30):
        lin.append(g.round(3).to_string())
    lin.append("\nd-aislada de 1 MW o mas (las que mas pesarian en el tablero)")
    x = d[(d.clase == "d-aislada") & (d.vrp_mw >= 1)][["volcan", "sensor", "datetime_utc", "vrp_mw", "n_pix", "pc_dist_km",
                                                        "pico_bt_k", "dT_pico_k", "cenit", "n_ind_disp", "n_ind_rep", "n_banda_rep", "f_borde", "f_incompleta"]]
    with pd.option_context("display.width", 250, "display.max_columns", 30, "display.max_rows", 100):
        lin.append(x.sort_values("vrp_mw", ascending=False).to_string(index=False))
    txt = "\n".join(lin)
    open(os.path.join(OUT, "s05_salida.txt"), "w", encoding="utf-8").write(txt)
    print(txt)


if __name__ == "__main__":
    main()
