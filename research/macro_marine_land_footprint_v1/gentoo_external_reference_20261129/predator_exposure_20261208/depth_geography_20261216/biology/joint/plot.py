import pandas as pd,numpy as np,matplotlib.pyplot as plt
a=pd.read_csv('joint/extra.csv').query("species=='SIA' and subset=='room'")
z=a.groupby(['model','scenario'])[['plus_depth','plus_range']].mean()
z['gap']=z.plus_depth-z.plus_range
z=z.reset_index().pivot(index='model',columns='scenario',values='gap').sort_values('ssp585')
print(z.round(2));print('tile wins',a.groupby(['scenario','tile']).apply(lambda b:b.plus_depth.mean()>b.plus_range.mean(),include_groups=False).groupby('scenario').sum())
z.to_csv('joint/model_gap.csv')
fig,ax=plt.subplots(1,2,figsize=(9.2,4.1),sharey=True)
fig.subplots_adjust(top=.77,bottom=.18,left=.225,right=.97,wspace=.13)
for i,(e,col) in enumerate(zip(['ssp245','ssp585'],['#26737d','#b64e28'])):
 b=ax[i];b.axvline(0,color='#33485c',lw=.9);v=z[e]
 b.hlines(range(13),0,v,color=col,lw=1.2);b.scatter(v,range(13),color=col,s=23);b.set_yticks(range(13),z.index,fontsize=8)
 b.set_xlim(z.min().min()-1,z.max().max()+1)
 b.set_title(['SSP2-4.5','SSP5-8.5'][i]+'     mean  +%.1f pp'%v.mean(),color=col,fontsize=11,loc='left')
 b.spines[['right','top','left']].set_visible(False);b.tick_params(length=0,labelsize=8)
fig.text(.04,.92,'Which 25% expansion recovers more historical conditions?',fontsize=15,color='#183748',weight='bold')
fig.text(.23,.055,'Range recovers more     ←     Depth gain minus range gain (percentage points)     →     Depth recovers more',fontsize=8)
fig.savefig('joint/paired.png',dpi=200)
