"""BCO-DMO 949922 v1 and 916046 v1, original files."""
import hashlib
from pathlib import Path
import subprocess

for name, path, digest in [
 ('krill.csv','949922/file/6YNZ87mholJX8K/949922_v1_ek80krill.csv','18a1baaa95776638850605c5ec718acc18fd2948e7c55839b5cead2953598c36'),
 ('acrobat.nc','916046/file/OJR8PoXIDZAPq/swarm2020_acrobat.nc','3ebe4fa73eb1935fe6aca6d034bf684d9848c0fda03a79f6034e0d1ad4426cc7')]:
    if not Path(name).exists():
        subprocess.run(['curl','-fsSL','--max-time','90','--retry','2','-o',name,
                        'https://datadocs.bco-dmo.org/dataset/'+path],check=True)
    if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=digest:
        raise ValueError(name)
