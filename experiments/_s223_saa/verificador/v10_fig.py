import json,random,glob,os,sys
import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
sys.stdout.reconfigure(encoding='utf-8')
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
X=json.load(open(B+r'\censo_clasificado.json',encoding='utf-8'))
print(len(X),X[0].keys())
fs={}
for sub in('censo','validacion'):
    for f in glob.glob(B+rf'\{sub}\crudo\*.npz'): fs[os.path.basename(f)[:-4]]=f
rnd=random.Random(5150)
cand=[x for x in X if x.get('dT4') is not None and x.get('r') is not None]
for nom,cond in(('destello',True),('no',False)):
    S=[x for x in cand if x['destello']==cond]; sel=rnd.sample(S,10)
    fig,ax=plt.subplots(10,3,figsize=(9,30))
    for k,x in enumerate(sel):
        z=np.load(fs[x['id']]); i,j=x['i'],x['j']; mi,mj=(int(z['f0'])+i)//2-int(z['f0'])//2,(int(z['c0'])+j)//2-int(z['c0'])//2
        for a,(A,t,c) in zip(ax[k],((z['I04_bt'],'I4',(i,j)),(z['I05_bt'],'I5',(i,j)),(z['M13_bt'],'M13',(mi,mj)))):
            a.imshow(A,cmap='inferno'); a.plot(c[1],c[0],'c+',ms=14)
            r=7 if t!='M13' else 4
            a.set_xlim(c[1]-r,c[1]+r); a.set_ylim(c[0]+r,c[0]-r); a.set_xticks([]);a.set_yticks([])
            a.set_title(f"{t}",fontsize=7)
        ax[k][0].set_ylabel(x['id'][:34],fontsize=6)
        ax[k][1].set_title(f"dT4 {x['dT4']:.1f} dT5 {x['dT5']:.1f} r {x['r']:.2f} d {x['dist_final_km']:.1f}km n{x['n_px']} {x['vrp_mw']}MW",fontsize=7)
        print(nom,k,x['id'],'dT4',round(x['dT4'],1),'dT4min',round(x['dT4min'],1),'dT5',round(x['dT5'],2),'r',round(x['r'],2),'dist',round(x['dist_final_km'],1),'npx',x['n_px'],'mw',x['vrp_mw'],'pub',x['publicada'])
    plt.tight_layout(); plt.savefig(B+rf'\verificador\recortes_{nom}.png',dpi=60); plt.close()
