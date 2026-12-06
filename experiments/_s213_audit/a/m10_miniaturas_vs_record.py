"""M10. Cada miniatura del indice (data/miniaturas/<v>/indice.json) contra el record publicado de la misma pasada
(data/mirova_equivalent/<v>.json), en e956bd923: granulo, version (nrt/standard), vrp_mw y n_anomalous_pixels.
Por que: R4FB-102 (ronda 4 de Codex) dice que imagen y record podrian ser de versiones distintas del mismo granulo; el
operador ve la imagen al lado del numero. Pregunta 1: si la imagen fuera de otra version, el granulo o la version difieren
y se cuenta. Pregunta 2: imprime cuantas miniaturas pareo; 0 pareadas = instrumento muerto. Control positivo: una miniatura
sin record (borrada) se cuenta en «sin_record»; ademas se altera a proposito el granulo de una y debe contarse.
"""
import json, subprocess, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
VOLS = ["Isluga","Lascar","Lastarria","Tupungatito","PlanchonPeteroa","NevadosDeChillan","Copahue","Llaima","Villarrica","PuyehueCordonCaulle","Chaiten"]
def show(p): return json.loads(subprocess.run(["git", "-C", REPO, "show", "e956bd923:" + p], capture_output=True).stdout)
T = dict(pareadas=0, sin_record=0, granulo_distinto=0, version_distinta=0, vrp_distinto=0, npx_distinto=0)
ejemplos = []
ctrl_hecho = False
for v in VOLS:
    idx = show(f"data/miniaturas/{v}/indice.json")
    recs = {(r["datetime_utc"], r["sensor"]): r for r in show(f"data/mirova_equivalent/{v}.json")["records"]}
    for fam, lst in idx["familias"].items():
        for e in lst:
            if not ctrl_hecho:
                e = dict(e); e["granule"] = "CONTROL_ALTERADO"; ctrl_hecho = True; es_ctrl = True
            else:
                es_ctrl = False
            r = recs.get((e["datetime_utc"], e["sensor"]))
            if r is None:
                T["sin_record"] += 1; ejemplos.append(("sin_record", v, e["datetime_utc"], e["sensor"])); continue
            T["pareadas"] += 1
            if e.get("granule") != r.get("granule"):
                T["granulo_distinto"] += 1; ejemplos.append(("granulo" + ("_CONTROL" if es_ctrl else ""), v, e["datetime_utc"], e["sensor"], e.get("granule"), r.get("granule")))
            if e.get("product_version") != r.get("product_version"):
                T["version_distinta"] += 1; ejemplos.append(("version", v, e["datetime_utc"], e["sensor"], e.get("product_version"), r.get("product_version")))
            if abs((e.get("vrp_mw") or 0) - (r.get("vrp_mw") or 0)) > 1e-3:
                T["vrp_distinto"] += 1; ejemplos.append(("vrp", v, e["datetime_utc"], e["sensor"], e.get("vrp_mw"), r.get("vrp_mw")))
            if (e.get("n_anomalous_pixels") or 0) != (r.get("n_anomalous_pixels") or 0):
                T["npx_distinto"] += 1
print(json.dumps(T))
print("(el control positivo agrega 1 a granulo_distinto)")
for x in ejemplos[:15]: print("  ", x)
