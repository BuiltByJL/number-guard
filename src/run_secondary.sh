#!/bin/bash
# Secondary models on a Mac with Ollama. usage: src/run_secondary.sh <job id, only used by HEARTBEAT_CMD if set>
cd "$(dirname "$0")/.."
JOB=$1
for m in gemma4:12b qwen3:14b; do for c in full instr; do
  python3 src/run_ollama.py --model $m --condition $c --split test --timeout 300 \
    --out data/processed/runs_secondary/${m//:/-}_${c}_test.jsonl --resume
  [ -n "$HEARTBEAT_CMD" ] && $HEARTBEAT_CMD   # optional: a command that reports progress to a shared job queue
done; done
echo ALLDONE
