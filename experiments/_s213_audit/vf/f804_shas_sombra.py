"""VF F-804 (extension): records de data/sombra_34/<V>.json@e956bd923 de los 7 volcanes con centro cambiado en S190 cuyo codigo_sha
NO contiene 19ff4c3c9 (generados con el centro viejo, no se reemplazan: store.py solo reemplaza NRT->Standard o overwrite).
P1: si hubiera records viejos en la sombra, saldrian n>0 con pasada anterior al 2026-11-17; P2: n total impreso. Control positivo: los records >= 11-18 SI contienen S190.
Denominador: todos los records via sombra_34 de cada JSON. Ventana: 2026-11-03..2026-12-05."""
import json, subprocess, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
def g(*a): return subprocess.run(["git","-C",REPO,*a],capture_output=True,text=True,encoding="utf-8")
cache = {}
def contiene(sha):
    if sha not in cache: cache[sha] = g("merge-base","--is-ancestor","19ff4c3c9",sha).returncode == 0
    return cache[sha]
for v in ["Callaqui","AntillancaCasablanca","Michinmahuida","CorcovadoYanteles","Mentolat","MacaCay","SanPedro"]:
    d = json.loads(g("show","e956bd923:data/sombra_34/%s.json"%v).stdout)
    rs = [r for r in d["records"] if (r.get("regimen") or {}).get("perfil") == "sombra_34"]
    viejos = [r for r in rs if not contiene((r.get("regimen") or {}).get("codigo_sha","?"))]
    nuevos_ant = [r for r in rs if contiene((r.get("regimen") or {}).get("codigo_sha","?")) and r["datetime_utc"] < "2026-11-17"]
    f = (min(r["datetime_utc"] for r in viejos), max(r["datetime_utc"] for r in viejos)) if viejos else None
    print(f"{v:22s} records sombra={len(rs):4d}  con centro VIEJO={len(viejos):4d} pasadas {f}  | con vrp>0 viejos={sum(1 for r in viejos if (r.get('vrp_mw') or 0)>0)}")
