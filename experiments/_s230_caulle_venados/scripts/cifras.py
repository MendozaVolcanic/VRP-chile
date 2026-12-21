# -*- coding: utf-8 -*-
"""S230: todas las cifras del INFORME.md salen de aquí (ninguna transcrita a mano). Lee las salidas de medir.py,
apilado.py, comparar.py, comparar_calibrado.py y linea_base.py en medir_corr (primaria), medir_sin (sin corrección de
geolocalización) y medir_inyeccion (control positivo, +0,5 MW en Los Venados).
Uso: python -I cifras.py <carpeta caulle>; escribe cifras.json y cifras_salida.txt."""
import io, json, math, os, sys
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", line_buffering=True)
B = sys.argv[1]
SAL = io.open(os.path.join(B, "cifras_salida.txt"), "w", encoding="utf-8")
def log(*a):
    print(*a, flush=True); print(*a, file=SAL, flush=True)
J = lambda d, f: json.load(open(os.path.join(B, d, f), encoding="utf-8"))
res, ap, cp, cc, lb = (J("medir_corr", f) for f in ("resumen.json", "apilado.json", "comparar.json", "comparar_calibrado.json", "linea_base.json"))
api, aps = J("medir_inyeccion", "apilado.json"), J("medir_sin", "apilado.json")
NOM = {"crater": "Cráter 2011-2012", "azufral": "El Azufral", "sopas": "Las Sopas", "venados": "Los Venados", "trahuilco": "Trahuilco"}
R = {"crater": 2.2, "azufral": 0.85, "sopas": 0.5, "venados": 0.6, "trahuilco": 0.3}
out = {"tabla": {}}
log("| Área | Radio | Noches sobre el piso P95 (de 92) | Piso P95 noche | Apilado 3 meses | Controles bajo el área | Veredicto apilado | Por km² |")
for med in ("vrp_mw", "vrp_corr_mw"):
    suf = "" if med == "vrp_mw" else "_corr"
    log(f"medida {med}")
    for k in NOM:
        a = ap[f"todas|{med}|{k}"]; a40 = ap[f"cenit<40|{med}|{k}"]
        ver = "SOBRE EL RUIDO APILADO" if a["fraccion_controles_bajo_el_area"] >= 0.95 else "DENTRO DEL RUIDO"
        ver40 = "SOBRE EL RUIDO APILADO" if a40["fraccion_controles_bajo_el_area"] >= 0.95 else "DENTRO DEL RUIDO"
        f = {"noches_sobre_piso": res[f"{k}{suf}"]["noches_sobre_ruido"], "piso_p95": res[f"piso{suf}"][k]["p95"],
             "apilado": a["media_area"], "ctrl_p95_apilado": a["ctrl_p95"], "frac": a["fraccion_controles_bajo_el_area"],
             "ver": ver, "frac40": a40["fraccion_controles_bajo_el_area"], "ver40": ver40,
             "densidad": a["media_area"] / (math.pi * R[k] ** 2), "mediana_noche": res[f"{k}{suf}"]["mediana_mw"], "max_noche": res[f"{k}{suf}"]["max_mw"]}
        out["tabla"][f"{med}|{k}"] = f
        log(f"| {NOM[k]} | {R[k]} km | {f['noches_sobre_piso']} | {f['piso_p95']:.2f} MW | {f['apilado']:+.3f} MW (P95 de controles {f['ctrl_p95_apilado']:.3f}) | "
            f"{100 * f['frac']:.0f} % (cenit<40: {100 * f['frac40']:.0f} %) | {ver} / {ver40} | {f['densidad']:+.3f} MW/km² |")
    # umbral de detección del apilado de Los Venados: cuánto exceso persistente le falta para cruzar el P95 de sus controles
    a = ap[f"todas|{med}|venados"]
    falta = a["ctrl_p95"] - a["media_area"]
    out[f"falta_venados|{med}"] = falta
    log(f"Los Venados ({med}): apilado {a['media_area']:+.3f} MW; P95 de las medias de sus controles {a['ctrl_p95']:.3f}; le faltan "
        f"{falta:.3f} MW de exceso persistente para quedar sobre el ruido apilado")
    g = api[f"todas|{med}|venados"]
    out[f"inyeccion|{med}"] = {"antes": a["media_area"], "despues": g["media_area"], "subida": g["media_area"] - a["media_area"],
                               "frac_despues": g["fraccion_controles_bajo_el_area"]}
    log(f"control positivo ({med}): +0,5 MW inyectados -> apilado de {a['media_area']:+.3f} a {g['media_area']:+.3f} MW "
        f"(sube {g['media_area'] - a['media_area']:.3f}); sobre {100 * g['fraccion_controles_bajo_el_area']:.0f} % de los controles")
    for k in NOM:
        s = aps[f"todas|{med}|{k}"]
        log(f"sin corrección de geolocalización ({med}) {NOM[k]}: apilado {s['media_area']:+.3f} MW, sobre {100 * s['fraccion_controles_bajo_el_area']:.0f} % de los controles")
for k in NOM:
    t4, t5 = ap[f"todas|dbt4_area_k|{k}"], ap[f"todas|dbt5_area_k|{k}"]
    out[f"dbt|{k}"] = {"dbt4": t4["media_area"], "dbt5": t5["media_area"], "frac4": t4["fraccion_controles_bajo_el_area"]}
    log(f"contraste de temperatura apilado {NOM[k]}: I4 {t4['media_area']:+.2f} K, I5 {t5['media_area']:+.2f} K respecto del anillo "
        f"(I4 sobre {100 * t4['fraccion_controles_bajo_el_area']:.0f} % de los controles)")
for k, v in cc.items():
    pre = cp["pares"][k]
    log(f"par {k}: diferencia {v['dif']:+.3f}; preregistrada (vara 0): IC95 [{pre['ic95'][0]:+.3f}, {pre['ic95'][1]:+.3f}] -> {pre['veredicto']} "
        f"(SIN CALIBRAR); calibrada (pares de control) P5 {v['nulo_p05']:+.3f} P95 {v['nulo_p95']:+.3f} -> {v['veredicto']}")
for k, v in cp["placebo"].items():
    log(f"placebo {k}: {v['distinguidos']} de {v['pares']} (tasa {v['tasa']:.2f})")
for k, v in lb.items():
    log(f"identidad {k}: Spearman {v['spearman']:.3f}, pisos NODD/L1B {v['cociente_pisos']:.2f}, noches sobre el piso {v['sobre_ruido_nodd']} contra {v['sobre_ruido_l1b']}")
json.dump(out, open(os.path.join(B, "cifras.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
