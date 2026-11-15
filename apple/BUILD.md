# apple_cleanup: build and run

Runs Apple's on-device model (FoundationModels) on dictated-text cleanup, set up like Verbaline's `LLMEngine`
(same instructions, same 9 worked examples as prior turns, permissive guardrails, greedy, fresh session per request).
No timeout and no output guard on purpose.

Build (macOS 26, Apple Silicon, command-line tools only):

    ./build.sh
    # which runs: swiftc -swift-version 5 -O -parse-as-library -target arm64-apple-macos26.0 apple_cleanup.swift -o apple_cleanup

Run:

    ./apple_cleanup --in items.jsonl --out results.jsonl [--condition full|instr|both] [--limit N] [--resume]

- Input lines: `{"id": "...", "raw": "..."}`. Output lines: `id, condition, output, error, seconds, model_availability`.
- `full` = instructions + 9 examples (Verbaline's real setup); `instr` = same instructions, no examples.
- Each line is flushed as written. `--resume` skips (id, condition) pairs already in the out file.
  Without `--resume`, an existing out file is refused (nothing is overwritten).
- The binary `apple_cleanup` is git-ignored.
