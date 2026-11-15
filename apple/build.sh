#!/bin/bash
# Builds apple/apple_cleanup (needs macOS 26 + Apple Silicon; no Xcode project needed).
set -euo pipefail
cd "$(dirname "$0")"
swiftc -swift-version 5 -O -parse-as-library -target arm64-apple-macos26.0 apple_cleanup.swift -o apple_cleanup
echo "Built $(pwd)/apple_cleanup"
