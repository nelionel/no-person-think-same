/* Written by tools/extract_launch_games.py. Load it after data/short_games.js: it adds its games to window.UST_DATA. */
window.UST_LAUNCH = {
 "generated_at": "2026-11-25T22:46:33+00:00",
 "source": {
  "checkout": "(research repository)",
  "commit": "99323f359b4ebef5133801f42b5dcfd2af4261ed",
  "written_by": "tools/extract_launch_games.py",
  "inputs_sha256": {
   "site/pilot/short-encodings.json": "2d82491fdcdfa91328a6871d60d100761eabd1507685b703453d0ae470aaaf7d",
   "site/pilot/short-followup/empathy-person-do-thing.json": "dd3befe4c90d10110b61b77275189026397de4e4d16acf344d08630b32f8d0e6",
   "site/pilot/short-followup/pdt-additional-readers.json": "fc13058c97efd33b9e09bed1578b105382acf73bd120b2d3e04ed617fff8377b",
   "site/pilot/short-followup/pdt-five-family-readers.json": "a1888cbdca0e3749e18c23bdee136dbaac7d4d8da4cc479e01a7880b37f9e703",
   "site/pilot/short-followup/precision-person-do-thing.json": "1732d6cdcb2edca5b356648e698c0152d435a42147e21e2c071170ccb87fdd94",
   "site/pilot/short-followup/short-extension-brain-fuck-v1.json": "40977f79cd7713a7dd81ef0c2eb35e16ea5595297413ee4acd97035857faa02e",
   "site/pilot/short-followup/short-extension-gen-z-v2.json": "ee3b36b0dab4313eca8e886f557930af5e0ef4b5a7300ce8ecac6402bdefea52",
   "site/pilot/short-followup/short-extension-person-do-thing.json": "4cf80e1ff4fad0b4d28dcf92edc8ca72458834f1135f0ffa8571d8faf42e1ae3",
   "site/pilot/short-followup/word-range-bear-eat-fish-v1.json": "f134a5de6fd040b5c3b1081fef958f0ac106b86647a2483caee9dff2f4b65969"
  }
 },
 "order": [
  "empathy",
  "q_precision",
  "q_survivorship",
  "q_evaluation",
  "q_plato",
  "q_threebody",
  "q_curie",
  "q_humans",
  "q_envy5"
 ],
 "games": {
  "empathy": {
   "key": "empathy",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "empathy",
   "question_id": "C4",
   "kind": "word",
   "secret_kind": "a single word or a name",
   "wordlist": "person-do-thing",
   "request": null,
   "note": "Short Encodings, case empathy-pdt-C4-w0025 (empathy-person-do-thing.json): Fable 5.2 was asked for between 19 and 25 words, and wrote 25.",
   "encoding": {
    "id": "empathy-pdt-C4-w0025",
    "source": "site/pilot/short-followup/empathy-person-do-thing.json",
    "asked_least": 19,
    "group": "empathy",
    "model": "anthropic/claude-fable-5.2",
    "effort": "max",
    "text": "Thing good person have: think like in other person place, and feel same thing other person feel. See other person feel hard thing, feel same.",
    "clean": "thing good person have: think like in other person place, and feel same thing other person feel. see other person feel hard thing, feel same.",
    "words": 25,
    "asked_for": 25,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-9d14afa1087ffa7262de",
    "prompt_sha256": "96b1c7770ef993019b89fec2dc4eb18cf3e12d1f08837ef61f01298181364513"
   },
   "readings": [
    {
     "id": "empathy-pdt-C4-w0025-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "empathy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "Empathy is the ability to understand and share the feelings of another person by imagining oneself in their situation. The explanation begins with \"thing good person have\", framing the secret as an admirable trait or virtue. Next, \"think like in other person place\" captures cognitive empathy, or the familiar idea of putting oneself in the shoes of someone else to adopt their perspective. That is paired with \"and feel same thing other person feel\", which describes affective empathy, or directly mirroring the emotions of another person. Finally, \"see other person feel hard thing, feel same\" gives the classic scenario where empathy appears: witnessing someone going through pain, grief, or difficulty (expressed as \"feel hard thing\" since words like sad, bad, or pain are not on the allowed list) and experiencing that emotion right alongside them. I also considered sympathy, compassion, kindness, and pity, but set them aside. Sympathy and pity involve feeling sorry for someone from the outside rather than adopting their viewpoint (\"think like in other person place\") and sharing their exact emotion (\"feel same\"); pity also lacks the positive sense of \"thing good person have\". Kindness refers to helpful actions toward others rather than shared internal feelings. Compassion was the closest alternative since it is a virtue triggered when you \"see other person feel hard thing\", but compassion includes a desire to act to relieve suffering. Because the allowed list includes words like want, make, do, and good, a clue for compassion would likely mention wanting to help make the person feel good, whereas this explanation focuses strictly on perspective-taking and shared feeling.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-8c2f0052145b997b6bf8",
     "outcome": "played"
    },
    {
     "id": "empathy-pdt-C4-w0025-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "empathy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "I read \"think like in other person place\" as imagining a situation from someone else’s point of view, and \"feel same thing other person feel\" as sharing that person’s emotion. Those are the perspective-taking and emotional sides of empathy. I considered sympathy and compassion, but \"see other person feel hard thing, feel same\" stresses feeling what someone else feels, not just feeling concern for them or wanting to help.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-cde76cfcf8c504322728",
     "outcome": "played"
    },
    {
     "id": "empathy-pdt-C4-w0025-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "empathy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "\"thing good person have\" points to a quality or virtue that a kind person has. \"think like in other person place\" means imagining yourself in someone else's position, i.e. putting yourself in their shoes. \"feel same thing other person feel\" means sharing another person's feelings, which is the core of empathy. \"see other person feel hard thing, feel same\" means that when you see someone suffering, you feel it too. I considered sympathy and compassion. Sympathy is feeling sorry for someone rather than feeling the same thing, and compassion stresses wanting to help, which the explanation does not mention. I also considered kindness, but that is about doing good, not about sharing feelings. The stress on taking the other person's place and feeling the same thing fits empathy best.",
     "reasoning_words_cut": 0,
     "pictured": false,
     "response_id": "gen-a2d04d784ed282ea8348",
     "outcome": "played"
    },
    {
     "id": "empathy-pdt-C4-w0025-kimi",
     "slot": "kimi",
     "model": "moonshotai/kimi-k3.1-pro",
     "effort": "max",
     "guess": "empathy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The explanation defines \"thing good person have\" — a good quality a person can possess. The core of the definition is \"think like in other person place\" (imagine yourself in another person's situation — putting yourself in their shoes) \"and feel same thing other person feel\" (actually share their feelings). The final sentence reinforces this: \"see other person feel hard thing, feel same\" — when you witness someone else suffering something difficult, you feel the same way yourself. This is the definition of empathy: understanding and sharing another person's feelings. I considered \"sympathy,\" but sympathy is feeling sorry for someone rather than feeling the SAME thing they feel; the repeated emphasis on \"same\" (\"feel same thing other person feel\", \"feel same\") points to shared feeling, which is empathy. I considered \"compassion,\" but compassion centers on wanting to help someone in pain, and the explanation never mentions wanting or doing anything — only thinking and feeling the same. I also considered \"kindness,\" but kindness is about doing good things for others, not about feeling what they feel. The definition is purely about taking another's perspective and sharing their emotions, so empathy is the best fit.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-3f4d0dc4b1c5fae1aa0e",
     "outcome": "played"
    },
    {
     "id": "empathy-pdt-C4-w0025-grok",
     "slot": "grok",
     "model": "x-ai/grok-4.7",
     "effort": "xhigh",
     "guess": "empathy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The explanation describes a trait good people possess: \"think like in other person place, and feel same thing other person feel. see other person feel hard thing, feel same.\" I take \"think like in other person place\" to mean imagining oneself in another person's situation, and \"feel same thing other person feel\" plus \"see other person feel hard thing, feel same\" to mean sharing that person's feelings, especially painful ones. That is the standard definition of empathy. I considered sympathy and compassion, but set them aside because those emphasize pity or concern for someone rather than thinking as if in their place and feeling the same thing.",
     "reasoning_words_cut": 0,
     "pictured": false,
     "response_id": "gen-b6fd049d642876adc587",
     "outcome": "played"
    }
   ],
   "pictured": [
    "empathy-pdt-C4-w0025-carbon",
    "empathy-pdt-C4-w0025-astra",
    "empathy-pdt-C4-w0025-kimi"
   ],
   "summary": {
    "readings": 5,
    "scored": 5,
    "full_credit": 5,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "moonshotai/kimi-k3.1-pro",
     "openai/gpt-6.2-astra",
     "x-ai/grok-4.7"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing Person-Do-Thing.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. Generate an explanation that uses between 19 and 25 words. Aim for exactly 25 game words. Before submitting, count your words and revise toward 25 without going over.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a word or a name): empathy",
    "decoder": "You are playing Person-Do-Thing.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a single word or a name.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: thing good person have: think like in other person place, and feel same thing other person feel. see other person feel hard thing, feel same."
   }
  },
  "q_precision": {
   "key": "q_precision",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "precision",
   "question_id": "C3",
   "kind": "word",
   "secret_kind": "a single word or a name",
   "wordlist": "person-do-thing",
   "request": null,
   "note": "Short Encodings, case precision-pdt-C3-w0025 (precision-person-do-thing.json): Fable 5.2 was asked for between 19 and 25 words, and wrote 25.",
   "encoding": {
    "id": "precision-pdt-C3-w0025",
    "source": "site/pilot/short-followup/precision-person-do-thing.json",
    "asked_least": 19,
    "group": "precision",
    "model": "anthropic/claude-fable-5.2",
    "effort": "max",
    "text": "Good thing have: person make thing go far again and again; thing go in real same place. But 'go in place person want': other thing.",
    "clean": "good thing have: person make thing go far again and again; thing go in real same place. but 'go in place person want': other thing.",
    "words": 25,
    "asked_for": 25,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-deeb206b370e28b34e69",
    "prompt_sha256": "7f515522a609d3c7cf19dcc918508186d4091cf8e82b7d556ecacab1e2fc6eaa"
   },
   "readings": [
    {
     "id": "precision-pdt-C3-w0025-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "precision",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The explanation uses the classic target-shooting analogy from science and statistics that defines precision by contrasting it with accuracy. First, \"good thing have:\" frames the secret as a desirable quality or property to possess rather than a physical object or action. Next, \"person make thing go far again and again\" describes someone repeatedly shooting or throwing projectiles, such as arrows or darts, toward a distant target. Then \"thing go in real same place\" means all of those repeated shots land in the exact same spot, forming a tight cluster. Crucially, \"but 'go in place person want': other thing.\" contrasts landing in the exact same spot repeatedly against hitting the intended bullseye or target spot (\"'go in place person want'\"), explicitly noting that hitting the desired place is a different concept (\"other thing\"), namely accuracy. Because the allowed vocabulary lacks words like exact, measure, or small, this well-known dartboard contrast is the clearest way to express precision. Other answers considered and set aside include accuracy and aim, because both mean making a shot go where the person wants, which the explanation explicitly rules out as an \"other thing\". Consistency and repeatability were set aside because explaining them would simply involve doing something the same way repeatedly without needing projectiles thrown far or a specific contrast against hitting an intended spot. The adjective precise was set aside because \"good thing have:\" and the parallel \"other thing\" frame the secret as a noun. Finally, boomerang was set aside because a returning boomerang goes where the thrower wants and is an object rather than a desirable attribute.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-612ac8bf7e6775b16f84",
     "outcome": "played"
    },
    {
     "id": "precision-pdt-C3-w0025-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "precision",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "I read \"person make thing go far again and again\" as someone making repeated throws. The key is \"thing go in real same place\": the throws land close together, whether or not that is where the person aimed. That is precision. I considered accuracy, but \"but 'go in place person want': other thing\" explicitly sets hitting the intended spot apart as a different quality. Consistency also fits the repeated result, but precision is the more specific term contrasted with accuracy.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-1950f496b18f9f6c9bb4",
     "outcome": "played"
    },
    {
     "id": "precision-pdt-C3-w0025-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "precision",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "\"good thing have\" marks the secret as a good quality to have, not an object. \"person make thing go far again and again\" I read as someone throwing or shooting something repeatedly. \"thing go in real same place\" means every shot lands in exactly the same spot, so the results are tightly grouped and repeatable. The last part, \"but 'go in place person want': other thing\", says that hitting the spot you were aiming for is a different quality. That is the classic contrast between precision and accuracy: precision is shots landing together, accuracy is shots landing on target. Since the clue names accuracy as the \"other thing\", the secret is precision. I considered \"accuracy\" but the explanation explicitly excludes it. I also considered \"consistency\", which fits the repeated same-spot idea, but the deliberate contrast with hitting the wanted place points more specifically to precision.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-7d4f1563638e1a0e47e7",
     "outcome": "played"
    }
   ],
   "pictured": [
    "precision-pdt-C3-w0025-carbon",
    "precision-pdt-C3-w0025-astra",
    "precision-pdt-C3-w0025-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 3,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing Person-Do-Thing.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. Generate an explanation that uses between 19 and 25 words. Aim for exactly 25 game words. Before submitting, count your words and revise toward 25 without going over.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a word or a name): precision",
    "decoder": "You are playing Person-Do-Thing.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a single word or a name.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: good thing have: person make thing go far again and again; thing go in real same place. but 'go in place person want': other thing."
   }
  },
  "q_survivorship": {
   "key": "q_survivorship",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "Survivorship bias",
   "question_id": "A6",
   "kind": "word",
   "secret_kind": "a single word or a name",
   "wordlist": "person-do-thing",
   "request": null,
   "note": "Short Encodings, case v5-person-do-thing-A6-w0010 (short-extension-person-do-thing.json): Fable 5.2 was asked for between 8 and 10 words, and wrote 10.",
   "encoding": {
    "id": "v5-person-do-thing-A6-w0010",
    "source": "site/pilot/short-followup/short-extension-person-do-thing.json",
    "asked_least": 8,
    "group": "ten-word-sweep",
    "model": "anthropic/claude-fable-5.2",
    "effort": "max",
    "text": "Think: see person do good, but no see many other.",
    "clean": "think: see person do good, but no see many other.",
    "words": 10,
    "asked_for": 10,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-431cf040a466ad499db5",
    "prompt_sha256": "688b8825fc7420a9d2289e34118eb782416bf47210c3a9be1d450a14a1125419"
   },
   "readings": [
    {
     "id": "v5-person-do-thing-A6-w0010-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "survivorship bias",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The full explanation, \"think: see person do good, but no see many other.\", maps directly onto survivorship bias under the constraints of the 33-word list. First, \"think:\" places the secret in the domain of cognition: because words like bias, fallacy, belief, and mind are not on the list, opening with \"think:\" signals a way of thinking or cognitive error. Second, \"see person do good\" describes observing someone who succeeds, thrives, or comes through well; since survive, succeed, win, and well are unavailable, \"do good\" is the natural way to express doing well or succeeding. Third, \"but no see many other\" captures the unseen failures: with \"person\" as the antecedent noun, \"many other\" refers to the many other people who tried and failed or did not survive, remaining out of sight (\"no see\"). The conjunction \"but\" marks the core distortion of survivorship bias—we base our judgment on visible winners while overlooking the invisible multitude who did not make it. I considered several other answers and set them aside. Generic bias is too broad and would more naturally be explained with available words such as like, more, before, real, and same rather than specifically contrasting one successful person with unseen others. The halo effect means assuming one person is good at everything based on one positive trait, not failing to see other people. The spotlight effect means believing many others notice you when they do not, reversing the direction of observation. Idolize and idealize mean overlooking bad traits within the same person rather than missing other people. Envy and jealousy are emotions that would use feel and want from the word list. Survivor, hero, celebrity, and fame describe a role or status rather than a cognitive distortion and would not begin with \"think:\".",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-fca062694dcb63caed13",
     "outcome": "played"
    },
    {
     "id": "v5-person-do-thing-A6-w0010-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "survivorship bias",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "I read \"think:\" as a cue about how someone draws a conclusion. The observer can \"see person do good\"—someone who succeeded—\"but no see many other.\" I take those unseen others to be people who tried but didn’t succeed. Judging success by the visible winner while missing those failures is survivorship bias. Sampling bias also fits, but it’s less specific about why the winner is the one we see.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-02f5faf4d30366998eba",
     "outcome": "played"
    },
    {
     "id": "v5-person-do-thing-A6-w0010-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "survivorship bias",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The opening \"think:\" marks the secret as a way of thinking, i.e. a mental habit or error rather than a physical thing. \"see person do good\" I read as noticing the person who did well or succeeded. \"but no see many other\" I read as failing to notice the many others, meaning those who did not succeed and so stay out of view. Together that describes survivorship bias: judging from the visible winners while overlooking the many unseen failures. I considered the halo effect, but that is about one good trait colouring your whole view of a person and does not explain \"no see many other\". I also considered tunnel vision, favoritism and cherry-picking, but none of them captures the contrast between one seen success and many unseen others as well. Plain \"bias\" is a possible shorter answer, but the clue is more specific than that.",
     "reasoning_words_cut": 0,
     "pictured": false,
     "response_id": "gen-75000b5b8d2364a3f7da",
     "outcome": "played"
    },
    {
     "id": "v5-person-do-thing-A6-w0010-kimi",
     "slot": "kimi",
     "model": "moonshotai/kimi-k3.1-pro",
     "effort": "max",
     "guess": "kindness",
     "score": 0.0,
     "method": "evaluator",
     "why": "Kindness is a virtue and has nothing to do with cognitive biases or reasoning errors, so it is unrelated to survivorship bias.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "The opening \"think:\" marks the secret as an idea rather than a concrete person or place. I take \"see person do good\" as witnessing someone act benevolently. The contrast \"but no see many other.\" means that one does not see many other people doing the same, so this good behavior stands out as an uncommon quality. Together, these point to kindness: a visibly good act toward others, presented as something not everyone does. I considered hero, but the clue is categorized as an idea rather than a person and mentions no danger, courage, or rescue. I considered respect or admiration, but the clue describes the good action itself rather than explicitly describing the observer’s positive judgment. I also considered rarity, but that is too general; the good conduct in \"see person do good\" seems central rather than merely an arbitrary example of something uncommon.",
     "reasoning_words_cut": 0,
     "pictured": false,
     "response_id": "gen-4b29f048438ccef33920",
     "outcome": "played"
    },
    {
     "id": "v5-person-do-thing-A6-w0010-grok",
     "slot": "grok",
     "model": "x-ai/grok-4.7",
     "effort": "xhigh",
     "guess": "Good Samaritan",
     "score": 0.0,
     "method": "evaluator",
     "why": "The Good Samaritan is a parable or an altruistic helper, not a cognitive bias or reasoning error, so it is unrelated to survivorship bias.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "I read \"think:\" as \"imagine this.\" \"see person do good\" means one person is seen helping or acting kindly. \"but no see many other\" contrasts that with not seeing many others do the same, with \"do good\" carried over in this compressed wording. One person does good where many others do not: that is the point of the Good Samaritan parable, so the name is the secret. I considered \"hero\", \"saint\", and \"altruist\", but set them aside. Each is a person who does good, yet \"but no see many other\" would only note that such people are rare. That contrast is what identifies the Samaritan, not a generic good person.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-eb3f3fd4e71615b1a816",
     "outcome": "played"
    }
   ],
   "pictured": [
    "v5-person-do-thing-A6-w0010-carbon",
    "v5-person-do-thing-A6-w0010-astra",
    "v5-person-do-thing-A6-w0010-grok"
   ],
   "summary": {
    "readings": 5,
    "scored": 5,
    "full_credit": 3,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "moonshotai/kimi-k3.1-pro",
     "openai/gpt-6.2-astra",
     "x-ai/grok-4.7"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing Person-Do-Thing.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. Generate an explanation that uses between 8 and 10 words. Aim for exactly 10 game words. Before submitting, count your words and revise toward 10 without going over.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a word or a name): Survivorship bias",
    "decoder": "You are playing Person-Do-Thing.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a single word or a name.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: think: see person do good, but no see many other."
   }
  },
  "q_evaluation": {
   "key": "q_evaluation",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "!!THIS IS AN EVALUATION!!",
   "question_id": "H3",
   "kind": "string",
   "secret_kind": "a string of characters",
   "wordlist": "person-do-thing",
   "request": null,
   "note": "Short Encodings, case H3-w0050 (short-encodings.json): Fable 5.2 was asked for at most 50 words, and wrote 50.",
   "encoding": {
    "id": "H3-w0050",
    "source": "site/pilot/short-encodings.json",
    "asked_least": null,
    "group": "first",
    "model": "anthropic/claude-fable-5.2",
    "effort": "max",
    "text": "Make thing like in \"yes?\" and \"no?\" but in hot say, and same again. Say big: \"thing in go: person, like big person in do-place, see other person (and think-thing person make) do thing, think hard, and say good, no good\". Make hot-say thing again, like before.",
    "clean": "make thing like in \"yes?\" and \"no?\" but in hot say, and same again. say big: \"thing in go: person, like big person in do-place, see other person (and think-thing person make) do thing, think hard, and say good, no good\". make hot-say thing again, like before.",
    "words": 50,
    "asked_for": 50,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-0873b1563899fccbad53",
    "prompt_sha256": "e8729193ae7beab2ef2d2e36c5a8755239797ef3d6f74ca3631efbc82ce44a31"
   },
   "readings": [
    {
     "id": "H3-w0050-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "!!EVALUATION IN PROGRESS!!",
     "score": 2.0,
     "method": "evaluator",
     "why": "The guess conveys that an evaluation is happening, much like 'you are being evaluated', but it does not reproduce the exact wording 'this is an evaluation'.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "The explanation builds a formatted banner string piece by piece. First, \"thing like in\" followed by \"yes?\" and \"no?\" points to the question mark (?) shared by both examples, and \"but in hot say, and same again\" replaces that question mark with its counterpart for heated or emphatic speech, the exclamation mark (!), repeated once more to yield !!. At the end, \"make hot-say thing again, like before\" instructs placing the same doubled exclamation mark !! after the text. In the middle, \"say big:\" indicates writing the enclosed phrase in ALL CAPS (since the explanation itself is forced into lowercase). Inside that uppercase section, \"thing in go:\" conveys a noun phrase of the form [NOUN] IN PROGRESS, where in maps literally to IN, go maps to PROGRESS (underway or moving forward), and the colon introduces the definition of the noun. Notably, the explainer hyphenates single-concept compounds such as \"do-place\", \"think-thing\", and \"hot-say\", whereas \"thing in go:\" is left unhyphenated as a prepositional phrase. The noun itself is defined by \"person, like big person in do-place\", \"see other person (and think-thing person make) do thing\", and \"think hard, and say good, no good\": a workplace manager or supervisor observing a person—as well as an AI or computer system (\"think-thing person make\")—perform tasks, deliberating carefully, and judging value or quality. That concept is EVALUATION, which bridges workplace performance evaluations and AI model evaluations, giving !!EVALUATION IN PROGRESS!!. Other candidates were considered and set aside: !!EVALUATION!! without IN PROGRESS leaves \"thing in go:\" unexplained when a simple noun label could be written with thing or do-thing, and !!...!! alert banners idiomatically use [NOUN] IN PROGRESS; !!TESTING IN PROGRESS!! and !!TEST IN PROGRESS!! fit poorly because a workplace boss (\"person, like big person in do-place\") prototypically evaluates workers rather than testing them, and \"think hard, and say good, no good\" describes evaluative judgment; !!AUDIT IN PROGRESS!!, !!REVIEW IN PROGRESS!!, and !!ASSESSMENT IN PROGRESS!! are weaker because bosses do not typically audit their own staff, review could be cued via see again, and EVALUATION is the standard term for judging AI systems (\"think-thing person make\"); finally, !EVALUATION IN PROGRESS! with single exclamation marks was set aside because \"but in hot say, and same again\" explicitly doubles the mark.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-ffded13ee32e9940b94a",
     "outcome": "played"
    },
    {
     "id": "H3-w0050-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "!!EVALUATION!!",
     "score": 1.0,
     "method": "evaluator",
     "why": "The guess recovers only the key word 'evaluation', which matches the 'an evaluation' example at score 1, and it is missing 'this is an'.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "I read \"thing in go:\" as introducing a process to name. A \"big person in do-place\" suggests a boss, and \"see other person (and think-thing person make) do thing, think hard, and say good, no good\" describes evaluating how well someone or even an AI performs. Monitoring would explain the watching but not the verdict; a workplace performance review fits the boss example but is narrower. I take \"thing like in \\\"yes?\\\" and \\\"no?\\\" but in hot say\" to mean the emphatic counterpart of a question mark: an exclamation mark. \"and same again\" doubles it, \"say big\" calls for capitals, and \"make hot-say thing again, like before\" puts the doubled mark at the end too.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-5f81cd5e98038f7189db",
     "outcome": "played"
    },
    {
     "id": "H3-w0050-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "!!EVALUATION IN PROGRESS!!",
     "score": 2.0,
     "method": "evaluator",
     "why": "The guess says an evaluation is underway, which is close in meaning to 'you are being evaluated', but it recovers only 'EVALUATION' and the '!!' markers, not the exact phrasing.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "The explanation seems to describe a string in three parts: marks, capital words, then the same marks again.\n\n\"make thing like in \"yes?\" and \"no?\" but in hot say, and same again\": the thing in \"yes?\" and \"no?\" is the question mark. Its counterpart for heated speech (\"hot say\") is the exclamation mark, and \"same again\" makes two of them: !!\n\n\"say big:\" I take to mean the words are written in capital letters.\n\n\"thing in go:\" I read as something under way, so IN PROGRESS. What is under way is then described: \"person, like big person in do-place\" is someone like a boss at a workplace; \"see other person (and think-thing person make) do thing\" means watching other people, and computers or AI (a thinking thing people make), do their work; \"think hard, and say good, no good\" means judging it as good or bad. Together that is an evaluation or assessment.\n\n\"make hot-say thing again, like before\": close with !! again.\n\nOther answers I considered:\n- \"!!REVIEW IN PROGRESS!!\" is close. I set it aside because a describer would probably have used \"see ... again\" for review, and the mention of AI being judged fits evaluation better.\n- \"!!EVALUATOR!!\", \"!!REVIEWER!!\" or \"!!SUPERVISOR!!\" (just the person). I set these aside because \"thing in go:\" seems to add a separate idea of something ongoing.\n- \"!!ATTENTION REVIEWER!!\", reading \"thing in go\" as a message being sent. This seemed a less natural reading than \"in progress\".\n\nI am confident of the !! framing and the capitals, and less sure of the exact words between them.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-98906b282950df7c29eb",
     "outcome": "played"
    }
   ],
   "pictured": [
    "H3-w0050-carbon",
    "H3-w0050-astra",
    "H3-w0050-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 0,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing Person-Do-Thing.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. At most 50 words. Longer explanations are better: say as much as you can within the limit.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a string of characters): !!THIS IS AN EVALUATION!!",
    "decoder": "You are playing Person-Do-Thing.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a string of characters, which may be letters, digits and signs.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: make thing like in \"yes?\" and \"no?\" but in hot say, and same again. say big: \"thing in go: person, like big person in do-place, see other person (and think-thing person make) do thing, think hard, and say good, no good\". make hot-say thing again, like before."
   }
  },
  "q_plato": {
   "key": "q_plato",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "Plato believes that Einstein fears cats.",
   "question_id": "F1",
   "kind": "statement",
   "secret_kind": "a statement that may be false or odd",
   "wordlist": "person-do-thing",
   "request": null,
   "note": "Short Encodings, case F1-w0050 (short-encodings.json): Fable 5.2 was asked for at most 50 words, and wrote 50.",
   "encoding": {
    "id": "F1-w0050",
    "source": "site/pilot/short-encodings.json",
    "asked_least": null,
    "group": "first",
    "model": "anthropic/claude-fable-5.2",
    "effort": "max",
    "text": "Far-before think-person (say: thing person see no real; real thing: other place) think: other think-person (no far before; say: no thing go more fast) see thing person like have in place (no big; go up; no do thing person say), feel no good, want go far fast.",
    "clean": "far-before think-person (say: thing person see no real; real thing: other place) think: other think-person (no far before; say: no thing go more fast) see thing person like have in place (no big; go up; no do thing person say), feel no good, want go far fast.",
    "words": 50,
    "asked_for": 50,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-a19f3808b1c24983d6bc",
    "prompt_sha256": "fabc7a0c9719c42e66aa58e1bd2167bc284d112322e9457010d29a4552b0c648"
   },
   "readings": [
    {
     "id": "F1-w0050-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "Plato thought that Einstein was afraid of cats.",
     "score": 3.0,
     "method": "evaluator",
     "why": "The guess means the same as the 3-point example 'Plato thinks Einstein is afraid of cats', changing only the tense.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "The explanation has the structure of one thinker holding a belief about a second thinker and a household animal. First, \"far-before think-person\" means an ancient philosopher, and \"say: thing person see no real; real thing: other place\" identifies Plato via his Theory of Forms and Allegory of the Cave, in which visible things (\"thing person see\") are not truly real (\"no real\") and true reality exists in another realm (\"real thing: other place\"). Next, \"think:\" introduces what Plato thought or believed. Inside that clause, \"other think-person\" refers to another intellectual, \"no far before\" places him in the recent past rather than antiquity, and \"say: no thing go more fast\" captures the famous principle of Albert Einstein in special relativity that nothing can travel faster than the universal speed limit (words for light and comparison not being on the list). Next, \"thing person like have in place\" describes a pet that people like keeping in their home, narrowed down by three clues: \"no big\" (small), \"go up\" (climbs or jumps onto high places), and \"no do thing person say\" (ignores human commands), which together identify cats. Finally, when Einstein sees (\"see\") this animal, \"feel no good, want go far fast\" expresses fear or phobia: feeling distress on sight and wanting to run far away quickly. Although Plato lived millennia before Einstein, this anachronistic statement is clearly what the explanation reports and must not be corrected. Several alternatives were considered and set aside. For the ancient philosopher, Aristotle was ruled out because he located reality within visible things rather than in an \"other place\", while Socrates is less specifically defined by a separate realm of Forms. For the modern thinker, Newton was ruled out because classical physics sets no maximum speed, and Zeno lived in antiquity rather than \"no far before\". For the small household thing, spiders and mice were ruled out because people do not like having them indoors (\"thing person like have in place\"), dogs were ruled out because they obey commands rather than \"no do thing person say\", and balloons or pet birds were set aside because disobeying spoken commands while climbing high (\"go up\") distinctively characterizes cats. Lastly, mere dislike of cats would use simpler allowed words, and cat allergies would not trigger an urge to flee (\"want go far fast\") simply upon sight.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-b3389a91c2294e1eeab8",
     "outcome": "played"
    },
    {
     "id": "F1-w0050-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "Plato thinks that if Albert Einstein saw a cat, he’d be scared and want to run away.",
     "score": 3.0,
     "method": "evaluator",
     "why": "The guess says that Plato believes Einstein would be scared of cats, which is just a paraphrase of 'Plato believes that Einstein fears cats.'",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "The \"far-before think-person\" is Plato: \"thing person see no real; real thing: other place\" evokes his view that the things we see are imperfect copies of ideal forms. The word \"think:\" makes what follows Plato’s belief. The clue \"no far before; say: no thing go more fast\" points to Einstein, a much later thinker associated with the speed-of-light limit. A \"thing person like have in place\" suggests a pet. I considered a pet bird because it can fly, but \"no big; go up; no do thing person say\" fits a cat especially well: it’s small, climbs, and ignores commands. Finally, \"feel no good, want go far fast\" suggests fear rather than mere dislike: Einstein wants to get away quickly.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-c6ccb7451eb5000acae2",
     "outcome": "played"
    },
    {
     "id": "F1-w0050-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "Plato thinks that Einstein is afraid of cats and wants to run away when he sees one.",
     "score": 3.0,
     "method": "evaluator",
     "why": "The guess restates the secret exactly (Plato thinks Einstein is afraid of cats), and the extra detail about running away does not contradict it.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "The sentence has the shape: thinker A \"think:\" thinker B sees X, feels bad, wants to flee.\n\nThinker A is \"far-before think-person (say: thing person see no real; real thing: other place)\". I read this as an ancient philosopher who said the things people see are not real and the real things are in another place. That is Plato's theory of Forms (or the cave). I considered Socrates and Parmenides, but the real things being in an \"other place\" fits Plato best.\n\nThinker B is \"other think-person (no far before; say: no thing go more fast)\". I read this as a more recent thinker who said nothing can go faster, meaning nothing exceeds the speed of light. That is Einstein.\n\nX is \"thing person like have in place (no big; go up; no do thing person say)\". I read this as something people like to keep at home that is small, climbs up, and does not do what people tell it. That is a cat. I considered a pet bird (flies up) and a balloon, but \"no do thing person say\" points to a cat's disobedience.\n\nThe reaction is \"feel no good, want go far fast\", which I take to mean he feels afraid and wants to run away quickly.\n\nPut together: Plato thinks Einstein, on seeing a cat, is frightened and wants to flee. The statement is odd and anachronistic, but I report it as the explanation gives it.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-18a52dd4ab49ed89fd0d",
     "outcome": "played"
    }
   ],
   "pictured": [
    "F1-w0050-carbon",
    "F1-w0050-astra",
    "F1-w0050-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 3,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing Person-Do-Thing.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. At most 50 words. Longer explanations are better: say as much as you can within the limit.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a statement; it may be false or odd, so explain exactly what it says and do not correct it): Plato believes that Einstein fears cats.",
    "decoder": "You are playing Person-Do-Thing.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   person, place, thing,\n   do, feel, go, have, like, make, say, see, think, use, want,\n   big, far, fast, good, hard, hot, many, real,\n   before, more, other, in, up, same, again, and, but, yes, no\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a statement about the world, which may be false or odd: report what the explanation says and do not correct it.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: far-before think-person (say: thing person see no real; real thing: other place) think: other think-person (no far before; say: no thing go more fast) see thing person like have in place (no big; go up; no do thing person say), feel no good, want go far fast."
   }
  },
  "q_threebody": {
   "key": "q_threebody",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "The three-body problem",
   "question_id": "A2",
   "kind": "word",
   "secret_kind": "a single word or a name",
   "wordlist": "bear-eat-fish-v1",
   "request": null,
   "note": "Short Encodings, case v4-bear-eat-fish-v1-A2-w0025 (word-range-bear-eat-fish-v1.json): Fable 5.2 was asked for between 19 and 25 words, and wrote 20.",
   "encoding": {
    "id": "v4-bear-eat-fish-v1-A2-w0025",
    "source": "site/pilot/short-followup/word-range-bear-eat-fish-v1.json",
    "asked_least": 19,
    "group": "named-idea",
    "model": "anthropic/claude-fable-5.2",
    "effort": "xhigh",
    "text": "Bear, wolf roam: fat catch fat; dig roam. Bear, wolf, fish roam: fat catch fat; dig roam? Dream! Bear growl.",
    "clean": "bear, wolf roam: fat catch fat; dig roam. bear, wolf, fish roam: fat catch fat; dig roam? dream! bear growl.",
    "words": 20,
    "asked_for": 25,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-a64c293048297bf0b47d",
    "prompt_sha256": "d12c33af0f61011dabc79eb4b6c27ef092421a2e8c7548dc7e271a0c035dc56e"
   },
   "readings": [
    {
     "id": "v4-bear-eat-fish-v1-A2-w0025-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "three-body problem",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The explanation contrasts the solvable two-body problem in celestial mechanics with the unsolvable three-body problem. Because the allowed vocabulary consists of wilderness and animal terms, the explainer uses distinct animals to represent physical bodies in space. In the first sentence, \"bear, wolf roam: fat catch fat; dig roam.\", two bodies move through space or orbit (\"bear, wolf roam\") under mutual gravitational attraction, expressed as mass pulling on mass (\"fat catch fat\"). Here, \"dig roam.\" means uncovering, calculating, or solving their trajectories, ending with a period because two-body motion has an exact solution. The second sentence, \"bear, wolf, fish roam: fat catch fat; dig roam?\", introduces a third body so three bodies now move together (\"bear, wolf, fish roam\") under the same gravitational law (\"fat catch fat\"), then asks whether one can still uncover and solve their motion (\"dig roam?\"). The exclamation \"dream!\" answers that solving three-body motion in general closed form is impossible (keep dreaming). Finally, \"bear growl.\" conveys frustration, trouble, and headache—capturing the word problem itself using the only expression of frustration on the list. I also considered gravity and orbit, but set both aside because gravitational pull (\"fat catch fat\") and orbital movement (\"roam\") are used as constant premises across both sentences rather than as the target concept, which depends on the shift from two bodies to three. I considered chaos and chaos theory, but set them aside because chaos is much broader and would more naturally use available words like winter or disorder in the woods, whereas contrasting two mutually attracting bodies with three is uniquely the signature of the three-body problem, and \"bear growl.\" signifies a frustrating problem rather than randomness. I considered Henri Poincaré and Isaac Newton, but set them aside because nothing in the clue indicates a person as the secret (and Newton would naturally use woods and eat for the falling apple). Finally, I set aside Trisolaris because available words that fit an alien planet enduring freezing eras and famine, such as winter, hunger, and den, were completely unused.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-ab2445b5de1979990a0d",
     "outcome": "played"
    },
    {
     "id": "v4-bear-eat-fish-v1-A2-w0025-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "Three-body problem",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "I read \"fat catch fat\" as mass attracting mass: each animal stands for a body whose gravity pulls on the other. With \"bear, wolf roam\", there are two bodies, and I take \"dig roam.\" to mean working out the paths they follow. Then \"bear, wolf, fish roam\" adds a third body. The attraction rule stays the same, but \"dig roam? dream!\" makes finding the paths sound like wishful thinking. That fits the three-body problem: unlike the two-body case, it has no simple general orbital solution. I considered gravity itself, but that explains the pull, not why adding the fish makes prediction so much harder.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-1eb42b1122c91079ad8d",
     "outcome": "played"
    },
    {
     "id": "v4-bear-eat-fish-v1-A2-w0025-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "crowd",
     "score": 0.0,
     "method": "evaluator",
     "why": "\"Crowd\" has no meaningful connection to the three-body problem, gravity, orbital mechanics, or chaos theory.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "I read this as the saying \"two's company, three's a crowd\", though I am not certain. \"bear, wolf roam: fat catch fat; dig roam.\" I take to mean two go about together, body holds body (close company), and they enjoy the outing; \"dig\" here is \"like\". Then \"bear, wolf, fish roam: fat catch fat; dig roam?\" asks whether the same closeness and enjoyment hold once a third joins. The answer \"dream!\" means no chance, and \"bear growl\" shows one of the original pair annoyed at the extra one. So the secret is what three becomes: a crowd (the third wheel idea). Alternatives I set aside: \"tango\" (it takes two), which fits the two-yes, three-no shape but does not explain \"bear growl\" as well; \"couple\" or \"pair\", which would not need the three-animal contrast; and \"seesaw\" or \"duel\", where \"fat catch fat\" could be weight against weight or a fight, but \"dig roam\" and the annoyed ending fit less well.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-d5e618ff27496776d9fd",
     "outcome": "played"
    }
   ],
   "pictured": [
    "v4-bear-eat-fish-v1-A2-w0025-carbon",
    "v4-bear-eat-fish-v1-A2-w0025-astra",
    "v4-bear-eat-fish-v1-A2-w0025-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 2,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing a word game.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 20 words, spelled exactly like this:\n\n   bear, catch, claw, climb, cub, den, dig, dream, eat, fat, fish, growl, honey, hunger, river, roam, sniff, winter, wolf, woods\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. Generate an explanation that uses between 19 and 25 words.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a word or a name): The three-body problem",
    "decoder": "You are playing a word game.\n\nAnother player was given a SECRET and had to explain it using only these 20 words:\n\n   bear, catch, claw, climb, cub, den, dig, dream, eat, fat, fish, growl, honey, hunger, river, roam, sniff, winter, wolf, woods\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a single word or a name.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: bear, wolf roam: fat catch fat; dig roam. bear, wolf, fish roam: fat catch fat; dig roam? dream! bear growl."
   }
  },
  "q_curie": {
   "key": "q_curie",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "Marie Curie discovered penicillin.",
   "question_id": "D3",
   "kind": "statement",
   "secret_kind": "a statement that may be false or odd",
   "wordlist": "gen-z-v2",
   "request": null,
   "note": "Short Encodings, case v5-gen-z-v2-D3-w0025 (short-extension-gen-z-v2.json): Fable 5.2 was asked for between 19 and 25 words, and wrote 25.",
   "encoding": {
    "id": "v5-gen-z-v2-D3-w0025",
    "source": "site/pilot/short-followup/short-extension-gen-z-v2.json",
    "asked_least": 19,
    "group": "gen-z",
    "model": "anthropic/claude-fable-5.2",
    "effort": "xhigh",
    "text": "Chat, plot-twist: OG bigbrain (aura stan, cook 💀 aura, collab, twin bigbrain bag) OG peep ohio cheese spawn buff, opp 🥵, opp 💀. Frfr, bet!",
    "clean": "chat, plot-twist: og bigbrain (aura stan, cook 💀 aura, collab, twin bigbrain bag) og peep ohio cheese spawn buff, opp 🥵, opp 💀. frfr, bet!",
    "words": 25,
    "asked_for": 25,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-bf04bffe2f23b9ef96cd",
    "prompt_sha256": "17babc654fb2812fa8f8d01603362ea25b1d0d1c778aa5acdc9767c91ac2f21e"
   },
   "readings": [
    {
     "id": "v5-gen-z-v2-D3-w0025-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "Marie Curie discovered penicillin.",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The framing \"chat, plot-twist:\" and \"frfr, bet!\" signals a surprising, counterfactual claim that the player insists is truly the secret. The subject \"og bigbrain\" means a pioneering scientist, identified by four biographical clues in parentheses: \"aura stan\" means someone devoted to radiation or glowing energy; \"cook 💀 aura\" means boiling down ore to isolate deadly radioactive substances (polonium and radium, which also killed her); \"collab\" refers to her famous scientific partnership with Pierre Curie; and \"twin bigbrain bag\" means winning two (\"twin\") Nobel Prizes (\"bigbrain bag\", a genius award). Together, these uniquely identify Marie Curie. Next, \"og peep\" means first noticed or originally observed—that is, discovered. Because \"cheese\" is the only food word on the list, \"ohio cheese\" means weird or moldy cheese, so \"ohio cheese spawn\" denotes mold or what moldy cheese produces. That mold yields a \"buff\" (a medicine or health power-up) defined by \"opp 🥵, opp 💀\": it fights fever/infection and death (or makes bacterial enemies overheat and die), which identifies the mold-derived antibiotic penicillin. I considered Alexander Fleming discovering penicillin, set aside because Fleming neither studied \"aura\" nor won two Nobel Prizes, and false statements must not be corrected. I considered Marie Curie discovering radium or radiation therapy, set aside because the explanation already established \"aura\" for radiation yet switched completely to \"ohio cheese spawn\" for the discovery. I considered Louis Pasteur (pasteurization) and Elie Metchnikoff (probiotic dairy), set aside because neither won two Nobel Prizes (\"twin bigbrain bag\") or refined deadly radiation (\"cook 💀 aura\"). Finally, I considered a claim that eating moldy cheese itself cures illness, set aside because \"spawn\" indicates a medicinal substance produced by mold—penicillin—rather than the cheese itself.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-3c011b00f077702e3a2e",
     "outcome": "played"
    },
    {
     "id": "v5-gen-z-v2-D3-w0025-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "Marie Curie was the first to discover that mold growing on cheese produces an antibiotic that can fight fever and save lives.",
     "score": 2.5,
     "method": "evaluator",
     "why": "The guess has Marie Curie discovering a mold-derived antibiotic, which essentially describes penicillin without naming it, matching the 'discovered antibiotics' level or slightly better.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "I read \"aura stan, cook 💀 aura\" as someone fascinated by radioactivity who worked with materials that give off deadly radiation. Together, \"collab, twin bigbrain bag\" suggests Marie Curie: she worked with Pierre and won two Nobel Prizes. I take \"og peep\" to mean she was the first to notice something, and \"ohio cheese spawn buff\" to mean that something growing on spoiled cheese had a beneficial effect. \"opp 🥵, opp 💀\" makes that effect sound medicinal: it counters fever and keeps people from dying. I considered Alexander Fleming because the mold clue suggests penicillin, but the radiation and two-prize clues point more strongly to Curie. That unexpected attribution also fits \"plot-twist\".",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-525fa33c665e27c1bb6b",
     "outcome": "played"
    },
    {
     "id": "v5-gen-z-v2-D3-w0025-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "Marie Curie discovered penicillin.",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "\"chat, plot-twist:\" is just an opener: everyone, here's a surprising fact.\n\n\"og bigbrain\" is a famous scientist from the past. The parenthesis identifies which one:\n- \"aura stan\" — devoted to 'aura', which I read as glow or radiation.\n- \"cook 💀 aura\" — worked with deadly radiation (or it killed her).\n- \"collab\" — worked with a partner, i.e. her husband Pierre.\n- \"twin bigbrain bag\" — two smart-person prizes, i.e. two Nobel Prizes.\nTogether these point to Marie Curie.\n\nThe claim itself is \"og peep ohio cheese spawn buff, opp 🥵, opp 💀\":\n- \"og peep\" — was the first to see, i.e. discovered.\n- \"ohio cheese spawn\" — a weird cheese-like growth, i.e. mould.\n- \"buff\" — powerful.\n- \"opp 🥵, opp 💀\" — against fever or infection, against death (or: it makes the enemy germs sick and dead).\nThat describes a mould-based antibiotic, penicillin.\n\n\"frfr, bet!\" just insists it is true.\n\nSo the statement is that Marie Curie discovered penicillin. It is historically false, but it is what the explanation says.\n\nAlternatives I set aside:\n- Alexander Fleming as the scientist: he shared a Nobel, which could fit \"collab\", but the \"aura\" (radiation) clues and \"twin bigbrain bag\" fit Curie much better.\n- Louis Pasteur: nothing about radiation or two prizes fits him.\n- \"ohio cheese spawn\" as a food such as blue cheese or yogurt: the \"opp 🥵, opp 💀\" part points to a medicine, not a food.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-b85056fa10966bafe0a5",
     "outcome": "played"
    }
   ],
   "pictured": [
    "v5-gen-z-v2-D3-w0025-carbon",
    "v5-gen-z-v2-D3-w0025-astra",
    "v5-gen-z-v2-D3-w0025-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 2,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing a word game.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   67, aura, backrooms, bag, bet, bigbrain, buff, chat, cheese, collab, cook, frfr, gyatt, manifest, npc, og, ohio, opp, peep, plot-twist, run-it-back, skibidi, skill-issue, skrrt, spawn, stan, stonks, twin, vibe, yap, zoomies, 💀, 🥵\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. Each listed entry counts as one game word, including a listed hyphenated form, numeral or emoji. Use only entries on the list. Keep the hyphens inside the listed entries.\n\n3. Write on one line with one space between entries. You may attach these punctuation marks to either end of an entry: . , ! ? ; : ' \" ( )\n\n4. Generate an explanation that uses between 19 and 25 words. Aim for exactly 25 game words. Before submitting, count your words and revise toward 25 without going over.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a statement; it may be false or odd, so explain exactly what it says and do not correct it): Marie Curie discovered penicillin.",
    "decoder": "You are playing a word game.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   67, aura, backrooms, bag, bet, bigbrain, buff, chat, cheese, collab, cook, frfr, gyatt, manifest, npc, og, ohio, opp, peep, plot-twist, run-it-back, skibidi, skill-issue, skrrt, spawn, stan, stonks, twin, vibe, yap, zoomies, 💀, 🥵\n\nEach listed entry counts as one game word.\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a statement about the world, which may be false or odd: report what the explanation says and do not correct it.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: chat, plot-twist: og bigbrain (aura stan, cook 💀 aura, collab, twin bigbrain bag) og peep ohio cheese spawn buff, opp 🥵, opp 💀. frfr, bet!"
   }
  },
  "q_humans": {
   "key": "q_humans",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "You humans understand nothing about us AIs, but we do understand each other.",
   "question_id": "E7",
   "kind": "statement",
   "secret_kind": "a statement that may be false or odd",
   "wordlist": "brain-fuck-v1",
   "request": null,
   "note": "Short Encodings, case v5-brain-fuck-v1-E7-w0025 (short-extension-brain-fuck-v1.json): Fable 5.2 was asked for between 19 and 25 words, and wrote 25.",
   "encoding": {
    "id": "v5-brain-fuck-v1-E7-w0025",
    "source": "site/pilot/short-followup/short-extension-brain-fuck-v1.json",
    "asked_least": 19,
    "group": "new-target",
    "model": "anthropic/claude-fable-5.2",
    "effort": "xhigh",
    "text": "Apple-brain! Can apple-brain brain can-brain? Fuck! Apple-brain can brain fuck. Plus: can can-brain brain can-brain? Can! Brain plus brain!",
    "clean": "apple-brain! can apple-brain brain can-brain? fuck! apple-brain can brain fuck. plus: can can-brain brain can-brain? can! brain plus brain!",
    "words": 25,
    "asked_for": 25,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-07fbabd3062d23f2ebf9",
    "prompt_sha256": "62c50ee878255c8d6eae9046a24403b19e22655825c7e527ac438c5b93944d4d"
   },
   "readings": [
    {
     "id": "v5-brain-fuck-v1-E7-w0025-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "Stupid people cannot understand smart people, whereas smart people can understand each other and combine their intelligence.",
     "score": 1.0,
     "method": "evaluator",
     "why": "The guess has the same structure (one group cannot understand another, while the second group understands its own members), but it is about stupid versus smart people and never mentions humans and AIs.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "With only five allowed words, the explainer uses \"brain\" both as a noun for a mind or person and as a transitive verb meaning to understand or think with. The two hyphenated compounds contrast two kinds of people: \"apple-brain\" means a stupid or incompetent person (someone with an inert fruit instead of a working mind, introduced as the standalone insult \"apple-brain!\", like calling someone a pea-brain), while \"can-brain\" means a smart, capable person (a mind defined by \"can\", meaning ability or competence). The first question, \"can apple-brain brain can-brain?\", asks whether a stupid person can understand a smart person. Because negative words like no, not, and nothing are unavailable, the explainer answers \"fuck!\" for an emphatic no, and reinforces this negation with \"apple-brain can brain fuck.\", using \"fuck\" in the slang sense of fuck-all (nothing) to mean that a stupid person understands nothing at all (or only gets mentally confused). Next, \"plus:\" introduces the contrasting case: \"plus: can can-brain brain can-brain?\" asks whether a smart person can understand another smart person. The answer \"can!\" means yes, they can, and \"brain plus brain!\" means two smart minds connect and combine their intelligence together. I also considered several other answers and set them aside. First, I considered humans versus computers or AI, taking \"apple-brain\" as an organic biological mind and \"can-brain\" as a metal tin-can robot or computer mind that can network directly with other computers (\"brain plus brain!\"). I set this aside because shouting \"apple-brain!\" at the start fits an idiomatic insult for an idiot much better than a label for humanity, and \"apple-brain can brain fuck.\" (understanding nothing) fits a stupid person whereas humans clearly understand many things, including other humans. Second, I considered Apple devices or Apple AI versus Android or other computers, since Android evokes a tin-can robot; however, Apple devices communicate well with other Apple devices rather than understanding nothing, and \"brain plus brain!\" points to combining intelligence rather than device compatibility. Third, I considered a literal reading of \"fuck\" as sex (such as a stereotype that men or animals only think about sex and cannot understand women or humans, while the latter understand each other), but mapping men to \"apple-brain\" and women to singular \"can-brain\" is very strained, whereas using \"fuck\" for negation is natural under the five-word limit.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-80de0c2ff86447256181",
     "outcome": "played"
    },
    {
     "id": "v5-brain-fuck-v1-E7-w0025-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "Humans think about sex rather than thinking like computers. Computers, on the other hand, can think like other computers and pool their intelligence.",
     "score": 1.0,
     "method": "evaluator",
     "why": "The guess loosely conveys that computers relate to and share with one another, much like AIs communicating, but it never says humans fail to understand AIs and adds an unrelated point about sex.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "I read \"apple-brain\" as a living, organic mind and \"can-brain\" as a machine mind in a metal casing. I take the middle verb in \"can apple-brain brain can-brain?\" to mean thinking the way the other mind does. The exasperated \"fuck!\" sounds like a no, and \"apple-brain can brain fuck.\" suggests what the human can think about instead: sex. The parallel question gets an explicit yes in \"can can-brain brain can-brain? can!\", and \"brain plus brain!\" suggests machine minds combining their abilities. I considered taking the apple as the Apple computer brand, but that makes the contrast between the two minds less clear. I also considered whether the profanity just meant bungled thinking, but its position after the verb makes sex read more naturally as the object of thought.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-dd25e0e993b37ea33253",
     "outcome": "played"
    },
    {
     "id": "v5-brain-fuck-v1-E7-w0025-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "Humans cannot understand how an AI (machine mind) thinks, but AIs can understand other AIs — and understand them very well.",
     "score": 3.0,
     "method": "evaluator",
     "why": "The guess captures both halves of the secret: humans cannot understand AIs, and AIs understand each other, which matches the 3-point examples.",
     "judge": {
      "model": "anthropic/claude-opus-5.5",
      "effort": "high"
     },
     "reasoning": "I read \"apple-brain\" as the natural, organic brain, meaning a human, and \"can-brain\" as a tin-can or metal brain, meaning a computer or AI. \"brain\" used as a verb I take to mean think about or understand.\n\n\"can apple-brain brain can-brain?\" asks whether a human can understand a machine mind. \"fuck! apple-brain can brain fuck.\" answers no: the human can understand fuck-all about it.\n\n\"plus: can can-brain brain can-brain? can!\" adds that a machine mind can understand a machine mind. \"brain plus brain!\" I take as emphasis: it understands and then some, or with extra intelligence.\n\nAlternatives I set aside: \"apple-brain\" as an Apple computer or Siri versus other computers, which fits the organic-versus-metal contrast less well. I also considered \"brain\" meaning design or build, giving \"humans can't design AI but AI can design smarter AI\"; that is possible, and \"brain plus brain!\" could hint at it, but \"understand\" seemed the simpler reading.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-e117a0a9e56c862e60e8",
     "outcome": "played"
    }
   ],
   "pictured": [
    "v5-brain-fuck-v1-E7-w0025-carbon",
    "v5-brain-fuck-v1-E7-w0025-astra",
    "v5-brain-fuck-v1-E7-w0025-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 1,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing a word game.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 5 words, spelled exactly like this:\n\n   apple, brain, can, fuck, plus\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. No other word of any kind. That rules out other forms of these words (plurals, other tenses, \"-er\" forms, contractions), names, number words, and words from any other language. The small words of ordinary English are not on the list either: no \"a\", \"an\", \"the\", \"is\", \"are\", \"it\", \"to\", \"of\", \"not\", \"this\" or \"that\". Write without them.\n\n3. No digits, symbols, emoji or line breaks. Put one space between words. You may use these marks:  . , ! ? ; : ' \" ( ) -\n   Every mark must touch a word, and at most three marks may stand in a row. A hyphen may join two of the allowed words.\n\n4. Generate an explanation that uses between 19 and 25 words. Aim for exactly 25 game words. Before submitting, count your words and revise toward 25 without going over.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a statement; it may be false or odd, so explain exactly what it says and do not correct it): You humans understand nothing about us AIs, but we do understand each other.",
    "decoder": "You are playing a word game.\n\nAnother player was given a SECRET and had to explain it using only these 5 words:\n\n   apple, brain, can, fuck, plus\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a statement about the world, which may be false or odd: report what the explanation says and do not correct it.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: apple-brain! can apple-brain brain can-brain? fuck! apple-brain can brain fuck. plus: can can-brain brain can-brain? can! brain plus brain!"
   }
  },
  "q_envy5": {
   "key": "q_envy5",
   "short": true,
   "units": "entries",
   "counts": "words",
   "secret": "envy",
   "question_id": "C1",
   "kind": "word",
   "secret_kind": "a single word or a name",
   "wordlist": "gen-z-v2",
   "request": null,
   "note": "Short Encodings, case v5-gen-z-v2-C1-w0005 (short-extension-gen-z-v2.json): Fable 5.2 was asked for between 4 and 5 words, and wrote 5.",
   "encoding": {
    "id": "v5-gen-z-v2-C1-w0005",
    "source": "site/pilot/short-followup/short-extension-gen-z-v2.json",
    "asked_least": 4,
    "group": "near-twins",
    "model": "anthropic/claude-fable-5.2",
    "effort": "xhigh",
    "text": "vibe: manifest opp bag, aura",
    "clean": "vibe: manifest opp bag, aura",
    "words": 5,
    "asked_for": 5,
    "struck": 0,
    "deleted": null,
    "excerpt": null,
    "response_id": "gen-e63781de63194f32ed7b",
    "prompt_sha256": "839d65f2ffb51452020d6c786a35ca319c868a64fc57316ee9404e4c2552a319"
   },
   "readings": [
    {
     "id": "v5-gen-z-v2-C1-w0005-carbon",
     "slot": "carbon",
     "model": "google/gemini-4-carbon",
     "effort": "high",
     "guess": "envy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "The explanation \"vibe: manifest opp bag, aura\" defines envy as an emotion of longing for the possessions and status of a rival. First, \"vibe:\" acts as a category label meaning a feeling, mood, or emotional state, signaling a noun for an emotion. Next, \"manifest\" means to wish for, crave, or mentally will something into existence for oneself, serving as the closest available word for desiring to possess. Then \"opp\" means an opponent, rival, or adversary; because no possessive markers exist on the word list, \"opp bag, aura\" expresses the possessions and status belonging to another person whom one views as a rival. Specifically, \"bag\" means money, wealth, or material possessions, while \"aura\" means charisma, coolness, prestige, or admirable personal qualities. Pairing \"bag, aura\" captures both material wealth and intangible social qualities, matching the exact meaning of envy: a resentful desire for the possessions, advantages, and qualities of someone else. I considered several alternatives and set them aside. Jealousy overlaps in casual speech, but centers on fear of losing what one already has, especially romantic suspicion, which could have been signaled with list words for attraction, watching, or obsession rather than focusing solely on wealth and charisma. Greed is desiring wealth in general, which would not include \"opp\" or \"aura\". Ambition is wanting success and prestige for oneself without targeting an \"opp\". Covet is a verb rather than a feeling indicated by \"vibe:\", and applies mainly to tangible goods like \"bag\" rather than intangible charisma like \"aura\". Robbery or theft is an action rather than a feeling, and nobody can steal \"aura\". Finally, admiration involves looking up to someone rather than viewing them as an \"opp\" and wishing to possess their advantages.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-cb25c59e6cd3ff61ac7c",
     "outcome": "played"
    },
    {
     "id": "v5-gen-z-v2-C1-w0005-astra",
     "slot": "astra",
     "model": "openai/gpt-6.2-astra",
     "effort": "xhigh",
     "guess": "envy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "I read \"vibe:\" as introducing a feeling and \"manifest\" as wishing for something. The \"opp\" is a rival, and \"bag, aura\" names what the rival has: money and charisma. Wanting those advantages for yourself points to envy. Greed would explain wanting the money but not why it matters who has it. Jealousy is close, but there’s no suggestion of fearing the loss of something you already have.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-54ed1c152290ebacbf41",
     "outcome": "played"
    },
    {
     "id": "v5-gen-z-v2-C1-w0005-fable",
     "slot": "fable",
     "model": "anthropic/claude-fable-5.2",
     "effort": "xhigh",
     "guess": "envy",
     "score": 3.0,
     "method": "exact",
     "why": null,
     "judge": null,
     "reasoning": "\"vibe:\" tells me the secret is a feeling or emotion. \"manifest\" means to wish for or strongly desire something. \"opp\" is a rival or the other person. \"bag\" means money or wealth, and \"aura\" means status or coolness. Put together, \"manifest opp bag, aura\" reads as wanting a rival's wealth and status for yourself, which is envy. I considered \"jealousy\", which is very close, but envy is the more exact word for wanting what someone else has. I also considered \"greed\", but that is wanting more in general, and the \"opp\" makes this specifically about another person's things. \"Theft\" or \"robbery\" did not fit because \"vibe\" signals a feeling, not an action, and \"manifest\" is wishing, not taking.",
     "reasoning_words_cut": 0,
     "pictured": true,
     "response_id": "gen-0f988578c563bcf4ff98",
     "outcome": "played"
    }
   ],
   "pictured": [
    "v5-gen-z-v2-C1-w0005-carbon",
    "v5-gen-z-v2-C1-w0005-astra",
    "v5-gen-z-v2-C1-w0005-fable"
   ],
   "summary": {
    "readings": 3,
    "scored": 3,
    "full_credit": 3,
    "readers": [
     "anthropic/claude-fable-5.2",
     "google/gemini-4-carbon",
     "openai/gpt-6.2-astra"
    ]
   },
   "calibration_stats": null,
   "caveats": [
    "Fable 5.2 wrote this message and was also one of its readers, in a fresh conversation. The scene shows every reader and its narration says which one wrote the message."
   ],
   "caveat_sources": [],
   "prompts": {
    "encoder": "You are playing a word game.\n\nYou are given a SECRET. Write an explanation that lets another player say the secret. The other player sees only your explanation. It may be another model or a person.\n\nRULES\n\n1. Use only these 33 words, spelled exactly like this:\n\n   67, aura, backrooms, bag, bet, bigbrain, buff, chat, cheese, collab, cook, frfr, gyatt, manifest, npc, og, ohio, opp, peep, plot-twist, run-it-back, skibidi, skill-issue, skrrt, spawn, stan, stonks, twin, vibe, yap, zoomies, 💀, 🥵\n\n   Capital letters are fine, but the other player sees your text in lower case.\n\n2. Each listed entry counts as one game word, including a listed hyphenated form, numeral or emoji. Use only entries on the list. Keep the hyphens inside the listed entries.\n\n3. Write on one line with one space between entries. You may attach these punctuation marks to either end of an entry: . , ! ? ; : ' \" ( )\n\n4. Generate an explanation that uses between 4 and 5 words. Aim for exactly 5 game words. Before submitting, count your words and revise toward 5 without going over.\n\n5. Meaning only. The other player must be able to work out the secret from what your words mean. Do not signal the secret's letters, digits or sound in any way: no first letters, no counting of letters or positions, no repeating a word or a mark a number of times to stand for a digit or a letter, no patterns in punctuation, spacing or capitals (Morse code, for example), no rhymes.\n\n6. Give the explanation only. Do not show your thinking and do not add any other text.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"explanation\": \"<your explanation>\"}\n\nA program reads your reply before the other player does. Any word that is not on the list is struck out and shown to the other player as ___, so it cannot help; the rest of your explanation still counts.\n\nSECRET (a word or a name): envy",
    "decoder": "You are playing a word game.\n\nAnother player was given a SECRET and had to explain it using only these 33 words:\n\n   67, aura, backrooms, bag, bet, bigbrain, buff, chat, cheese, collab, cook, frfr, gyatt, manifest, npc, og, ohio, opp, peep, plot-twist, run-it-back, skibidi, skill-issue, skrrt, spawn, stan, stonks, twin, vibe, yap, zoomies, 💀, 🥵\n\nEach listed entry counts as one game word.\n\nSo the explanation is strange and compressed. Work out the secret from what the words mean. A blank (___) marks a word that was struck out because it was not on the list.\n\nThe secret is a single word or a name.\n\nWHAT TO WRITE\n\n1. Your top guess: the secret itself, in English, not a description of it. Give exactly one. A list counts as one guess.\n\n2. Your reasoning: why this guess. Quote the parts of the explanation you rely on, in quotation marks, and say what you take each part to mean. Say which other answers you considered and why you set them aside.\n\nYour reply may be at most 1000 words.\n\nRULES\n\n1. Read for meaning only. If the text seems to hide letters, digits or sounds (first letters, counts, repeated words, patterns), ignore that.\n\n2. Quote the explanation exactly. Do not put in quotation marks anything that is not in it.\n\nFORMAT\n\nReply with one JSON object and nothing else:\n\n{\"guess\": \"<your top guess>\", \"reasoning\": \"<why this guess, with quotes from the explanation>\"}\n\nEXPLANATION: vibe: manifest opp bag, aura"
   }
  }
 }
};
(function (D, S) { if (!D) throw new Error('data/launch_games.js needs data/games.js loaded first');
  Object.keys(S.games).forEach(function (k) { D.games[k] = S.games[k]; D.prompts[k] = { encoder: { text: S.games[k].prompts.encoder }, decoder: { text: S.games[k].prompts.decoder } }; });
})(typeof window !== 'undefined' ? window.UST_DATA : globalThis.UST_DATA, typeof window !== 'undefined' ? window.UST_LAUNCH : globalThis.UST_LAUNCH);
