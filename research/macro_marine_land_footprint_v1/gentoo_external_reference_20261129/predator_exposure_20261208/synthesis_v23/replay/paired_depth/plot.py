"""Render Figure S8 from Table S14 and the paired native-level curves."""
import matplotlib as mpl
mpl.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import MultipleLocator
from pathlib import Path
import numpy as np, pandas as pd
R=Path(__file__).resolve().parent
dst=R.parents[1]/'figures'
dst.mkdir(exist_ok=True)
s=pd.read_csv(R/'tables/TableS14.csv')
c=pd.read_csv(R/'tables/curves.csv',float_precision='round_trip').query("definition=='time_q95' and method=='annual_sd' and scale==1")
dark='#142F40';ink='#3A5566';blue='#12768B';shade='#B4DCE0';gold='#DF8D3A'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':11.6,'text.color':dark,'axes.labelcolor':dark,'axes.edgecolor':'#94A6AF','xtick.color':ink,'ytick.color':ink,'axes.spines.top':False,'axes.spines.right':False,'axes.spines.left':False,'pdf.fonttype':42,'svg.fonttype':'none','svg.hashsalt':'v023_depth'})
fig=plt.figure(figsize=(10.2,6.7))
sites=['GOPT','BISC']
add_axes=fig.add_axes
for j,site in enumerate(sites):
    sub=c[c.site==site].sort_values('cap_m')
    x=.10+.48*j
    ax=add_axes([x,.58,.383,.292])
    a,b=sub.cap_m.values,sub.delta_pp.values
    assert len(a)==44 and np.all(b>0) and np.all(sub.omit_one_min_pp>0)
    ax.fill_between(a,sub.omit_one_min_pp.values,sub.omit_one_max_pp.values,step='post',color=shade,edgecolor='none')
    ax.step(a,b,where='post',color=blue,lw=2.4)
    ax.scatter(a[-1],b[-1],s=33,facecolor=blue,zorder=5,clip_on=False,edgecolor='white',linewidth=.8)
    ax.set(xlim=(a[0],100),ylim=(0,56),xticks=[30,40,50,60,70,80,90,100],yticks=[0,10,20,30,40,50],xlabel='Maximum search depth (m)')
    ax.set_axisbelow(True);ax.grid(axis='y',color='#DEE7EB',linewidth=.8)
    ax.tick_params(length=3,axis='x');ax.tick_params(length=0,axis='y')
    if not j:ax.set_ylabel('Increase (percentage points)',labelpad=8,fontsize=11)
    fig.text(x-.049,.905,'AB'[j],color=blue,fontsize=16,weight='bold')
    fig.text(x,.905,['Signy','Biscoe Point'][j],fontsize=15,weight='bold')
    ag=add_axes([x,.101,.36,.244])
    sub=s[s.site==site].set_index('species').loc[['ADPE','CHPE','GEPE']]
    v=sub.delta_full_pp.values;w=sub.delta_extra_pp.values
    assert (w>0).all() and np.allclose(v+w,sub.delta_pp.values)
    y=np.array([2,1,0])
    ag.barh(y,v,color=dark,height=.56)
    ag.barh(y,w,left=v,color=gold,height=.56)
    ag.set(xticks=[0,5,10,15,20,25],yticks=y,yticklabels=['Adélie','Chinstrap','Gentoo'],xlim=(0,26),ylim=(-.57,2.57),xlabel='Increase (percentage points)')
    ag.set_axisbelow(True);ag.grid(axis='x',color='#DEE7EB',lw=.8)
    ag.tick_params(length=0,axis='y',pad=7);ag.tick_params(length=3,axis='x')
    for k,bottom,full,extra in zip(y,v+w,v,w):
        ag.text(bottom+.38,k,f'{bottom:.2f}',weight='bold',va='center',fontsize=10.4)
        if full>3:ag.text(full/2,k,f'{full:.2f}',va='center',ha='center',color='white',fontsize=9.9)
        if extra>3.4:ag.text(full+extra/2,k,f'{extra:.2f}',va='center',ha='center',color='#1E292E',fontsize=9.9)
    fig.text(x-.049,.374,'CD'[j],color=blue,fontsize=16,weight='bold')
    fig.text(x,.374,['Signy depth samples','Same samples at Biscoe Point'][j],fontsize=12.6,weight='bold')
fig.legend(handles=[Line2D([0],[0],color=blue,lw=2.5,label='Mean of 13 models'),Patch(facecolor=shade,label='Range after omitting one model at a time')],loc='upper center',bbox_to_anchor=(.527,1.009),ncol=2,frameon=False,fontsize=11.8,columnspacing=2)
fig.legend(handles=[Patch(facecolor=dark,label='Increase with a 100 m limit'),Patch(facecolor=gold,label='Additional change with observed depth limits')],loc='upper center',bbox_to_anchor=(.52,.474),ncol=2,frameon=False,fontsize=11.4,columnspacing=2.2)
for ext in ('png','svg','pdf'):
    fig.savefig(dst/('FigureS8.'+ext),dpi=260,metadata={'CreationDate':None} if ext=='pdf' else {'Date':None} if ext=='svg' else {})
