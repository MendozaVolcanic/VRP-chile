import numpy as np, datetime as dt
etq=['12-01-2012','03-05-2012','22-07-2012','26-10-2012','30-01-2013','12-04-2013','30-05-2013','17-07-2013','03-09-2013','06-11-2013','24-12-2013','30-03-2014','18-06-2014','22-09-2014','27-12-2014','02-04-2015','19-03-2016','23-06-2016','27-09-2016','01-01-2017','07-04-2017','12-07-2017','16-10-2017','21-02-2018','29-06-2018','03-10-2018','07-01-2019','29-04-2019','20-09-2019','10-01-2020']
px=[148.5,216.5,287.5,357.5,428.5,498.5,567.5,637.5,708.5,778.5,847.0,917.5,988.0,1058.5,1128.5,1197.5,1267.5,1338.5,1408.5,1479.5,1547.5,1618.5,1688.5,1758.5,1827.5,1897.5,1968.5,2038.5,2109.5,2177.5]
f=[dt.datetime.strptime(e,'%d-%m-%Y') for e in etq]
dias=np.array([(a-f[0]).days for a in f]); px=np.array(px)
print('n marcas',len(f))
for i in range(1,len(f)):
    d=(f[i]-f[i-1]).days; p=px[i]-px[i-1]
    print(etq[i-1],'->',etq[i],'dias',d,'px',p,'px/dia',round(p/d,2))
c=np.polyfit(dias,px,1); res=px-np.polyval(c,dias)
print('ajuste lineal tiempo: pendiente px/dia',round(c[0],3),'residuo max (px)',round(abs(res).max(),0),'= dias',round(abs(res).max()/c[0]))
print('paso entre marcas px: media',round(np.diff(px).mean(),1),'sd',round(np.diff(px).std(),2),'min',np.diff(px).min(),'max',np.diff(px).max())
print('dias entre marcas: min',np.diff(dias).min(),'max',np.diff(dias).max())
