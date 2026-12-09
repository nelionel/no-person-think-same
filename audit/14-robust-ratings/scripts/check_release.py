#!/usr/bin/env python3
"""Audit 14: the table of writer hosts that the robust rating needs covers every released message that has a text, with the writer and
setting the release gives it, and the review's numbers that this repository does not recompute are all there.

    python3 -B audit/14-robust-ratings/scripts/check_release.py
"""
import csv
import gzip
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parents[1]


def main() -> int:
    bad = []
    released = {}
    with gzip.open(ROOT / "data" / "benchmark" / "encodings.jsonl.gz", "rt", encoding="utf-8") as fh:
        for line in fh:
            e = json.loads(line)
            if e.get("clue_delivered") is not None:          # the 339 writer calls that produced no message have no row
                released[int(e["encoding_id"])] = (e["encoder_model"], e["encoder_effort"])
    with (HERE / "data" / "writer_hosts.csv").open(encoding="utf-8", newline="") as fh:
        hosts = {int(r["encoding_id"]): r for r in csv.DictReader(fh)}
    if set(hosts) != set(released):
        bad.append(f"writer_hosts.csv has {len(hosts)} messages, the release {len(released)}")
    differ = [i for i, r in hosts.items() if i in released and (r["writer_model"], r["writer_effort"]) != released[i]]
    if differ:
        bad.append(f"{len(differ)} messages with another writer or setting than the release, e.g. {differ[:3]}")
    kt = [i for i, r in hosts.items() if r["writer_host"] == "KT"]
    if not kt or any(hosts[i]["writer_model"] != "moonshotai/kimi-k3" for i in kt):
        bad.append("the messages written on the host KT are not all Kimi K3's")
    review = json.loads((HERE / "data" / "review_numbers.json").read_text(encoding="utf-8"))
    for key in ("interval_coverage", "gpt62_astra_minus_gpt6_astra_like_for_like", "first_place_on_the_review_snapshot"):
        if key not in review:
            bad.append(f"review_numbers.json lacks {key}")
    for line in bad:
        print("FAIL " + line)
    print(f"audit 14: {len(hosts):,} writer hosts, {len(kt)} messages written on KT; {len(bad)} problem(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
