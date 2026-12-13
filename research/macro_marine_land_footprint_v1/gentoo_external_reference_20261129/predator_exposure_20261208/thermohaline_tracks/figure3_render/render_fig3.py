"""Figure 3 from the archived rounded result receipt, NOT raw tracking replay."""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
P=Path(__file__).resolve().parent
rows=[]
for line in (P/'figure3_source_table.md').read_text().splitlines()[2:]:
    if not line.strip(): continue
    name,*pairs=[x.strip() for x in line.strip().strip('|').split('|')]
    assert len(pairs)==6
    v=[float(z) for p in pairs for z in p.split('/')]
    rows.append([name,*v])
cols=['panel','paired_used','paired_available','disjoint_used_moderate','disjoint_used_high','disjoint_available_moderate','disjoint_available_high','distance_used_moderate','distance_used_high','distance_available_moderate','distance_available_high','positive_distance_models','defined_distance_models']
D=pd.DataFrame(rows,columns=cols)
assert len(D)==11 and D.panel.is_unique
for c in ['positive_distance_models','defined_distance_models']: D[c]=D[c].astype(int)
assert (D.positive_distance_models<=D.defined_distance_models).all() and (D.defined_distance_models<=27).all()
for k in ['disjoint','distance']:
    for cohort in ['used','available']:
        D[f'{k}_{cohort}_increment']=D[f'{k}_{cohort}_high']-D[f'{k}_{cohort}_moderate']
        assert (D[f'{k}_{cohort}_increment']>0).all()
    D[f'{k}_relative_increment']=D[f'{k}_used_increment']-D[f'{k}_available_increment']
assert (D.disjoint_relative_increment>0).sum()==5
assert (D.distance_relative_increment>0).sum()==7
assert (D.defined_distance_models==27).sum()==1
D['undefined_distance_models']=27-D.defined_distance_models
D['tied_distance_models']=D.defined_distance_models-D.positive_distance_models
D.to_csv(P/'figure3_panel_summary.csv',index=False,float_format='%.2f')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.labelsize':8,'axes.titlesize':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','axes.linewidth':.7,'xtick.labelsize':7,'ytick.labelsize':7})
f,ax=plt.subplots(3,2,figsize=(8.1,10.5),layout='constrained',gridspec_kw={'height_ratios':[1.05,1,1]})
y=np.arange(len(D)); labels=['Signy ADPE crèche','Signy ADPE guard','Signy ADPE incubation','Signy CHPE crèche','Signy CHPE guard','Signy CHPE incubation','Signy GEPE guard','Signy GEPE incubation','Hukuro ADPE*','Pointe Géologie ADPE*','Antarctic petrel†']
use='#166F87'; avail='#92999D'; pos='#176F87'; neg='#B36D3D'
for a in ax.flat:
    a.set_ylim(10.65,-.65);a.set_yticks(y);a.set_yticklabels(labels if a in ax[:,0] else ['']*len(y));a.tick_params(axis='y',length=0,pad=3)
    a.grid(axis='x',lw=.4,color='.9');a.set_axisbelow(True)
    for j in [2.5,5.5,7.5,9.5]:a.axhline(j,color='.91',lw=.55,zorder=0)
for a,k,t,xlab in [(ax[0,0],'disjoint','a  Paired disjoint fraction','Disjoint historical references (%)'),(ax[0,1],'distance','b  Minimum match-set separation','Mean separation (km; zeros retained)')]:
    for cohort,co,off in [('used',use,-.15),('available',avail,.15)]:
        lo=D[f'{k}_{cohort}_moderate'];hi=D[f'{k}_{cohort}_high'];yy=y+off
        a.hlines(yy,lo,hi,color=co,lw=1.3);a.scatter(lo,yy,facecolors='white',edgecolors=co,s=21,linewidths=.9,zorder=3);a.scatter(hi,yy,facecolors=co,edgecolors=co,s=21,linewidths=.65,zorder=3)
    a.set_title(t,loc='left');a.set_xlabel(xlab);a.set_xlim(left=-.6)
for a,k,t,xlab in [(ax[1,0],'disjoint','c  Relative disjoint increment','Used − available (percentage points)'),(ax[1,1],'distance','d  Relative separation increment','Used − available (km)')]:
    v=D[f'{k}_relative_increment'];a.barh(y,v,height=.48,color=[pos if z>0 else neg for z in v]);a.axvline(0,lw=.9,color='.35');a.set_title(t,loc='left');a.set_xlabel(xlab)
    a.text(.98,.02,f'{(v>0).sum()}/11 positive',transform=a.transAxes,ha='right',va='bottom',fontsize=7,color='.35')
a=ax[2,0];a.scatter(D.paired_used,y-.15,color=use,s=19,zorder=3);a.scatter(D.paired_available,y+.15,color=avail,s=19,zorder=3);a.set(xlim=(0,101),xlabel='Paired reference mass (%)');a.set_title('e  Support in both scenarios',loc='left')
a=ax[2,1];left=np.zeros(len(D))
for k,co,lab in [('positive_distance_models',use,'Positive'),('tied_distance_models','#C9D7DB','Tied'),('undefined_distance_models','#F1EFEA','Undefined')]:
    v=D[k];a.barh(y,v,left=left,height=.54,color=co,edgecolor='white',linewidth=.45,label=lab);left+=v
assert np.all(left==27)
a.set(xlim=(0,27),xticks=[0,9,18,27],xlabel='Number of models (used positions)');a.set_title('f  Direction and model support',loc='left');a.legend(frameon=False,ncol=3,fontsize=6.5,loc='upper center',bbox_to_anchor=(.5,-.17))
ax[0,0].legend(handles=[Line2D([],[],color=use,lw=1.5,label='Used'),Line2D([],[],color=avail,lw=1.5,label='Available'),Line2D([],[],ls='',marker='o',markerfacecolor='white',markeredgecolor='.35',label='SSP2-4.5'),Line2D([],[],ls='',marker='o',color='.35',label='SSP5-8.5')],ncol=2,frameon=False,fontsize=6.6,loc='upper center',bbox_to_anchor=(.53,-.18))
f.suptitle('Thermohaline analogue separation at observed marine-use locations',fontsize=12,fontweight='semibold')
f.text(.02,.003,'* Breeding stage unknown.  † Alive-at-departure, complete tracks; HMM states 2/3.\nPanel summaries are rounded archived values; differences are descriptive, not uncertainty intervals.',fontsize=7,color='.28')
f.get_layout_engine().set(rect=(0,.035,1,.965))
f.savefig(P/'Figure3_v08.svg');f.savefig(P/'Figure3_v08.png',dpi=450);plt.close(f)
print(D[['panel','disjoint_relative_increment','distance_relative_increment','positive_distance_models','defined_distance_models']].to_string(index=False))
