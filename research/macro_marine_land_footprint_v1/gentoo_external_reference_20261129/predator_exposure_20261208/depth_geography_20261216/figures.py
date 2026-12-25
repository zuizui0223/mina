"""Generate all regional figures from the supported tile summaries."""
from pathlib import Path
import pandas as pd,numpy as np,matplotlib as mpl,matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.colors import Normalize
from matplotlib.cm import ScalarMappable
from matplotlib.ticker import MultipleLocator
R=Path(__file__).resolve().parent
F=R/'figures';F.mkdir(exist_ok=True)
D=R/'out'
base=pd.read_csv(R/'input/S1_coastal_tiles.csv')
a=pd.read_csv(D/'estimates_by_tile.csv',float_precision='round_trip')
r=pd.read_csv(D/'roster.csv')
esc=pd.read_csv(D/'depth_emissions_by_tile.csv')
gps=pd.read_csv(R/'input/Signy_GPS_species_footprints.csv',float_precision='round_trip').set_index('species').median_max_km.to_dict()
ink='#15344a';mut='#4e6978';teal='#007570';orange='#b14d17';grey='#bdd0d5'
mpl.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'text.color':ink,'axes.labelcolor':ink,'axes.edgecolor':grey,'xtick.color':mut,'ytick.color':mut,'pdf.fonttype':42,'svg.fonttype':'none','axes.spines.right':False,'axes.spines.top':False})
def save(fig,n):
    for ext in ('pdf','png'):fig.savefig(F/(n+'.'+ext),dpi=220,facecolor='white',bbox_inches='tight',pad_inches=.09)
    plt.close(fig)
def draw(ax,t,c,norm,cmap,title,flag=None):
    t=base[['tile','x','y']].merge(t,validate='one_to_one')
    if flag:
        unknown=base[base.tile.isin(r.tile)&~base.tile.isin(t.tile)]
        ax.scatter(unknown.y/1000,-unknown.x/1000,marker='x',s=15,c='#abafb7',lw=1,zorder=2)
    ax.set(xlim=(785,2395),ylim=(2200,2730))
    ax.set_aspect('equal')
    ax.scatter(base.y/1000,-base.x/1000,c='#d0dadd',s=5,lw=0,zorder=1)
    ax.scatter(t.y/1000,-t.x/1000,s=31,c=t[c],norm=norm,cmap=cmap,edgecolors='white',lw=.36,zorder=3)
    if flag:
        h=t[t['recorded_'+flag]==1]
        ax.scatter(h.y/1000,-h.x/1000,s=44,facecolors='none',edgecolors=ink,lw=.94,zorder=4)
    ax.text(851,2704,title,va='top',weight='bold',fontsize=11)
    for x,y,lab in [(910,2355,'68.5°W'),(1210,2355,'64°W'),(1520,2355,'59°W'),(1825,2530,'55°W'),(2295,2380,'45°W')]:
        ax.text(x,y,lab,ha='center',fontsize=8,color=mut)
    ax.plot([2030,2230],[2660,2660],c=mut,lw=1.6)
    ax.text(2130,2600,'200 km',ha='center',fontsize=8,color=mut)
    ax.set_facecolor('#f5f8f9');ax.set_xticks([]);ax.set_yticks([])
    for spine in ax.spines.values():spine.set_visible(False)
def plotmaps(g=False):
    fig,axs=plt.subplots(3,1,figsize=(9,9.7))
    fig.subplots_adjust(left=.04,right=.87,top=.91,bottom=.085,hspace=.11)
    cmap='viridis';norm=Normalize(0,60 if not g else 72)
    for ax,(sp,name) in zip(axs,zip(['ADPE','CHPE','GEPE'],['Adélie','Chinstrap','Gentoo'])):
        rad=gps[sp] if g else 100
        t=a[(a.scenario=='ssp585')&(a.radius==rad)]
        draw(ax,t,sp+'_pct',norm,cmap,f'{name}     {rad:.1f} km     {len(t)} tiles, {t["recorded_"+sp].sum()} with records',sp)
    fig.colorbar(ScalarMappable(norm=norm,cmap=cmap),cax=fig.add_axes([.90,.186,.016,.62]),label='Historical conditions left unmatched (%)')
    fig.text(.055,.96,'Depth profiles from Signy applied across the same regional frame' if not g else 'Signy depth profiles paired with separate GPS distance scenarios',fontsize=14,weight='bold')
    fig.text(.055,.929,'SSP5-8.5   /   2081–2100   /   DJF   /   near-30 m references   /   13-model means',fontsize=10,color=mut)
    fig.text(.052,.04,'Dark rims mark tiles with records of the focal species. Crosses mark unsupported regional tiles.\nGrey dots show coastal sample locations. Polar stereographic grid rotated 90° clockwise. Seventeen eastern tiles lie outside the view.',fontsize=8.6,color=mut)
    save(fig,'distance_scenarios' if g else 'three_profiles')
for g in (False,True):plotmaps(g)
high=a.query('scenario=="ssp585" and radius==100')
delts=esc[esc.species=='ADPE']
fig,axs=plt.subplots(2,1,figsize=(10,6.45))
fig.subplots_adjust(left=.02,right=.885,top=.99,bottom=.02,hspace=.11)
for ax,t,c,cmap,hi,lab,unit in zip(axs,[high,delts],['to100_pct','delta'],['viridis','magma_r'],[45,20],['A    Unmatched even at 100 m under high emissions','B    Increase in matches gained by searching to 100 m'],['% of references','Percentage points']):
    norm=Normalize(0,hi); draw(ax,t,c,norm,cmap,lab)
    h=ax.get_position()
    fig.colorbar(ScalarMappable(cmap=cmap,norm=norm),cax=fig.add_axes([.907,h.y0+.025,.014,h.height-.05]),label=unit,ticks=np.linspace(0,hi,6))
save(fig,'geography')
# Compare the two additive components of exposure under the same transferred profile.
fig,ax=plt.subplots(figsize=(9.1,2.73));ax.set_axisbelow(True)
def plot_bar(y,sc):
    t=a[(a.scenario==sc)&(a.radius==100)]
    l,d,tot=t.to100_pct.mean(),t.ADPE_extra_pp.mean(),t.ADPE_pct.mean()
    ax.barh(y,l,height=.51,color='#214b65');ax.barh(y,d,left=l,height=.51,color='#07847b')
    ax.text(l/2,y,f'{l:.1f}',ha='center',va='center',color='white',weight='bold',fontsize=12)
    ax.text(l+d/2,y,f'{d:.1f}',ha='center',va='center',color='white',weight='bold',fontsize=12)
    ax.text(tot+.7,y,f'{tot:.1f}%',ha='left',va='center',color=ink,weight='bold',fontsize=12)
plot_bar(1,'ssp245');plot_bar(0,'ssp585')
ax.set(xlim=(0,41),ylim=(-.6,1.57),yticks=[0,1],yticklabels=['SSP5-8.5','SSP2-4.5'])
ax.xaxis.set_major_locator(MultipleLocator(10))
ax.grid(axis='x',color='#dfe6e9',zorder=-2);ax.tick_params(length=0,pad=7,labelsize=11)
ax.spines['left'].set_visible(False);ax.spines['bottom'].set_visible(False)
save(fig,'partition')
# Show the two distinct margins of the emissions comparison.
fig,(ax,bx)=plt.subplots(1,2,figsize=(12,4.65),gridspec_kw={'width_ratios':[1.1,1]})
fig.subplots_adjust(wspace=.59,left=.06,right=.98,bottom=.15,top=.89)
for k in [ax,bx]:k.grid(axis='x',color='#e1eaed');k.set_axisbelow(True);k.tick_params(length=0,pad=6)
ax.plot([0,25],[0,25],lw=1,ls='--',c=mut)
q=delts.merge(r);ad=q.recorded_ADPE==1
for sel,col,lab in [(~ad,'#86b8bc','Other breeding records'),(ad,orange,'Adélie recorded')]:
    ax.scatter(q[sel].ssp245,q[sel].ssp585,c=col,s=31,edgecolor='white',lw=.4,alpha=.9,label=lab)
ax.legend(frameon=False,loc='lower right',fontsize=9)
ax.set(xlim=(0,25),ylim=(0,25),xlabel='SSP2-4.5 (percentage points)',ylabel='SSP5-8.5 (percentage points)')
ax.set_title('A    Each tile averaged over 13 models',loc='left',fontsize=11,weight='bold',pad=11)
m=pd.read_csv(D/'depth_emissions_by_model.csv').query('species=="ADPE"').sort_values('delta')
bx.hlines(m.model,0,m.delta,color='#90b4b4',lw=2)
bx.scatter(m.delta,m.model,s=31,color=teal)
bx.axvline(m.delta.mean(),ls='--',color=orange,lw=1.4)
bx.set(xlabel='SSP5-8.5 minus SSP2-4.5 (percentage points)',xlim=(0,43))
bx.set_title('B    Each model averaged over 90 tiles',loc='left',fontsize=11,weight='bold',pad=11)
save(fig,'scenario_margins')
