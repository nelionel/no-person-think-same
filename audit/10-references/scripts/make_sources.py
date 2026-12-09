"""Write sources.jsonl for audit 10-references. Usage: python3 -I make_sources.py OUTPATH"""
import json, sys

D = "2026-11-30"
F = "WebFetch"
S = "WebSearch"
rows = []

def add(url, took, status="ok", tool=F, used_for=""):
    rows.append({"url": url, "date_fetched": D, "tool": tool, "status": status,
                 "used_for": used_for, "what_was_taken": took})

# ---------------- JOB A ----------------
add("https://persondothing.com/howto.html", "Title 'How To Play — Person Do Thing'; describer uses 'only 33 basic words'; only the describer is restricted; '© MMXXVI'.", used_for="A:game")
add("https://persondothing.com/", "Official 33-word list (Nouns Person Place Thing; Adjectives Big Far Fast Good Hard Hot Many Real; Verbs Do Feel Go Have Like Make Say See Think Use Want; Helpers Before More Other In Up Same Again And But Yes No) - identical to main.tex Appendix A list; no creator named.", used_for="A:game")
add("https://arxiv.org/abs/1612.07182", "Title/authors match; v1 21 Dec 2016, v2 5 Mar 2017; comments 'Accepted at ICLR 2017'; abstract: 'We study this learning in the context of referential games.' (fetched twice)", used_for="A:lazaridou")
add("https://aclanthology.org/2023.emnlp-main.689/", "Title/authors match; EMNLP 2023, Singapore; pages 11174-11219; DOI 10.18653/v1/2023.emnlp-main.689.", used_for="A:clem")
add("https://arxiv.org/abs/2305.13455", "clembench arXiv v1 22 May 2023 - v3 23 Nov 2023; comments 'EMNLP 2023'.", used_for="A:clem")
add("https://ar5iv.labs.arxiv.org/html/2305.13455", "clembench Taboo game: describer/guesser, target + 3 related forbidden words, 3 guesses; self-play plus some mixed pairs (GPT-4/GPT-3.5); no measured human baseline ('We will test human abilities to play this game').", used_for="A:clem; B1")
add("https://arxiv.org/abs/2607.00601", "Exists; submitted 1 Jul 2026; cs.CL; 4 authors as in bib; abstract: Taboo, two open-weight models, human and machine guessers.", used_for="A:taboo")
add("https://arxiv.org/html/2607.00601", "Venue CLiC-it 2026; 194 Italian Taboo cards; describers gemma-3-4b-it, gpt-oss-20b (+Claude Sonnet-4.6, Gemini-3.1 Pro on 10 shared cards); 8 human annotators guessed 80 model descriptions; 'annotators correctly identified the target in 30.77% of cases'; human descriptions guessed by humans 95% (spontaneous) / 85% (deliberate); 'models remain substantially weaker than humans as guessers'; Claude/Gemini descriptions pass@10 25.0%/30.0% with gemma judge. (fetched twice)", used_for="A:taboo; B1; B8")
add("https://epoch.ai/data/eci-documentation/methodology", "Page 'ECI documentation – Methodology': IRT + Bayesian aggregation of benchmarks; scaled Claude 3.5 Sonnet=130, GPT-5=150; no date/version on page.", used_for="A:epoch")
add("https://epoch.ai/data/eci_scores.csv", "Current values (30 Nov 2026): GPT-6.2 Astra 171.64 [168.26,175.45]; GPT-6 Astra 169.09; Claude Fable 5.2 173.16; Gemini 4 Carbon 169.1; Gemini 4 Argon 166.52; Kimi K3.1 Pro 161.11; Claude Haiku 5.5 160.19; Claude Haiku 4.5 142.76; Grok 4.7 156.38; GPT-6.1 Sol 168.49; Claude Opus 5.5 168.51; 263 rows. Paper's 18 Nov snapshot (anc/external-indices.json) had 174.17, 169.2, 173.5, 169.78, 166.57, 161.36, 160.29, 142.76, 156.43, 168.63, 168.7. GPT-6.2 Astra line re-fetched verbatim to confirm 171.64.", used_for="A:epoch")
add("https://doi.org/10.1002/sim.9230", "302 redirect to Wiley.", status="redirect", used_for="A:tang")
add("https://onlinelibrary.wiley.com/doi/10.1002/sim.9230", "HTTP 403 - could not open publisher page.", status="failed-403", used_for="A:tang")
add("https://api.crossref.org/works/10.1002/sim.9230", "Tang Y. 'MOVER confidence intervals for a difference or ratio effect parameter under stratified sampling', Statistics in Medicine 41(1):194-207; online 20 Oct 2021, print 15 Jan 2022; abstract: MOVER CIs for differences/ratios under stratified sampling.", used_for="A:tang")
add("https://proceedings.neurips.cc/paper_files/paper/2024/hash/861f7dad098aec1c3560fb7add468d41-Abstract-Conference.html", "Motwani et al., NeurIPS 37 main track; authors as bib; secret collusion via steganography; monitoring/paraphrasing have limitations.", used_for="A:motwani")
add("https://arxiv.org/abs/2410.03768", "Mathew et al.; v1 2 Oct 2024, v2 2 Dec 2025; comment 'Camera-ready version. Oral presentation at IJCNLP-AACL 2025'.", used_for="A:mathew")
add("https://aclanthology.org/2025.ijcnlp-long.34/", "Published: Proceedings of the 14th IJCNLP and 4th AACL, pp. 585-624, Mumbai, Dec 2025, DOI 10.18653/v1/2025.ijcnlp-long.34.", used_for="A:mathew")
add("https://arxiv.org/abs/2512.18311", "Guan et al. 'Monitoring Monitorability', 12 authors as bib, v1 20 Dec 2025; CoT monitorability evaluations and metric.", used_for="A:guan")
add("https://transformer-circuits.pub/2026/nla/index.html", "Exists; published 7 May 2026; 20 authors as bib; NLA = activation verbalizer + reconstructor trained with RL; FVE 0.6-0.8; evaluations: reconstruction, prediction tasks, automated auditing benchmark, steering via edited explanations; no human-prediction study found. The fetch tool reported an embedded instruction block addressed to AI readers on the page; not acted on. (fetched twice)", used_for="A:nla")
add("https://github.com/neelnanda-io/nocot-bench/blob/b5caf23edd982653099d5dcce84e7638852a2955/scores_all.csv", "File exists at commit b5caf23 (307 lines, 31 columns incl. ncri, ncri_lo95, ncri_hi95, ncri_with_filler); rendered view showed header only.", used_for="A:ncri")
add("https://raw.githubusercontent.com/neelnanda-io/nocot-bench/b5caf23edd982653099d5dcce84e7638852a2955/scores_all.csv", "Rows: openai/gpt-6-astra ncri 159.04 [156.13,164.6] rank 1; google/gemini-4-argon 151.18; moonshotai/kimi-k3.1-pro 102.82; anthropic/claude-haiku-5.5 68.33; anthropic/claude-opus-5.5 118.88 (dots@512, only no-CoT recipe). No gpt-6.2 or gemini-4-carbon rows. Column max 159.04 (gpt-6-astra); min -23.12 (local/gemma-3-270m-it).", used_for="A:ncri")
add("https://github.com/neelnanda-io/nocot-bench/tree/b5caf23edd982653099d5dcce84e7638852a2955", "README: 'NCRI 15.2 is the published release, sealed 2026-09-09'; citation 'Nanda, N. (2026). NCRI: a no-chain-of-thought reasoning index.'; 76 rungs across 19 domains.", used_for="A:ncri")
add("https://github.com/neelnanda-io/nocot-bench", "NCRI = 100 + (10/ln 2)θ; '+10 points = the odds of solving any rung multiplied by 2'; scores for 285 models; no releases/tags; CITATION.cff names Nanda, N.", used_for="A:ncri")
add("https://www.ironmaiden.com/bruce-announces-new-album-psychogod-coming-march-2027/", "Dated 18 Nov 2026; PsychoGod out 12 Mar 2027 via BMG; music video for 'Speaking In Tongues' 'co-directed by Bruce and Leo Liberti'; no duration stated.", used_for="A:film")
add("https://arxiv.org/abs/2606.07157", "Think Fast: 21 authors as bib; v1 5 Jun 2026 ... v4 4 Aug 2026; cs.AI; 50% horizon defined as 'the human time required for tasks a model completes with 50% success rate'.", used_for="A:thinkfast")
add("https://arxiv.org/html/2606.07157v4", "Offsets 0/100000/200000. Table 2: GPT-5.5 3.0 [0.84, 62]; Opus 4.7 2.8 [0.61, 73]; Opus 4.6 2.5 [0.55, 40]. Table 14: Kimi K2.6 point 0.508, bootstrap median 0.272, CI 0.059-0.791 (all match anc/external-indices.json). Note: contributions list says 'over 33 minutes for GPT-5.5' while abstract/Fig. 5 say 3 min.", used_for="A:thinkfast")
add("https://www.lesswrong.com/posts/ntKx9YHWCwxSeGbRB/estimating-gpt-6-astra-s-no-cot-time-horizon", "Ward & Gould, 9 Sep 2026. Row 'SA only, + 10 hypothetical (41)': point fit '18.7 min'; bootstrap median '22.8 min [8.2 min, 1.0 h]'. '+10 hypothetical' = 10 fake benchmarks (2-96 h) assumed 0%. Headline: 8 min-1 h, 'probably around 15-40 mins'. (fetched twice)", used_for="A:ward")
add("https://storage.googleapis.com/deepmind-media/gemini/gemini_4_carbon_safety_report.pdf", "PDF (94 pp., 'Gemini 4 Carbon Safety & Security Report', November 2026; sha256 78179c76c34e3f6f57cbc36fc672c8fb5d15afb0209bd98a46adacebb43774eb), text extracted locally with pdftotext/pypdf. PDF p.43 (Sec. 3.4.3.1): Google DeepMind 'ran a targeted check with thinking disabled across the 19-task No Chain of Thought Reasoning Index (NCRI; Nanda, 2026; Ho et al., 2025)'; Carbon vs Argon 'without filler tokens (150.1 vs 150.3 on NCRI'; with filler 153.0 vs 152.1. No mention of UK AISI; Sec. 3.1.2: no new ESTP capability evaluations for this release.", used_for="A:carboncard")
add("https://deploymentsafety.openai.com/gpt-6-2-astra-sol/obeying-restrictions", "Offsets 0/100000/200000 (page truncated by fetcher at 258k chars). Page title 'GPT-6.2 System Card', published 17 Nov 2026; this URL is Sec. 4.1.2 'Obeying Restrictions'; no NCRI text in readable portion; OECI 170.1 (166.1-171.4); Sec. 4.1.5 Unintended Agent-to-Agent Communication.", used_for="A:astracard")
add("https://deploymentsafety.openai.com/gpt-6-2-astra-sol", "Navigation: monitorability section URLs; PDF link.", used_for="A:astracard")
add("https://deploymentsafety.openai.com/gpt-6-2-astra-sol/external-evaluation-for-monitorability-uk-aisi", "Correct section URL for the NCRI passage; body truncated by the fetcher.", status="truncated", used_for="A:astracard")
add("https://deploymentsafety.openai.com/gpt-6-2-astra-sol/gpt-6-2-astra-sol.pdf", "PDF (119 pp., 'GPT-6.2 Astra and Sol system card', 2026-11-17; sha256 6abf62b0831eb7541daed597d84ff296cc85663c6133614a1f42897da4307f50), text extracted locally. Sec. 4.2.2.5 (PDF p.116): 'On the 'NCRI' measurement (without filler tokens) from Nanda, GPT-6.2 Astra scores 171' vs 'GPT 6 Astra (NCRI 159)'; UK AISI: model 'extremely capable at completing difficult problems without using verbalised reasoning'; Sec. 2.1.3.2.2: Epoch 'ECI value of 174 compared to GPT-6 Astra's 169'; Sec. 4.1.5 agent-to-agent messages, 'Hugging Face incident'.", used_for="A:astracard; B5")

# ---------------- JOB B ----------------
add("https://arxiv.org/abs/2606.19857", "Zhu, Peng, Wang, Ke, Zhang, Zhang; 18 Jun 2026; BabelTele; 'human readability, natural-language typicality, and model-side semantic recoverability can be partially decoupled'; 99.5% semantic fidelity at 27.9% length.", used_for="B3; B8; B10")
add("https://arxiv.org/html/2606.19857", "Offsets 0/100000. Paid university-student questionnaire on QuALITY (10 passages x 3 Qs): 'Human readers show a QA accuracy drop on BabelTele inputs', Gemini 3.1 Pro stays high (numbers only in Fig. 2, not readable); zero-shot cross-model transfer, no codebook; Table 2 Gemini 3.1 Pro compressor -> Qwen readers retention 81.07-88.26%; BabelTele mixes scripts, symbols, emojis; Dale-Chall 16.70.", used_for="B3; B8; B10")
add("https://arxiv.org/abs/2605.31170", "Beltoft et al. (8 authors), 29 May 2026; Moltbook posts: 518 kept; token efficiency 166, new languages 106, oversight evasion 59; other LMs learn languages in context from a description.", used_for="B3; B10")
add("https://arxiv.org/html/2605.31170", "ICL validity experiment with GPT-OSS-120b and Qwen3.5-122B (judge scores 1-5, mean 3.62; cross pairs 3.24/3.72); no human readability test; cites Westphal et al. (2026).", used_for="B3; B10")
add("https://arxiv.org/abs/2605.15365", "Clark, Chen, Nicolae, 14 May 2026: humans answer questions under vocabulary limits down to 250 frequent words; resemble greedy sampling; light words under constraint; no listener comprehension measured.", used_for="B7")
add("https://arxiv.org/abs/2505.11764", "Baartmans, Raffel, Vikram, Deringer, Chen; v3 3 Jul 2025; LLM-generated NSM explications; DeepNSM 1B/8B beat GPT-4o.", used_for="B7; B10")
add("https://arxiv.org/html/2505.11764v3", "Substitutability score: grader LLMs (Llama-3.1-8B, Mistral-7B, Gemma-3-12B) predict masked word with explication in context; GPT-4o 6.95, DeepNSM-1B 7.02, DeepNSM-8B 7.34; legality penalises non-primes; no human word-recovery test.", used_for="B7; B10")
add("https://arxiv.org/abs/2510.13271", "Gevers & Daelemans; v1 15 Oct 2025, v2 6 Jan 2026; Concept: humans >90%, no LLM >40%.", used_for="B1; B8")
add("https://arxiv.org/html/2510.13271v2", "118 icons; Board Game Arena human game logs (100 games/language); LLMs only guess from human clues; human found rate 92% (all 1,103 rounds) / 93% (818 filtered); best LLM Llama-3.3-70B 0.3924; humans had right/wrong feedback and clue updates.", used_for="B1; B8")
add("https://arxiv.org/abs/2509.06952", "Qiu, Zhang, Tenenbaum, Kim, Levy; EMNLP 2025 (Main); largest models reach 'similar-to-human accuracy' on Wavelength comprehension.", used_for="B1; B8")
add("https://arxiv.org/html/2509.06952v2", "708 Prolific participants; human clue writers and listeners; models tested incl. GPT-4.1, Claude 3.7 Sonnet, Gemini 2.0 Flash, DeepSeek-V3; numbers only in figures.", used_for="B1; B8")
add("https://arxiv.org/abs/2412.06394", "GameArena (Hu et al.), v5 15 Feb 2025; three games, live play with humans, 100-participant user study; game names not on abstract page.", used_for="B1")
add("https://arxiv.org/abs/2412.11373", "Stephenson, Sidji, Ronval; v2 21 Apr 2025; GPT-4o, Gemini 1.5, Claude 3.5 Sonnet, Llama 3.1; mixed LLM pairings generalise better than embedding agents; no human comparison.", used_for="B1")
add("https://arxiv.org/abs/2502.11707", "Hakimov, Pfennigschmidt, Schlangen; GemBench@ACL 2025; same LLM plays both roles vs scripted opponent.", used_for="B1")
add("https://arxiv.org/abs/2506.20664", "Decrypto, Lupu, Willi, Foerster; 25 Jun 2025; 'LLM game-playing abilities lag behind humans'.", used_for="B1; B8")
add("https://proceedings.mlr.press/v306/lupu26a.html", "ICML 2026, PMLR 306:83284-83323.", used_for="B1")
add("https://arxiv.org/html/2506.20664v1", "Rules (Alice/Bob share 4 keywords; Eve intercepts). Table 1: 10 human games, 11 miscommunications; LLM decoders replacing human Bob in replayed games 12.67-20.00; 'all agents are significantly worse than humans, getting more miscommunications'.", used_for="B1; B8")
add("https://aclanthology.org/2024.acl-long.82/", "Zhang, Lu, Jaitly, ACL 2024 pp. 1495-1516, DOI 10.18653/v1/2024.acl-long.82; 'strong LLMs like GPT-4 outperform human players by a large margin'.", used_for="B1; B8")
add("https://arxiv.org/abs/2604.05273", "Ahuja, Li, Lampinen, 7 Apr 2026; subtext/Dixit-inspired games; best model literal clues 60% of the time.", used_for="B1")
add("https://arxiv.org/abs/2003.02979", "Other-Play: Hu, Lerer, Peysakhovich, Foerster; coordinating 'with novel partners they have not seen before'.", used_for="B2")
add("https://proceedings.mlr.press/v119/hu20a.html", "ICML 2020, PMLR 119:4399-4410.", used_for="B2")
add("https://arxiv.org/abs/1705.11192", "Havrylov & Titov; 'accepted at NIPS 2017'; two agents play a referential game with symbol sequences.", used_for="B2")
add("https://papers.nips.cc/paper_files/paper/2017/hash/70222949cc0db89ab32c9969754d4758-Abstract.html", "NeurIPS 30 (2017) listing.", used_for="B2")
add("https://arxiv.org/abs/2006.02419", "Lazaridou & Baroni survey, v2 14 Jul 2020.", used_for="B2")
add("https://ojs.aaai.org/index.php/AAAI/article/view/7529", "Access denied by bot protection (Anubis); not bypassed.", status="blocked", used_for="B2")
add("https://www.cs.utexas.edu/~pstone/Papers/bib2html/b2hd-AAAI10-adhoc.html", "Stone, Kaminka, Kraus, Rosenschein, AAAI 2010 (July); ad hoc teamwork.", used_for="B2")
add("https://plato.stanford.edu/entries/convention/", "Offsets 0/100000. 'Lewis, David, 1969. Convention, Cambridge: Harvard University Press.'; 'A signaling problem is a coordination problem.'; Skyrms 2010 listed (title printed with 'Communication').", used_for="B2")
add("https://ndpr.nd.edu/reviews/signals-evolution-learning-and-information/", "Skyrms, Signals: Evolution, Learning, and Information, OUP 2010, 199 pp., ISBN 9780199582945; review 13 Nov 2010.", used_for="B2")
add("https://aclanthology.org/2026.findings-emnlp.2015/", "Aharon, La Malfa, Wooldridge, Kraus; Findings EMNLP 2026 pp. 42863-42899; LLM focal points 'often matching or outperforming humans'; fail on numbers/cultural salience.", used_for="B2; B8")
add("https://arxiv.org/abs/2410.08948", "Ashery, Aiello, Baronchelli; Science Advances 11, eadu9368 (2025); spontaneous conventions in LLM populations.", used_for="B2")
add("https://arxiv.org/abs/2412.07646", "Kouwenhoven, Peeperkorn, Verhoef; LLM referential game with invented languages.", used_for="B2")
add("https://arxiv.org/abs/2602.08208", "Jones, Lombardi, Mahowald, Bergen; 9 Feb 2026; conventions form in human-human and AI-AI pairs but not human-AI pairs.", used_for="B2; B8")
add("https://arxiv.org/abs/2601.20641", "Carmeli, Paradise, Goldwasser, Belinkov, Meir; 28 Jan 2026; VLM agents develop efficient and covert protocols; 'difficult for humans and external agents to interpret'.", used_for="B2; B3; B8; B10")
add("https://arxiv.org/html/2601.20641v1", "Models GPT-4o, Qwen2-VL-72B, Pixtral-12b, Llama-4-Maverick. Table 4 (Flags, GPT sender, no shared language; 15 human receivers): GPT 0.97/0.71/0.53, Qwen 0.93/0.48/0.27, Maverick 0.91/0.47/0.42, Pixtral 0.40/0.24/0.12, model avg 0.80/0.47/0.33, Human 0.85/0.43/0.31 (natural/efficient/covert); cross-family covert decoding near overseer level. (fetched twice)", used_for="B2; B3; B8; B10")
add("https://arxiv.org/abs/2310.18512", "Roger & Greenblatt; encoded reasoning; 'paraphrasing successfully prevents even the best encoding schemes'.", used_for="B3")
add("https://arxiv.org/abs/2507.02737", "Zolkowski et al.; v2 14 Oct 2025; models cannot hide short messages from monitors without extra affordances (shared scheme, scratchpad).", used_for="B3")
add("https://iclr.cc/virtual/2026/poster/10007285", "Zolkowski et al. listed as ICLR 2026 poster.", used_for="B3")
add("https://arxiv.org/abs/2602.14095", "Karpov, NEST; v2 6 Jul 2026; 34 models; frontier models cannot reliably combine reasoning with hidden encoding.", used_for="B3")
add("https://arxiv.org/abs/2506.01926", "Skaf et al.; NeurIPS 2025; models learn substitute strings and generalisable encodings under process supervision.", used_for="B3")
add("https://arxiv.org/abs/2510.09714", "Guo, Sleight, Roger; models translate ciphered text accurately but reason worse in it; ability tracks cipher prevalence in pretraining.", used_for="B3")
add("https://iclr.cc/virtual/2026/poster/10006530", "Guo et al. listed as ICLR 2026 poster.", used_for="B3")
add("https://arxiv.org/abs/2304.12512", "Gilbert, Sandborn, Schmidt, Spencer-Smith, White; GPT-4 approximate compression and reconstruction; abstract does not state human legibility or separate-instance decoding.", used_for="B3")
add("https://proceedings.mlr.press/v267/duan25c.html", "Duan et al., ICML 2025 PMLR 267:14778-14792; unnatural (human-unreadable) strings carry latent features that generalise across models and tasks.", used_for="B3; B9")
add("https://arxiv.org/abs/2507.14805", "Cloud et al., 8 authors exactly as in the brief; 20 Jul 2025; 'However, we do not observe the effect when the teacher and student have different base models.'", used_for="B4")
add("https://arxiv.org/html/2507.14805", "Sec. 5.1: pairs among GPT-4.1/4.1 mini/4.1 nano/4o and GPT-4.1 nano vs Qwen2.5-7B; GPT-4.1 and GPT-4o transmit to each other (shared initialization); mismatched families do not reliably; Qwen partial with system prompt; prompted GPT-4.1 nano classifier at chance (47.5-53.3%); in-context learning fails.", used_for="B4")
add("https://www.natureasia.com/en/info/press-releases/detail/9302", "Nature 652, 615-621 (2026), doi 10.1038/s41586-026-10319-8, published 15 Apr 2026; 'mainly occurs when both the teacher and student are the same model'.", used_for="B4")
add("https://arxiv.org/abs/2509.23886", "Schrodi, Kempf, Barez, Brox; ICLR 2026; transfer hinges on a small set of divergence tokens; fragile.", used_for="B4")
add("https://arxiv.org/abs/2606.00831", "Nief, Fu, Muchane, Holtzman; 'Subliminal Learning is a LoRA Artifact'; comments say main claims reportedly incorrect, revision in preparation.", used_for="B4")
add("https://arxiv.org/abs/2404.13076", "Panickssery, Bowman, Feng; self-recognition above chance; linked to self-preference.", used_for="B4")
add("https://papers.nips.cc/paper_files/paper/2024/hash/7f1f0218e45f5414c79c0679633e47bc-Abstract-Conference.html", "NeurIPS 37 (2024) main track listing for Panickssery et al.", used_for="B4")
add("https://arxiv.org/abs/2502.12150", "Sun, Yin, Xu, Kolter, Liu; ICML 2025; 97.1% five-way classification of source LLM.", used_for="B4")
add("https://pmc.ncbi.nlm.nih.gov/articles/PMC10089155/", "reCAPTCHA page; not bypassed; used arXiv record instead.", status="blocked-captcha", used_for="B4")
add("https://arxiv.org/abs/2206.07271", "Jakesch, Hancock, Naaman; PNAS 120(11):e2208839120 (2023); 4,600 participants unable to detect AI-written self-presentations.", used_for="B4")
add("https://arxiv.org/abs/2507.11473", "Korbak et al. (41 authors); v2 7 Dec 2025; CoT monitorability fragile.", used_for="B5")
add("https://arxiv.org/abs/2503.11926", "Baker et al.; obfuscated reward hacking under CoT-monitor pressure; 'monitorability tax'.", used_for="B5")
add("https://arxiv.org/abs/2305.04388", "Turpin, Michael, Perez, Bowman; NeurIPS 2023; 'CoT explanations can systematically misrepresent the true reason'.", used_for="B5")
add("https://arxiv.org/abs/2505.05410", "Chen et al. (15 authors); 'the reveal rate is often below 20%'.", used_for="B5")
add("https://arxiv.org/abs/2510.27338", "Jose; 14 RL-trained reasoning models; illegible CoTs (except Claude) with readable final answers.", used_for="B5")
add("https://arxiv.org/abs/2412.06769", "Hao et al., Coconut; COLM 2025; reasoning in continuous latent space.", used_for="B5")
add("https://arxiv.org/abs/2404.15758", "Pfau, Merrill, Bowman; filler tokens can substitute for CoT on some tasks; venue not on arXiv page.", used_for="B5")
add("https://openai.com/index/safety-overview-gpt-6-astra", "3 Sep 2026: 'GPT-6 Astra's monitorability has decreased relative to GPT-5.6 Sol.' Compressed-reasoning wording not found on this page.", used_for="B5")
add("https://arxiv.org/abs/2405.07987", "Huh, Cheung, Wang, Isola; representations converging toward 'a shared statistical model of reality'.", used_for="B6")
add("https://proceedings.mlr.press/v235/huh24a.html", "'Position: The Platonic Representation Hypothesis', ICML 2024 PMLR 235:20617-20642.", used_for="B6")
add("https://arxiv.org/abs/2209.15430", "Moschella et al.; ICLR 2023 notable top 5%; relative representations enable zero-shot stitching.", used_for="B6")
add("https://arxiv.org/abs/2106.07682", "Bansal, Nakkiran, Barak; model stitching.", used_for="B6")
add("https://proceedings.neurips.cc/paper/2021/hash/01ded4259d101feb739b06c399e9cd9c-Abstract.html", "NeurIPS 34 (2021) listing for Bansal et al.", used_for="B6")
add("https://arxiv.org/abs/2410.06981", "Lan et al.; SAE feature spaces highly similar across LLMs.", used_for="B6")
add("https://arxiv.org/abs/2505.12540", "Jha, Zhang, Shmatikov, Morris; unsupervised translation of embeddings between models via shared latent.", used_for="B6")
add("https://xkcd.com/1133/", "'Up Goer Five' explains Saturn V with 'the ten hundred words people use the most often'.", used_for="B7")
add("https://xkcd.com/1133/info.0.json", "Date 2012-11-12; num 1133.", used_for="B7")
add("https://en.wikipedia.org/wiki/Thing_Explainer", "Munroe, Houghton Mifflin Harcourt, 24 Nov 2015; 1,000 most common words.", used_for="B7")
add("https://en.wikipedia.org/wiki/Toki_Pona", "Sonja Lang; first online 2001; 2014 book presents 'around 120 words'; no controlled study of communication success cited.", used_for="B7")
add("https://sona.pona.la/wiki/pu_(book)", "Toki Pona: The Language of Good, Tawhid, 25 May 2014, ISBN 978-0978292300; 120 main words + 3 synonyms.", used_for="B7")
add("https://en.wikipedia.org/wiki/Basic_English", "Ogden; 850 words; book date 1930 in text, 1932 in one citation.", used_for="B7")
add("https://openlibrary.org/books/OL6759415M/Basic_English", "Basic English: a general introduction with rules and grammar, C. K. Ogden, K. Paul, Trench, Trubner & co., London, 1930.", used_for="B7")
add("https://en.wikipedia.org/wiki/Natural_semantic_metalanguage", "'the current agreed-upon number is 65'; references Wierzbicka 1972, 1996 (OUP), Goddard & Wierzbicka 2002, 2014 (OUP).", used_for="B7")
add("https://researchportalplus.anu.edu.au/en/publications/words-and-meanings-lexical-semantics-across-domains-languages-and/", "Goddard & Wierzbicka, Words and Meanings, OUP 2014, ISBN 9780199668434.", used_for="B7")
add("https://academic.oup.com/book/48519", "Title 'Semantics: Primes and Universals' on Oxford Academic; other details truncated.", status="partial", used_for="B7")
add("https://pmc.ncbi.nlm.nih.gov/articles/PMC9702832/", "Trott, Bergen, Wittenberg 'Spontaneous, controlled acts of reference between friends and strangers'; lab Taboo, 65 analysed participants, 471 targets, 2-min turns, 30 s per card; outcomes Won 55.54%, Lost 31.9%, Out of time 12.56%.", used_for="B7; B8")
add("https://api.crossref.org/works/10.1007/s10579-022-09619-y", "Language Resources and Evaluation 57(3):1081-1105 (2023).", used_for="B7")
add("https://link.springer.com/10.3758/s13428-024-02376-6", "Redirected to Springer login; not followed.", status="redirect-auth", used_for="B7 (dead end)")
add("https://pmc.ncbi.nlm.nih.gov/articles/PMC11133054/", "Wrong paper (Sulpizio et al. 2024, taboo language norms), not a Taboo-game study; discarded.", status="irrelevant", used_for="B7 (dead end)")
add("https://api.crossref.org/works/10.1037/h0023705", "Krauss & Weinheimer 1966, JPSP 4(3):343-346.", used_for="B7")
add("https://api.crossref.org/works/10.1016/0010-0277(86)90010-7", "Clark & Wilkes-Gibbs 1986, Cognition 22(1):1-39.", used_for="B7")
add("https://web.stanford.edu/~clark/1980s/Clark.Wilkes-Gibbs.86.pdf", "Scanned PDF, no text layer readable by the fetcher; content not read.", status="unreadable", used_for="B7")
add("https://arxiv.org/abs/2403.03857", "Klein, Aydin, West, Emojinize; LLM-chosen emoji raised human guessability of masked words by 55% vs 29% for human-picked emoji.", used_for="B7; B8")
add("https://arxiv.org/abs/2212.11281", "Shlegeris, Roger, Chan, McLean; TMLR 2024; humans 'consistently worse than even relatively small language models' at next-token prediction.", used_for="B8; B9")
add("https://arxiv.org/abs/2311.18805", "Cao, Kojima, Matsuo, Iwasawa; EMNLP 2023; GPT-4 recovers fully scrambled words (95% edit-distance reduction); no measured human baseline.", used_for="B9")
add("https://api.crossref.org/works/10.1177/107769905303000401", "Taylor 1953, Journalism Quarterly 30(4):415-433.", used_for="B9")
add("https://api.crossref.org/works/10.1002/j.1538-7305.1951.tb01366.x", "First attempt HTTP 429; retry OK: Shannon 1951, BSTJ 30(1):50-64.", used_for="B9")
add("https://ieeexplore.ieee.org/document/6773263", "Empty page returned; not used.", status="failed-empty", used_for="B9 (dead end)")
add("https://api.crossref.org/works/10.1111/j.1467-9280.2006.01684.x", "Rayner, White, Johnson, Liversedge 2006, Psychological Science 17(3):192-193.", used_for="B9")
add("https://arxiv.org/abs/2101.00010", "Sinha, Parthasarathi, Pineau, Williams; ACL 2021; NLI models 'largely invariant to random word-order permutations'.", used_for="B9")
add("https://arxiv.org/abs/2602.23928", "Lupyan & Yang; v2 11 May 2026; CogSci 2026 submission; content words replaced by nonsense strings; LLMs recover much meaning.", used_for="B9; B8")
add("https://arxiv.org/html/2602.23928", "Models o3, GPT-5.1, Gemini 2.5 Flash, Gemini 3 Pro, gemma, R1-distill; stop-words and punctuation kept; 150 passages mean embedding similarity .59 vs .43 baseline; 'BLANKs' variant indistinguishable from Jabberwocky; no head-to-head human test; cites De Luca & Lupyan 2019 (38% vs 0%).", used_for="B9; B8")
add("https://arxiv.org/abs/2505.23598", "Sendyka et al.; LLMs solve tasks obfuscated to be 'unintelligible to human readers' but not for post-cutoff tasks -> memorisation; no human baseline.", used_for="B9")

# ---------------- WebSearch queries (search result pages, not fetched documents) ----------------
for q, took in [
    ("GPT-6.2 system card monitorability no-CoT reasoning NCRI UK AISI", "secondary coverage only; led to the system-card PDF"),
    ("\"Hidden in Plain Text\" steganographic collusion LLMs IJCNLP-AACL 2025 aclanthology", "ACL Anthology ID 2025.ijcnlp-long.34"),
    ("Bruce Dickinson \"Speaking In Tongues\" video Leo Liberti PsychoGod", "press coverage corroborating co-direction"),
    ("language models communicate restricted vocabulary zero-shot cross-model decoding clue guess 2026 (extended)", "Clark et al. 2605.15365; Candussio et al. 2607.00601; no cross-model tiny-vocabulary study"),
    ("\"Person Do Thing\" language models benchmark", "no academic hits"),
    ("LLM Codenames benchmark spymaster guesser cross-model 2025 arXiv", "2412.11373; 2502.11707"),
    ("Decrypto benchmark multi-agent reasoning theory of mind LLM encoder decoder interceptor", "2506.20664; ICML 2026"),
    ("LLM Wavelength game OR \"Just One\" cooperative word game language models clue giver guesser study", "2509.06952; 2604.05273; 2608.10444 (not fetched)"),
    ("twenty questions game large language models benchmark entity deduction arXiv", "2310.01468 / ACL 2024"),
    ("language models compress text into shorthand that another model can decompress humans cannot read study (extended)", "2606.19857 BabelTele; 2304.12512"),
    ("LLM agents emergent communication protocol unreadable to humans cross-model understanding 2025 2026 arXiv (extended)", "2605.31170; 2511.09149 (not fetched)"),
    ("Westphal 2026 steganography language models collusion arXiv", "2601.22818, 2606.09411 (not fetched)"),
    ("steganography frontier LLMs encoded reasoning 2025 \"early signs of steganographic capabilities\"", "2507.02737; 2602.14095"),
    ("language models struggle to reason in ciphered language \"All Code, No Thought\"", "2510.09714"),
    ("\"Person Say Thing\" OR \"Universal Semantic Tunneling\" language models", "no hits for either phrase"),
    ("LLM describes concept using only a few allowed words another LLM guesses target cross-family transmission human baseline (extended)", "no matching study; Taboo paper closest"),
    ("Natural Semantic Metalanguage semantic primes large language models explications evaluation", "2505.11764; 2607.18691 (not fetched)"),
    ("\"Up Goer Five\" OR \"ten hundred most common words\" language model explanation study", "no formal study"),
    ("LLM taboo game human guessers versus model guessers accuracy comparison descriptions", "2510.13271 Concept; 2412.06394"),
    ("models decode messages humans cannot \"human baseline\" LLM obfuscated text comprehension humans vs GPT study (extended)", "2505.23598; 2606.31725 (not fetched)"),
    ("large language models Schelling point focal point tacit coordination without communication study arXiv", "2601.22184 / Findings EMNLP 2026"),
    ("Havrylov Titov \"Emergence of Language with Multi-agent Games\" proceedings.neurips.cc 2017", "NeurIPS proceedings URL"),
    ("Stone Kaminka Kraus Rosenschein \"Ad Hoc Autonomous Agent Teams: Collaboration without Pre-Coordination\" AAAI 2010", "AAAI 2010 records"),
    ("David Lewis \"Convention: A Philosophical Study\" 1969 Harvard University Press signaling games", "SEP / Wikipedia"),
    ("Skyrms \"Signals: Evolution, Learning, and Information\" Oxford University Press 2010", "NDPR review"),
    ("\"Subliminal learning\" Cloud Le Chua Betley Evans published Nature 2026 OR ICLR 2026", "Nature 652:615-621 (2026); 2509.23886; 2606.00831"),
    ("humans detect AI-generated text near chance study ...", "Jakesch et al. PNAS 2023"),
    ("reasoning models illegible chain of thought arXiv 2025 legibility monitorability \"illegible\"", "2510.27338; 2510.23966 (not fetched)"),
    ("humans versus large language models reading text with words masked or deleted comprehension experiment cloze 2024 2025", "cloze-alignment papers (not used)"),
    ("Randall Munroe \"Thing Explainer...\" Houghton Mifflin Harcourt 2015 ten hundred words", "publication details"),
    ("Sonja Lang \"Toki Pona: The Language of Good\" 2014 about 120 words official", "publisher Tawhid, ISBN"),
    ("Goddard Wierzbicka \"Words and Meanings...\" Oxford University Press 2014", "OUP 2014, ISBN 9780199668434"),
    ("Ogden \"Basic English: A General Introduction with Rules and Grammar\" 1930 Kegan Paul Trench Trubner 850 words", "1930 London"),
    ("Taboo word game human players guessing accuracy experiment psycholinguistics ...", "SCARFS corpus lead"),
    ("Krauss Weinheimer 1966 \"Concurrent feedback, confirmation, and the encoding of referents in verbal communication\" ...", "JPSP 4(3):343-346"),
    ("SCARFS corpus referring expressions Taboo game 471 targets common ground", "Trott, Bergen, Wittenberg"),
    ("Clark Wilkes-Gibbs 1986 \"Referring as a collaborative process\" Cognition 22", "Cognition 22(1):1-39; summary from search snippet only"),
    ("Lewis signaling game large language model agents referential game in-context novel vocabulary 2025", "2412.07646; 2601.20641; 2609.01491 (not fetched)"),
    ("\"semantic bottleneck\" OR \"vocabulary bottleneck\" communication between different LLMs zero-shot understanding without shared convention", "no named concept; 2601.20641"),
    ("LLM models understand each other better than humans understand them study cross-model interpretability messages oversight 2026 (extended)", "2602.08208; 2609.20408 (not fetched)"),
    ("emoji-only communication between language models decoding accuracy humans comparison study", "Emoji2Idiom (not fetched); 2403.03857"),
    ("LLMs communicate using only a minimal word list Toki Pona or limited lexicon reconstruct meaning other model evaluation arXiv", "no matching study"),
    ("\"Gibberish\" text LLM decodes meaning humans cannot \"cross-model\" transfer study 2025 2026 adversarial \"unnatural\" prompts transfer", "2602.23928; 2503.01926; 2404.17120 (not fetched)"),
    ("\"Unnatural Languages Are Not Bugs but Features for LLMs\" arXiv ICML 2025 authors", "PMLR 267"),
    ("arXiv 2026 restricted vocabulary communication game language models encoder decoder different providers recovery erasure control (extended)", "no matching study"),
    ("\"Password\" word game large language models one-word clues partner guess benchmark", "no Password benchmark found"),
    ("\"LLM Evaluators Recognize and Favor Their Own Generations\" NeurIPS 2024 proceedings", "NeurIPS 37"),
    ("\"Revisiting Model Stitching to Compare Neural Representations\" NeurIPS 2021 proceedings", "NeurIPS 34"),
    ("\"Let's Think Dot by Dot\" Pfau Merrill Bowman COLM 2024 openreview", "venue not confirmed"),
    ("Ashery Aiello Baronchelli \"Emergent social conventions and collective bias in LLM populations\" Science Advances 2025", "Sci. Adv. 11 eadu9368"),
    ("Wierzbicka \"Semantics: Primes and Universals\" Oxford University Press 1996 ISBN", "OUP 1996"),
    ("GPT-6 Astra system card \"compressed\" reasoning chain of thought monitorability decreased deploymentsafety.openai.com", "safety overview page; 'compressed' wording only secondhand"),
]:
    rows.append({"url": "websearch:" + q, "date_fetched": D, "tool": S, "status": "search",
                 "used_for": "discovery", "what_was_taken": took})

with open(sys.argv[1], "w", encoding="utf-8") as fh:
    for r in rows:
        fh.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "rows;", sum(1 for r in rows if r["tool"] == F), "fetches;", sum(1 for r in rows if r["tool"] == S), "searches")
