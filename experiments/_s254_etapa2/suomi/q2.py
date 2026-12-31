# mira la forma del error fijo de NOAA: por angulo, cara del espejo y detector
import glob,numpy as np,os
P='D:/claude/vrp-chile/vrp-trabajo/s251_suomi/par/'
def lee(f):
    z=np.load(f);d={k:z[k] for k in z.files};s,t,th,fi=d['s'],d['t'],d['th'],d['fila'];esc=fi//32;par=esc%2
    k=np.isfinite(t)&np.isfinite(th);r=np.where(par[:,None]==0,1,-1)*np.ones(t.shape)
    a,b=np.median(t[k&(r>0)]),np.median(t[k&(r<0)]);d['ham']=np.where((par==0)==(a>b),1,-1);d['det']=fi%32;d['sep']=abs(a-b);d['esc']=esc;d['ok']=k&np.isfinite(s);return d
if __name__=='__main__':
    fs=sorted(glob.glob(P+'*.npz'));print(len(fs));ths=np.arange(-57,58,6.);A={}
    acc=[]
    for f in fs:
        try:d=lee(f)
        except Exception as e:continue
        k=d['ok'];
        if k.sum()<3000:continue
        H=np.broadcast_to(d['ham'][:,None],k.shape)[k];E=np.broadcast_to(d['det'][:,None],k.shape)[k]
        acc.append(np.c_[np.degrees(d['th'][k]),H,E,d['s'][k],d['t'][k]][::7].astype('f4'))
    X=np.concatenate(acc);print(X.shape)
    ib=np.digitize(X[:,0],ths)
    for i in range(1,len(ths)):
        w=ib==i
        if w.sum()<500:continue
        o='%4.0f '%(ths[i-1]+3)
        for h in(1,-1):
            q=w&(X[:,1]==h);o+=' | h%+d s %4.0f'%(h,np.median(X[q,3]))+' t det0-7,8-15,16-23,24-31: '+' '.join('%4.0f'%np.median(X[q&(X[:,2]//8==j),4]) for j in range(4))+' s: '+' '.join('%4.0f'%np.median(X[q&(X[:,2]//8==j),3]) for j in range(4))
        print(o)
