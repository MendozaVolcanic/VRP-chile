import json,pickle,glob,os
W='C:/vrp-trabajo/worktrees/s247-probe-bowtie/experiments/_s247_bowtie_modis/'
O={o['id']:o for o in json.load(open(W+'objetivos.json',encoding='utf-8'))};P=pickle.load(open('C:/vrp-trabajo/temporales/s248/fondo/pot26.pkl','rb'));E={int(k):v for k,v in json.load(open('C:/vrp-trabajo/worktrees/s248-triangulos/experiments/_s247_bowtie_modis/resultado.json')).items()}
h=lambda i:E[i]['hoy']['mw']>0 and E[i]['hoy']['clase']=='summit'
n=lambda i:P[i]['lat_g propio']>0 and E[i]['mirova_noche']['clase']=='summit'
for luz in('noche','dia'):
    a=[i for i in P if O[i]['luz']==luz and O[i]['mirova_mw']>0];c=[i for i in P if O[i]['luz']==luz and O[i]['mirova_mw']==0]
    print(luz,'alertas',len(a),'vistas hoy',sum(map(h,a)),'nuevo',sum(map(n,a)),'| MIROVA 0 y publicamos',len(c),'hoy',sum(map(h,c)),'nuevo',sum(map(n,c)))
    for i in a+c:
        if h(i)!=n(i):print('  ','aparece' if n(i) else 'se va',O[i]['volcan'],O[i]['hora_utc'],O[i]['sensor'][6:],'MIROVA',O[i]['mirova_mw'],'hoy',round(E[i]['hoy']['mw'],2),E[i]['hoy']['clase'],'nuevo',round(P[i]['lat_g propio'],2),E[i]['mirova_noche']['clase'])
    for i in a:
        if not n(i):print('   sigue sin verse' if not h(i) else '   PERDIDA',O[i]['volcan'],O[i]['hora_utc'],O[i]['sensor'][6:],O[i]['mirova_mw'])
