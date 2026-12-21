import h5py, glob, os, numpy as np
ND=r'D:\vrp-trabajo\temporales\s230\fn69\nodd'
def f1(pref,sat,t): 
    g=glob.glob(f'{ND}\\{pref}_{sat}_d20260731_t{t}_*.h5'); assert len(g)==1,(pref,sat,t,g); return g[0]
def cargar(sat,t):
    d={}
    with h5py.File(f1('GITCO',sat,t),'r') as h:
        b=h['All_Data/VIIRS-IMG-GEO-TC_All']
        d['lat']=b['Latitude'][:]; d['lon']=b['Longitude'][:]
        d['szen']=b['SatelliteZenithAngle'][:]; d['sunz']=b['SolarZenithAngle'][:]; d['sazi']=b['SatelliteAzimuthAngle'][:]
        d['height']=b['Height'][:]
    for band,pref,grp in (('I4','SVI04','VIIRS-I4-SDR_All'),('I5','SVI05','VIIRS-I5-SDR_All')):
        with h5py.File(f1(pref,sat,t),'r') as h:
            b=h['All_Data/'+grp]
            raw=b['BrightnessTemperature'][:]; fac=b['BrightnessTemperatureFactors'][:]
            bt=raw.astype('float32')*fac[0]+fac[1]; bt[raw>=65528]=np.nan
            d[band]=bt; d[band+'_qf']=b['QF1_VIIRSIBANDSDR'][:]
            d[band+'_rawfill']=raw>=65528
            rad=b['Radiance'][:]; rf=b['RadianceFactors'][:]
            r=rad.astype('float32')*rf[0]+rf[1]; r[rad>=65528]=np.nan; d[band+'_rad']=r
    with h5py.File(f1('SVDNB',sat,t),'r') as h:
        d['dnb']=h['All_Data/VIIRS-DNB-SDR_All/Radiance'][:]
    with h5py.File(f1('GDNBO',sat,t),'r') as h:
        b=h['All_Data/VIIRS-DNB-GEO_All']
        d['dnb_lat']=b['Latitude'][:]; d['dnb_lon']=b['Longitude'][:]
        try: d['lunz']=b['LunarZenithAngle'][:]; d['lunfrac']=h['All_Data/VIIRS-DNB-GEO_All/MoonIllumFraction'][:]
        except Exception as e: d['lunz']=None
    return d
