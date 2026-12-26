import h5py,glob,numpy as np
np.set_printoptions(linewidth=170,suppress=True,precision=2)
la0,lo0=-36.863,-71.377
def ab(p): return h5py.File(glob.glob(p+'_j01*t0610253*')[0])
g=ab('GMTCO')['All_Data/VIIRS-MOD-GEO-TC_All'];la=g['Latitude'][:];lo=g['Longitude'][:]
i,j=np.unravel_index(np.hypot(la-la0,(lo-lo0)*.8).argmin(),la.shape);print('centro M',i,j)
w=(slice(i-4,i+5),slice(j-4,j+5))
print('dist km\n',np.hypot((la[w]-la0)*111.2,(lo[w]-lo0)*89))
print('lat',la[i,j],'lineas',i%16)
def rad(b,w):
  h=ab(b);k=[x for x in h['All_Data']][0];q=h['All_Data/'+k];r=q['Radiance'][w]
  fa=q['RadianceFactors'][:] if 'RadianceFactors' in q else None
  R=r*fa[0]+fa[1] if fa is not None and r.dtype.kind!='f' else r
  B=None
  if 'BrightnessTemperature' in q:
    b_=q['BrightnessTemperature'][w];fb=q['BrightnessTemperatureFactors'][:] if 'BrightnessTemperatureFactors' in q else None
    B=b_*fb[0]+fb[1] if fb is not None and b_.dtype.kind!='f' else b_
  Q=[n for n in q if n.startswith('QF1')][0]
  return R,B,q[Q][w]
for b in ('SVM08','SVM10','SVM11','SVM12','SVM13','SVM14','SVM15','SVM16'):
  R,B,Q=rad(b,w);print(b,'RAD' if B is None else 'BT');print(R if B is None else B);print('QF1 distintos de 0:',[(a-4,c-4,int(Q[a,c])) for a,c in zip(*np.nonzero(Q))])
  if b=='SVM13':print('rad M13\n',R)
wi=(slice(2*i-8,2*i+10),slice(2*j-8,2*j+10))
R4,B4,Q4=rad('SVI04',wi);print('I4 BT\n',B4);print('QF',np.unique(Q4,return_counts=True))
print('I4 rad media 2x2\n',R4.reshape(9,2,9,2).mean((1,3)));R5,B5,Q5=rad('SVI05',wi);print('I5 BT\n',B5)
