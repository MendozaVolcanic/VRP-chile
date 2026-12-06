# v511: cuenta usos de acciones (`uses:`) por accion@version en .github/workflows de la base (activos y _archive por separado).
# P1: si hubiera acciones Node 20, ¿se verían? Sí: lista literal. P2: control +: nrt-healthcheck.yml usa checkout@v5 (visto en l.37) -> debe aparecer.
import re,glob,collections,os
W="D:/vrp-trabajo/temporales/s213-audit/main/.github/workflows/"
pat=re.compile(r'^\s*-?\s*uses:\s*([\w\-./]+)@([\w.\-]+)',re.M)
act=collections.Counter();arc=collections.Counter();porarch=collections.defaultdict(list)
for f in glob.glob(W+"*.yml"):
    for a,v in pat.findall(open(f,encoding="utf-8").read()): act[(a,v)]+=1; porarch[(a,v)].append(os.path.basename(f))
for f in glob.glob(W+"_archive/*.yml"):
    for a,v in pat.findall(open(f,encoding="utf-8").read()): arc[(a,v)]+=1
print("== ACTIVOS (fuera de _archive): total usos",sum(act.values()))
for k,n in act.most_common(): print("  %-45s %3d usos, %2d archivos"%("%s@%s"%k,n,len(set(porarch[k]))))
print("== _archive: total usos",sum(arc.values()))
for k,n in arc.most_common(): print("  %-45s %3d"%("%s@%s"%k,n))
# Node 20 segun la tabla publica (checkout@v4, setup-python@v5, github-script@v7, upload-artifact@v4, upload-pages-artifact@v3, deploy-pages@v4, cache@v4)
n20={("actions/checkout","v4"),("actions/setup-python","v5"),("actions/github-script","v7"),("actions/upload-artifact","v4"),("actions/cache","v4"),("actions/download-artifact","v4")}
print("\nusos activos con version candidata a Node 20 (segun lista local, NO verificada contra action.yml):",sum(n for k,n in act.items() if k in n20))
print("usos _archive idem:",sum(n for k,n in arc.items() if k in n20))
print("activos + archive de las versiones v4/v5/v7 citadas por el auditor (checkout@v4 + setup-python@v5 + github-script@v7):",
 sum(n for k,n in list(act.items())+list(arc.items()) if k in {("actions/checkout","v4"),("actions/setup-python","v5"),("actions/github-script","v7")}))
