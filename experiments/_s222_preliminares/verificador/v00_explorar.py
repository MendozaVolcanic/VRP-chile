import json,glob,collections
D='D:/vrp-trabajo/temporales/s222/preliminares/datos/data/'
n=0
keys=collections.Counter(); dc=collections.Counter(); sens=collections.Counter()
ex=None
for f in glob.glob(D+'*/*.json'):
    for r in json.load(open(f,encoding='utf-8'))['records']:
        keys.update(r.keys()); dc[r.get('distance_class')]+=1; sens[r.get('sensor')]+=1
        if r.get('primary_cluster') and ex is None: ex=r
print(keys); print(dc); print(sens)
print(json.dumps(ex,indent=1)[:3500])
