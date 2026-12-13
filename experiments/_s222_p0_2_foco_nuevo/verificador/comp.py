import pickle, sys, json, datetime as dt, collections
sys.stdout.reconfigure(encoding="utf-8")
from verif import *
DATA = pickle.load(open("datos.pkl","rb"))
J=json.load(open("D:/vrp-trabajo/worktrees/p0_2/experiments/_s222_p0_2_foco_nuevo/resultado.json",encoding="utf-8"))
EPI=[("E1","NevadosDeChillan","2026-06-15"),("E2","NevadosDeChillan","2026-09-25"),("E3","Villarrica","2026-06-03"),("E4","Villarrica","2026-08-16"),("E5","Lascar","2026-02-09"),("C1","Tupungatito","2026-02-01"),("C2","PuyehueCordonCaulle","2026-01-07")]
o=lambda s:di(dt.date.fromisoformat(s))
bad=0; tot=0
for unidad in("celda","sector"):
  for N in(30,60,90):
    for M in(1,2,3):
      key=f"{unidad}_N{N}_M{M}"; celda=unidad=="celda"
      R={}
      for v in VOLC:
        obs,cel,sec,_=DATA[v]
        R[v]=avisos(obs,cel if celda else sec,N,M,celda)
        a=J["combos"][key]["por_volcan"][v]
        tot+=1
        if a["avisos"]!=len(R[v][0]) or a["noches_evaluables"]!=len(R[v][1]): bad+=1; print("DIF",key,v,a["avisos"],len(R[v][0]),a["noches_evaluables"],len(R[v][1]))
      for eid,v,t0 in EPI:
        av,ev=R[v]; a,b=o(t0)-30,o(t0)+60
        nights=[d for d,_ in av]; k=sum(a<=d<=b for d in nights)
        nev=sum(d in ev for d in range(a,b+1))
        excl=[(o(t)-30,o(t)+60) for (_,vv,t) in EPI if vv==v]
        tt=mm=0
        for s in range(min(ev),max(ev)-89):
          e=s+90
          if any(not(e<x or s>y) for x,y in excl): continue
          if sum(d in ev for d in range(s,e+1))<45.5: continue
          tt+=1; mm+= sum(s<=d<=e for d in nights)>=k
        p=mm/tt if tt else None
        je=J["combos"][key]["episodios"][eid]
        tot+=1
        if je.get("avisos",0)!=k and not(k==0 and je["estado"]=="SIN_AVISO") or (k>0 and abs(je["p"]-p)>1e-12):
            bad+=1; print("DIFEP",key,eid,je.get("avisos"),k,je.get("p"),p)
print("comparaciones",tot,"diferencias",bad)
