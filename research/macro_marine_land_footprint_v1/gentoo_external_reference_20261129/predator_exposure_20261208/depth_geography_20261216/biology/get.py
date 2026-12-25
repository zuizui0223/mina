import subprocess,re,concurrent.futures as cf
base='https://ramadda.data.bas.ac.uk/repository/entry/'
data={'gps':'55b4d36f-c5e1-4d64-bb14-0b832dcd4b88','tdr':'bf62d713-93e5-487f-acba-1ec2da35c7e1','cgps':'8f8ccba5-01af-4b00-8a3b-c3c85b24bf92','ctdr':'da13e049-be2b-4345-bbdd-ab960cb24731','ggps':'9cb04ca6-f88f-4368-b715-45ff73ff81eb','gtdr':'ff0cbcb7-bdad-4d03-bdf2-a54c54d67d9f'}
def get(x):
 k,u=x
 subprocess.run(['curl','-LfsS','--max-time','200','-w',k+' %{http_code} %{size_download}\n','-o','raw/'+k+'.zip',u])
urls={k:base+'show?entryid='+id+'&output=zip.tree' for k,id in data.items()}
with cf.ThreadPoolExecutor(5) as p:list(p.map(get,urls.items()))
