import sys;sys.path.insert(0,'C:/vrp-trabajo/temporales/s248/fondo')
import neg,final,json,glob,re,yaml
from concurrent.futures import ProcessPoolExecutor
if __name__=='__main__':
    V={v["name"]:v for v in yaml.safe_load(open(final.W+"volcanoes.yaml",encoding="utf-8"))["volcanoes"]};O={o['id']:o for o in json.load(open(final.W+'experiments/_s248_modis_completo/objetivos.json'))}
    F={int(re.search(r'n_(\d+)',f)[1]):f for f in glob.glob('C:/vrp-trabajo/temporales/s248/mneg/**/n_*.npz',recursive=True)}
    with ProcessPoolExecutor(3) as ex:R=dict(ex.map(neg.una,[(F[i],O[i],V[O[i]['volcan']]) for i in sorted(F)],chunksize=6))
    s=lambda x:x[0]>0 and x[1]=='summit';print('negativas de dia',len(R),'de',len(O),'cumbre: hoy',sum(s(r['hoy']) for r in R.values()),'nuevo',sum(s(r['nuevo']) for r in R.values()))
    for i,r in R.items():
        if r['hoy'][0]>0 or r['nuevo'][0]>0:print('  ',O[i]['volcan'],O[i]['hora_utc'],O[i]['sensor'][6:],round(O[i]['z']),r)
