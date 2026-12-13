import pandas as pd,numpy as np,yaml,json
df=pd.read_pickle('v01_todos.pkl')
Y=yaml.safe_load(open('D:/vrp-trabajo/temporales/s222/preliminares/datos/volcanoes.yaml',encoding='utf-8'))['volcanoes']
co={v['name']:(v['lat'],v['lon']) for v in Y}
print('volcanes en df no en yaml:',set(df.vol)-set(co))
def hav(a,b,c,d):
    r=np.pi/180;p=np.sin((c-a)*r/2)**2+np.cos(a*r)*np.cos(c*r)*np.sin((d-b)*r/2)**2
    return 2*6371*np.arcsin(np.sqrt(p))
df['vlat']=df.vol.map(lambda v:co[v][0]);df['vlon']=df.vol.map(lambda v:co[v][1])
m=df.has_pc
df.loc[m,'pcd_re']=hav(df.vlat[m],df.vlon[m],df.pclat[m],df.pclon[m])
print('dif max pcd vs recalc:',(df.pcd-df.pcd_re).abs().describe())
print('records con vrp>0 sin pc:',((df.vrp>0)&~df.has_pc).sum(), 'pc con pcv<=0:',(m&(df.pcv<=0)).sum(),'pcv<0:',(m&(df.pcv<0)).sum())
print('vrp != pcv donde pc:',(m&((df.vrp-df.pcv).abs()>1e-6)).sum())
df['valida']=df.motivo.isna()&(df.dayflag==0)
df['pub']=df.has_pc&(df.pcv.fillna(0)>0)&(df.pcd<=5)
df['lejana']=df.has_pc&(df.pcv.fillna(0)>0)&(df.pcd>5)
print('publicadas incl no validas:',df.pub.sum(),'dentro de validas:',(df.pub&df.valida).sum(),'lejanas',df.lejana.sum())
print(pd.crosstab(df.valida,df.has_pc))
print('has_pc & no valida:',(df.has_pc&~df.valida).sum())
df.to_pickle('v02_df.pkl')
g=df.groupby('vol').agg(n=('dt','size'),nval=('valida','sum'),pub=('pub','sum'),lej=('lejana','sum'))
print(g.sort_values('pub',ascending=False).to_string())
print(g.sum())
g.to_csv('v02_por_volcan.csv')
