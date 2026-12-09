"""Summaries of data/pattern_counts.csv: per subpattern x role x text kind (all contexts / general targets only),
and per model for the substantive subpatterns. Writes data/pattern_counts_summary.csv and data/pattern_counts_by_model.csv.
Usage: python3 -B audit/07-reasoning/scripts/pattern_summary.py"""
import csv, json
from collections import defaultdict
from pathlib import Path
OUT = Path(__file__).resolve().parents[1]
rows = list(csv.DictReader(open(OUT / "data" / "pattern_counts.csv")))
scanned = json.loads((OUT / "_work" / "pattern-summary.json").read_text())["scanned"]
sc_role = defaultdict(int)
for k, v in scanned.items():
    m, r, kind = k.split("|")
    sc_role[(r, kind)] += v
tot = defaultdict(lambda: [0, 0, 0, 0])
bym = defaultdict(lambda: [0, 0])
for r in rows:
    key = (r["pattern"], r["subpattern"], r["expected_protocol_echo"], r["role"], r["text_kind"])
    n = int(r["traces_matched"])
    tot[key][0] += n
    general = (r["target_context"] in ("", None)) and r["masked_input_study"] == "False"
    if general:
        tot[key][1] += n
    if r["target_context"] == "H3":
        tot[key][2] += n
    if r["masked_input_study"] == "True":
        tot[key][3] += n
    if general:
        bym[(r["pattern"], r["subpattern"], r["model"], r["role"], r["text_kind"])][0] += n
        bym[(r["pattern"], r["subpattern"], r["model"], r["role"], r["text_kind"])][1] = int(r["traces_scanned_model_role_kind"])
with open(OUT / "data" / "pattern_counts_summary.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["pattern", "subpattern", "expected_protocol_echo", "role", "text_kind", "traces_matched_all", "traces_matched_general_targets",
                "traces_matched_H3_evaluation_target", "traces_matched_masked_input_studies", "traces_scanned_role_kind_all"])
    for k in sorted(tot):
        w.writerow(list(k) + tot[k] + [sc_role[(k[3], k[4])]])
with open(OUT / "data" / "pattern_counts_by_model.csv", "w", newline="") as fh:
    w = csv.writer(fh)
    w.writerow(["pattern", "subpattern", "model", "role", "text_kind", "traces_matched_general_targets", "traces_scanned_model_role_kind"])
    for k in sorted(bym):
        w.writerow(list(k) + bym[k])
for k in sorted(tot):
    if k[2] == "False":
        print(k[1], k[3], k[4], tot[k], sc_role[(k[3], k[4])])
