"""Frente C, medición C12: censo de fechas fijas (literal de año 2026 o 2027) en líneas de código ejecutable de
pipeline/, scripts/ (los que llaman los workflows con cron) y .github/workflows/ de la base e956bd923. Una fecha fija
en código vivo es un vencimiento: deja de valer o empieza a valer con el calendario.
Pregunta 1: si hubiera una fecha fija en código vivo, el censo la listaría (salvo que esté armada por partes, p. ej.
2000+26: límite declarado). Pregunta 2: control positivo: scripts/nrt_monitor_decision.js tiene SOMBRA_DESDE =
'2026-11-03T15:00:00Z' en código; si no aparece, código 2.
Filtro: se descartan líneas que empiezan con # o // y docstrings de triple comilla (aproximado).
"""
import os, re, sys
sys.stdout.reconfigure(encoding='utf-8')
R = "D:/vrp-trabajo/temporales/s213-audit/main/"
wf = open(R + ".github/workflows/nrt.yml", encoding="utf-8").read()
vivos = set()
for f in [x for x in os.listdir(R + ".github/workflows") if x.endswith((".yml", ".yaml"))]:
    t = open(R + ".github/workflows/" + f, encoding="utf-8").read()
    if "schedule:" in t or f in ("nrt.yml",):
        vivos |= set(re.findall(r"scripts/[\w/]+\.(?:py|js|sh)", t))
        vivos.add(".github/workflows/" + f)
for d in ("pipeline",):
    for f in os.listdir(R + d):
        if f.endswith(".py"): vivos.add(f"{d}/{f}")
pat = re.compile(r"(?<![\w.])20(2[6-9])(?:[-_/,]|\b)")
hits = []
for f in sorted(vivos):
    p = R + f
    if not os.path.exists(p): continue
    en_doc = False
    for i, l in enumerate(open(p, encoding="utf-8", errors="replace"), 1):
        s = l.strip()
        if s.count('"""') % 2 == 1 or s.count("'''") % 2 == 1:
            en_doc = not en_doc; continue
        if en_doc or s.startswith(("#", "//", "*")) or not s: continue
        codigo = re.split(r"\s#\s|\s//\s", l)[0]
        if pat.search(codigo):
            hits.append((f, i, codigo.strip()[:160]))
print(f"archivos vivos revisados: {len(vivos)}; líneas de código con año 2026-2029: {len(hits)}")
for h in hits: print(f"{h[0]}:{h[1]}: {h[2]}")
if not any("nrt_monitor_decision.js" in h[0] and "SOMBRA_DESDE" in h[2] for h in hits):
    print("CONTROL POSITIVO FALLIDO"); sys.exit(2)
print("CONTROL POSITIVO OK")
