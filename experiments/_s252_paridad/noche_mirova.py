import sys,json,subprocess
sys.path.insert(0,'C:/vrp-trabajo/worktrees/s252-reemplazo/experiments/_s249_historia')
import comparar_mirova as C
R='C:/vrp-trabajo/worktrees/s252-reemplazo'; s=lambda p:subprocess.run(['git','-C',R,'show','origin/main:'+p],capture_output=True,check=True).stdout

mir=C.leer_mirova(['C:/vrp-trabajo/temporales/s252/vivo.csv'],'2026-12-30','2026-12-30'); n=q=0
for v in 'Isluga Lascar Lastarria Tupungatito PlanchonPeteroa NevadosDeChillan Copahue Llaima Villarrica PuyehueCordonCaulle Chaiten'.split():
    for r in json.loads(s(f'data/mirova_equivalent/{v}.json'))['records']:
        h=str(r['datetime_utc'])[:16]
        if h[:10]!='2026-12-30': continue
        m=C.buscar(mir.get((v,C.familia(r['sensor'])),[]),C.t(h))
        if not m: q+=1; continue
        m=m[-2:]; n+=1; x=r.get('vrp_mw') or 0
        if m[0]>0 or x>0: print(v,h,r['sensor'],'nuestro',x,r.get('distance_class'),r.get('product_version'),'| MIROVA',*m)
print('pareadas',n,'sin fila de MIROVA',q)
