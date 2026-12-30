import sys,json,collections
sys.path.insert(0,'C:/vrp-trabajo/worktrees/s252-reemplazo/experiments/_s249_historia')
import comparar_mirova as C
E='C:/vrp-trabajo/temporales/s252/ens/'
mir=C.leer_mirova([E+'cons.csv'],'2026-09-01','2026-12-28')
import glob,os
K=lambda r:(str(r['datetime_utc'])[:16].replace('T',' '),r['sensor'])
G=collections.defaultdict(collections.Counter); F=[]
def val(r):  # potencia de la pasada
    return r.get('vrp_mw') or 0
for lado in ('antes','despues'):
  for f in glob.glob(E+lado+'/data/mirova_equivalent/*.json'):
    v=os.path.basename(f)[:-5]
    for r in json.load(open(f))['records']:
        h,s=K(r)
        if not '2026-09-01'<=h[:10]<='2026-12-28': continue
        m=C.buscar(mir.get((v,C.familia(s)),[]),C.t(h))
        if not m: continue
        m=m[-2:]
        if m[1]!='ALERTA_TERMICA' or m[0]<=0: continue
        g=('NPP' if 'SNPP' in s else 'NOAA-20/21' if 'VIIRS' in s else s[6:])+(' 750' if s.endswith('_750') else ' 375' if 'VIIRS' in s else '')
        ok=abs(val(r)-m[0])<=max(.01,.01*m[0])+1e-9; d10=abs(val(r)-m[0])<=max(.01,.1*m[0])+1e-9
        G[g][lado,'n']+=1;G[g][lado,'cifra']+=ok;G[g][lado,'a10']+=d10;G[g][lado,'en0']+=val(r)==0
        if lado=='despues' and not ok: F.append((g,v,h,m[0],round(val(r),3)))
for g,c in sorted(G.items()): print(g,{l:[c[l,x] for x in('n','cifra','a10','en0')] for l in('antes','despues')})
print('no dan la cifra, sin Aqua ni Suomi:')
for x in sorted(F):
    if not x[0].startswith(('AQUA','NPP')): print(*x)
print('Suomi/Aqua en 0:',[x for x in F if x[4]==0])
