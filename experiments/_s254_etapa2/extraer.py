"""Censo exploratorio: (volcan, hora) de 2026-01..08 en archivos de pruebas. Uso: extraer.py SALIDA.json"""
import os, re, sys, json, pickle, collections, csv, zipfile
V=['Chaiten','Copahue','Isluga','Lascar','Lastarria','Llaima','NevadosDeChillan','PlanchonPeteroa','PuyehueCordonCaulle','Tupungatito','Villarrica']
ALIAS={v.lower():v for v in V}
ALIAS.update({'peteroa':'PlanchonPeteroa','chillan':'NevadosDeChillan','caulle':'PuyehueCordonCaulle','nevados de chillan':'NevadosDeChillan','puyehue-cordon caulle':'PuyehueCordonCaulle'})
RX=re.compile('|'.join(sorted(map(re.escape,ALIAS),key=len,reverse=True)),re.I)
T=re.compile(r'(2026-0[1-8]-\d\d)[ T_](\d\d):?(\d\d)')
G=re.compile(r'A2026(\d{3})\.(\d{4})')
import datetime as dt
def tiempos(s):
    out={f'{d} {h}:{m}' for d,h,m in T.findall(s)}
    for j,hm in G.findall(s):
        if 1<=int(j)<=243:
            out.add((dt.date(2026,1,1)+dt.timedelta(int(j)-1)).isoformat()+f' {hm[:2]}:{hm[2:]}')
    return out
def vols(s): return {ALIAS[m.lower()] for m in RX.findall(s)}
def walk(o,out,ctx=None):
    if isinstance(o,dict):
        own=set()
        for k,v in o.items():
            if isinstance(v,str) and str(k).lower() in ('volcan','volcano','v','vol','volcan_name'): own|=vols(v)
        c=own or ctx
        for k,v in o.items():
            kv=vols(str(k))
            walk(v,out,kv or c)
            if c:
                for t in tiempos(str(k)):
                    for x in (kv or c): out.add((x,t))
    elif isinstance(o,(list,tuple,set)):
        own=set()
        for v in o:
            if isinstance(v,str) and len(v)<60: own|=vols(v)
        for v in o: walk(v,out,own or ctx)
    elif isinstance(o,str):
        c=vols(o) or ctx
        if c:
            for t in tiempos(o):
                for x in c: out.add((x,t))
def texto(s,out,ctx=None):
    for ln in s.splitlines():
        t=tiempos(ln)
        if t:
            for v in (vols(ln) or ctx or ()):
                for x in t: out.add((v,x))
def de_archivo(p):
    out=set(); e=p.rsplit('.',1)[-1].lower(); base=vols(os.path.basename(p))
    if e=='zip':
        for n in zipfile.ZipFile(p).namelist():
            for t in tiempos(n):
                for v in vols(n): out.add((v,t))
    elif e in ('pk','pkl'):
        return None
    elif e in ('json','jsonl'):
        s=open(p,'rb').read().decode('utf-8','replace')
        try: walk(json.loads(s),out,base)
        except Exception:
            for ln in s.splitlines():
                try: walk(json.loads(ln),out,base)
                except Exception: texto(ln,out,base)
    elif e in ('csv','txt','log','md','py','sh','tsv'):
        texto(open(p,'rb').read().decode('utf-8','replace'),out,base)
    return out
