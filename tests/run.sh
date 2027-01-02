#!/bin/bash
# 전부: bash tests/run.sh   하나만: bash tests/run.sh kind
# 처음 한 번: cd tests && npm install && pip install playwright && playwright install chromium
cd "$(dirname "$0")"; mkdir -p shots
for t in ${@:-login kakao profile hue period board scope push install talk bands sub kind food lead maker qa drag guests day reply found dawn fresh egg active safe look works fixes undo motion ui}; do
  node server.mjs > shots/server.log 2>&1 & S=$!
  for i in $(seq 40); do curl -s -o /dev/null localhost:8123/ && break; sleep .5; done
  echo "== $t"; python3 $t.py; R=$?; kill $S; wait $S 2>/dev/null
  [ $R -eq 0 ] || { echo "$t 실패"; F=1; }
done; exit ${F:-0}
