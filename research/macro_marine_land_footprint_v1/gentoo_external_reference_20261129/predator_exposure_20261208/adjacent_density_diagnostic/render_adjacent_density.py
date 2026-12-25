"""Figure S4: background structure first, conditional recovery separately."""
from pathlib import Path
import json, hashlib
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

P=Path(__file__).resolve().parent
B=pd.read_csv(P/'background_summary.csv').query('sampling=="raw" and thermo=="CT" and weight=="model_equal"')
S=pd.read_csv(P/'selected_summary.csv').query('sampling=="raw" and thermo=="CT" and weight=="model_equal" and method=="annual_sd" and scale==1')
D=pd.read_csv(P/'background_change_model.csv').query('sampling=="raw" and thermo=="CT" and comparison=="ssp585_minus_historical"')
domains=['regional','BISC','GOPT'];labels=['Regional\n38 tiles','Biscoe','Signy']
periods=['historical','ssp245','ssp585'];period_labels=['Historical','SSP2-4.5','SSP5-8.5']
TC='#C46242';SC='#277DA8';cold='#416C8D';warm='#CC8B66';grey='#4A525C'
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','axes.titleweight':'bold'})
fig,axs=plt.subplots(2,2,figsize=(13.1,9.3),gridspec_kw={'wspace':.30,'hspace':.52})
fig.subplots_adjust(top=.86,bottom=.12,left=.075,right=.98)
fig.suptitle('Adjacent-layer structure accompanying deeper climate analogs',fontsize=16,fontweight='bold',y=.97)
fig.text(.5,.925,'Same 13 models, 100-km domains; near-30-m reference and one adjacent lower layer',ha='center',color=grey)

a=axs[0,0]
w=.24
for j,p in enumerate(periods):
 for i,d in enumerate(domains):
  row=B.query('region==@d and scenario==@p').iloc[0]
  x=i+(j-1)*w
  cool=100*row.sign_Tneg_Spos;hot=100*row.sign_Tpos_Spos
  a.bar(x,cool,w*.92,color=cold,alpha=[.5,.75,1][j],edgecolor='white',linewidth=.4)
  a.bar(x,hot,w*.92,bottom=cool,color=warm,alpha=[.5,.75,1][j],edgecolor='white',linewidth=.4)
  a.text(x,102.8,f'{cool:.1f}',ha='center',va='bottom',fontsize=7.6,rotation=90)
a.set_ylim(0,122);a.set_yticks([0,25,50,75,100]);a.set_xticks(range(3),labels)
a.set_ylabel('Candidate weight (%)')
a.set_title('a   Background T/S structure',loc='left',pad=12)
a.legend(handles=[Patch(facecolor=cold,label='Cooler + saltier below'),Patch(facecolor=warm,label='Warmer + saltier below')],fontsize=8.4,loc='lower left',frameon=False)
a.text(.02,-.24,'Within each group: historical, SSP2-4.5, SSP5-8.5.\nAll other archived T/S sign categories have zero mass.',transform=a.transAxes,fontsize=8.6,color=grey)

b=axs[0,1]
for j,p in enumerate(periods):
 for i,d in enumerate(domains):
  row=B.query('region==@d and scenario==@p').iloc[0];x=i+(j-1)*w
  b.bar(x,row.thermal_per10m,w*.92,color=TC,alpha=[.5,.75,1][j])
  b.bar(x,row.haline_per10m,w*.92,bottom=row.thermal_per10m,color=SC,alpha=[.5,.75,1][j])
b.set_xticks(range(3),labels);b.set_ylim(0,.27)
b.set_ylabel(r'Common-EOS density contrast / $\Delta z$'+'\n'+r'(kg m$^{-3}$ per 10 m)')
b.set_title('b   Background density accounting',loc='left',pad=12)
b.legend(handles=[Patch(facecolor=TC,label='Temperature term'),Patch(facecolor=SC,label='Salinity term')],fontsize=8.4,loc='upper right',frameon=False)
b.text(.02,-.24,'Same order as panel a; terms sum to the total.\nAll evaluated adjacent density contrasts are positive.',transform=b.transAxes,fontsize=8.6,color=grey)

c=axs[1,0]
for j,p in enumerate(periods[1:]):
 for i,d in enumerate(domains):
  row=S.query('region==@d and scenario==@p').iloc[0];x=i+(j-.5)*.30
  t=row.thermal_per10m_conditional;s=row.haline_per10m_conditional
  c.bar(x,t,.27,color=TC,alpha=[.65,1][j]);c.bar(x,s,.27,bottom=t,color=SC,alpha=[.65,1][j])
  c.text(x,t+s+.008,f'{100*row.lower_mass:.1f}%',ha='center',va='bottom',fontsize=8)
c.set_xticks(range(3),labels);c.set_ylim(0,.29)
c.set_ylabel(r'Selected-match density contrast / $\Delta z$'+'\n'+r'(kg m$^{-3}$ per 10 m)')
c.set_title('c   Conditional on deeper-only recovery',loc='left',pad=12)
c.text(.02,-.24,'Pairs: SSP2-4.5, SSP5-8.5. Labels give lower-only\nreference mass; bars are conditional means (SD1).',transform=c.transAxes,fontsize=8.6,color=grey)

dax=axs[1,1]
for i,d in enumerate(domains):
 z=D.query('region==@d').sort_values('model');x=i+np.linspace(-.14,.14,len(z))
 dax.scatter(x,z.density_per10m,s=29,alpha=.78,color=grey,edgecolor='white',linewidth=.4,zorder=2)
 dax.scatter([i],[z.density_per10m.mean()],s=76,marker='D',color='#B82F3A',edgecolor='white',linewidth=.8,zorder=3)
 pos=(z.density_per10m>1e-8).sum();neg=(z.density_per10m< -1e-8).sum()
 dax.text(i,.975,f'{pos} increase / {neg} decrease',transform=dax.get_xaxis_transform(),ha='center',va='top',fontsize=8.1)
dax.axhline(0,color='black',lw=.9,ls='--',zorder=1)
dax.set_xticks(range(3),labels)
dax.set_xlim(-.45,2.45)
dax.set_ylabel(r'Change in density contrast / $\Delta z$'+'\n'+r'(kg m$^{-3}$ per 10 m)')
dax.set_title('d   Background change: high − historical',loc='left',pad=12)
lo,hi=dax.get_ylim();dax.set_ylim(lo,hi+(hi-lo)*.17)
dax.text(.02,-.24,'Points: model means; red diamonds: equal-model mean.\nModel differences are descriptive, not independent trials.',transform=dax.transAxes,fontsize=8.6,color=grey)

for ax in axs.flat:ax.grid(axis='y',color='#E2E5E9',lw=.6,zorder=0);ax.set_axisbelow(True)
fig.text(.075,.025,'Common standard-composition EOS applied to monthly climatological fields; not model mixed-layer depth or causal ocean dynamics.',fontsize=9,color=grey)
for ext in ['png','svg','pdf']:
 fig.savefig(P/('FigureS4_adjacent_structure.'+ext),dpi=220,facecolor='white',metadata={'Creator':'mina adjacent-density diagnostic'})
plt.close(fig)
source=['background_summary.csv','selected_summary.csv','background_change_model.csv']
qa={'source_sha256':{n:hashlib.sha256((P/n).read_bytes()).hexdigest() for n in source},'panels':4,'primary_convention':'CT','sampling':'raw','model_weight':'model_equal','selected_tolerance':'annual_sd1','density_model_points':len(D),'background_rows':len(B),'selected_rows':len(S),'note':'No confidence intervals. Primary five figures and preceding three supplementary figures remain unchanged.'}
(P/'figure_qa.json').write_text(json.dumps(qa,indent=2)+'\n')
print(json.dumps(qa,indent=2))
