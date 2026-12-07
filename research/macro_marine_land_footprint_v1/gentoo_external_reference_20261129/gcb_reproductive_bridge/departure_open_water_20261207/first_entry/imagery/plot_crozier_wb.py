"""Plot the two registered 30 m Crozier acquisitions used in the January 2017 contrast."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.ndimage import label
from landsat import HERE,get,STAC,mask_land
from crozier_images import CENT
from crozier_landsat_bounds import native
from crozier_wb import WB,window

if __name__=='__main__':
    params={'bbox':'169.19,-77.453,169.21,-77.447','datetime':'2017-01-02T00:00:00Z/2017-01-09T23:59:59Z',
            'collections':'landsat-c2-l2','limit':80}
    items=get(STAC,params).json()['features']
    fig,axes=plt.subplots(1,2,figsize=(8.5,5.4),sharex=True,sharey=True)
    fig.subplots_adjust(left=.09,right=.99,bottom=.23,top=.84,wspace=.12)
    colors=['#fffdfa','#9ca5ac','#344a57','#b8cac0','#fffcf7','#266b8c']
    j=0
    for it in sorted(items,key=lambda item:item['properties']['datetime']):
        day=it['properties']['datetime'][:10]
        if day not in ['2017-01-02','2017-01-09']:
            continue
        qa,tr,crs=native(it,'qa_pixel',345);rad,_,_=native(it,'qa_radsat',345)
        red,_,_=native(it,'red',345);nir,_,_=native(it,'nir08',345)
        clear=((qa&31)==0)&(rad==0)&(red>0)&(nir>0)
        red=red*.0000275-.2;nir=nir*.0000275-.2
        water=np.pad(clear&((qa&128)!=0)&((qa&32)==0)&(red<.12)&(nir<.08),32)
        ice=np.pad(clear&((qa&32)!=0)&(red>.12)&(nir>.08),32)
        d,ocean=window(crs,tr,345)
        arr=np.where(d<=5000,2,0)
        arr[ocean]=1
        arr[np.pad(clear,32)&ocean]=3
        arr[ice&ocean]=4
        lab,_=label(water&ocean,structure=np.ones((3,3),int))
        large=np.bincount(lab.ravel())>=9;large[0]=False
        patch=large[lab]
        arr[patch]=5
        x,y=Transformer.from_crs(4326,crs,always_xy=True).transform(*WB)
        from rasterio import Affine
        padtr=tr*Affine.translation(-32,-32)
        l,t=padtr*(0,0);r,b=padtr*(arr.shape[1],arr.shape[0])
        ax=axes[j];j+=1
        ax.imshow(arr,extent=[(l-x)/1000,(r-x)/1000,(b-y)/1000,(t-y)/1000],
                  cmap=ListedColormap(colors),vmin=-.5,vmax=5.5,interpolation='nearest')
        ax.scatter([0],[0],marker='*',c='#fdb44e',edgecolor='#2b2826',s=108,lw=.7,zorder=5)
        mr,mc=np.unravel_index(np.argmin(np.where(patch,d,np.inf)),d.shape)
        nx,ny=padtr*(mc+.5,mr+.5);dx=(nx-x)/1000;dy=(ny-y)/1000
        ax.plot([0,dx],[0,dy],lw=1.5,color='#ad341e')
        ax.scatter([dx],[dy],s=19,color='#ad341e',edgecolors='white',lw=.5,zorder=6)
        ax.set_xlim(-5.15,5.15);ax.set_ylim(-5.15,5.15)
        ax.set_title(day+'     '+f'{d[mr,mc]/1000:.2f} km')
        ax.set_xlabel('Polar grid easting from subcolony (km)')
    axes[0].set_ylabel('Polar grid northing from subcolony (km)')
    fig.suptitle('Nearest observed open water at the Cape Crozier weighbridge',y=.975)
    fig.legend(handles=[Patch(facecolor=colors[i],edgecolor='#555555' if i==4 else None,label=title) for i,title in
                        [(2,'Mapped land / shore buffer'),(1,'Unresolved'),(3,'Other clear'),(4,'Snow / ice'),(5,'Open water')]],
               loc='lower center',bbox_to_anchor=(.5,.015),ncol=3,frameon=False,fontsize=9)
    fig.savefig(HERE/'crozier_january_wb.png',dpi=160)
