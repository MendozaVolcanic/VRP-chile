import numpy as np
from scipy.optimize import brentq
exec(open('leer.py').read().split("for b in ('SVM08'")[0].replace('print(','(lambda *a:None)('))
c1,c2=1.191042e8,1.4387752e4
B=lambda l,T:c1/l**5/(np.exp(c2/(l*T))-1)
W={'SVM08':1.238,'SVM10':1.602,'SVM11':2.257,'SVM12':3.697,'SVM13':4.067,'SVM14':8.58,'SVM15':10.729,'SVM16':11.845,'SVI04':3.74,'SVI05':11.45}
e={}
for b in list(W)[:8]:
  R,_,_=rad(b,(slice(i-4,i+5),slice(j-4,j+5))); bg=np.median(np.r_[R[2:7,2:3].ravel(),R[2:7,6:7].ravel()]); e[b]=(R[3:6,3:6]-bg).sum(); print(b,'exceso 3x3',round(float(e[b]),3),'pixel central',round(float(R[4,4]),3))
for b in ('SVI04','SVI05'):
  R,_,_=rad(b,(slice(2*i-8,2*i+10),slice(2*j-8,2*j+10)));bg=np.median(np.r_[R[4:14,4],R[4:14,13]]); e[b]=(R[6:12,6:12]-bg).sum()/4; print(b,'exceso 3x3 en unidades de pixel M',round(float(e[b]),3),'max',R[4:14,4:14].max())
print('I4 techo 367 K rad',B(3.74,367))
print('I4/M12',e['SVI04']/e['SVM12'],' I5/M15.5',e['SVI05']/((e['SVM15']+e['SVM16'])/2))
# ajuste de dos temperaturas: SWIR (1.24/1.6/2.25) y resto
for a,b in (('SVM08','SVM10'),('SVM10','SVM11'),('SVM11','SVM12'),('SVM12','SVM13')):
  f=lambda T:B(W[a],T)/B(W[b],T)-e[a]/e[b]
  try:T=brentq(f,300,2500);A=771*820*e[b]/B(W[b],T);print(a,b,'T',round(T),'K area m2',round(A,1))
  except Exception as x:print(a,b,x)
# ¿La magnitud de M13 calza con lo que predicen las bandas de onda corta (independientes de M12, M13 e I4)?
for a,b in (('SVM08','SVM10'),('SVM10','SVM11')):
  T=brentq(lambda T:B(W[a],T)/B(W[b],T)-e[a]/e[b],300,2500); f=e[b]/B(W[b],T)
  print('desde',a,b,round(T),'K predice:',{x:round(f*B(W[x],T),2) for x in ('SVM12','SVI04','SVM13')},'medido:',{x:round(float(e[x]),2) for x in ('SVM12','SVI04','SVM13')})
