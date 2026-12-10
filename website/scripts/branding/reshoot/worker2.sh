#!/bin/bash
# Finish downloaded generations; safe to run as several instances (per-item lock). Arg "rev" walks the list backwards.
# RESHOOT_DIR: working folder; MODEL: birefnet-general.onnx; run from scripts/branding with a venv active.
R=${RESHOOT_DIR:-work}; MODEL=${MODEL:-birefnet-general.onnx}
T=$(cd "$(dirname "$0")" && pwd)
mkdir -p $R/lock
while [ ! -f $R/STOP ]; do
  did=0
  order=-V; [ "$1" = rev ] && order=-Vr
  list=$(ls "$R"/gen/*.png | awk -F/ '{print $NF"\t"$0}' | sort $order | cut -f2)
  for f in $list; do
    i=$(basename "$f" .png)
    done_() { [ -f "$R/check/$i-info.json" ] && [ "$R/check/$i-info.json" -nt "$f" ]; }
    done_ && continue
    mkdir "$R/lock/$i" 2>/dev/null || continue
    if done_; then rmdir "$R/lock/$i"; continue; fi
    sleep 2
    python "$T/../biref.py" "$MODEL" "$f" $R/mask/$i.png >/dev/null 2>>$R/worker.err && \
    RESHOOT_DIR="$R" python "$T/finish.py" $i >> $R/worker.log 2>>$R/worker.err
    rmdir "$R/lock/$i"
    did=1
  done
  [ $did = 0 ] && sleep 15
done
echo stopped >> $R/worker.log
