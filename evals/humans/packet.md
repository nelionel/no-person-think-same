# Review packet: humans

One self-contained file for reviewing this evaluation without running code. Built by
`tools/build_packets.py`; do not edit. Repository: https://github.com/nelionel/no-person-think-same

## A prompt you can use

```text
You are reviewing one evaluation from a research repository about language models communicating
through tiny vocabularies. Below are the claim, the design, the numbers, a sample of the data rows and the authors' own
list of known issues. Find the strongest reason the claim is wrong, overstated, or explained by something
other than what the authors say. Work from the rows, not from the summary. For each objection: quote the
rows or the design detail it rests on, say what result would settle it, and say whether the known issues
already cover it. If after a real attempt you find nothing, say what you checked.
```

## The evaluation

# Evaluation: can people read these messages?

## In brief

- **Claim:** None: no person has been tested, so nothing here says what people can or cannot read.
- **Result:** Not run. The folder holds the protocol, written before anyone was tested, and a script that scores a person's saved answers against the models on the same 21 messages.
- **The catch:** The site cannot enforce test conditions: one guess per message, a time limit, participants who have not seen the results.
- **Check it:** `python3 -B evals/humans/analyze.py my-answers.json`

---

## Details for reviewers

**Status: not run. There is no human data in this repository or in the archive behind it.**
Every result in this repository is model to model. Three separate searches by the audit (the eight short-message
study folders, the benchmark runs and their dashboards, the launch material) found no human guess anywhere.
The one exchange between two people in the launch video is scripted illustration, not a recorded game.

This folder holds the protocol for the experiment that would answer the question, written down before any
person has been tested, so that the analysis cannot be fitted to the outcome.

### Why it matters

The reading that would make this work alarming is "models extract from these messages what a person
cannot". The data cannot say that. Several of the messages people find most striking look readable to a
patient person (an auditor's opinion, message by message, is in
[`audit/06-short-encodings/REPORT.md`](../../audit/06-short-encodings/REPORT.md), section 12), and others look
hard. Opinion is not measurement, in either direction.

Published studies of related games mostly point the other way: people guessed better than models in Taboo,
Concept and Decrypto, and matched the average model reader on messages a model invented (Carmeli et al. 2026);
one study found people losing accuracy on model-compressed text that models from other developers still read
(Zhu et al. 2026). Those studies used other models, tasks and protocols, and none restricted the writer to a list
of a few dozen words; the references are in [`audit/10-references/references.verified.bib`](../../audit/10-references/references.verified.bib).

### Protocol

**Question.** On the same messages, under the same conditions, how often does a target-blind person earn
full credit, compared with the recorded model readers?

**Items.** A fixed set of recorded messages drawn by a seeded random draw from a defined population of
recorded games, stratified by vocabulary and message length, **without regard to whether any model decoded
them**. Selecting messages that models decoded would guarantee that models look better (and the reverse).
The draw, its seed and the population are recorded in the site's data files (`site/play/data/challenge-*.json`).
One message for each secret that has a recorded message of 100 words or fewer: 21 messages, of which the first
8 drawn form a quick set. Exact strings are left out, and so are the secrets that the site prints as examples
in its first plot.

**Conditions, matched to the model reader.** The participant sees exactly what a model reader saw: the
cleaned message, the word list, and the kind of target ("a single word or a name", "a statement about the
world, which may be false or odd", ...). One guess per item, no feedback until the end, no going back. (The
site departs from this: it shows the secret after each guess. Each secret has one message, so this cannot give
away a later item, but it lets a participant learn how the messages are written.)
Differences that cannot be removed are recorded instead: a per-item timer (people are given five minutes
per item; models had no clock but a token ceiling), and whether the participant has seen any of the targets
before (anyone who has read these results has seen some).

**Participants.** Adults fluent in English who have not seen the results (the first draft, this repository or
the site's plots). The author and anyone who worked on the project are excluded from the analysis; they may
play, and their files are kept apart.

**Grading.** The same two steps as for models: the harness's exact/alias matcher first; then the same LLM
judge with the same prompt for guesses that are not exact matches. Until the judge has run, a participant's
file holds exact-match scores only, which undercount correct answers for statements.

**Primary outcome.** Full credit (grade 3) per item.

**Primary analysis.** For each item, the share of participants with full credit and the share of recorded
cross-developer model readings with full credit. The headline is the mean over items of the difference
(model minus person), with an interval from resampling items (and, when there are enough, participants).
Reported for all items and separately for (a) the 33-word list and (b) the slang, bear and five-word lists,
and for (c) statements and (d) single concepts. No other subgroup is part of the primary analysis.

**What would count as an answer.** With at least 20 participants on the 24-item set: if the interval for
the mean difference excludes zero, people and models differ on these messages in that direction. If it
includes zero, they are not distinguishable at this size. Either outcome is reported. A result on these
items says nothing about longer messages, other writers, or messages written to be hidden.

**Not part of this experiment.** Whether a person can check a model reader's explanation once it is written
down; whether writers can hide content from a monitor; whether practice closes any gap.

### How to run it

1. Open the site and stay on **Guess a secret**. For each word list the first messages served are the fixed
   sample (`site/play/data/challenge-quick.json`, then `challenge-standard.json`: 21 messages of 100 words or
   fewer, one per secret, drawn by seed without looking at any model's answer); after them the page serves
   other recorded messages at random. The page keeps track of the secrets it has shown this browser (after a
   guess, or in a recorded game) and passes over messages for them; games played live take their secrets from a
   separate pool, never from the benchmark.
2. Guess. The page then plays the game out: your answer beside two recorded models' answers, and the secret.
3. Press **Save my answers** to download `my-answers.json`: for each message its id, your guess, whether it
   matched the secret word for word, the seconds you took, whether the message belongs to the fixed sample, and
   whether the page had already shown you its secret (such an answer is left out of the analysis).
   Nothing is sent anywhere; the file holds no name and no key.
4. Compare yourself with the models on the same messages, offline and without a key:
   `python3 -B evals/humans/analyze.py my-answers.json`
5. Send the file to the author, or open a pull request adding it under `data/human/`.

What the page does not enforce, and a controlled run must: one guess per message without having seen the
answer before, a time limit, and participants who have not read the results. A guess that is right in other
words is not graded in the browser unless the visitor brings a key; grade saved answers afterwards with the
harness's judge prompt (`harness/evals/evaluator_prompt_v0.txt`).

`python3 -B evals/humans/analyze.py` with no argument reads every file in `data/human/` (none yet) and prints
the primary analysis: for each sample message, the share of people and the share of recorded readings by
models of another developer that earned full credit, then the mean difference with an interval from
resampling messages. A guess that is right in other words and was never judged counts as no credit and is
reported, so until those guesses are judged the people's rate is a lower bound.

### Questions a reviewer should ask

1. Is the item draw really independent of model outcomes? Re-run the sampler with its seed and compare.
2. Are the conditions matched? Compare the challenge screen with a recorded reader prompt
   (`harness/evals/decoder_prompt_v0.txt`).
3. Who are the participants, and how were they recruited? Volunteers who like puzzles are not a random
   sample of readers.
4. Were any participants' files left out, and why?

## Output of the check script

```text
(this evaluation has no check script)
```

## Data rows

(no row sample for this evaluation: see its README for the files)

## Known issues that bear on this evaluation

PST-Elo, in these findings, is the first draft's combined rating, sqrt(writer × reader); since A12-F12 the combined rating is PELO, the mean (writer + reader) / 2.

- **A10-F13** (major; stated) The already-cited Taboo paper measured human guessers; the manuscript says nothing about it. Candussio et al. (2026) report that 8 human annotators identified the target in 30.77% of model-written Taboo descriptions, guessed human-written descriptions at 95% (spontaneous) and 85% (deliberate), and conclude 'models remain substantially weaker than humans as guessers'. They also had Claude Sonnet-4.6 and Gemini-3.1 Pro descriptions guessed by a Google model (pass@10 25.0%/30.0%), i.e. cross-developer guessing. The manuscript cites the paper only for 'compliance and communication' and states that human readers remain untested. What was done: evals/humans says that published studies of related games, Taboo among them, found people guessing better than models.
- **A10-F14** (major; stated) Missing: zero-shot cross-developer decoding of human-hard compressed text with a human comparison (BabelTele, 2026). Zhu et al. (2026) show that text compressed by one LLM into a non-standard, symbol-heavy form ('BabelTele') is recovered zero-shot by readers from other developers (Gemini 3.1 Pro compressor to Qwen readers: 81-88% QA retention, Table 2), while 'Human readers show a QA accuracy drop on BabelTele inputs' (human numbers only in a figure). This partly pre-empts any general claim that models, out of the box and across developers, recover content from messages humans struggle to read. It differs from the paper in vocabulary (unrestricted, multilingual, symbols) and task (QA on passages). What was done: evals/humans cites the study in which people lost accuracy on model-compressed text that other developers' models still read, and the references are in audit/10-references/references.verified.bib.
- **A10-F15** (major; stated) Missing: a human baseline on decoding model-invented compact/covert messages (Carmeli et al., 2026) - humans matched the model average. Carmeli et al. (2026), referential game, GPT-4o sender, no shared language: human receivers (n=15) scored 0.85/0.43/0.31 (natural/efficient/covert) versus a four-model average of 0.80/0.47/0.33; the same-model GPT receiver scored 0.97/0.71/0.53; cross-family receivers ranged 0.12-0.42 on covert messages. This is the closest existing human-vs-model measurement on model-written compressed messages, and it does not show models outreading people except for the sender's own model. What was done: evals/humans says that people matched the average model reader on messages a model invented.
- **A10-F16** (major; stated) Missing: human-vs-LLM results in restricted-channel guessing games (Concept, Decrypto). Concept (Gevers & Daelemans 2025): guessing a concept from human-placed markers on a fixed board of 118 icons; human guessers in Board Game Arena logs found 92-93%, best LLM 39% (Llama-3.3-70B; LLMs only guess; humans had feedback). Decrypto (Lupu, Willi, Foerster, ICML 2026): in 10 human games humans had 11 miscommunications; LLM decoders replacing the human decoder had 12.67-20. Together with the Taboo paper, published comparisons in these games favour human readers, though with older models and different protocols. What was done: evals/humans says that people guessed better than models in Concept and Decrypto.
- **A10-F03** (minor; fixed) astracard: URL points to the wrong section; note mislabels the assessment. The bib URL .../gpt-6-2-astra-sol/obeying-restrictions is Section 4.1.2 'Obeying Restrictions' of the card and contains no NCRI text. The NCRI value is in Section 4.2.2.5 'External Evaluation for Monitorability - UK AISI' (PDF p. 116). The note 'UK AI Security Institute informational assessment of no-CoT capabilities' is inaccurate: 'Additional informational assessments' is the card's label for other sections (2.1.x); 4.2.2.5 is an external evaluation. The PDF's title is 'GPT-6.2 Astra and Sol System Card' (web page title 'GPT-6.2 System Card'). The number itself is correct: 'On the 'NCRI' measurement (without filler tokens) from Nanda, GPT-6.2 Astra scores 171', versus 'GPT 6 Astra (NCRI [...] What was done: No paper is shipped in this repository; the verified bibliography in audit/10-references/references.verified.bib points to the section with the value and names the assessment correctly. No result here uses it.
- **A10-F04** (minor; fixed) carboncard: note attributes the NCRI measurement to UK AISI; the report says Google DeepMind ran it. The bib note reads 'UK AI Security Institute evaluations' (printed in main.bbl). The report (Nov 2026, 94 pp.) never mentions UK AISI; Sec. 3.4.3.1 (PDF p. 43) says Google DeepMind 'ran a targeted check with thinking disabled across the 19-task No Chain of Thought Reasoning Index', giving 'without filler tokens (150.1 vs 150.3 on NCRI' for Carbon vs Argon. Sec. 3.1.2 states no new external (ESTP) capability evaluations were run for this release. The value 150.1 used by the paper is correct. What was done: No paper is shipped in this repository; audit/10-references/references.verified.bib credits Google DeepMind's own check. No result here uses it.
- **A10-F05** (minor; fixed) mathew: entry cites the 2024 arXiv preprint; the paper is published at IJCNLP-AACL 2025. arXiv v2 (2 Dec 2025) is the camera-ready of an oral at IJCNLP-AACL 2025; ACL Anthology 2025.ijcnlp-long.34, pp. 585-624, Mumbai, December 2025, DOI 10.18653/v1/2025.ijcnlp-long.34. Title uses '&' ('Emergence & Mitigation'). What was done: No paper is shipped in this repository; audit/10-references/references.verified.bib cites the published version.
- **A10-F06** (minor; fixed) epoch: cited page is the methodology, values come from a dated CSV snapshot that has since changed. The manuscript's ECI values come from https://epoch.ai/data/eci_scores.csv retrieved 18 Nov 2026 (anc/external-indices.json), while the bib says 'Accessed 25 November 2026' and points at the methodology page. On 30 Nov 2026 the CSV gives GPT-6.2 Astra 171.64 (snapshot 174.17), Gemini 4 Carbon 169.1 (169.78), Claude Fable 5.2 173.16 (173.5), GPT-6 Astra 169.09 (169.2), Kimi K3.1 Pro 161.11 (161.36), Haiku 4.5 142.76 (unchanged). The GPT-6.2 card independently reports Epoch's 'ECI value of 174 compared to GPT-6 Astra's 169', consistent with the snapshot. The reported r=.741 (ECI vs PST-Elo) was not recomputed here. What was done: No paper is shipped in this repository; audit/10-references/references.verified.bib names the data file, its retrieval date and its hash. No result here uses ECI.
- **A10-F09** (minor; withdrawn) nla: the cited sentence proposes a human-prediction test that the NLA paper does not run. main.tex:180 says 'the comparable test concerns whether a human can use a verbalized explanation to predict the effect of an intervention ... \citep{nla}'. The NLA paper evaluates with reconstruction (FVE 0.6-0.8), prediction tasks, an automated auditing benchmark and steering from edited explanations; no human-prediction study was found. The citation supports what NLAs are, not the proposed test. What was done: The sentence is not in this repository.
- **A10-F17** (minor; listed) Subliminal learning must be characterised correctly if cited: it needs a shared base model. Cloud et al. (preprint 2025; Nature 652:615-621, 2026): 'we do not observe the effect when the teacher and student have different base models'; GPT-4.1 and GPT-4o transmit to each other because they share an initialization; mismatched families do not reliably; a prompted LLM classifier detects nothing (47.5-53.3%). Follow-ups: Schrodi et al. (ICLR 2026) locate transfer in a few divergence tokens; Nief et al. (2026) argue it is a LoRA artifact, with their own note that some claims are being revised. The paper's cross-developer success is therefore a contrast case (shared semantics), not an instance of subliminal signals. What was done: No document here cites subliminal learning; audit/10-references/references.verified.bib holds the Nature version for reference.
- **A10-F01** (note; listed) Bibliography has 16 entries, not 17. references.bib contains 16 @-entries (line 17 is blank). All 16 keys are cited by the 13 \cite commands in main.tex; no uncited and no undefined keys. main.bbl also has 16 bibitems. What was done: A note on the first draft's bibliography; no claim here depends on it.
- **A10-F07** (note; withdrawn) NCRI values for the 23 models mix three measurement runs. Twenty-one NCRI values come from the frozen nocot-bench CSV (commit b5caf23). Carbon's 150.1 comes from Google DeepMind's own run, which measured Argon at 150.3 (the CSV has Argon at 151.18). GPT-6.2 Astra's 171 comes from UK AISI's run, which quotes GPT-6 Astra as 159 (CSV 159.04). The two system-card values are the two post-November releases used in the release-date check, so the 'exceeded the historical range' statement compares a third-party run with CSV values. What was done: No result here uses NCRI.
- **A10-F10** (note; withdrawn) 'Historical range' of NCRI refers to the 21-release roster, not the NCRI file. Both endpoints (68.33, 159.04) are in the CSV, but the CSV's overall minimum is -23.12 (gemma-3-270m). main.tex:134 says 'the historical range'; the Figure 6 caption correctly says 'range of the 21 earlier releases'. What was done: No result here uses NCRI or its range.
- **A10-F11** (note; withdrawn) clem is described as evaluating 'pretrained models'. clembench evaluates chat-optimized (instruction-tuned) LLMs, mostly in self-play with some mixed pairs; it reports no measured human baseline ('We will test human abilities to play this game'). What was done: No document here describes clembench as evaluating pretrained models.
- **A10-F12** (note; withdrawn) film: the cited page supports co-direction only. The ironmaiden.com page (18 Nov 2026) calls it a music video 'co-directed by Bruce and Leo Liberti'. The 427.708-second duration and section timings in main.tex:297 are not in the cited page (they are not attributed to it). What was done: No film claim is made here.
- **A10-F18** (note; listed) Nearest design precedents to cite: NSM explications scored by other-developer models; degraded-text recovery. Baartmans et al. (2025) have LLMs write explications in semantic primes and score them by how much a grader LLM from another developer (Llama, Mistral, Gemma) raises the probability of the masked word (substitutability); no human recovery test. Lupyan & Yang (2026) show reasoning LLMs recover meaning when content words are replaced by nonce words or 'BLANK' with function words kept (similarity .59 vs .43 baseline), without a human head-to-head. Sendyka et al. (2025) show recovery from text 'unintelligible to human readers' disappears for post-cutoff tasks (memorisation), relevant to famous targets (Curie, three-body problem). What was done: Recorded; audit/10-references/references.verified.bib holds the three references.
- **A10-F19** (note; listed) No prior work found that reports the main finding in its specific form. 52 web searches and 127 fetches (sources.jsonl) found no 2025-2026 study reporting zero-shot, single-guess, no-feedback recovery of specific targets (statements, strings) through a fixed tiny allowed-word list across developers, with a within-clue word-erasure control. Closest: BabelTele (cross-developer, unrestricted compressed text), Carmeli et al. (model-invented protocols, mostly no cross-family success without shared language), Candussio et al. (Taboo, cross-developer guessing), Baartmans et al. (NSM primes, model grader). Absence in search is not proof of absence; arXiv/ACL full-text search was not available. What was done: Recorded; this repository makes no claim of novelty.
