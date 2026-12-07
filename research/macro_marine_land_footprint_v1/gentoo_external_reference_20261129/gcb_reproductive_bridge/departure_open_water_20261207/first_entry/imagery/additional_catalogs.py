"""Independent USGS Level-1 and ASTER 15-m acquisition screen."""
import pandas as pd
from landsat import HERE, YEARS, MAIN, A43, get

if __name__=='__main__':
    rows=[]
    for year in YEARS:
        x,y=A43 if year==2007 else MAIN
        dates=f'{year}-12-01T00:00:00Z/{year+1}-01-31T23:59:59Z'
        usgs=get('https://landsatlook.usgs.gov/stac-server/search',{'collections':'landsat-c2l1',
             'bbox':f'{x-.003},{y-.002},{x+.003},{y+.002}','datetime':dates,'limit':80}).json()
        ast=get('https://cmr.earthdata.nasa.gov/search/granules.json',{'short_name':'AST_L1T',
             'point':f'{x},{y}','temporal':dates.replace('/',','),'page_size':100}).json()
        for label,scenes in [('USGS Landsat L1',[(i['id'],i['properties']['datetime']) for i in usgs['features']]),
                             ('ASTER L1T',[(i['title'],i['time_start']) for i in ast['feed']['entry']])]:
            rows.extend((year,label,ident,time) for ident,time in scenes or [('', '')])
    pd.DataFrame(rows,columns=['season','catalog','scene','time_utc']).to_csv(HERE/'additional_catalogs.csv',index=False)
    base={'bbox':'169.19,-77.453,169.21,-77.447','datetime':'2018-12-01T00:00:00Z/2019-01-31T23:59:59Z','limit':1000}
    crozier=[]
    for collection in ['landsat-c2-l2','sentinel-2-l2a','sentinel-1-grd']:
        response=get('https://planetarycomputer.microsoft.com/api/stac/v1/search',
                     {**base,'collections':collection}).json()
        assert not any(x['rel']=='next' for x in response['links'])
        for item in response['features']:
            props=item['properties']
            crozier.append([collection,item['id'],props['datetime'],props.get('eo:cloud_cover')])
    pd.DataFrame(crozier,columns=['collection','scene','time_utc','scene_cloud_pct']).to_csv(
        HERE/'crozier_2018_catalog.csv',index=False)
