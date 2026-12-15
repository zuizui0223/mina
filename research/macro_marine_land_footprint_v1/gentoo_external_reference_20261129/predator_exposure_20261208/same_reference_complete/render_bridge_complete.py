"""Fixed four-panel view of full-tolerance bridge and same-cell T/S accounting."""
from pathlib import Path
import argparse
import hashlib
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

HERE = Path(__file__).resolve().parent
SETTINGS = [('annual_sd',.5),('annual_sd',1.),('annual_sd',2.),('absolute',1.)]
LABELS = ['0.5 SD','1 SD','2 SD','Absolute']
BLUE = '#147C91'
PALE = '#CFDBDF'
ORANGE = '#CA7D35'
DARK = '#334C57'
GREEN = '#7B9A67'

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,default=HERE)
    args=p.parse_args(); out=args.output
    e=pd.read_csv(out/'bridge_summary.csv')
    s=e.loc[(e.ref=='shallow') & (e.weight=='model_equal')]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.titlesize':10,
                         'axes.labelsize':8,'xtick.labelsize':8,'ytick.labelsize':8,
                         'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,axes=plt.subplots(2,2,figsize=(9.0,7.2),layout='constrained')
    plot_values=[]
    max_split=float(s.split.max()*100)
    upper=max(10,np.ceil(max_split/5)*5+3)
    for ax,radius,letter in zip(axes[0],[100,1000],['a','b']):
        for i,(method,scale) in enumerate(SETTINGS):
            g=s.loc[(s.radius==radius)&(s.method==method)&(s.scale==scale)].set_index('scenario')
            h=g.loc['ssp585']; m=g.loc['ssp245']
            np.testing.assert_allclose(h.split,h.split_deep_only+h.split_unrecovered,atol=1e-12)
            ax.bar(i,100*h.split_deep_only,color=BLUE,width=.62,zorder=3)
            ax.bar(i,100*h.split_unrecovered,bottom=100*h.split_deep_only,color=PALE,
                   width=.62,edgecolor=DARK,linewidth=.5,zorder=3)
            ax.scatter(i,100*m.split_deep_only,marker='D',s=30,color=ORANGE,
                       edgecolor='white',linewidth=.5,zorder=5)
            ax.text(i,100*h.split+.55,f'{100*h.split_deep_only:.2f}',ha='center',fontsize=8,color=DARK)
            plot_values.append(dict(panel=letter,radius=radius,method=method,scale=scale,
                                    high_split=h.split,high_recovered=h.split_deep_only,
                                    high_unrecovered=h.split_unrecovered,moderate_recovered=m.split_deep_only))
        ax.set(xticks=range(4),xticklabels=LABELS,ylim=(0,upper),ylabel='All historical references (%)',
               title=f'{letter}  Search radius: {radius:,} km')
        ax.grid(axis='y',color='.91',lw=.5,zorder=0); ax.set_axisbelow(True)
    axes[0,0].legend(handles=[Patch(facecolor=BLUE,label='High: split, recovered deeper'),
                              Patch(facecolor=PALE,edgecolor=DARK,label='High: split, no match to 100 m'),
                              Line2D([],[],marker='D',ls='',color=ORANGE,label='Moderate: split, recovered deeper',ms=5)],
                     fontsize=7,frameon=False,loc='upper left')
    for ax,axis,unit,letter in zip(axes[1],['T','S'],['°C','archived salinity units'],['c','d']):
        names=['Reference-layer residual','Vertical difference','Deeper-layer residual']
        colors=[ORANGE,BLUE,GREEN]
        for k,radius in enumerate([100,1000]):
            z=s.loc[(s.radius==radius)&(s.method=='annual_sd')&(s.scale==1)&(s.scenario=='ssp585')].iloc[0]
            values=[z['witness_ref_residual_'+axis+'_conditional'],
                    z['witness_g_'+axis+'_conditional'],z['witness_deep_residual_'+axis+'_conditional']]
            np.testing.assert_allclose(values[0]+values[1],values[2],atol=1e-12)
            for j,(v,c) in enumerate(zip(values,colors)):
                x=k*4+j
                ax.bar(x,v,width=.74,color=c,zorder=3)
                ax.annotate(f'{v:+.3f}',(x,v),xytext=(0,3 if v>=0 else -10),
                            textcoords='offset points',ha='center',fontsize=7.4)
            plot_values.append(dict(panel=letter,radius=radius,axis=axis,
                                    reference_residual=values[0],vertical_difference=values[1],
                                    deeper_residual=values[2],selected_mass=z.witness_mass,
                                    selected_depth=z.witness_depth_conditional))
        ax.axhline(0,color='.4',lw=.6,zorder=2)
        ax.set(xticks=[1,5],xticklabels=['100 km','1,000 km'],ylabel=f'Conditional mean difference ({unit})',
               title=f'{letter}  Same-cell '+('temperature' if axis=='T' else 'salinity')+' accounting')
        ax.margins(y=.25);ax.grid(axis='y',color='.92',lw=.5);ax.set_axisbelow(True)
        if axis=='T':
            low,high=ax.get_ylim()
            ax.set_ylim(low,high*1.4)
            ax.legend(handles=[Patch(facecolor=c,label=n) for c,n in zip(colors,names)],
                      fontsize=7,frameon=False,loc='upper right')
    fig.suptitle('Same historical references: separation at the shallowest layer and a deeper joint match',fontsize=11)
    fig.supxlabel('a–b: all four fixed tolerances, both scenarios.  c–d: 1 SD, high emissions, recovered split references only.\n'
                  'Reference residual + vertical difference = deeper residual, at the identical future horizontal cell.',fontsize=8)
    for ext in ['png','svg','pdf']:
        fig.savefig(out/('FigureS5_bridge_complete.'+ext),dpi=300)
    plt.close(fig)
    (out/'figure_values.json').write_text(json.dumps(plot_values,indent=2)+'\n')
    (out/'figure_qa.json').write_text(json.dumps({'panels':4,'summary_sha256':sha(out/'bridge_summary.csv'),
        'renderer_sha256':sha(Path(__file__)),'matplotlib':matplotlib.__version__,
        'figure_sha256':{ext:sha(out/('FigureS5_bridge_complete.'+ext)) for ext in ['png','svg','pdf']}},indent=2)+'\n')

if __name__=='__main__':main()
