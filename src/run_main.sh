#!/bin/bash
# Main run on a Mac with Ollama. Drafted with Claude (AI).
# usage: src/run_main.sh <job id, only used by HEARTBEAT_CMD if set>
cd "$(dirname "$0")/.."
JOB=$1
ollama list | grep -E "qwen3:8b|gemma4:e2b|gemma4:e4b" > data/processed/runs/MODEL_IDS.txt
for m in qwen3:8b gemma4:e2b gemma4:e4b; do for c in full instr; do
  python3 src/run_ollama.py --model $m --condition $c --split test \
    --out data/processed/runs/${m//:/-}_${c}_test.jsonl --resume
  [ -n "$HEARTBEAT_CMD" ] && $HEARTBEAT_CMD   # optional: a command that reports progress to a shared job queue
done; done
echo ALLDONE
