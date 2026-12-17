from pathlib import Path
import csv,base64,hashlib,subprocess,concurrent.futures
def get(row):
 k,h=row
 if not (k.startswith('SIC') and k.endswith('_TDR.csv')):return
 f=Path('raw/sic')/k
 if f.exists() and hashlib.sha256(f.read_bytes()).hexdigest()==h:return
 url='https://ramadda.data.bas.ac.uk/repository/entry/get/'+k+'?entryid=synth:da13e049-be2b-4345-bbdd-ab960cb24731:'+base64.b64encode(('/SIC/'+k).encode()).decode()
 subprocess.run(['curl','-fsSL','--connect-timeout','15','--speed-limit','1024','--speed-time','45','--max-time','140','--retry','2',url,'-o',str(f)+'.part'],check=True)
 b=Path(str(f)+'.part');assert hashlib.sha256(b.read_bytes()).hexdigest()==h,k
 b.rename(f);print("Verified pressure record",k[:6],flush=True)
with concurrent.futures.ThreadPoolExecutor(5) as pool:list(pool.map(get,csv.reader(open('bio/sources.csv'))))
