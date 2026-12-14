import json,glob,os,collections,pickle
B=r'D:\vrp-trabajo\temporales\s223\ruido_saa'
def load(p):
    d=json.load(open(p,encoding='utf-8')); return d['records'] if isinstance(d,dict) else d
G={}
for f in sorted(glob.glob(B+r'\datos_main\*.json')):
    n=os.path.basename(f)[:-5]; R=[r for r in load(f) if r.get('via_codigo_mirova')]
    if R: G.setdefault(n,{})['main']=R
for f in sorted(glob.glob(B+r'\datos_historia_34\*.json')):
    n=os.path.basename(f)[:-5]; G.setdefault(n,{})['hist']=load(f)
for f in sorted(glob.glob(B+r'\datos_sombra_34\*.json')):
    n=os.path.basename(f)[:-5]; G.setdefault(n,{})['som']=[r for r in load(f)]
for n,v in G.items(): print(n,{k:(len(x),sum(1 for r in x if r.get('via_codigo_mirova'))) for k,x in v.items()})
