"""Use upstream calculation bodies with the verified 15-file archive and fresh roster."""
from pathlib import Path
for name in ['reach/project.py','effort/weights.py','trips/restrict.py']:
    path = Path(name)
    s = path.read_text()
    start = s.index('arc=Path')
    geo = s.index('geo=read_np')
    tiles = s.index('tiles=pd.read_csv')
    tracks = s.index('b=pd.concat')
    assert start < geo < tiles < tracks
    path.write_text(s[:start]+"z=zipfile.ZipFile('climate.zip')\n"+s[geo:tiles]+
                    "roster=pd.read_csv('roster.csv')\nassert len(roster)==90\n"+s[tracks:])
