"""M11. Estado de data/cobertura/<v>.json de los 11 en e956bd923: items no medidos por motivo, y si existe cobertura para
los 42 de la sombra. Pregunta 2: imprime cuantos archivos leyo (11 esperados). Control positivo: dias_cerrados no vacio
en cada archivo (el instrumento ve el archivo).
"""
import json, subprocess, sys, io, collections
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
ls = subprocess.run(["git", "-C", REPO, "ls-tree", "--name-only", "e956bd923", "data/cobertura/"], capture_output=True, text=True).stdout.split()
print("archivos en data/cobertura:", len(ls))
tot = collections.Counter()
for p in ls:
    d = json.loads(subprocess.run(["git", "-C", REPO, "show", "e956bd923:" + p], capture_output=True).stdout)
    c = collections.Counter(it.get("motivo") for it in d.get("no_medidas", []))
    tot.update(c)
    ult = sorted(d["dias_cerrados"])[-1] if d.get("dias_cerrados") else None
    print(d["volcan"], "actualizado", d.get("actualizado_utc"), "no_medidas", dict(c), "dias_cerrados", len(d.get("dias_cerrados", {})), "ultimo", ult,
          "aqua_en_ultimos_3", [k for k in sorted(d.get("dias_cerrados", {}))[-3:] if "MODIS_AQUA" in d["dias_cerrados"][k]])
print("total por motivo:", dict(tot))
