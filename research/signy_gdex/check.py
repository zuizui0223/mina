import urllib.request as u, re
root='https://tds.gdex.ucar.edu/thredds/'
def get(url):
    with u.urlopen(url,timeout=45) as f:
        return f.read(400000).decode()
for y in (2011,2013,2015,2018):
    catalog=get(root+f'catalog/files/d010049/{y}/catalog.xml')
    files=sorted(set(re.findall(r'mercatorglorys12v1_gl12_mean_'+str(y)+r'12\d{2}_R\d{8}\.nc',catalog)))
    print(y,len(files),flush=True)
    assert len(files)==31
    base=root+f'dodsC/files/d010049/{y}/'+files[15]
    print(base)
    attrs=get(base+'.das')
    print(attrs[attrs.find('mlotst {'):][:480],attrs[-900:])
    print(get(base+'.ascii?mlotst[0][230:232][1610:1612]')[:650])
