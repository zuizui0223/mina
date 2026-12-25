import pandas as pd,numpy as np,matplotlib.pyplot as plt
a=pd.read_csv('reach/summary.csv')
a=a.query("(sp=='SIA' and subset=='SIA031') or (sp=='SIC' and subset=='all')").set_index(['sp','status'])
fig,axs=plt.subplots(1,2,figsize=(9.2,3.65),sharey=True)
fig.subplots_adjust(left=.22,right=.94,bottom=.15,top=.76,wspace=.25)
for ax,s,name in zip(axs,['SIA','SIC'],['Adélie   /   11 deployments','Chinstrap   /   38 deployments']):
 for off,st,col,label in [(.15,'onlyH','#00796d','Unmatched only under high emissions'),(-.15,'shared','#b45427','Unmatched under both scenarios')]:
  y=a.loc[(s,st),['D25','d10_300','D999','B999']].to_numpy(dtype=float)
  ax.barh(np.arange(4)[::-1]+off,y,height=.26,color=col,label=label)
  for i,v in enumerate(y):ax.text(v+1,3-i+off,f'{v:.1f}',va='center',fontsize=9)
 ax.set_yticks([3,2,1,0],['Depth +25%','Depth reached\non ≥10 dives','Depth to 100 m','Depth to 100 m and\nradius to 100 km'])
 ax.set_xlim(0,86);ax.spines[['top','left','right']].set_visible(False)
 ax.tick_params(length=0,labelsize=9);ax.set_title(name,loc='left',fontsize=11,weight='bold',color='#183e52')
 ax.set_xlabel('Recovery within each group (%)',fontsize=9)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,fontsize=10)
fig.savefig('reach/figure.png',dpi=230)
