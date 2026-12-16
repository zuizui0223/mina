from tracks import *
import matplotlib.pyplot as plt
from matplotlib.ticker import PercentFormatter
fig,ax=plt.subplots(1,3,figsize=(13,4.6))
fig.subplots_adjust(left=.07,right=.98,top=.76,bottom=.24,wspace=.42)
rng=np.random.default_rng(12)
a=pd.concat([pd.read_csv('bio/'+s+'_tracks.csv') for s in 'acg']).query('seconds==300')
b=pd.read_csv('bio/egg_records.csv').query('seconds==300')
c=pd.read_csv('bio/paired_seasons.csv').query("species=='Adelie'")
navy='#15334A';blue='#147C85';orange='#BB5429'
for x,title in zip(ax,['A   Near the island','B   Return nest record','C   Annual breeding output']):
 x.set_title(title,loc='left',color=navy,weight='bold',pad=14)
 x.spines[['top','right']].set_visible(False);x.grid(axis='y',alpha=.18);x.set_axisbelow(True);x.tick_params(labelsize=9)
for j,(_,w) in enumerate(a.groupby('species')):
 v=w.share50.dropna()
 ax[0].scatter(j+rng.uniform(-.19,.19,len(v)),v,s=14,color=blue,alpha=.56)
 ax[0].plot([j-.25,j+.25],[v.median()]*2,lw=3,color=navy)
ax[0].set_xticks(range(3),['Adélie','Chinstrap','Gentoo']);ax[0].yaxis.set_major_formatter(PercentFormatter(1))
ax[0].set_ylabel('Share of submerged samples >50 m');ax[0].set_xlabel('Within 50 km of the first fix')
for zero,w in b.groupby(b.return_code=='0'):
 ax[1].scatter(w.day+rng.uniform(-.2,.2,len(w)),w.q95,color=orange if zero else blue,label='Code 0' if zero else 'Eggs or chicks',s=34,alpha=.86)
ax[1].legend(frameon=False,fontsize=9);ax[1].set_ylabel('Depth, 95th percentile (approx. m)');ax[1].set_xlabel('Day since 1 Dec 2018 (day 1)')
ax[2].scatter(c.unmatched_pp,c.median_ratio,c=blue,s=33)
for row in c.itertuples():ax[2].annotate(str(row.year),(row.unmatched_pp,row.median_ratio),xytext=(5,-3),textcoords='offset points',fontsize=8)
ax[2].set_xlim(-6,126);ax[2].set_xticks([0,25,50,75,100]);ax[2].set_ylim(.3,1.25);ax[2].set_xlabel('Unmatched surface references (%)');ax[2].set_ylabel('Adélie chicks per pair (colony median)')
fig.text(.045,.91,'Signy Island    /    Diving, nest records and breeding output',weight='bold',fontsize=17,color=navy)
fig.text(.045,.045,'A  One dot per deployment with in-range samples. Bars show medians.     B  Chinstrap, 2018/19.     C  August–November GLORYS, 33 cells. Labels show season start years.',fontsize=9,color=navy)
fig.savefig('bio/Signy_evidence.png',dpi=190)
