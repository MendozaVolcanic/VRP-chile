import pandas as pd,numpy as np
P=pd.read_pickle('v09_P.pkl');df=pd.read_pickle('v02_df.pkl')
df['t']=pd.to_datetime(df.dt);df['noche']=(df.t-pd.Timedelta(hours=13)).dt.date
v=df[df.valida]
g=pd.DataFrame({'pasadas_validas':v.groupby('vol').size(),'noches_validas':v.groupby('vol').noche.nunique(),
  'pub_records':P.groupby('vol').size(),'pub_noches':P.groupby('vol').noche.nunique()}).fillna(0).astype(int)
g['%noches']=(100*g.pub_noches/g.noches_validas).round(2)
print(g.sort_values('pub_noches',ascending=False).to_string()); print(g.sum())
g.to_csv('v10_noches.csv')
# sombra solo vs historia
for o,gg in df.groupby('origen'):
    print(o,'validas',gg.valida.sum(),'pub',gg.pub.sum())
# 42 con al menos 1 publicada
print('volcanes con >=1 pub:',(g.pub_records>0).sum(),'de',df.vol.nunique())
# por origen/sombra últimos 40 días: lo que ve el tablero (ventana)
s=df[df.origen=='sombra_34']
print('sombra: volcanes con pub',s[s.pub].vol.nunique(), s.pub.sum())
print(s[s.pub].groupby('vol').size().sort_values(ascending=False).to_string())
