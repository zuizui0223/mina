set -euo pipefail
python ../research/mina_b8_replay/stage.py
python ../research/mina_b8_replay/support.py
python reach/peaks.py
python reach/project.py
python effort/series.py
python effort/weights.py
python effort/analyze.py
python trips/segment.py
python trips/analyze.py
python trips/restrict.py
python trips/check.py
python ../research/mina_b8_replay/verify.py
python ../research/mina_b8_replay/paired.py
