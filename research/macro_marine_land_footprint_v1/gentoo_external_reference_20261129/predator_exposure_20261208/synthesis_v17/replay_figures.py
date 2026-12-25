"""Render the ten retained/new figures from selected derived inputs; no internet or raw-score replay."""
from pathlib import Path
import tempfile, shutil, subprocess, os, sys, json
from concurrent.futures import ThreadPoolExecutor
from PIL import Image,ImageChops
P=Path(__file__).resolve().parent
R=P/'replay'; F=P/'figures'
jobs=[('fig1','render_fig1.py',{'Figure1_v08':'Figure1'}),('fig2','render_fig2.py',{'Figure2_v08':'Figure2'}),('fig3','render_replay.py',{'Figure3_v08_replayed':'Figure3'}),('fig4','render_fig4.py',{'Figure4_v08':'Figure4'}),('fig5','render_fig5_cached.py',{'Figure5_v08':'Figure5'}),('supplement','render_core_supplement.py',{'FigureS1':'FigureS1','FigureS2':'FigureS2'}),('bridge','render_bridge.py',{'FigureS5_bridge':'FigureS3'}),('adjacent_density','render_adjacent_density.py',{'FigureS4_adjacent_structure':'FigureS4'}),('bridge_complete','render_bridge_complete.py',{'FigureS5_bridge_complete':'FigureS5'})]
with tempfile.TemporaryDirectory(prefix='mina_core_') as tmp:
 W=Path(tmp);shutil.copytree(R,W/'replay');R0=W/'replay'
 def run(job):
  d,script,mapping=job;d=R0/d
  env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MPLBACKEND='Agg')
  p=subprocess.run([sys.executable,str(d/script)],cwd=d,env=env,capture_output=True,text=True,timeout=120)
  if p.returncode:raise RuntimeError(f'{script}: {p.stderr[-6000:]}')
  out=[]
  for n,new in mapping.items():
   a=Image.open(F/(new+'.png')).convert('RGBA');b=Image.open(d/(n+'.png')).convert('RGBA')
   same=a.size==b.size and ImageChops.difference(a,b).getbbox(alpha_only=False) is None
   out.append({'figure':new,'original_name':n,'pixel_identical':same,'dimensions':list(b.size),'svg_created':(d/(n+'.svg')).stat().st_size>0})
  return out
 with ThreadPoolExecutor(max_workers=3) as ex: rows=[r for z in ex.map(run,jobs) for r in z]
 # Preserve exact numeric values used to redraw the retained S1/S2 panels.
 for n in ['S1_coastal_tiles.csv','S2_tracked_ensemble.csv','S2_tracked_models.csv']:
  shutil.copyfile(R0/'supplement'/n,P/'tables'/n)
 q={'scope':'selected derived-input rendering, not raw-score or source-rights validation','figures':rows,'rendered':len(rows),'pixel_identical':sum(x['pixel_identical'] for x in rows),'svg_created':sum(x['svg_created'] for x in rows),'python':sys.version.split()[0]}
 print(json.dumps(q,indent=2));(P/'figure_replay_QA.json').write_text(json.dumps(q,indent=2)+'\n');assert q['rendered']==q['pixel_identical']==q['svg_created']==10
