"""Show two Crozier 20-m scenes and the unresolved portions of the nearshore disk."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np
from scipy.ndimage import label
from landsat import CACHE,HERE

if __name__=='__main__':
    colors=['#fbfaf8','#b9bcc0','#344a57','#a9b5b2','#658db1','#eaf4fb','#147c80']
    fig,axes=plt.subplots(1,2,figsize=(8.4,4.8),layout='constrained',sharex=True,sharey=True)
    for ax,date in zip(axes,['2018-12-25','2018-12-29']):
        with np.load(CACHE/f'crozier-mosaic-{date}.npz') as data:
            codes,ocean,d=data['classes'],data['ocean'],data['dist']
        row=np.where(d>5000,0,np.where(ocean,1,2))
        row[(codes==1)&ocean]=3
        row[(codes==3)&ocean]=5
        lab,_=label(ocean&(codes==2),structure=np.ones((3,3),int))
        large=np.bincount(lab.ravel())>=21;large[0]=False
        patch=large[lab]
        edge=patch&np.isin(lab,np.unique(lab[patch&(d>=4800)]))
        row[patch]=4;row[edge]=6
        ax.imshow(row,extent=[-5.15,5.15,-5.15,5.15],cmap=ListedColormap(colors),vmin=-.5,vmax=6.5,interpolation='nearest')
        ax.scatter([0],[0],marker='*',s=85,c='#e6953e',edgecolor='#382b1f',lw=.5)
        ax.set_title(date)
        ax.set_xlabel('Easting from colony (km)')
        ax.set_aspect('equal')
    axes[0].set_ylabel('Northing from colony (km)')
    fig.legend(handles=[Patch(color=colors[i],label=lab) for i,lab in
                        [(2,'Mapped land / shore buffer'),(1,'Unknown'),(3,'Other clear'),
                         (5,'Snow / ice'),(4,'Water patch'),(6,'Water touching disk edge')]],
               loc='outside lower center',ncol=3,frameon=False,fontsize=9)
    fig.suptitle('Open water observed near Cape Crozier',fontsize=15)
    fig.savefig(HERE/'crozier_optical_examples.png',dpi=160)
