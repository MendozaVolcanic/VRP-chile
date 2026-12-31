# empareja cada recorte NOAA (pos/) con la posicion definitiva del recalculo (recortes-*.zip) y guarda s,t por pixel. q1.py k n
import zipfile,io,glob,os,sys,re,json,numpy as np,datetime as dt
D='D:/claude/vrp-chile/vrp-trabajo/s251_suomi/';Z='D:/claude/vrp-chile/vrp-trabajo/s251_recortes/';OUT=D+'par/';ZS='C:/vrp-trabajo/temporales/s251/suomi/snpp_zips/'
RT,H=6378137.,833e3
def indice():
    I={}
    for z in sorted(glob.glob(Z+'recortes-?.zip'))+sorted(glob.glob(ZS+'recortes-*.zip')):
        for n in zipfile.ZipFile(z).namelist():
            m=re.match(r'(\w+)/VIIRS375__VNP02IMG\.A(\d{7})\.(\d{4})\.',n)
            if m:I.setdefault(m[1],[]).append((dt.datetime.strptime(m[2]+m[3],'%Y%j%H%M'),z,n))
    return I
def ejes(la,lo):
    k=np.cos(np.radians(np.nanmean(la)))*111195.;E,N=lo*k,la*111195.
    a,b=np.nanmedian(np.diff(E,axis=1)),np.nanmedian(np.diff(N,axis=1));m=np.hypot(a,b);sE,sN=a/m,b/m;tE,tN=-sN,sE
    if np.nanmedian((E[64:]-E[:-64])*tE+(N[64:]-N[:-64])*tN)<0:tE,tN=-tE,-tN
    return k,sE,sN,tE,tN
def alinea(la,lo,l0,c0,n):
    """NOAA sobre la malla de la definitiva. l0,c0: linea y columna absolutas del recorte; n: npz NOAA"""
    nla,nlo=n['lat'].astype(float),n['lon'].astype(float);nla[nla<-91]=np.nan;nlo[nlo<-181]=np.nan;dc=int(c0)-int(n['c0']);best=(1e9,0)
    b0,b1=max(0,-dc),min(la.shape[1],nla.shape[1]-dc);base=-(int(l0)%32) if l0%32 else 0
    def corte(R):
        a0,a1=max(0,-R),min(la.shape[0],nla.shape[0]-R);return a0,a1
    for j in range(-15,16):
        R=(int(l0)%32)+32*j;a0,a1=corte(R)
        if a1-a0<32:continue
        w=(slice(a0,a1,4),slice(b0,b1,4));q=(slice(a0+R,a1+R,4),slice(b0+dc,b1+dc,4));d=np.hypot(nla[q]-la[w],(nlo[q]-lo[w])*.85)*111195.
        if np.isfinite(d).sum()<50:continue
        e=np.nanmedian(d)
        if e<best[0]:best=(e,R)
    e,R=best
    if e>450:return None
    a0,a1=corte(R);A,B=np.full(la.shape,np.nan),np.full(la.shape,np.nan);w=(slice(a0,a1),slice(b0,b1));q=(slice(a0+R,a1+R),slice(b0+dc,b1+dc));A[w],B[w]=nla[q],nlo[q]
    return A,B,R,e
def par(z,l0,c0,n):
    la,lo=z['lat'].astype(float),z['lon'].astype(float);r=alinea(la,lo,l0,c0,n)
    if r is None:return None
    A,B,R,e=r;k,sE,sN,tE,tN=ejes(la,lo);dx,dy=(B-lo)*k,(A-la)*111195.;az=np.radians(z['ang_sensor_azimuth'].astype(float));hs=np.sign(np.nanmedian(np.sin(az)*sE+np.cos(az)*sN))
    zen=np.radians(z['ang_sensor_zenith'].astype(float));th=hs*np.arcsin(np.sin(zen)*RT/(RT+H));fil=np.arange(la.shape[0])+R
    return dict(s=np.round(dx*sE+dy*sN,1).astype('f4'),t=np.round(dx*tE+dy*tN,1).astype('f4'),th=np.round(th,4).astype('f4'),zen=np.round(zen,4).astype('f4'),la=np.round(la,4).astype('f4'),lo=np.round(lo,4).astype('f4'),fila=fil,u=np.array([sE,sN,tE,tN]),e=e,hs=hs)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True);I=indice();fs=sorted(glob.glob(D+'pos/*.npz'));fs=[f for f in fs if '.tmp' not in f][int(sys.argv[1])::int(sys.argv[2])];c=[0,0,0];zz={}
    import time;t=time.time()
    for f in fs:
        b=os.path.basename(f)[:-4];h=dt.datetime.strptime(b[:13],'%Y%m%d_%H%M');v=b[14:]
        for hh,z,n in I.get(v,[]):
            if not dt.timedelta(0)<=hh-h<=dt.timedelta(minutes=25):continue
            o=OUT+f'{hh:%Y%m%d_%H%M}_{v}.npz'
            if os.path.exists(o):c[0]+=1;continue
            if time.time()-t>50:print('sigue');print(c);sys.exit()
            zz.setdefault(z,zipfile.ZipFile(z));R=np.load(io.BytesIO(zz[z].read(n)));P=np.load(f);r=par(R,int(R['linea0']),int(R['col0']),P)
            if r is None:c[1]+=1;print('no calza',o);continue
            np.savez_compressed(o,midtime=P['midtime'],actitud=P['actitud'],**r);c[2]+=1
    print('ya, no calza, nuevas',c)
