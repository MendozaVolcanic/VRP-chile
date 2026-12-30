# Un gráfico por volcán: arriba cada alerta de MIROVA y nuestro valor en la misma pasada; abajo la energía acumulada con esas mismas pasadas.
# Usa la lectura y las reglas de experiments/_s253_paridad/paridad_grupo.py (sin tocarlo).
import sys
from pathlib import Path
G=str(Path(__file__).resolve().with_name('paridad_grupo.py'))
src=open(G,encoding='utf-8').read(); src=src.replace('if a.solo_cifras:','if False:',1); exec(compile(src[:src.index('def serie(')],G,'exec'))
def junto(vol,nombre,archivo,quien):
    al=sorted((x for x in alertas if x['v']==vol),key=lambda x:x['hora']); t=[x['hora'] for x in al]
    m=np.array([x['m'][1] for x in al]); n=np.array([x['val'] for x in al]); ig=np.array([x in iguales for x in al]); s=np.array([d.timestamp() for d in t])
    E=lambda v:np.cumsum(np.concatenate([[0.],(v[1:]+v[:-1])/2*1e6*np.diff(s)]))/1e12
    e,em=E(n),E(m); T=np.array(t); NAR='#E08A00'
    fig=plt.figure(figsize=(11.83,6.2)); b1=fig.add_axes([.09,.43,.88,.43]); b2=fig.add_axes([.09,.13,.88,.25],sharex=b1)
    fig.text(.09,.945,nombre,fontsize=19,color=GRIS,weight='bold'); fig.text(.09,.905,f'{ig.sum()} de {len(al)} alertas de MIROVA con la misma cifra',fontsize=14,color=GRIS)
    r=b1.scatter(T,m,s=62,facecolors='none',edgecolors=ROJO,lw=1.4,zorder=3,label='MIROVA'); p=b1.scatter(T[ig],n[ig],s=20,color=AZUL,zorder=4,label='VRP Chile, misma cifra')
    q=b1.scatter(T[~ig],n[~ig],s=26,color=NAR,zorder=5,label=f'VRP Chile, otra cifra ({(~ig).sum()})')
    fig.legend(handles=[r,p,q],frameon=False,ncol=1,loc='upper right',bbox_to_anchor=(.975,1.0),fontsize=11.5,labelspacing=.25)
    b1.set_ylabel('Potencia (MW)',fontsize=14); plt.setp(b1.get_xticklabels(),visible=False)
    b2.plot(T,e,color=AZUL,lw=2.8,label='VRP Chile'); b2.fill_between(T,0,e,color=AZUL,alpha=.12); b2.plot(T,em,color=ROJO,lw=2.4,ls='--',label='MIROVA')
    b2.set_ylabel('Energía\nacumulada (TJ)',fontsize=14); b2.legend(frameon=False,loc='upper left'); b2.set_ylim(0,max(e[-1],em[-1])*1.15)
    f=mticker.FuncFormatter(lambda x,_:f'{x:g}'.replace('.',',')); b1.yaxis.set_major_formatter(f); b2.yaxis.set_major_formatter(f)
    b2.xaxis.set_major_locator(mdates.MonthLocator()); b2.xaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f'{MESES[mdates.num2date(x).month-1]} {mdates.num2date(x):%Y}'))
    b1.set_xlim(INI-timedelta(days=2),FIN+timedelta(days=2)); limpiar(b1); limpiar(b2)
    fig.text(.5,.02,f'MODIS y VIIRS, de día y de noche, del {dm(INI)} al {dm(FIN)} de {FIN.year}. Los dos paneles usan las mismas pasadas: las alertas de MIROVA.',ha='center',fontsize=10.5,color=GRIS_CL)
    fig.savefig(SAL/archivo,dpi=200); plt.close(fig); print(nombre,ig.sum(),len(al),'energia',round(e[-1],2),round(em[-1],2),'dif %',round(100*(e[-1]/em[-1]-1),2),collections.Counter(grupo(x['sensor']) for x,i in zip(al,ig) if not i))
junto('Lascar','Láscar','Lascar_junto.png',0); junto('NevadosDeChillan','Nevados de Chillán','NevadosDeChillan_junto.png',0)
