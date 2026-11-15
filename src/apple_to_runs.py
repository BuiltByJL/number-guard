"""Convert apple_cleanup output (id, condition, output, error, seconds) to the run format used by analyze.py.
  python3 src/apple_to_runs.py data/processed/runs_apple_raw/apple_both_test.jsonl data/processed/runs/apple-on-device_test.jsonl
"""
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
with open(src) as f, open(dst, "w") as g:
    for l in f:
        if not l.strip():
            continue
        j = json.loads(l)
        g.write(json.dumps({"id": j["id"], "model": "apple-on-device", "condition": j["condition"], "output": j["output"],
                            "error": j["error"], "seconds": j["seconds"], "eval_count": None, "done_reason": "stop" if not j["error"] else "error"}) + "\n")
