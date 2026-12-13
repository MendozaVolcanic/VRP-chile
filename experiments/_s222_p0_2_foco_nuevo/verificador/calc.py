import pickle, sys, datetime as dt, collections, json
sys.stdout.reconfigure(encoding="utf-8")
from verif import *
DATA = pickle.load(open("datos.pkl","rb"))
def f(n): return dt.date.fromordinal(base0.toordinal()+n)
res={}
for (unidad,N,M) in [("celda",30,2),("sector",30,1),("celda",30,1),("celda",60,2),("sector",90,3)]:
    celda = unidad=="celda"
    tasas=[]; row={}
    for v in VOLC:
        obs,cel,sec,_=DATA[v]
        av,ev = avisos(obs, cel if celda else sec, N, M, celda)
        meses = len(ev)/30.4375
        row[v]=(len(av),len(ev),len(av)/meses)
        tasas.append(len(av)/meses)
        res[(unidad,N,M,v)]=(av,ev)
    print(f"== {unidad} N{N} M{M}: media {sum(tasas)/len(tasas):.3f} max {max(tasas):.3f}")
    for v in VOLC: print("  %-20s %4d %4d %6.3f"%(v,*row[v]))
pickle.dump(res,open("res.pkl","wb"))
# tasa por volcan y mes para dos combos
for (unidad,N,M) in [("celda",30,2),("sector",30,1)]:
    print("== por mes", unidad,N,M)
    for v in VOLC:
        av,ev = res[(unidad,N,M,v)]
        am=collections.Counter(f(d).strftime("%Y-%m") for d,_ in av)
        em=collections.Counter(f(d).strftime("%Y-%m") for d in ev)
        print(v, {m:(am[m],round(am[m]/(em[m]/30.4375),2)) for m in sorted(em) if am[m]}) 
# episodios
EPI={"E2":("NevadosDeChillan","2026-09-25"),"E3":("Villarrica","2026-06-03"),"E1":("NevadosDeChillan","2026-06-15"),"E4":("Villarrica","2026-08-16"),"E5":("Lascar","2026-02-09"),"C1":("Tupungatito","2026-02-01"),"C2":("PuyehueCordonCaulle","2026-01-07")}
def ordn(s): return di(dt.date.fromisoformat(s))
def epi(unidad,N,M,eid,full=False):
    v,t0=EPI[eid]; av,ev=res[(unidad,N,M,v)]
    a,b=ordn(t0)-30, ordn(t0)+60
    nights=sorted(d for d,_ in av)
    k=sum(1 for d in nights if a<=d<=b)
    nev=sum(1 for d in range(a,b+1) if d in ev)
    excl=[(ordn(t)-30,ordn(t)+60) for (vv,t) in EPI.values() if vv==v]
    tot=may=0
    for s in range(min(ev),max(ev)-90+1):
        e=s+90
        if any(not(e<x or s>y) for x,y in excl): continue
        if sum(1 for d in range(s,e+1) if d in ev)<45.5: continue
        tot+=1
        if sum(1 for d in nights if s<=d<=e)>=k: may+=1
    return k,nev,(may/tot if tot else None),tot,[(str(f(d)),) for d in nights if a<=d<=b]
for unidad,N,M in [("celda",30,2),("sector",30,1),("celda",30,1)]:
    for e in EPI:
        k,nev,p,tot,det=epi(unidad,N,M,e)
        print(unidad,N,M,e,"avisos",k,"ev",nev,"p",p,"placebo",tot)
for e in ("E2","E3"):
    print(e, epi("celda",30,2,e)[4])
