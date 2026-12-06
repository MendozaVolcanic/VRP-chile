"""VF F-804: efecto del cambio de centro de San Pedro (S190, 19ff4c3c9) sobre la historia generada con el centro anterior.
Centro anterior (-21.88,-68.40) = grillas_mirova.yaml@9a7f37bcc (sha de la historia); centro nuevo (-21.89,-68.39) = @19ff4c3c9 y @e956bd923.
P1: si el cambio de centro importara, habria records con final_hotspot_dist_km distinto y clase summit/far distinta segun el centro;
    el control positivo es que la distancia guardada coincida con el centro ANTERIOR (si coincidiera con el nuevo, la historia no estaria en la grilla vieja).
P2: si el script no leyera records, n=0 se imprime. Denominador: records de data/historia_34/SanPedro.json@e956bd923 con final_hotspot_lat no nulo.
inner_radius_km de SanPedro en el tablero para la sombra = 5 (index.html l.906)."""
import json, math, subprocess, sys, collections
sys.stdout.reconfigure(encoding="utf-8")
REPO = r"C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
def show(p): return subprocess.run(["git","-C",REPO,"show",p],capture_output=True,encoding="utf-8").stdout
def hav(la1,lo1,la2,lo2):
    R=6371.0088; p1,p2=math.radians(la1),math.radians(la2); dp=p2-p1; dl=math.radians(lo2-lo1)
    a=math.sin(dp/2)**2+math.cos(p1)*math.cos(p2)*math.sin(dl/2)**2; return 2*R*math.asin(math.sqrt(a))
OLD=(-21.88,-68.40); NEW=(-21.89,-68.39)
print("desplazamiento del centro (km):", round(hav(*OLD,*NEW),3))
d = json.loads(show("e956bd923:data/historia_34/SanPedro.json"))
rs = [r for r in d["records"] if r.get("final_hotspot_lat") is not None and r.get("final_hotspot_lon") is not None]
print("records totales:", len(d["records"]), "| con posicion final:", len(rs), "| con vrp_mw>0:", sum(1 for r in d["records"] if (r.get("vrp_mw") or 0)>0))
ok_old=ok_new=0; flip=0; flipseis=[]
for r in rs:
    la,lo=r["final_hotspot_lat"],r["final_hotspot_lon"]; do=hav(*OLD,la,lo); dn=hav(*NEW,la,lo); g=r.get("final_hotspot_dist_km")
    if g is not None:
        ok_old += abs(g-do)<0.05; ok_new += abs(g-dn)<0.05
    if (do<=5)!=(dn<=5): flip+=1; flipseis.append((r["datetime_utc"],r["sensor"],round(do,2),round(dn,2),r.get("vrp_mw")))
print("distancia guardada coincide con centro anterior en", ok_old, "records; con centro nuevo en", ok_new, "(de", len(rs), ")")
print("records cuya clase summit/far (corte 5 km) cambia con el centro nuevo:", flip)
print("de ellos con vrp_mw>0:", sum(1 for x in flipseis if (x[4] or 0)>0))
for x in flipseis[:12]: print("  ", x)
c=collections.Counter(r.get("distance_class") for r in d["records"]); print("distance_class guardada:", dict(c))
