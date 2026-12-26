import urllib.request,re,h5py,numpy as np,os,json
B='https://noaa-nesdis-n20-pds.s3.amazonaws.com/'
def ls(p,t):
  s=urllib.request.urlopen(f'{B}?list-type=2&prefix={p}/2026/12/26/&start-after={p}/2026/12/26/'+PRE[p]+f'_j01_d20261226_t{t}&max-keys=1',timeout=60).read().decode()
  return re.findall('<Key>(.*?)<',s)[0]
PRE={'VIIRS-MOD-GEO-TC':'GMTCO','VIIRS-IMG-GEO-TC':'GITCO','VIIRS-M13-SDR':'SVM13','VIIRS-M12-SDR':'SVM12','VIIRS-M14-SDR':'SVM14','VIIRS-M15-SDR':'SVM15','VIIRS-M16-SDR':'SVM16','VIIRS-M11-SDR':'SVM11','VIIRS-M10-SDR':'SVM10','VIIRS-M8-SDR':'SVM08','VIIRS-I4-SDR':'SVI04','VIIRS-I5-SDR':'SVI05'}
def get(k):
  f=os.path.basename(k)
  if not os.path.exists(f): urllib.request.urlretrieve(B+k,f+'.p');os.replace(f+'.p',f)
  return f
la0,lo0=-36.863,-71.377
for t in ('0610','0611'):
  f=get(ls('VIIRS-MOD-GEO-TC',t))
  with h5py.File(f) as h:
    g=h['All_Data/VIIRS-MOD-GEO-TC_All'];la=g['Latitude'][:];lo=g['Longitude'][:]
    d=np.hypot((la-la0)*111.2,(lo-lo0)*111.2*np.cos(np.radians(la0)))
    i=np.unravel_index(d.argmin(),d.shape);print(f,d.min(),i,g['SatelliteZenithAngle'][i])
  if d.min()<1: break
from concurrent.futures import ThreadPoolExecutor as T
def una(p):
  try: return get(ls(p,t))
  except Exception as e: return (p,repr(e))
print(*T(6).map(una,[p for p in PRE if p!='VIIRS-MOD-GEO-TC']),sep='\n')
