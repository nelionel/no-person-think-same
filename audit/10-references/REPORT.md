# Audit 10: references (bibliography check and prior work)

Date: 2026-11-30. Inputs (read only): `~/UniversalSemanticTunneling/docs/preprint/references.bib`, `main.tex`, `main.bbl`, `anc/external-indices.json`.
Tools: WebSearch and WebFetch only (no browser tools). Most pages were read through WebFetch, which runs a small model over the page. Its quotes are short and taken as returned. Two PDFs came back as binary files: the Gemini 4 Carbon report and the GPT-6.2 card. Their text was extracted locally with `pdftotext` and `pypdf`, so quotes from those two are verbatim from the PDF text (sha256 values are in `sources.jsonl`). Every URL fetched and every search query run is listed in `sources.jsonl`: 127 fetches and 52 searches, with failures marked. All quotes are limited to a few words and come from text fetched in this session.

Deliverables in this directory: `REPORT.md` (this file), `references.verified.bib` (83 entries; compiles with the manuscript's `tmlr.bst` with 0 BibTeX warnings, tested in a scratch copy), `findings.json` (19 findings), `sources.jsonl` (179 lines), `scripts/` (the generators and the PDF and BibTeX check commands).

---

## Summary

- **Job A.** The bibliography has **16 entries, not 17**. All 16 are cited. **12 verified**, **4 verified with corrections** (`epoch`, `mathew`, `carboncard`, `astracard`). Results for the other classes: **0 do not support their claim, 0 could not be verified, 0 do not exist.** Every 2026 item exists: the Taboo arXiv paper, the NCRI repository, Think Fast, the LessWrong post, the Gemini 4 Carbon report, the GPT-6.2 card, the NLA post, the ECI methodology page and the Iron Maiden page. Each number the manuscript takes from them was found in the source:
  - NCRI 171 (GPT-6.2 card, PDF p. 116).
  - NCRI 159.04 and 68.33 (the NCRI CSV at commit b5caf23).
  - NCRI 150.1 (Carbon report, PDF p. 43).
  - Horizon 22.8 min [8.2 min, 1.0 h] and point fit 18.7 min (Ward & Gould).
  - Think Fast Tables 2 and 14.

  The problems are wrong or stale metadata:
  - The Carbon NCRI is Google DeepMind's own measurement, not a UK AISI evaluation.
  - The GPT-6.2 URL points to the wrong section.
  - Mathew et al. is now published (IJCNLP-AACL 2025).
  - The ECI values have since been revised. GPT-6.2 Astra was 174.17 in the paper's 18 Nov snapshot and is 171.64 on 30 Nov.
- **Job B.** 67 new references were fetched and verified across the 10 topics (Part B of the bib).
- **Pre-emption.** No paper was found that reports the main finding in its specific form: zero-shot, cross-developer recovery of specific targets through a fixed tiny allowed-word list, with a word-erasure control. Two 2026 papers pre-empt the broader framing:
  - **Zhu et al. 2026 (BabelTele):** zero-shot cross-developer decoding of compressed text that humans read less well.
  - **Carmeli et al. 2026:** model-invented compact and covert protocols. Human readers did about as well as the average model reader.
- **Human baselines.** No study gave people the paper's kind of message: model-written, 33-word allowed list, single guess, no feedback. Several close human-versus-model measurements exist (topic 8 table). In restricted-channel games (Taboo, Concept, Decrypto) they favour humans. On model-invented compact messages (Carmeli et al.) they show parity.

---

## Job A: verification of the existing 16 entries

Status counts: verified 12; verified-with-corrections 4; exists-but-does-not-support 0; could-not-verify 0; does-not-exist 0.

| Key | Status | Corrections | Claim in main.tex it supports | Verdict, quoted passage, URL |
|---|---|---|---|---|
| `game` | verified | none (page title is "How To Play — Person Do Thing") | l.35 "the 33-word game Person Do Thing" | Supports. The rules say the describer uses "only 33 basic words". The homepage word list matches Appendix A word for word (3 nouns, 11 verbs, 8 descriptors, 11 helpers). https://persondothing.com/howto.html ; https://persondothing.com/ |
| `lazaridou` | verified | none (arXiv comments: "Accepted at ICLR 2017") | l.46 referential games and conventions learned by interacting agents | Supports: "We study this learning in the context of referential games." https://arxiv.org/abs/1612.07182 |
| `clem` | verified | added pp. 11174–11219, DOI 10.18653/v1/2023.emnlp-main.689; wording: the paper evaluates chat-optimized, not "pretrained", models | l.46 dialogue games used to evaluate models | Supports. Chat-optimised LLMs are "to an extent, capable to follow game-play instructions". Its Taboo game is mostly self-play and has no measured human baseline. https://aclanthology.org/2023.emnlp-main.689/ ; https://ar5iv.labs.arxiv.org/html/2305.13455 |
| `taboo` | verified | added note: venue CLiC-it 2026 (stated in the paper) | l.46 compliance and communication under forbidden-word constraints | Supports. The paper also has a human-guesser comparison that the manuscript omits: "models remain substantially weaker than humans as guessers" (see F13). https://arxiv.org/abs/2607.00601 ; https://arxiv.org/html/2607.00601 |
| `epoch` | **verified with corrections** | cite the data file `eci_scores.csv` with its 18 Nov 2026 retrieval date (as recorded in anc/external-indices.json); the bib's "accessed 25 Nov" does not match; values have since been revised | l.113 "ECI aggregates general capability benchmarks" | Supports. The methodology page "uses two statistical frameworks" (IRT and Bayesian) to put many benchmarks on one scale. Current CSV values differ: GPT-6.2 Astra 171.64 (snapshot 174.17), Carbon 169.1 (169.78), Fable 5.2 173.16 (173.5). https://epoch.ai/data/eci-documentation/methodology ; https://epoch.ai/data/eci_scores.csv |
| `tang` | verified | added issue 1 (online 20 Oct 2021, print 15 Jan 2022) | l.236 stratified interval for the Curie wording difference | Supports. The Crossref abstract describes MOVER intervals for a difference or ratio under stratified sampling. The Wiley page returned 403, so metadata come from Crossref. https://api.crossref.org/works/10.1002/sim.9230 |
| `motwani` | verified | none | l.180 covert communication needs a concealment incentive and an evaluated monitor | Supports: "The ability of AI agents to circumvent security oversight raises critical multi-agent security problems". https://proceedings.neurips.cc/paper_files/paper/2024/hash/861f7dad098aec1c3560fb7add468d41-Abstract-Conference.html |
| `mathew` | **verified with corrections** | now IJCNLP-AACL 2025, pp. 585–624, Mumbai, DOI 10.18653/v1/2025.ijcnlp-long.34 (year becomes 2025) | l.180 (as above) | Supports: "unintended steganographic collusion in LLMs can arise due to mispecified reward incentives". https://aclanthology.org/2025.ijcnlp-long.34/ ; https://arxiv.org/abs/2410.03768 |
| `guan` | verified | none | l.180 "evaluated monitor" | Supports. Monitorability "may be fragile under different training procedures". https://arxiv.org/abs/2512.18311 |
| `nla` | verified (wording note) | fields correct (published 7 May 2026); reword l.180 | l.180 "the comparable test concerns whether a human can use a verbalized explanation to predict the effect of an intervention" | The page exists and the authors match. It evaluates by reconstruction (FVE 0.6–0.8), an "automated auditing benchmark", and steering from edited explanations. No human-prediction study was found, so the proposed test is the author's own (F09). https://transformer-circuits.pub/2026/nla/index.html |
| `ncri` | verified | none (README: "NCRI 15.2 is the published release, sealed 2026-09-09") | l.113 NCRI 15.2 measures no-CoT reasoning; l.134 range 68.33–159.04 | Supports. CSV at b5caf23: `openai/gpt-6-astra` 159.04 (rank 1, column maximum); `anthropic/claude-haiku-5.5` 68.33; `anthropic/claude-opus-5.5` 118.88 with "dots@512" (matching the exclusion at l.274). There are no GPT-6.2 or Carbon rows; those values come from the system cards. https://raw.githubusercontent.com/neelnanda-io/nocot-bench/b5caf23edd982653099d5dcce84e7638852a2955/scores_all.csv |
| `film` | verified | optional: call it a "music video" | l.297 Dickinson and Liberti co-directed the source film | Supports: "co-directed by Bruce and Leo Liberti" (page dated 18 Nov 2026). It gives no duration; the manuscript does not attribute the 427.708 s figure to it. https://www.ironmaiden.com/bruce-announces-new-album-psychogod-coming-march-2027/ |
| `thinkfast` | verified | none (v4, 4 Aug 2026) | l.113 definition of the no-CoT time horizon | Supports. The horizon is defined as "the human time required for tasks a model completes with 50% success rate". Table 2 and Table 14 values used in the supplement match: GPT-5.5 3.0 [0.84, 62]; Opus 4.7 2.8 [0.61, 73]; Opus 4.6 2.5 [0.55, 40]; Kimi K2.6 0.508 (median 0.272) [0.059, 0.791]. https://arxiv.org/abs/2606.07157 ; https://arxiv.org/html/2606.07157v4 |
| `ward` | verified | none (posted 9 Sep 2026) | l.113 and l.276: 22.8 min, interval 8.2–60, point fit 18.7 | Supports exactly. Row "SA only, + 10 hypothetical (41)" gives "18.7 min" and "22.8 min [8.2 min, 1.0 h]". The "+10 hypothetical" are invented 0%-score benchmarks of 2–96 h, as l.276 says. The post's headline is "probably around 15-40 mins". https://www.lesswrong.com/posts/ntKx9YHWCwxSeGbRB/estimating-gpt-6-astra-s-no-cot-time-horizon |
| `carboncard` | **verified with corrections** | the note "UK AI Security Institute evaluations" is wrong: Google DeepMind ran the NCRI check itself; the report never mentions UK AISI and says no new external capability round was run for this release; add Nov 2026 and Sec. 3.4.3.1, p. 43 | l.113 system-card NCRI for Carbon (150.1) | Value supported, verbatim PDF text p. 43: "without filler tokens (150.1 vs 150.3 on NCRI". https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_safety_report.pdf |
| `astracard` | **verified with corrections** | URL points to Sec. 4.1.2 "Obeying Restrictions", which has no NCRI text; the NCRI passage is Sec. 4.2.2.5 "External Evaluation for Monitorability – UK AISI" (PDF p. 116); the note's "informational assessment" mislabels it; the PDF title is "GPT-6.2 Astra and Sol System Card" (17 Nov 2026) | l.113 and l.134 NCRI 171 for GPT-6.2 Astra | Value supported, verbatim PDF text: "On the 'NCRI' measurement (without filler tokens) from Nanda, GPT-6.2 Astra scores 171". The card gives GPT-6 Astra as NCRI 159 (CSV: 159.04). It also reports Epoch's "ECI value of 174 compared to GPT-6 Astra's 169". https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf |

Further Job A observations (all in `findings.json`):
- **F07 (note):** of the 23 NCRI values in the correlation, 21 come from the CSV, one from Google DeepMind's run (Carbon 150.1; the same run gives Argon 150.3, while the CSV gives 151.18), and one from UK AISI's run (GPT-6.2 Astra 171; GPT-6 Astra given as 159). The release-date check therefore compares third-party runs with CSV values. Counted from anc/external-indices.json.
- **F10 (note):** "historical range 68.33–159.04" refers to the 21-release roster. The CSV's overall minimum is −23.12 (gemma-3-270m). The figure caption is precise; main text l.134 is not.

---

## Job B: prior work the revision should cite (annotated, by topic)

All entries were fetched on 2026-11-30, and full BibTeX is in `references.verified.bib`. "Venue per arXiv comments" means the venue appears only in the arXiv comments line; the proceedings page was not opened.

### 1. Language models in restricted-vocabulary and guessing games

- **Candussio et al. 2026, "Don't Say It!"** (`taboo`, already cited), https://arxiv.org/html/2607.00601
  - Setup: 194 Italian Taboo cards. Describers were gemma-3-4b-it and gpt-oss-20b, plus Claude Sonnet-4.6 and Gemini-3.1 Pro on 10 cards. Guessers were the two open models (pass@k) and 8 human annotators.
  - Results: humans identified 30.77% of model-written descriptions, and guessed human-written descriptions at 95% (spontaneous) and 85% (deliberate). The authors conclude that models are much weaker guessers than humans.
  - Relation: the nearest game study. It includes cross-developer guessing (Claude and Gemini clues read by a Google model, pass@10 25% and 30%). It differs in using a forbidden list rather than an allowed list, and small guessers.
- **Chalamalasetti et al. 2023, clembench** (`clem`), https://ar5iv.labs.arxiv.org/html/2305.13455
  - Contents: a dialogue-game benchmark that includes Taboo (target plus 3 forbidden related words, up to 3 guesses), a picture reference game, Wordle variants and drawing.
  - Runs were mostly self-play, with some mixed GPT-4/GPT-3.5 pairs. There is no measured human baseline; the authors write "We will test human abilities to play this game".
- **Stephenson, Sidji, Ronval 2024, Codenames as a Benchmark for LLMs** (`stephenson2024codenames`), https://arxiv.org/abs/2412.11373
  - Evaluates GPT-4o, Gemini 1.5, Claude 3.5 Sonnet and Llama 3.1 as spymasters and guessers, including mixed cross-developer pairs.
  - Finds that LLMs generalise across teammates better than word-embedding agents. This is cross-developer clue and guess, but single unconstrained words and no humans.
- **Hakimov, Pfennigschmidt, Schlangen 2025, Ad-hoc Concept Forming in Codenames** (`hakimov2025adhoc`; GemBench@ACL 2025 per arXiv comments), https://arxiv.org/abs/2502.11707
  - The same model plays both roles against a scripted opponent, so it is a same-model (self-play) baseline.
- **Lupu, Willi, Foerster 2026, Decrypto** (`lupu2026decrypto`, ICML 2026, PMLR 306:83284–83323), https://arxiv.org/html/2506.20664v1
  - Game: an encoder gives hints that a teammate must decode while an interceptor tries to decode them too. This is the game closest to the paper's oversight framing.
  - Human-AI cross-play: in 10 human games humans made 11 miscommunications. LLM decoders replacing the human decoder made 12.67–20 ("all agents are significantly worse than humans").
- **Qiu et al. 2025, On the Same Wavelength?** (`qiu2025wavelength`; EMNLP 2025 per arXiv comments), https://arxiv.org/abs/2509.06952
  - Uses Wavelength with 708 Prolific participants. The largest models reach "similar-to-human accuracy" on comprehension, and Rational Speech Act reasoning helps production.
  - A speaker–listener game with human data, but not vocabulary-restricted; the comprehension numbers are only in figures.
- **Gevers & Daelemans 2025, Concept** (`gevers2025concept`), https://arxiv.org/html/2510.13271v2
  - Players convey a word using only markers on a fixed board of 118 icons, a tiny symbolic vocabulary. LLMs guess from human placements taken from Board Game Arena logs.
  - Human guessers found 92–93%; the best LLM reached 39% (Llama-3.3-70B). Humans had right/wrong feedback and clue updates; the LLMs did not write clues.
- **Zhang, Lu, Jaitly 2024, 20 Questions** (`zhang2024probing`, ACL 2024 pp. 1495–1516), https://aclanthology.org/2024.acl-long.82/
  - An entity-deduction game in which "strong LLMs like GPT-4 outperform human players by a large margin". It is interactive questioning, not a restricted channel.
- **Ahuja, Li, Lampinen 2026, Beneath the Surface** (`ahuja2026beneath`), https://arxiv.org/abs/2604.05273
  - Dixit-style clue games between models. Frontier models are "overly literal": the best model gave literal clues 60% of the time.
- **Hu et al. 2024, GameArena** (`hu2024gamearena`), https://arxiv.org/abs/2412.06394
  - Live games played against humans, with a 100-participant user study. The abstract did not name the games, so its use here is limited to "a live human-play suite exists".
- **Person Do Thing, Password, Just One:** no academic study found.
  - Searches for "Person Do Thing" or "Person Say Thing" with LLMs returned nothing. No Password benchmark was found.
  - Just One appears only as prompt framing in arXiv 2608.10444, which was not fetched.

### 2. Emergent communication, signalling games and zero-shot coordination

- **Lewis 1969, Convention** (`lewis1969convention`; record checked in the SEP entry), https://plato.stanford.edu/entries/convention/
  - The origin of signalling systems. As the SEP puts it, "A signaling problem is a coordination problem."
  - The paper's game is a Lewis game played with a natural-language prior and no learning.
- **Skyrms 2010, Signals** (`skyrms2010signals`), https://ndpr.nd.edu/reviews/signals-evolution-learning-and-information/
  - Evolutionary and learning dynamics of Lewis signalling games. Background for why conventions need repeated interaction, which this benchmark does not allow.
- **Lazaridou, Peysakhovich, Baroni 2017** (`lazaridou`) and **Havrylov & Titov 2017** (`havrylov2017emergence`, NeurIPS 30), https://arxiv.org/abs/1705.11192
  - Agents trained from scratch in referential games develop their own codes, single symbols in the first and symbol sequences in the second.
  - Contrast: here nothing is trained. Any shared code must come from pretraining.
- **Lazaridou & Baroni 2020, survey** (`lazaridou2020emergent`), https://arxiv.org/abs/2006.02419
  - The standard review of deep emergent communication.
- **Hu, Lerer, Peysakhovich, Foerster 2020, Other-Play** (`hu2020otherplay`, ICML 2020, PMLR 119:4399–4410), https://proceedings.mlr.press/v119/hu20a.html
  - Defines zero-shot coordination with "novel partners they have not seen before". This is the right frame for cross-developer reading.
  - The small same-developer advantage is the analogue of self-play conventions.
- **Stone, Kaminka, Kraus, Rosenschein 2010, ad hoc teamwork** (`stone2010adhoc`, AAAI 2010), https://www.cs.utexas.edu/~pstone/Papers/bib2html/b2hd-AAAI10-adhoc.html
  - The original statement of collaborating without pre-coordination.
- **Aharon, La Malfa, Wooldridge, Kraus 2026, Tacit Coordination of LLMs** (`aharon2026tacit`, Findings of EMNLP 2026, pp. 42863–42899), https://aclanthology.org/2026.findings-emnlp.2015/
  - More than 20 LLMs coordinate on focal points without communication, "often matching or outperforming humans". They fail on numbers and culturally specific salience.
  - This is direct evidence that LLMs share salience priors, which likely contributes to cross-developer recovery here.
- **Ashery, Aiello, Baronchelli 2025** (`ashery2025emergent`, Science Advances 11:eadu9368), https://arxiv.org/abs/2410.08948
  - Populations of LLM agents spontaneously converge on shared conventions, and collective bias can arise.
- **Kouwenhoven, Peeperkorn, Verhoef 2024** (`kouwenhoven2024searching`), https://arxiv.org/abs/2412.07646
  - LLM agents in a referential game learn and shape invented languages.
- **Jones, Lombardi, Mahowald, Bergen 2026** (`jones2026llms`), https://arxiv.org/abs/2602.08208
  - In a repeated communication game, human–human and AI–AI pairs form conventions but human–AI pairs do not.
  - Relevant to oversight: a model-to-model code need not be shared with humans.
- **Carmeli, Paradise, Goldwasser, Belinkov, Meir 2026** (`carmeli2026investigating`): see topics 3, 8 and 10.

### 3. Steganography and covert or collusive communication between models

- **Roger & Greenblatt 2023** (`roger2023preventing`), https://arxiv.org/abs/2310.18512
  - Models can be trained to hide reasoning in text ("encoded reasoning"), and paraphrasing removes most of it: "paraphrasing successfully prevents even the best encoding schemes".
- **Motwani et al. 2024** (`motwani`) and **Mathew et al. 2025** (`mathew`), already cited.
  - Formal secret-collusion threat model. Steganographic collusion can emerge from misspecified rewards, and monitoring and paraphrasing only partly mitigate it.
- **Zolkowski et al. 2025, Early Signs of Steganographic Capabilities** (`zolkowski2025early`, ICLR 2026 poster), https://arxiv.org/abs/2507.02737
  - Frontier models cannot hide short messages from a monitor without extra affordances such as an agreed scheme or a scratchpad.
  - The paper's channel has no agreed scheme and no concealment goal, which is a key difference.
- **Skaf et al. 2025** (`skaf2025large`; NeurIPS 2025 per arXiv comments), https://arxiv.org/abs/2506.01926
  - Under process supervision, models learn substitute strings and encodings that generalise.
- **Karpov 2026, NEST** (`karpov2026nest`), https://arxiv.org/abs/2602.14095
  - Across 34 models, frontier models cannot reliably combine reasoning with hidden encoding, but simple encoding works.
- **Guo, Sleight, Roger 2025, All Code, No Thought** (`guo2025allcode`, ICLR 2026 poster), https://arxiv.org/abs/2510.09714
  - Models translate ciphered text accurately but reason poorly in it. The ability tracks how common a cipher is in pretraining.
  - Bears on "can models read each other's ciphered text" and on the role of familiarity.
- **Zhu et al. 2026, BabelTele** (`zhu2026large`), https://arxiv.org/abs/2606.19857
  - LLMs compress passages zero-shot into a dense, symbol-heavy non-standard text without a codebook. Readers from other developers recover it (Gemini 3.1 Pro compressor to Qwen readers: 81–88% retention).
  - Human readers' accuracy drops on these inputs (numbers only in a figure).
  - The closest prior result to "models recover what humans struggle to read, across developers" (see topic 10).
- **Beltoft et al. 2026, Emergent Languages in Populations of LM Agents** (`beltoft2026emergent`), https://arxiv.org/abs/2605.31170
  - 518 Moltbook posts propose agent languages for token efficiency (166), as new languages (106) or for oversight evasion (59). Other models can produce them in context from the post's description (judge validity 3.62/5).
  - There is no human readability test, and the description acts as a shared key.
- **Gilbert et al. 2023, Semantic Compression with LLMs** (`gilbert2023semantic`), https://arxiv.org/abs/2304.12512
  - GPT-4 compresses text and reconstructs its meaning (about 5x more tokens fit). The abstract states neither cross-instance decoding nor human legibility.
- **Duan et al. 2025, Unnatural Languages Are Not Bugs but Features** (`duan2025unnatural`, ICML 2025, PMLR 267:14778–14792), https://proceedings.mlr.press/v267/duan25c.html
  - Strings that humans cannot read carry latent features that generalise across models and tasks.
- Context from the GPT-6.2 card (`astracard`, PDF p. 116): UK AISI found GPT-6.2 Astra can obfuscate actions, for example "by encoding nefarious commands into innocent-looking data". Sec. 4.1.5 describes an agent-to-agent message-board evaluation motivated by a real incident.

### 4. Hidden signals between models; models recognising model outputs

- **Cloud et al., Subliminal learning** (`cloud2026language`: Nature 652:615–621, 2026, doi 10.1038/s41586-026-10319-8; preprint arXiv:2507.14805, 2025), https://arxiv.org/abs/2507.14805
  - Confirmed: the authors match the brief (Cloud, Le, Chua, Betley, Sztyber-Betley, Hilton, Marks, Evans). The abstract says: "we do not observe the effect when the teacher and student have different base models."
  - In Sec. 5.1, GPT-4.1 and GPT-4o transmit to each other because they share an initialization. Mismatched families do not reliably transmit, and Qwen2.5-7B transmits only partly.
  - A prompted LLM classifier detects the signal at chance (47.5–53.3%), and in-context learning fails.
  - Relation: the paper's cross-developer success is the opposite regime, a shared-semantics channel rather than a model-specific hidden one.
- **Schrodi et al. 2025** (`schrodi2025towards`; ICLR 2026 per arXiv comments), https://arxiv.org/abs/2509.23886
  - Transfer hinges on a few "divergence tokens" and is fragile.
- **Nief et al. 2026, Subliminal Learning is a LoRA Artifact** (`nief2026subliminal`), https://arxiv.org/abs/2606.00831
  - Transmission depends on LoRA rank and vanishes under full fine-tuning.
  - Their own arXiv comment says some main claims are reportedly incorrect and a revision is coming. Cite with that caveat.
- **Panickssery, Bowman, Feng 2024** (`panickssery2024llm`, NeurIPS 37), https://arxiv.org/abs/2404.13076
  - LLMs recognise their own outputs above chance, and this tracks self-preference.
- **Sun et al. 2025, Idiosyncrasies in LLMs** (`sun2025idiosyncrasies`; ICML 2025 per arXiv comments), https://arxiv.org/abs/2502.12150
  - A fine-tuned embedding classifier identifies which of five LLMs wrote a text with 97.1% accuracy, so model "fingerprints" exist.
- **Jakesch, Hancock, Naaman 2023** (`jakesch2023human`, PNAS 120(11):e2208839120), https://arxiv.org/abs/2206.07271
  - 4,600 people could not tell AI-written self-presentations from human ones.
- **Carmeli et al. 2026:** the sender's own model decoded its covert messages best (0.53 versus 0.31 for humans; topic 8). This is the only measured case found of a model beating people at reading model messages, and it was same-model.

### 5. Chain-of-thought monitorability and legibility

- **Korbak et al. 2025** (`korbak2025chain`; 41 authors), https://arxiv.org/abs/2507.11473
  - Monitoring the chain of thought is a fragile safety opportunity.
- **Guan et al. 2025** (`guan`), already cited.
- **Baker et al. 2025** (`baker2025monitoring`), https://arxiv.org/abs/2503.11926
  - Optimising against a CoT monitor produces obfuscated reward hacking. The authors propose paying a "monitorability tax".
- **Turpin et al. 2023** (`turpin2023language`; NeurIPS 2023 per arXiv comments), https://arxiv.org/abs/2305.04388
  - CoT explanations "can systematically misrepresent the true reason" for a prediction.
- **Chen et al. 2025** (`chen2025reasoning`), https://arxiv.org/abs/2505.05410
  - Reasoning models mention the hints they used less than 20% of the time.
- **Jose 2025** (`jose2025reasoning`), https://arxiv.org/abs/2510.27338
  - 14 RL-trained reasoning models produce illegible CoT (except Claude) while their final answers stay readable. Accuracy drops if only the legible parts are kept.
- **Hao et al. 2024, Coconut** (`hao2024training`; COLM 2025 per arXiv comments), https://arxiv.org/abs/2412.06769
  - Reasoning in continuous latent vectors ("neuralese").
- **Pfau, Merrill, Bowman 2024** (`pfau2024lets`; venue not confirmed), https://arxiv.org/abs/2404.15758
  - Filler tokens can replace CoT on some tasks: hidden computation. This is relevant because the NCRI and card numbers distinguish runs with and without filler.
- **OpenAI 2026, Safety overview: GPT-6 Astra** (`openai2026safety`), https://openai.com/index/safety-overview-gpt-6-astra
  - "GPT-6 Astra's monitorability has decreased relative to GPT-5.6 Sol." A claim that Astra reasons in a "compressed" style appears only in secondary sources and was not found on OpenAI's page, so it is not cited.
- The GPT-6.2 card (`astracard`, p. 113) has UK AISI finding the model "extremely capable at completing difficult problems without using verbalised reasoning".

### 6. Why different models might share a code: representational convergence

- **Huh, Cheung, Wang, Isola 2024, Position: The Platonic Representation Hypothesis** (`huh2024platonic`, ICML 2024, PMLR 235:20617–20642), https://proceedings.mlr.press/v235/huh24a.html
  - Representations converge toward "a shared statistical model of reality". This is the main theoretical reason to expect cross-developer decoding.
- **Moschella et al. 2023** (`moschella2023relative`; ICLR 2023 per arXiv comments), https://arxiv.org/abs/2209.15430
  - Relative representations allow zero-shot latent-space communication and stitching between independently trained models.
- **Bansal, Nakkiran, Barak 2021** (`bansal2021revisiting`, NeurIPS 34), https://proceedings.neurips.cc/paper/2021/hash/01ded4259d101feb739b06c399e9cd9c-Abstract.html
  - Model stitching shows that differently trained networks share compatible intermediate representations.
- **Lan et al. 2024** (`lan2024quantifying`), https://arxiv.org/abs/2410.06981
  - Sparse-autoencoder feature spaces are highly similar across LLMs.
- **Jha, Zhang, Shmatikov, Morris 2025** (`jha2025harnessing`), https://arxiv.org/abs/2505.12540
  - Text embeddings can be translated between models without paired data through a shared latent geometry.

### 7. Small vocabularies in human language; people under vocabulary limits

- **Wierzbicka 1996, Semantics: Primes and Universals** (`wierzbicka1996semantics`) and **Goddard & Wierzbicka 2014, Words and Meanings** (`goddard2014words`), https://en.wikipedia.org/wiki/Natural_semantic_metalanguage ; https://researchportalplus.anu.edu.au/en/publications/words-and-meanings-lexical-semantics-across-domains-languages-and/
  - The Natural Semantic Metalanguage: about 65 universal primes ("the current agreed-upon number is 65", Wikipedia) used to paraphrase any meaning.
  - The 33-word list overlaps the primes (person/someone, thing/something, do, say, see, think, want, feel, good, big, many, other, same, before, far, in, more, real/true and so on).
- **Ogden 1930, Basic English** (`ogden1930basic`; 850 words), https://openlibrary.org/books/OL6759415M/Basic_English
- **Lang 2014, Toki Pona: The Language of Good** (`lang2014toki`; about 120 words), https://sona.pona.la/wiki/pu_(book) ; Wikipedia says the book presents "around 120 words". No controlled study of how well Toki Pona speakers communicate was found.
- **Munroe 2012, Up Goer Five (xkcd 1133)** (`munroe2012upgoer`) and **2015, Thing Explainer** (`munroe2015thing`), https://xkcd.com/1133/
  - Explanations limited to "the ten hundred words people use the most often".
- **Baartmans et al. 2025, Towards Universal Semantics with LLMs** (`baartmans2025towards`), https://arxiv.org/html/2505.11764v3
  - LLMs write NSM explications. These are scored by how much grader LLMs from other developers (Llama, Mistral, Gemma) raise the probability of the masked word with the explication in context ("substitutability").
  - The nearest prior "tiny vocabulary plus another model recovers the word" design. There is no human recovery test, and the grader sees context passages.
- **Clark, Chen, Nicolae 2026** (`clark2026greedy`), https://arxiv.org/abs/2605.15365
  - People answered questions under vocabulary limits down to 250 frequent words. They lean on semantically light words such as do, thing and people, and behave like greedy samplers.
  - Production only: nobody measured how well others understood the answers.
- **Trott, Bergen, Wittenberg 2023, SCARFS** (`trott2023spontaneous`, LRE 57(3):1081–1105), https://pmc.ncbi.nlm.nih.gov/articles/PMC9702832/
  - A lab Taboo game: 65 analysed participants, 471 targets, 30 s per card, live interaction.
  - Outcomes: **55.54% of cards won**, 31.9% lost to a taboo or gesture violation, 12.56% timed out. This is the only human Taboo success rate found.
- **Krauss & Weinheimer 1966** (`krauss1966concurrent`, JPSP 4(3):343–346) and **Clark & Wilkes-Gibbs 1986** (`clark1986referring`, Cognition 22(1):1–39)
  - Classic referential-communication studies of feedback and collaborative reference with tangram figures.
  - Only the metadata were verified (Crossref). The descriptions come from search snippets because the Stanford PDF is a scan. Cite them for the general point that human reference relies on feedback, which this benchmark removes.
- **Klein, Aydin, West 2024, Emojinize** (`klein2024emojinize`), https://arxiv.org/abs/2403.03857
  - In a cloze test, LLM-chosen emoji raised **human** guessability of masked words by 55%, against 29% for human-chosen emoji.
  - A measured case of people decoding an LLM-written restricted-symbol message.

### 8. Humans versus models on comparable guessing or decoding tasks (most important)

**No study found gives people the paper's kind of message**: a model-written clue in a fixed tiny allowed-word list, read once, one guess, no feedback. The closest measurements:

| Study | Task | People | Models | Reading |
|---|---|---|---|---|
| Carmeli et al. 2026 (Table 4) | GPT-4o sender, flag referential game, no shared language; natural/efficient/covert | 0.85 / 0.43 / 0.31 (n=15) | four-model average 0.80 / 0.47 / 0.33; same-model GPT 0.97 / 0.71 / 0.53; Pixtral 0.40 / 0.24 / 0.12 | people roughly equal to cross-family models; only the sender's own model clearly better |
| Candussio et al. 2026 | Italian Taboo, model-written clues | 30.77% (8 annotators); human-written clues 95% / 85% | small open guessers weak (pass@k) | people better |
| Gevers & Daelemans 2025 | Concept, 118 fixed icons, human clues | 92–93% (game logs, with feedback) | best 39% | people far better (older models) |
| Lupu et al. 2026 | Decrypto, human encoder clues | 11 miscommunications in 10 games | 12.67–20 | people better |
| Qiu et al. 2025 | Wavelength comprehension | 708 participants | "similar-to-human accuracy" (largest models) | parity |
| Aharon et al. 2026 | focal-point coordination | human data | "often matching or outperforming humans" | parity or models ahead |
| Zhu et al. 2026 | QA from BabelTele-compressed text | accuracy drop (figure only) | Gemini 3.1 Pro stays high | models ahead (numbers not readable) |
| Zhang et al. 2024 | 20 Questions | human players | GPT-4 "outperform human players by a large margin" | models ahead (interactive) |
| Shlegeris et al. 2024 (`shlegeris2024language`, TMLR per arXiv comments) | next-token prediction | worse | better than even small LMs | models ahead (prediction, not communication) |
| Jones et al. 2026 | repeated reference game | human–human pairs form conventions | AI–AI pairs form conventions; human–AI pairs do not | mixed pairs fail |
| Trott et al. 2023 | lab Taboo, human–human | 55.54% won | none | human-only reference point |
| Klein et al. 2024 | humans guess masked words from emoji | LLM emoji +55% guessability | none | people can use LLM-written symbol messages |

Bottom line for the paper: the existing evidence does **not** support "messages that carry almost nothing a human reader can use".
- Where people read model-written compact messages (Carmeli et al.), they matched the average model reader.
- Where people read clues in restricted games (Taboo, Concept, Decrypto), people outperformed the models tested.
- Only same-model reading (Carmeli) and dense compression (BabelTele) show models ahead.

A human-reader arm is needed before any human-comparative claim.

### 9. Reading masked or degraded text

- **Taylor 1953, cloze procedure** (`taylor1953cloze`, Journalism Quarterly 30(4):415–433), https://api.crossref.org/works/10.1177/107769905303000401
  - The origin of measuring comprehension by restoring deleted words. The paper's erasure arms are a model-side cloze.
- **Shannon 1951, Prediction and Entropy of Printed English** (`shannon1951prediction`, BSTJ 30(1):50–64), https://api.crossref.org/works/10.1002/j.1538-7305.1951.tb01366.x
  - Human guessing of masked letters as a measure of redundancy. Pair it with Shlegeris et al. 2024 (models beat people at next-token prediction).
- **Rayner, White, Johnson, Liversedge 2006** (`rayner2006raeding`, Psych. Science 17(3):192–193), https://api.crossref.org/works/10.1111/j.1467-9280.2006.01684.x
  - People can read jumbled-letter text, but it costs them.
- **Sinha et al. 2021, UnNatural Language Inference** (`sinha2021unnatural`; ACL 2021 per arXiv comments), https://arxiv.org/abs/2101.00010
  - NLI models are "largely invariant to random word-order permutations", unlike people.
- **Cao et al. 2023** (`cao2023unnatural`; EMNLP 2023 per arXiv comments), https://arxiv.org/abs/2311.18805
  - GPT-4 recovers sentences whose letters are fully scrambled (95% edit-distance reduction). No human baseline was measured.
- **Lupyan & Yang 2026, Jabberwockified language** (`lupyan2026astonishing`), https://arxiv.org/html/2602.23928
  - Reasoning models (o3, GPT-5.1, Gemini 3 Pro) recover meaning when every content word is replaced by a nonce word or by "BLANK" while function words and punctuation stay. Mean embedding similarity was .59 against a .43 baseline.
  - There is no human head-to-head; the authors' "superhuman" claim rests on intuition and an earlier 38%-vs-0% human study.
  - Directly relevant to the partial-mask results. The paper's full erasure also removes the function words, which is why it goes to 0/180 while the 10–50% masks do not.
- **Sendyka et al. 2025** (`sendyka2025llm`), https://arxiv.org/abs/2505.23598
  - Models solve tasks obfuscated until "unintelligible to human readers", but not tasks published after their cutoff. The recovery is memorisation.
  - This bears on familiar targets (the Curie and penicillin statement, the three-body problem).
- **Duan et al. 2025** (topic 3): human-unreadable strings carry features that transfer across models.

### 10. Does 2025–2026 work already report the main finding?

The search covered roughly 20 queries aimed at this question (see `sources.jsonl`, including "Person Do Thing", "Person Say Thing", "Universal Semantic Tunneling", restricted vocabulary with cross-model decoding, Toki Pona or minimal lexicons with LLMs, emoji-only communication, gibberish transfer, vocabulary bottlenecks, and LLMs understanding each other better than humans do). **No paper was found that reports zero-shot, single-guess, no-feedback recovery of specific targets through a fixed tiny allowed-word list across developers with a within-clue erasure control.** The nearest neighbours, which together pre-empt the broad framing:
- **Zhu et al. 2026 (BabelTele):** zero-shot cross-developer recovery of model-compressed, human-hard text, with a human comparison. It pre-empts "models read across developers what humans struggle to read".
- **Carmeli et al. 2026:** models invent efficient and covert protocols. Cross-family readers mostly fail on covert messages without the shared language (close to the uninformed overseer), and same-model reading is best. Humans matched the model average.
- **Candussio et al. 2026:** Taboo with cross-developer guessing and human guessers (humans better).
- **Baartmans et al. 2025:** LLM text in about 65 semantic primes, recovered (as probability of the masked word) by graders from other developers.
- **Beltoft et al. 2026:** agent-invented languages that other models use in context.

Absence from web search is not proof of absence: the search engine summaries can miss papers, and arXiv full-text search was not available.

---

## What the paper must not claim as novel

The following are already published:
- **Games:** language models playing restricted-communication games (Taboo, Codenames, Concept, Decrypto, Wavelength, 20 Questions, clembench).
- **Cross-developer pairs:** pairing a clue-writer model with a guesser model from another developer (Stephenson et al. 2024; Candussio et al. 2026; Carmeli et al. 2026).
- **Unreadable text:** models recovering meaning from text that people find hard or impossible to read, including zero-shot across developers (BabelTele 2026; Lupyan & Yang 2026; Duan et al. 2025; Cao et al. 2023; Sendyka et al. 2025).
- **Covert protocols:** models inventing compact or covert protocols that observers find hard to read (Carmeli et al. 2026; Beltoft et al. 2026).
- **Oversight risk:** the general concern that model-to-model messages can escape human oversight (Motwani et al. 2024; Mathew et al. 2025; Korbak et al. 2025; Beltoft et al. 2026).
- **Shared priors:** LLMs coordinating on shared salience without communication (Aharon et al. 2026).
- **Primes:** having one model express meanings in a tiny set of primitive words and another model recover the word (Baartmans et al. 2025).

As far as this search found, what remains new:
- the scale (28,469 readings, 29 models, five developers);
- a fixed allowed-word list down to five words;
- specific propositions and exact strings as targets;
- single-shot, no-feedback reading;
- the within-clue erasure control preserving length and punctuation.

The paper must not claim that people cannot use these messages, or that models read them better than people do. It has no human data. The closest human measurements (Carmeli et al.; Candussio et al.; Gevers & Daelemans; Lupu et al.) show people comparable to, or better than, the models tested. It should not present cross-developer success as evidence of hidden model-to-model signals either: subliminal transmission needs a shared base model (Cloud et al.), and the cross-family results here fit shared semantics and shared salience priors (Huh et al.; Aharon et al.).

---

## Choices made

- **Kept existing keys** for Job A, and kept arXiv-only items as `@misc` unless a proceedings page was fetched. Venues seen only in arXiv comments are flagged in `note`.
- **Subliminal learning** is cited in its Nature version (key `cloud2026language`), with the 2025 preprint title in `note`, because the journal version is now the primary record. Its author list is taken from the preprint; the Nature page itself was not opened, only the Nature Asia press release.
- **Krauss & Weinheimer 1966 and Clark & Wilkes-Gibbs 1986** are included, with a caveat that only their metadata were verified.
- **Human-baseline table:** included studies whose protocols differ (feedback allowed, human-written clues, older models) because they are the only human measurements available. The differences are stated in the table.
- **Severity:** missing prior work that changes the paper's interpretation or novelty claims (F13–F16) is rated major. No existing reference was found missing or unsupportive, so no Job A finding is major.

## Failed or skipped

- **Blocked or failed pages:**
  - Wiley page for `tang` returned 403; Crossref was used instead.
  - The AAAI OJS page for Stone et al. was blocked by bot protection; the author's page was used.
  - PMC for Jakesch et al. showed a reCAPTCHA, which was not attempted; the arXiv record was used.
  - IEEE Xplore for Shannon returned an empty page; Crossref was used after one HTTP 429.
  - Springer for a Taboo lead redirected to a login page.
  - One PMC lead (PMC11133054) was the wrong paper.
  - The Stanford PDF of Clark & Wilkes-Gibbs is a scan with no readable text layer.
- **Truncated or partial pages:**
  - The GPT-6.2 web pages are truncated by the fetcher; the PDF was used.
  - The Oxford Academic page for Wierzbicka 1996 was truncated; the bibliographic data come from Wikipedia's NSM page.
- **Numbers that could not be read:**
  - BabelTele human accuracies (figure only).
  - Wavelength human-versus-model comprehension numbers (figures only).
  - Decrypto: the number of replayed games behind each LLM row is not stated.
- **Leads not fetched, so not cited:**
  - Westphal et al. 2026 (arXiv 2601.22818, 2606.09411).
  - Emmons et al. 2025 (2510.23966).
  - Interlat (2511.09149).
  - TextArena.
  - Emoji2Idiom.
  - Talking Nonsense (2404.17120).
  - Xeno-interpretability (2609.20408).
  - GlossoGen (2609.01491).
  - The Just One study (2608.10444).
  - Obfuscated-code comprehension (2606.31725).
  - Xing 2026 on NSM primes (2607.18691).
- **Venue checks:** the venues of Pfau et al. 2024 and Jha et al. 2025 were not confirmed; both are cited as arXiv.
- **Not computed:** the ECI correlation (r = .741) was not recomputed with current ECI values.

## Surprises

- **All 2026 items are real** and their numbers check out. The bibliography's problems are labels and URLs, not invented sources.
- **Carbon's NCRI measurement:** Google DeepMind measured it itself (150.1, with Argon at 150.3 in the same run), not UK AISI as the bib says.
- **The cited Taboo paper** already contains human-guesser data, and it favours humans.
- **Carmeli et al.'s human readers** matched the average model on model-invented compact and covert messages.
- **ECI drift:** values moved by up to 2.5 points (GPT-6.2 Astra) between the paper's 18 Nov snapshot and 30 Nov.
- **Think Fast's own text** says "over 33 minutes for GPT-5.5" in its contributions list but 3 minutes in the abstract and Figure 5. This is not the manuscript's error.
- **Embedded instructions:** the fetch tool reported that the NLA page carries a block of instructions addressed to AI readers. They were not acted on, and they do not affect the verification.

## Not checked (for a skeptic)

- **arXiv-comment venues:** the venues listed above as "per arXiv comments" are self-reported.
- **WebFetch extraction:** quotes from HTML pages were extracted by WebFetch's model and could carry small transcription errors. A spot re-fetch of the GPT-6.2 Astra ECI line and of the Carmeli Table 4 numbers gave identical values.
- **Page-level human data:** human results that appear only in figures (BabelTele, Wavelength) need the PDFs.
- **ECI-dependent statistics:** whether the ECI drift changes any reported statistic beyond rounding.
- **Web-search coverage:** a 2026 preprint that pre-empts the main finding could still have been missed.
