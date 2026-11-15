"""Run Verbaline's cleanup prompt on the study items with one Ollama model. Drafted with Claude (AI).

  python3 src/run_ollama.py --model qwen3:8b --condition full --split test --out data/processed/runs/qwen3-8b_full_test.jsonl

Settings are fixed in the PREREG: temperature 0, seed 1, Ollama default context, thinking off, one connection reused,
Verbaline's output cap. Each line is written and flushed as it finishes; --resume skips finished ids.
Only one Ollama job should use a machine at a time.
"""
import argparse
import json
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import prompts

ROOT = Path(__file__).resolve().parent.parent


def load_items(path: Path, split: str | None, limit: int | None):
    items = [json.loads(l) for l in path.read_text().splitlines() if l.strip()]
    if split:
        items = [i for i in items if i["split"] == split]
    return items[:limit] if limit else items


def call(sess: requests.Session, host: str, model: str, text: str, condition: str, timeout: float):
    body = {
        "model": model,
        "messages": prompts.messages(text, condition),
        "stream": False,
        "think": False,
        "options": {"temperature": 0, "seed": 1, "num_predict": prompts.max_tokens(text)},
    }
    t0 = time.time()
    r = sess.post(f"{host}/api/chat", json=body, timeout=timeout)
    dt = time.time() - t0
    r.raise_for_status()
    j = r.json()
    return j["message"]["content"], dt, j.get("eval_count"), j.get("done_reason")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--condition", choices=["full", "instr"], required=True)
    ap.add_argument("--split", choices=["dev", "test"])
    ap.add_argument("--items", default=str(ROOT / "data/processed/dataset.jsonl"))
    ap.add_argument("--out", required=True)
    ap.add_argument("--host", default="http://127.0.0.1:11434")
    ap.add_argument("--limit", type=int)
    ap.add_argument("--resume", action="store_true")
    ap.add_argument("--timeout", type=float, default=120)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    items = load_items(Path(a.items), a.split, a.limit)
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.dry_run:
        print(json.dumps(prompts.messages(items[0]["raw"], a.condition), indent=1)[:1500]); print(len(items), "items"); return
    done = set()
    if out.exists():
        if not a.resume:
            sys.exit(f"{out} exists; use --resume or choose a new file (nothing overwritten)")
        done = {json.loads(l)["id"] for l in out.read_text().splitlines() if l.strip()}
    sess = requests.Session()
    n_err = 0
    t_start = time.time()
    with out.open("a") as f:
        for k, it in enumerate(items, 1):
            if it["id"] in done:
                continue
            rec = {"id": it["id"], "model": a.model, "condition": a.condition, "output": "", "error": "",
                   "seconds": None, "eval_count": None, "done_reason": None}
            for attempt in range(3):
                try:
                    rec["output"], rec["seconds"], rec["eval_count"], rec["done_reason"] = call(
                        sess, a.host, a.model, it["raw"], a.condition, a.timeout)
                    rec["error"] = ""
                    break
                except Exception as e:  # keep going; retry after a short pause
                    rec["error"] = f"{type(e).__name__}: {e}"[:300]
                    time.sleep(3)
            n_err += bool(rec["error"])
            f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush()
            if k % 25 == 0:
                print(f"{k}/{len(items)} done, {n_err} errors, {time.time() - t_start:.0f}s", flush=True)
    print(f"finished: {len(items)} items, {n_err} errors, {time.time() - t_start:.0f}s")


if __name__ == "__main__":
    main()
