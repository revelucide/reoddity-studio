#!/bin/bash
# usage: gate.sh FAMILIES OUTDIR   (build -> accepted foot lock -> QA)
set -e; F=$1; O=$2; mkdir -p $O; W=/home/claude/work
python3 -I $W/s2/stage2_generator.py $W/v3/final/v3_ik.blend $O $F 2>&1 | grep -E "S2 BUILD|Error|Traceback|rror:" || true
N=$(python3 -c "import json;print(json.load(open('$O/stage2_clips.json'))['stance_frames']-1)")
cd $W && IK_POLE=fk python3 -I ik_lock.py $O/stage2_stance.blend $O/stage2_stance_ik.blend $O/lock.json 0 $N UB2_STANCE_IK 2>&1 | tail -1
WK=$O/stage2_walk.blend; [ -f $WK ] || WK=-
python3 -I $W/s2/stage2_qa.py $O/stage2_stance_ik.blend $WK $W/v3/final/v3_ik.blend $O/stage2_clips.json $O/qa.json 2>&1 | grep -E "^[A-Z]|rror" | grep -v "^Info\|^Read\|^EGL" | cut -c1-600
