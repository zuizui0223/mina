import pandas as pd,numpy as np,matplotlib.pyplot as plt
x=pd.read_csv('equal/partition.csv').set_index(['species','status'])
fig,axs=plt.subplots(1,2,figsize=(8.6,3.25),sharey=True)
fig.subplots_adjust(left=.08,right=.99,bottom=.24,top=.76,wspace=.12)
for ax,(sp,label) in zip(axs,[('SIA','Adélie  ·  12 deployments'),('SIC','Chinstrap  ·  38 deployments')]):
 for i,(st,key) in enumerate([('onlyH','H'),('shared','M'),('shared','H')]):
  row=x.loc[(sp,st)]
  for j,c in enumerate(['D','R']):
   y=100*row[key+c]/row.mass
   ax.bar(i+(j-.5)*.36,y,width=.33,color=['#007974','#bb5229'][j],label=['Greater depth','Larger radius'][j] if i==0 else None)
   ax.text(i+(j-.5)*.36,y+.9,'%.1f'%y,ha='center',fontsize=9)
 ax.set_xticks([0,1,2],['High only\nSSP5-8.5','Both\nSSP2-4.5','Both\nSSP5-8.5'])
 ax.set_ylim(0,42);ax.set_axisbelow(True);ax.grid(axis='y',alpha=.18);ax.tick_params(length=0,labelsize=9)
 ax.spines[['top','right','left']].set_visible(False);ax.set_title(label,loc='left',fontsize=11,color='#16344B',weight='bold')
 ax.axvline(.5,ls=':',color='#97a5ac')
axs[0].set_ylabel('References recovered (%)',fontsize=9)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',ncol=2,frameon=False,fontsize=10)
fig.savefig('equal/recovery.png',dpi=240)
