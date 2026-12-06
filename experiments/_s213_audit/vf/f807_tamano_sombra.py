"""VF F-807: tamano de data/sombra_34/*.json en el tiempo (crecimiento) y proyeccion lineal.
P1: si crecieran sin tope, el tamano total medido en 3 commits distintos seria creciente y la pendiente > 0; si hubiera poda, se aplanaria.
P2: si git no devolviera blobs, n=0 y total=0 (se imprime n).
Denominador: los 32 volcanes antiguos (los 10 nuevos empiezan el 2026-12-06, se tratan aparte). Fuente: `git ls-tree -l <commit> data/sombra_34/`.
Commits elegidos: ultimo commit de main <= cada fecha (git rev-list --before)."""
import subprocess, sys
from datetime import datetime, timezone
sys.stdout.reconfigure(encoding="utf-8")
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
NUEVOS = {"Socompa","Maipo","Fui","PuntiagudoCordonCenizos","Hornopiren","ApagadoHualaihue","Yanteles","Lautaro","Reclus","MonteBurney"}
def git(*a): return subprocess.run(["git","-C",REPO,*a],capture_output=True,text=True,encoding="utf-8").stdout
pts = []
for fecha in ["2026-11-10","2026-11-17","2026-11-24","2026-12-01","2026-12-05T23:59"]:
    c = git("rev-list","-1","--first-parent","--before="+fecha+(" 23:59" if len(fecha)==10 else ""),"e956bd923").strip()
    t = datetime.fromisoformat(git("show","-s","--format=%cI",c).strip()).astimezone(timezone.utc)
    n = 0; tot = 0; mx = 0
    for l in git("ls-tree","-l",c,"data/sombra_34/").splitlines():
        sz = int(l.split()[3]); nm = l.split("\t")[1].split("/")[-1][:-5]
        if nm in NUEVOS: continue
        n += 1; tot += sz; mx = max(mx, sz)
    pts.append((t, tot, n, mx)); print(f"{c[:9]} {t:%Y-%m-%d %H:%M} n={n} total={tot/1e6:.2f} MB  medio={tot/max(n,1)/1e6:.3f} MB  max={mx/1e6:.3f} MB")
(t0,s0,_,_), (t1,s1,_,_) = pts[0], pts[-1]
dias = (t1-t0).total_seconds()/86400; pend = (s1-s0)/dias
print(f"pendiente total (32 volcanes): {pend/1e3:.1f} kB/dia = {pend*365/1e6:.1f} MB/ano; por volcan {pend/32*365/1e6:.2f} MB/ano")
base = pts[-1][1]
for anios in (1, 2, 3):
    print(f"proyeccion lineal +{anios} ano(s): total 32 = {(base+pend*365*anios)/1e6:.1f} MB; por volcan = {(base+pend*365*anios)/32/1e6:.2f} MB")
