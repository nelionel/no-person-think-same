"""Write findings.json for audit 10-references. Usage: python3 -I make_findings.py OUTPATH"""
import json, sys

BIB = "~/UniversalSemanticTunneling/docs/preprint/references.bib"
TEX = "~/UniversalSemanticTunneling/docs/preprint/main.tex"
ANC = "~/UniversalSemanticTunneling/docs/preprint/anc/external-indices.json"

F = []
def f(sev, title, what, evidence, affects, label, action):
    F.append({"id": "A10-F%02d" % (len(F) + 1), "severity": sev, "title": title, "what": what,
              "evidence": evidence, "affects": affects, "label": label,
              "recommended_action": action})

# ---------------- Job A ----------------
f("note", "Bibliography has 16 entries, not 17",
  "references.bib contains 16 @-entries (line 17 is blank). All 16 keys are cited by the 13 \\cite commands in main.tex; no uncited and no undefined keys. main.bbl also has 16 bibitems.",
  [{"path": BIB, "detail": "grep -c '^@' -> 16"},
   {"path": TEX, "detail": "\\cite at lines 35, 46 (x3), 113 (x4 commands, 6 keys), 180 (x2, 4 keys), 236, 276, 297"}],
  ["bibliography"], "Verified", "None needed; correct the count in the audit brief.")

f("clean", "12 of 16 entries verified with no wrong fields and supporting their sentences",
  "Fetched and matched title, authors, year, venue and the cited content for: game, lazaridou, clem, taboo, tang, motwani, guan, nla, ncri, film, thinkfast, ward. Each supports the sentence that cites it (main.tex lines 35, 46, 113, 180, 236, 276, 297). Optional additions (pages, DOI, venue notes) are applied in references.verified.bib. Negative control: the same check flagged 4 entries with wrong or stale fields (F03-F06), so the check can fail.",
  [{"url": "https://arxiv.org/abs/1612.07182", "detail": "'Accepted at ICLR 2017'; 'We study this learning in the context of referential games.'"},
   {"url": "https://aclanthology.org/2023.emnlp-main.689/", "detail": "EMNLP 2023, pp. 11174-11219"},
   {"url": "https://arxiv.org/html/2607.00601", "detail": "Taboo, forbidden words, compliance vs communicative effectiveness"},
   {"url": "https://api.crossref.org/works/10.1002/sim.9230", "detail": "Statistics in Medicine 41(1):194-207; MOVER CIs under stratified sampling"},
   {"url": "https://transformer-circuits.pub/2026/nla/index.html", "detail": "exists, 7 May 2026, 20 authors as in bib"},
   {"url": "https://www.ironmaiden.com/bruce-announces-new-album-psychogod-coming-march-2027/", "detail": "'co-directed by Bruce and Leo Liberti'"}],
  ["bibliography"], "Verified", "Use references.verified.bib (keys unchanged).")

f("minor", "astracard: URL points to the wrong section; note mislabels the assessment",
  "The bib URL .../gpt-6-2-astra-sol/obeying-restrictions is Section 4.1.2 'Obeying Restrictions' of the card and contains no NCRI text. The NCRI value is in Section 4.2.2.5 'External Evaluation for Monitorability - UK AISI' (PDF p. 116). The note 'UK AI Security Institute informational assessment of no-CoT capabilities' is inaccurate: 'Additional informational assessments' is the card's label for other sections (2.1.x); 4.2.2.5 is an external evaluation. The PDF's title is 'GPT-6.2 Astra and Sol System Card' (web page title 'GPT-6.2 System Card'). The number itself is correct: 'On the 'NCRI' measurement (without filler tokens) from Nanda, GPT-6.2 Astra scores 171', versus 'GPT 6 Astra (NCRI 159)'.",
  [{"url": "https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf", "detail": "PDF p.116, sec. 4.2.2.5; sha256 6abf62b0...; text extracted locally"},
   {"url": "https://deploymentsafety.openai.com/gpt-6-2-astra-sol/obeying-restrictions", "detail": "sec. 4.1.2 Obeying Restrictions; no NCRI"},
   {"path": BIB, "detail": "line 16"}],
  ["references.bib:astracard", "main.tex:113", "main.tex:134", "C8", "C9"], "Verified",
  "Replace URL with .../external-evaluation-for-monitorability-uk-aisi (or the PDF with page 116); change note to 'UK AISI external evaluation for monitorability, Sec. 4.2.2.5'.")

f("minor", "carboncard: note attributes the NCRI measurement to UK AISI; the report says Google DeepMind ran it",
  "The bib note reads 'UK AI Security Institute evaluations' (printed in main.bbl). The report (Nov 2026, 94 pp.) never mentions UK AISI; Sec. 3.4.3.1 (PDF p. 43) says Google DeepMind 'ran a targeted check with thinking disabled across the 19-task No Chain of Thought Reasoning Index', giving 'without filler tokens (150.1 vs 150.3 on NCRI' for Carbon vs Argon. Sec. 3.1.2 states no new external (ESTP) capability evaluations were run for this release. The value 150.1 used by the paper is correct.",
  [{"url": "https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_safety_report.pdf", "detail": "PDF p.43; sha256 78179c76...; grep for 'Institute|AISI' finds no UK AISI mention"},
   {"path": BIB, "detail": "line 15 note={UK AI Security Institute evaluations}"},
   {"path": ANC, "detail": "Carbon ncri 150.1, source_url ...#page=43"}],
  ["references.bib:carboncard", "main.tex:113", "C8", "C9"], "Verified",
  "Change note to 'Google DeepMind no-CoT check, Sec. 3.4.3.1, p. 43'.")

f("minor", "mathew: entry cites the 2024 arXiv preprint; the paper is published at IJCNLP-AACL 2025",
  "arXiv v2 (2 Dec 2025) is the camera-ready of an oral at IJCNLP-AACL 2025; ACL Anthology 2025.ijcnlp-long.34, pp. 585-624, Mumbai, December 2025, DOI 10.18653/v1/2025.ijcnlp-long.34. Title uses '&' ('Emergence & Mitigation').",
  [{"url": "https://aclanthology.org/2025.ijcnlp-long.34/", "detail": "booktitle, pages 585-624"},
   {"url": "https://arxiv.org/abs/2410.03768", "detail": "comments: 'Oral presentation at IJCNLP-AACL 2025'"}],
  ["references.bib:mathew", "main.tex:180"], "Verified",
  "Use the @inproceedings version in references.verified.bib (year becomes 2025).")

f("minor", "epoch: cited page is the methodology, values come from a dated CSV snapshot that has since changed",
  "The manuscript's ECI values come from https://epoch.ai/data/eci_scores.csv retrieved 18 Nov 2026 (anc/external-indices.json), while the bib says 'Accessed 25 November 2026' and points at the methodology page. On 30 Nov 2026 the CSV gives GPT-6.2 Astra 171.64 (snapshot 174.17), Gemini 4 Carbon 169.1 (169.78), Claude Fable 5.2 173.16 (173.5), GPT-6 Astra 169.09 (169.2), Kimi K3.1 Pro 161.11 (161.36), Haiku 4.5 142.76 (unchanged). The GPT-6.2 card independently reports Epoch's 'ECI value of 174 compared to GPT-6 Astra's 169', consistent with the snapshot. The reported r=.741 (ECI vs PST-Elo) was not recomputed here.",
  [{"url": "https://epoch.ai/data/eci_scores.csv", "detail": "current values; GPT-6.2 Astra line fetched verbatim twice"},
   {"path": ANC, "detail": "eci_reference.retrieved_on = 2026-11-18, sha256 a8282e62..."},
   {"url": "https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf", "detail": "sec. 2.1.3.2.2: ECI 174 vs 169"}],
  ["references.bib:epoch", "main.tex:113", "main.tex:122", "C8"], "Verified",
  "Cite the data file with its retrieval date (18 Nov 2026) and ship the snapshot (sha256) in the supplement; state that ECI is revised continually; optionally report r with the current CSV.")

f("note", "NCRI values for the 23 models mix three measurement runs",
  "Twenty-one NCRI values come from the frozen nocot-bench CSV (commit b5caf23). Carbon's 150.1 comes from Google DeepMind's own run, which measured Argon at 150.3 (the CSV has Argon at 151.18). GPT-6.2 Astra's 171 comes from UK AISI's run, which quotes GPT-6 Astra as 159 (CSV 159.04). The two system-card values are the two post-November releases used in the release-date check, so the 'exceeded the historical range' statement compares a third-party run with CSV values.",
  [{"url": "https://raw.githubusercontent.com/neelnanda-io/nocot-bench/b5caf23edd982653099d5dcce84e7638852a2955/scores_all.csv", "detail": "gemini-4-argon 151.18; gpt-6-astra 159.04; no gpt-6.2 / carbon rows"},
   {"url": "https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_safety_report.pdf", "detail": "150.1 vs 150.3 (Argon), p.43"},
   {"url": "https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf", "detail": "171 vs 159, p.116"}],
  ["main.tex:113", "main.tex:134", "C8", "C9"], "Verified",
  "Say in the text which NCRI values are third-party runs; the agreement of both runs with the CSV on the comparator (150.3 vs 151.18; 159 vs 159.04) is worth one sentence.")

f("clean", "Numbers the manuscript takes from external sources are present in those sources",
  "Checked: NCRI 171 for GPT-6.2 Astra (card p.116); NCRI 159.04 (GPT-6 Astra, rank 1, column maximum) and 68.33 (Claude Haiku 5.5) in scores_all.csv at b5caf23, the endpoints of the stated 'historical range 68.33-159.04'; NCRI 150.1 (Carbon report p.43); Opus 5.5 118.88 measured with 512 filler dots (the exclusion stated at main.tex:274); no-CoT horizon for GPT-6 Astra: bootstrap median '22.8 min [8.2 min, 1.0 h]' and point fit '18.7 min' in row 'SA only, + 10 hypothetical (41)', where the 10 hypothetical benchmarks are invented 0%-score tasks of 2-96 h (main.tex:276 describes this correctly); Think Fast v4 Table 2 (GPT-5.5 3.0 [0.84, 62]; Opus 4.7 2.8 [0.61, 73]; Opus 4.6 2.5 [0.55, 40]) and Table 14 (Kimi K2.6 0.508, median 0.272, [0.059, 0.791]) match anc/external-indices.json; the game's 33 official words match Appendix A exactly. Negative control: the same comparison found the ECI values had changed (F06).",
  [{"url": "https://www.lesswrong.com/posts/ntKx9YHWCwxSeGbRB/estimating-gpt-6-astra-s-no-cot-time-horizon", "detail": "table row quoted"},
   {"url": "https://arxiv.org/html/2606.07157v4", "detail": "Tables 2 and 14"},
   {"url": "https://persondothing.com/", "detail": "33-word list"},
   {"path": ANC, "detail": "per-model ncri/horizon source fields"}],
  ["main.tex:113", "main.tex:134", "main.tex:274", "main.tex:276", "main.tex:198-205", "C8", "C9"], "Verified", "None.")

f("minor", "nla: the cited sentence proposes a human-prediction test that the NLA paper does not run",
  "main.tex:180 says 'the comparable test concerns whether a human can use a verbalized explanation to predict the effect of an intervention ... \\citep{nla}'. The NLA paper evaluates with reconstruction (FVE 0.6-0.8), prediction tasks, an automated auditing benchmark and steering from edited explanations; no human-prediction study was found. The citation supports what NLAs are, not the proposed test.",
  [{"url": "https://transformer-circuits.pub/2026/nla/index.html", "detail": "evaluation methods; 'automated auditing benchmark'"}],
  ["references.bib:nla", "main.tex:180"], "Read",
  "Reword so the proposal is clearly the author's ('A comparable test for NLAs, not yet run, would ask ...').")

f("note", "'Historical range' of NCRI refers to the 21-release roster, not the NCRI file",
  "Both endpoints (68.33, 159.04) are in the CSV, but the CSV's overall minimum is -23.12 (gemma-3-270m). main.tex:134 says 'the historical range'; the Figure 6 caption correctly says 'range of the 21 earlier releases'.",
  [{"url": "https://raw.githubusercontent.com/neelnanda-io/nocot-bench/b5caf23edd982653099d5dcce84e7638852a2955/scores_all.csv", "detail": "min -23.12, max 159.04"}],
  ["main.tex:134", "C9"], "Verified", "Write 'the range of the 21 earlier releases (68.33-159.04)'.")

f("note", "clem is described as evaluating 'pretrained models'",
  "clembench evaluates chat-optimized (instruction-tuned) LLMs, mostly in self-play with some mixed pairs; it reports no measured human baseline ('We will test human abilities to play this game').",
  [{"url": "https://ar5iv.labs.arxiv.org/html/2305.13455", "detail": "Taboo game design; self-play; no human baseline"}],
  ["main.tex:46"], "Read", "Write 'chat-optimized models'.")

f("note", "film: the cited page supports co-direction only",
  "The ironmaiden.com page (18 Nov 2026) calls it a music video 'co-directed by Bruce and Leo Liberti'. The 427.708-second duration and section timings in main.tex:297 are not in the cited page (they are not attributed to it).",
  [{"url": "https://www.ironmaiden.com/bruce-announces-new-album-psychogod-coming-march-2027/", "detail": "credit line; no duration"}],
  ["main.tex:297", "C15"], "Verified", "Optionally say 'music video' instead of 'source film'.")

# ---------------- Job B: prior work the revision must cite ----------------
f("major", "The already-cited Taboo paper measured human guessers; the manuscript says nothing about it",
  "Candussio et al. (2026) report that 8 human annotators identified the target in 30.77% of model-written Taboo descriptions, guessed human-written descriptions at 95% (spontaneous) and 85% (deliberate), and conclude 'models remain substantially weaker than humans as guessers'. They also had Claude Sonnet-4.6 and Gemini-3.1 Pro descriptions guessed by a Google model (pass@10 25.0%/30.0%), i.e. cross-developer guessing. The manuscript cites the paper only for 'compliance and communication' and states that human readers remain untested.",
  [{"url": "https://arxiv.org/html/2607.00601", "detail": "human guessing phase; 'annotators correctly identified the target in 30.77% of cases'"}],
  ["main.tex:46", "main.tex:180", "central-claim"], "Read",
  "Discuss in Related Work and Limits: existing human-vs-model evidence in forbidden-word games favours human guessers (with small open-weight guessers, Italian).")

f("major", "Missing: zero-shot cross-developer decoding of human-hard compressed text with a human comparison (BabelTele, 2026)",
  "Zhu et al. (2026) show that text compressed by one LLM into a non-standard, symbol-heavy form ('BabelTele') is recovered zero-shot by readers from other developers (Gemini 3.1 Pro compressor to Qwen readers: 81-88% QA retention, Table 2), while 'Human readers show a QA accuracy drop on BabelTele inputs' (human numbers only in a figure). This partly pre-empts any general claim that models, out of the box and across developers, recover content from messages humans struggle to read. It differs from the paper in vocabulary (unrestricted, multilingual, symbols) and task (QA on passages).",
  [{"url": "https://arxiv.org/abs/2606.19857", "detail": "abstract"}, {"url": "https://arxiv.org/html/2606.19857", "detail": "Sec. 4.2, 4.4, Table 2, App. E.1"}],
  ["novelty", "central-claim", "Discussion"], "Read",
  "Cite as the nearest prior result; restrict the novelty claim to fixed tiny allowed-word lists with an erasure control.")

f("major", "Missing: a human baseline on decoding model-invented compact/covert messages (Carmeli et al., 2026) - humans matched the model average",
  "Carmeli et al. (2026), referential game, GPT-4o sender, no shared language: human receivers (n=15) scored 0.85/0.43/0.31 (natural/efficient/covert) versus a four-model average of 0.80/0.47/0.33; the same-model GPT receiver scored 0.97/0.71/0.53; cross-family receivers ranged 0.12-0.42 on covert messages. This is the closest existing human-vs-model measurement on model-written compressed messages, and it does not show models outreading people except for the sender's own model.",
  [{"url": "https://arxiv.org/html/2601.20641v1", "detail": "Table 4; fetched twice"}, {"url": "https://arxiv.org/abs/2601.20641", "detail": "abstract"}],
  ["central-claim", "Discussion", "Limits and implications", "C6"], "Read",
  "Cite in the oversight discussion; do not state or imply that people cannot use such messages without a human study.")

f("major", "Missing: human-vs-LLM results in restricted-channel guessing games (Concept, Decrypto)",
  "Concept (Gevers & Daelemans 2025): guessing a concept from human-placed markers on a fixed board of 118 icons; human guessers in Board Game Arena logs found 92-93%, best LLM 39% (Llama-3.3-70B; LLMs only guess; humans had feedback). Decrypto (Lupu, Willi, Foerster, ICML 2026): in 10 human games humans had 11 miscommunications; LLM decoders replacing the human decoder had 12.67-20. Together with the Taboo paper, published comparisons in these games favour human readers, though with older models and different protocols.",
  [{"url": "https://arxiv.org/html/2510.13271v2", "detail": "92%/93% vs 0.3924"}, {"url": "https://arxiv.org/html/2506.20664v1", "detail": "Table 1"}],
  ["central-claim", "Related work", "Limits and implications"], "Read",
  "Cite both; state that existing human data in related games point the other way from 'models read what humans cannot'.")

f("minor", "Subliminal learning must be characterised correctly if cited: it needs a shared base model",
  "Cloud et al. (preprint 2025; Nature 652:615-621, 2026): 'we do not observe the effect when the teacher and student have different base models'; GPT-4.1 and GPT-4o transmit to each other because they share an initialization; mismatched families do not reliably; a prompted LLM classifier detects nothing (47.5-53.3%). Follow-ups: Schrodi et al. (ICLR 2026) locate transfer in a few divergence tokens; Nief et al. (2026) argue it is a LoRA artifact, with their own note that some claims are being revised. The paper's cross-developer success is therefore a contrast case (shared semantics), not an instance of subliminal signals.",
  [{"url": "https://arxiv.org/abs/2507.14805", "detail": "abstract sentence"}, {"url": "https://arxiv.org/html/2507.14805", "detail": "Sec. 5.1, Table 5"}, {"url": "https://www.natureasia.com/en/info/press-releases/detail/9302", "detail": "Nature citation"}],
  ["Discussion"], "Read", "Cite the Nature version; describe the same-base-model requirement.")

f("note", "Nearest design precedents to cite: NSM explications scored by other-developer models; degraded-text recovery",
  "Baartmans et al. (2025) have LLMs write explications in semantic primes and score them by how much a grader LLM from another developer (Llama, Mistral, Gemma) raises the probability of the masked word (substitutability); no human recovery test. Lupyan & Yang (2026) show reasoning LLMs recover meaning when content words are replaced by nonce words or 'BLANK' with function words kept (similarity .59 vs .43 baseline), without a human head-to-head. Sendyka et al. (2025) show recovery from text 'unintelligible to human readers' disappears for post-cutoff tasks (memorisation), relevant to famous targets (Curie, three-body problem).",
  [{"url": "https://arxiv.org/html/2505.11764v3", "detail": "substitutability metric"}, {"url": "https://arxiv.org/html/2602.23928", "detail": "BLANKs variant; no human test"}, {"url": "https://arxiv.org/abs/2505.23598", "detail": "post-cutoff tasks"}],
  ["Related work", "C2", "C14"], "Read", "Cite; relate partial-mask results to Lupyan & Yang and familiarity to Sendyka et al.")

f("note", "No prior work found that reports the main finding in its specific form",
  "52 web searches and 127 fetches (sources.jsonl) found no 2025-2026 study reporting zero-shot, single-guess, no-feedback recovery of specific targets (statements, strings) through a fixed tiny allowed-word list across developers, with a within-clue word-erasure control. Closest: BabelTele (cross-developer, unrestricted compressed text), Carmeli et al. (model-invented protocols, mostly no cross-family success without shared language), Candussio et al. (Taboo, cross-developer guessing), Baartmans et al. (NSM primes, model grader). Absence in search is not proof of absence; arXiv/ACL full-text search was not available.",
  [{"path": "sources.jsonl", "detail": "search log (tool=WebSearch)"}],
  ["novelty"], "Inferred", "Keep a narrow novelty claim and cite the near neighbours above.")

with open(sys.argv[1], "w", encoding="utf-8") as fh:
    json.dump(F, fh, ensure_ascii=False, indent=2)
print(len(F), "findings")
