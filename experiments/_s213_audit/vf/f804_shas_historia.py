"""VF F-804 (otro camino): para los 7 volcanes cuyo centro cambio en S190 (19ff4c3c9), el codigo_sha con que se genero cada historia,
y si ese sha contiene el cambio de centro (git merge-base --is-ancestor 19ff4c3c9 <sha>). Tambien la grilla de ese volcan en ese sha.
P1: si otro volcan de los 7 tambien tuviera la historia con el centro viejo, saldria 'NO contiene'; control positivo: SanPedro sale NO (hallazgo).
P2: si no se leyeran records, la tabla vendria vacia. Denominador: data/historia_34/<V>.json@e956bd923 de los 7, todos sus records."""
import json, subprocess, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
def g(*a): return subprocess.run(["git","-C",REPO,*a],capture_output=True,text=True,encoding="utf-8")
for v in ["Callaqui","AntillancaCasablanca","Michinmahuida","CorcovadoYanteles","Mentolat","MacaCay","SanPedro"]:
    d = json.loads(g("show","e956bd923:data/historia_34/%s.json"%v).stdout)
    c = collections.Counter((r.get("regimen") or {}).get("codigo_sha","?") for r in d["records"])
    for sha, n in c.items():
        anc = g("merge-base","--is-ancestor","19ff4c3c9",sha).returncode == 0
        lin = [l for l in g("show",f"{sha}:pipeline/grillas_mirova.yaml").stdout.splitlines() if l.strip().startswith(v+":")]
        print(f"{v:22s} sha={sha[:9]} n_records={n:5d} contiene_S190={'SI' if anc else 'NO'} | grilla en ese sha: {lin[0].strip()[:110] if lin else 'SIN LINEA'}")
