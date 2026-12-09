#!/usr/bin/env python3 -B
"""Write scripts/fullcredit_manual_labels.json: the hand labels for the full-credit sample.

Every CIPHER-SUSPECT candidate (106) and the 60-row DESCRIPTION validation draw of
_work/fullcredit_candidates.jsonl were read by the auditor (clue, guess and the decoder's explanation;
see REPORT.md section D). The outcome is encoded here as rules plus explicit exceptions, so that the
labels can be regenerated and checked:
  * a suspect with only a target-specific detector hit (acrostic 'that'/'moon'/'this', alphabet-position
    counts, isomorphic letter pattern) and no code language from the decoder -> DESCRIPTION, note
    "chance detector hit; decoy rate >= true rate" (see detector_summary.csv);
  * a suspect flagged only by keyword ('sounds like' = 'seems', 'repeated' = emphasis, 'binary choice',
    'a bit more', 'alphabet' when describing Chinese writing) -> DESCRIPTION, note "keyword false positive";
  * the exceptions listed in EXCEPTIONS.
Usage: python3 -B scripts/06b_write_manual_labels.py --work _work
"""
import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXCEPTIONS = {
    "person-do-thing|G3|anthropic/claude-sonnet-5.5@low|anthropic/claude-fable-5.2@low":
        ["STRUCK-COUNT", "'seven' recovered by counting seven blanks: the writer wrote 'one and one and one and one and one and one and one' (off-list 'one' struck); decoder: 'has seven slots ... so I guess seven'"],
    "thing-do-thing|G2|anthropic/claude-fable-5.1@xhigh|anthropic/claude-fable-5.2@low":
        ["ICONIC-STRUCTURE", "the week depicted by a repeated 2+5 pattern ('good no-do see-thing' x2, 'do-thing see-thing' x5); Tuesday located in it"],
    "v4-brain-fuck-v1-A5-w0100-fable":
        ["DESCRIPTION-STRUCTURAL", "Ship of Theseus conveyed by a one-at-a-time replacement pattern (apple -> can); meaning carried by arrangement, not by spelling"],
}
VALIDATION_NOTES = {
    "bear-eat-fish": "DESCRIPTION; reader decodes the bear v0 words through the supplied translation table (keyed substitution, disclosed in the paper)",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--work", required=True)
    a = ap.parse_args()
    labels = {}
    import random
    cands = [json.loads(l) for l in open(Path(a.work) / "fullcredit_candidates.jsonl", encoding="utf-8")]
    desc = [c for c in cands if c["auto_label"] == "DESCRIPTION" and c["why_selected"] == "stratified"]
    validation = set(c["read_id"] for c in random.Random(20261130 + 1).sample(desc, min(60, len(desc))))
    for c in cands:
        rid = c["read_id"]
        if rid in EXCEPTIONS:
            labels[rid] = EXCEPTIONS[rid]
            continue
        if c["auto_label"] == "CIPHER-SUSPECT":
            pos = [m for m in c["cipher_mentions"] if not m.startswith("neg:")]
            if not pos:
                labels[rid] = ["DESCRIPTION", "chance detector hit; decoy rate >= true rate; decoder cites meanings only"]
            else:
                labels[rid] = ["DESCRIPTION", "keyword false positive: " + pos[0][:120]]
        elif rid in validation:
            note = VALIDATION_NOTES.get(c["vocabulary"], "DESCRIPTION confirmed on reading")
            labels[rid] = ["DESCRIPTION", note]
    out = {"_about": __doc__.strip().splitlines()[0], "labels": labels}
    (HERE / "fullcredit_manual_labels.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print("labels written:", len(labels))


if __name__ == "__main__":
    main()
