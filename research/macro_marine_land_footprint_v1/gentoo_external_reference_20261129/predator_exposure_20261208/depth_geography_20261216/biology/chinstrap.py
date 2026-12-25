from tracks import *
from concurrent.futures import ProcessPoolExecutor
import tempfile,os,shutil
def part(j):
 with tempfile.TemporaryDirectory() as wd:
  root=Path(wd)
  (root/'raw').mkdir();(root/'bio').mkdir()
  (root/'raw/cgps.zip').symlink_to(Path('raw/cgps.zip').resolve())
  with zipfile.ZipFile(root/'raw/ctdr.zip','w') as z:
   for k in sorted(Path('raw/sic').glob('SIC*.csv'))[j::4]:z.write(k,k.name)
  prev=Path.cwd()
  try:
   os.chdir(root);run('c');return pd.read_csv('bio/c_tracks.csv')
  finally:os.chdir(prev)
if __name__=='__main__':
 with ProcessPoolExecutor(4) as pool:
  pd.concat(pool.map(part,range(4))).sort_values(['dep','seconds']).to_csv('bio/c_tracks.csv',index=False)
