# S214 (decisión 2 del acta de la auditoría S213): en qué etapa de la vía se pierde cada alerta MODIS diurna de Nevados
# de Chillán que MIROVA publicó (2026-11-13 12:55, 2026-11-29 21:50, 2026-11-30 20:50), rehaciendo el detector del .m
# en local sobre la grilla remuestreada que guardó la sonda (bajar_grillas.py, run de Actions con EARTHDATA_TOKEN).
#
# POR QUÉ así: la sonda S208 dio sólo la celda decisiva. Aquí se recorre cada etapa en el orden del .m (reflejo solar,
# media escena sin dato, NTI absoluto K1, pase contextual 1 y 2 con NTI y ETI, piso contra mu + 15 sigma) y se mide
# cuánto falta en cada una; luego se pregunta qué pesa en la sigma de la escena y qué VRP habría dado la celda decisiva
# si se hubiera alertado, para compararlo con el VRP que publicó MIROVA en esa pasada.
#
# Las dos preguntas del instrumento (GUIA_MAESTRA_AUDITORIAS):
# (1) ¿Puede dar distinto de 0 / distinto de «se pierde en el contraste»? Sí: la tabla por etapa marca cualquier etapa
#     que corte antes (reflejo, escena inválida, cráter sin dato) o un K1 que dispare; y el control V1 compara contra lo
#     publicado, que puede no coincidir.
# (2) ¿Mide lo que dice? V1: procesar_grilla sobre la grilla guardada debe dar la misma celda decisiva y margen (1e-3)
#     que la sonda en Actions (calcular_vrp_granulo) y que el record publicado de la misma versión.
#
# Uso: python analizar_grillas.py <carpeta del artefacto s214-grillas-chillan> > salida_analisis.txt
import json
import sys
from pathlib import Path

import numpy as np

AQUI = Path(__file__).resolve().parent
ROOT = AQUI.parents[1]
sys.path.insert(0, str(ROOT))
from pipeline import mirova_v750_codigo as MV  # noqa: E402

PERDIDAS = {"2026-11-13 12:55", "2026-11-29 21:50", "2026-11-30 20:50"}
CFG = MV.FAMILIAS["MODIS"]


def cargar(ruta):
    z = np.load(ruta, allow_pickle=False)
    return {k: z[k] for k in z.files}


def grilla_meta(gz):
    return json.loads(str(gz["grilla"]))


def correr(gz):
    g = grilla_meta(gz)
    return MV.procesar_grilla(gz["m13g"], gz["m15g"], g, gz["box"], int(gz["dayflag"]), float(gz["sunglint"]),
                              tuple(gz["pos_crater"]), 5, "MODIS", familia="MODIS")


def etapas(gz):
    """Cada etapa del .m con su valor y su umbral. Devuelve dict."""
    m13, m15, box = gz["m13g"], gz["m15g"], gz["box"]
    dayflag, sg = int(gz["dayflag"]), float(gz["sunglint"])
    mask, d = MV.detectar_mirova(m13, m15, box, dayflag, sg, devolver_diag=True, lam_mir=CFG["lam_mir"],
                                 lam_tir=CFG["lam_tir"])
    out = {"dayflag": dayflag, "sunglint": round(sg, 1), "corta_reflejo": sg < 12, "motivo": d.get("motivo"),
           "celdas_sin_dato": int(np.isnan(m13).sum()), "n_alertados": int(mask.sum())}
    if d.get("motivo"):
        return out, d, mask
    nti = d["nti"]
    b = d["box"]
    out["nti_max_sensible"] = float(np.nanmax(np.where(b == 2, nti, np.nan)))
    out["nti_max_roi"] = float(np.nanmax(nti))
    out["k1_m"] = -0.5 if dayflag else -0.7
    out["k1_paper"] = -0.6 if dayflag else -0.8
    out["n_abs"] = d["n_abs"]
    return out, d, mask


def anatomia_sigma(d, celda, pase=1):
    """mu y sigma del contraste NTI y ETI del pase, y cuánto cambian si se saca de la población un grupo de celdas.
    Devuelve, por grupo, el margen que tendría la celda decisiva con esa sigma (mismo .m, sólo cambia la población)."""
    c_nti, c_eti = d["contrastes"][pase]
    dp = d[f"pasada{pase}"]
    f, k = celda
    tbox = d["box"]
    filas, cols = np.indices(c_nti.shape)
    cerca5 = (np.abs(filas - f) <= 2) & (np.abs(cols - k) <= 2)
    cerca3 = (np.abs(filas - f) <= 1) & (np.abs(cols - k) <= 1)
    res = {}

    def margen_con(excluir):
        cn = np.where(excluir, np.nan, c_nti)
        ce = np.where(excluir, np.nan, c_eti)
        mu, sd = np.nanmean(cn), np.nanstd(cn, ddof=1)
        mue, sde = np.nanmean(ce), np.nanstd(ce, ddof=1)
        un = max(mu + 15 * sd, 0.02)
        ue = max(mue + 15 * sde, 0.02)
        return {"sd_nti": sd, "u_nti": un, "u_eti": ue,
                "margen": min(c_nti[f, k] / un, c_eti[f, k] / ue)}

    nada = np.zeros(c_nti.shape, bool)
    res["produccion"] = margen_con(nada)
    res["sin_3x3_del_foco"] = margen_con(cerca3)
    res["sin_5x5_del_foco"] = margen_con(cerca5)
    v = np.abs(c_nti - np.nanmean(c_nti))
    q = np.nanquantile(v, 0.99)
    res["sin_1pct_extremo"] = margen_con(v >= q)
    # fracción de la varianza del contraste NTI que aportan las celdas a <= 2 del foco
    dev2 = (c_nti - np.nanmean(c_nti)) ** 2
    res["frac_var_5x5_foco"] = float(np.nansum(np.where(cerca5, dev2, 0)) / np.nansum(dev2))
    res["n_celdas_poblacion"] = int(np.isfinite(c_nti).sum())
    res["sd_nti_diag"] = dp["sd_nti"]
    return res


def vrp_celda(gz, celda):
    m = np.zeros(gz["m13g"].shape, bool)
    m[celda] = True
    v = MV.vrp_mirova(gz["m13g"], m, coef=CFG["coef"])
    return float(v["VRP_MW"]), int(v["n_sin_fondo"])


def bt_nube(gz):
    """Fracción de la grilla con BT11 bajo 265 K (nube o nieve fría): sólo descriptivo."""
    bt = MV.radiancia_a_temperatura(gz["m15g"], CFG["lam_tir"])
    return float(np.nanmean(bt < 265)), float(np.nanmedian(bt))


def main(carpeta):
    carpeta = Path(carpeta)
    meta = json.load(open(carpeta / "s214_grillas.json", encoding="utf-8"))["pasadas"]
    print("# V1: reproducción local contra la sonda en Actions y contra lo publicado (margen a 1e-3)")
    filas = []
    for p in meta:
        for v in p["versiones"]:
            if v.get("estado") != "ok":
                continue
            gz = cargar(carpeta / "grillas" / v["npz"])
            rec = correr(gz)
            cd = rec["diag_codigo_mirova"]["s1"].get("celda_decisiva") or {}
            cda = (v["A"] or {}).get("celda_decisiva") or {}
            pub = p["ref"]["publicado_celda_decisiva"]
            ok_a = abs((cd.get("margen") or 0) - (cda.get("margen") or 0)) < 1e-3
            ok_pub = abs((cd.get("margen") or 0) - (pub.get("margen") or 0)) < 1e-3
            print(f"{p['dt']} {v['version']:7s} {p['cat']:10s} local={cd.get('margen')} actions={cda.get('margen')} "
                  f"pub_s208={pub.get('margen')} | igual_actions={ok_a} igual_pub={ok_pub}")
            filas.append((p, v, gz, rec, cd))

    print("\n# Etapas del .m por pasada (todas las versiones con grilla)")
    print("dt | ver | cat | MIROVA MW | n_alert | reflejo | sin_dato | NTI max sensible (K1 .m / paper) | "
          "pase decisivo: c_nti/u_nti, c_eti/u_eti, umbral=piso? | margen")
    for p, v, gz, rec, cd in filas:
        e, d, mask = etapas(gz)
        if e.get("motivo"):
            print(f"{p['dt']} {v['version']} corta en {e['motivo']}")
            continue
        ps = cd.get("pase")
        piso = ("NTI" if abs(cd["u_nti"] - 0.02) < 1e-12 else "") + ("ETI" if abs(cd["u_eti"] - 0.02) < 1e-12 else "")
        piso = piso or "ninguno"
        rn, re_ = cd["c_nti"] / cd["u_nti"], cd["c_eti"] / cd["u_eti"]
        print(f"{p['dt']} | {v['version']} | {p['cat']} | {p['ref']['mirova_vrp_mw']} | {e['n_alertados']} | "
              f"{e['sunglint']} | {e['celdas_sin_dato']} | {e['nti_max_sensible']:.3f} ({e['k1_m']}/{e['k1_paper']}) | "
              f"pase {ps}: NTI {rn:.3f}, ETI {re_:.3f}, manda {'NTI' if rn < re_ else 'ETI'}, piso={piso} | "
              f"{cd['margen']:.3f}")

    print("\n# Anatomía de la sigma y VRP de la celda decisiva (pase de la celda decisiva)")
    for p, v, gz, rec, cd in filas:
        e, d, mask = etapas(gz)
        if e.get("motivo") or not cd:
            continue
        celda = (cd["fila"], cd["col"])
        an = anatomia_sigma(d, celda, cd["pase"])
        vrp, sinf = vrp_celda(gz, celda)
        nube, btmed = bt_nube(gz)
        pc = tuple(gz["pos_crater"])
        dist = float(np.hypot(celda[0] - pc[0], celda[1] - pc[1]))
        print(f"{p['dt']} {v['version']} {p['cat']}: celda {celda} a {dist:.2f} km del cráter; "
              f"VRP si se alertara sola {vrp:.2f} MW (sin fondo {sinf}); MIROVA {p['ref']['mirova_vrp_mw']} MW "
              f"publicado {p['ref']['publicado_vrp_mw']} MW; BT11 mediana {btmed:.1f} K, frac <265 K {nube:.2f}")
        print(f"   poblacion {an['n_celdas_poblacion']} celdas; varianza NTI que aporta el 5x5 del foco "
              f"{an['frac_var_5x5_foco']:.3f}")
        for k in ("produccion", "sin_3x3_del_foco", "sin_5x5_del_foco", "sin_1pct_extremo"):
            a = an[k]
            print(f"   {k:18s} sd_nti {a['sd_nti']:.5f} u_nti {a['u_nti']:.4f} u_eti {a['u_eti']:.4f} "
                  f"margen {a['margen']:.3f}")


if __name__ == "__main__":
    main(sys.argv[1])
