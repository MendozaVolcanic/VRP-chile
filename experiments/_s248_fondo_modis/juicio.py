import sys,json,pickle,math,numpy as np
sys.path.insert(0,'C:/vrp-trabajo/temporales/s248/fondo');from reglas import reglas
import pipeline.mirova_v750_codigo as MV
O={o['id']:o for o in json.load(open('C:/vrp-trabajo/worktrees/s247-probe-bowtie/experiments/_s248_fondo_modis/objetivos.json',encoding='utf-8'))}
R=pickle.load(open('C:/vrp-trabajo/temporales/s248/fondo/grillas.pkl','rb'))
def corre(par,forma,luz='noche'):
    X=[];tot=0
    for i in R:
        o=O[i]
        if o['mes']%2!=(0 if par else 1) and luz=='noche' or o['luz']!=luz:continue
        tot+=1;d=R[i][forma];al=np.zeros(d['M'].shape,bool);al[tuple(d['al'].T)]=1
        if al.sum()!=o['N'] or abs(d['M'][al].sum()/o['H']-1)>.005:continue
        M=d['M'].astype(float);p=reglas(M,al)['propio 3'];h=MV.vrp_mirova(M,al,coef=18.9)['L_bk'];X.append((i,p/o['B']-1,h/o['B']-1,18.9*(M[al].sum()-p)/o['V']-1,18.9*(M[al].sum()-h)/o['V']-1,o['sensor'],o['volcan'],o['N']))
    return tot,X
def inf(t,tot,X):
    a=np.array([[x[1],x[2],x[3],x[4]] for x in X],float);ok=np.abs(a)<.005;g=int((ok[:,0]&~ok[:,1]).sum());p=int((~ok[:,0]&ok[:,1]).sum());n=g+p
    pv=min(1,2*sum(math.comb(n,k) for k in range(min(g,p)+1))/2**n) if n else 1
    print(f"{t}: pasadas {tot}, con caliente igual {len(X)} | fondo a 0,5 %: propio {ok[:,0].mean():.3f} hoy {ok[:,1].mean():.3f} | a 0,1 % propio {np.mean(abs(a[:,0])<.001):.3f} | gana {g} pierde {p} p {pv:.1e} | potencia a 1 %: propio {np.mean(abs(a[:,2])<.01):.3f} hoy {np.mean(abs(a[:,3])<.01):.3f}")
    return ok[:,0].mean(),g,p,pv
inf('IMPARES (eleccion)',*corre(False,'lat_g'))
if '--abrir' in sys.argv:
    r=inf('PARES (juicio)',*corre(True,'lat_g'));print('VEREDICTO','CUMPLE' if r[0]>=.7 and r[1]>r[2] and r[3]<.01 else 'NO CUMPLE')
    tot,X=corre(True,'lat_g')
    for s in('MODIS_TERRA','MODIS_AQUA'):inf('  '+s,'-',[x for x in X if x[5]==s])
    for q,f in(('  N=1',lambda n:n==1),('  N 2 a 4',lambda n:1<n<5),('  N>=5',lambda n:n>4)):
        Y=[x for x in X if f(x[7])];Y and inf(q,'-',Y)
    Y=[x for x in X if x[6]!='Lascar'];Y and inf('  sin Lascar','-',Y)
    t,X=corre(True,'lat_g','dia');print('dia, caliente igual',len(X),'de',t,[(x[6],x[7],round(x[1],4),round(x[2],4)) for x in X])
