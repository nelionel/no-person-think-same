#!/bin/zsh
# Exploration helper: count matches of a regex in every Codex rollout of one day directory.
# Usage: scripts/explore/scan_codex.sh ~/.codex/sessions/2026/11/19 'Go-See|Tianshi'
# usage: scan_codex.sh <dir> <pattern>
for f in $1/*.jsonl.zst; do
  n=$(zstdcat "$f" 2>/dev/null | rg -c -e "$2" 2>/dev/null)
  if [[ -n "$n" && "$n" != "0" ]]; then echo "$n $f"; fi
done
