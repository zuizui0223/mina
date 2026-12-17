import pandas as pd,matplotlib.pyplot as plt
x=pd.read_csv('effort/summary.csv').query("subset=='all'").set_index(['species','status'])
c=pd.read_csv('effort/contiguous_species.csv').set_index('species')
fig,axs=plt.subplots(1,2,figsize=(9,3.18),sharey=True)
fig.subplots_adjust(left=.21,right=.96,bottom=.18,top=.72,wspace=.13)
for ax,sp,title in zip(axs,['SIA','SIC'],['Adélie   /   11 deployments','Chinstrap   /   38 deployments']):
 for st,col,lab in [('onlyH','#00796d','Unmatched only under high emissions'),('shared','#b45427','Unmatched under both scenarios')]:
  a=x.loc[(sp,st)]
  vs=[a.full,a.s381_10,c.loc[sp,st]]
  ax.scatter(vs,[2,1,0],s=50,color=col,label=lab)
  for i,v in enumerate(vs):ax.text(v+1.6,2-i,f'{v:.1f}',va='center',fontsize=9)
 ax.set_yticks([2,1,0],['All dives','381 sampled dives','381 consecutive dives'])
 ax.set_ylim(-.43,2.45);ax.set_xlim(0,50);ax.spines[['top','left','right']].set_visible(False)
 ax.grid(axis='y',color='#dfe5ea');ax.set_axisbelow(True);ax.tick_params(length=0,labelsize=9)
 ax.set_title(title,fontsize=11,color='#17364c',loc='left',weight='bold')
 ax.set_xlabel('Recovery within each group (%)',fontsize=9)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,fontsize=10)
fig.savefig('effort/figure.png',dpi=220)
