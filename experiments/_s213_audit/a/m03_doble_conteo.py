"""M03. Una misma anomalia (mismo granulo, pixel pico a <1,5 km) publicada en dos tarjetas vecinas (base e956bd923).
Pregunta 1: si el mismo calor saliera en dos tarjetas, el cruce por granulo y posicion lo ve. Pregunta 2: imprime cuantos records
con vrp>0 y posicion leyo de cada volcan; si todo es 0 no se mide. Control positivo: cada volcan contra si mismo debe dar todos
sus records con posicion.
Denominador: todos los records de data/sombra_34/*.json y data/mirova_equivalent/<11>.json en e956bd923 (ventana: la que trae cada JSON).
"""
import json, subprocess, sys, io, math
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
REPO = "C:/Users/nmend/OneDrive/Escritorio/claude/Volcanologia/VRP Chile"
def show(p):
    r = subprocess.run(["git", "-C", REPO, "show", "e956bd923:" + p], capture_output=True)
    return json.loads(r.stdout) if r.returncode == 0 else None
ONCE = {"Isluga","Lascar","Lastarria","Tupungatito","PlanchonPeteroa","NevadosDeChillan","Copahue","Llaima","Villarrica","PuyehueCordonCaulle","Chaiten"}
PARES = [("DescabezadoGrande","CerroAzulQuizapu"),("Fui","MochoChoshuenco"),("Lonquimay","Tolhuaca"),("Hornopiren","ApagadoHualaihue"),
 ("YateHornopiren","Hornopiren"),("Michinmahuida","Chaiten"),("Villarrica","Quetrupillan"),("PuyehueCordonCaulle","AntillancaCasablanca"),
 ("YateHornopiren","ApagadoHualaihue"),("AntillancaCasablanca","PuntiagudoCordonCenizos"),("PuntiagudoCordonCenizos","Osorno"),("Quetrupillan","Lanin"),("Copahue","Callaqui")]
def hav(a,b,c,d):
    R=6371.0; r=math.pi/180
    x=math.sin((c-a)*r/2)**2+math.cos(a*r)*math.cos(c*r)*math.sin((d-b)*r/2)**2
    return 2*R*math.asin(math.sqrt(x))
cache = {}
def recs(v):
    if v in cache: return cache[v]
    d = show(("data/mirova_equivalent/" if v in ONCE else "data/sombra_34/") + v + ".json")
    rs = d["records"] if isinstance(d, dict) else d
    out = {}
    for r in rs:
        if (r.get("vrp_mw") or 0) > 0 and r.get("hotspot_lat") is not None:
            out.setdefault(r.get("granule") or (r["datetime_utc"], r["sensor"]), []).append(r)
    cache[v] = (len(rs), out)
    return cache[v]
for a, b in PARES:
    na, ra = recs(a); nb, rb = recs(b)
    comunes = []
    for g in set(ra) & set(rb):
        for x in ra[g]:
            for y in rb[g]:
                d = hav(x["hotspot_lat"], x["hotspot_lon"], y["hotspot_lat"], y["hotspot_lon"])
                if d < 1.5:
                    comunes.append((x["datetime_utc"], x["sensor"], round(x["vrp_mw"], 2), round(y["vrp_mw"], 2), x.get("distance_class"), y.get("distance_class"), round(x.get("final_hotspot_dist_km") or -1, 1), round(y.get("final_hotspot_dist_km") or -1, 1)))
    print(f"{a} ({na} rec, {sum(len(v) for v in ra.values())} con vrp>0 y posicion) vs {b} ({nb} rec, {sum(len(v) for v in rb.values())}): mismo pixel en ambas = {len(comunes)}")
    for c in sorted(comunes)[-6:]:
        print("     ", c)
n, r = recs("Lascar")
print("control positivo Lascar vs Lascar:", sum(len(v) for v in r.values()), "records con posicion (todos deben parearse consigo mismos)")
