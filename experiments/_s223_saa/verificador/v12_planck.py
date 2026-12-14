import numpy as np
from scipy.optimize import brentq
P=lambda lam,T: 1.191042e8/lam**5/(np.exp(14387.77/(lam*T))-1)
for Tb in (265,285):
  for dT in (5,10,20,30):
    e=0.9*(P(3.74,Tb+dT)-P(3.74,Tb))/4
    print(Tb,dT,round(brentq(lambda T:P(4.05,T)-P(4.05,Tb)-e,Tb,Tb+50)-Tb,2))
