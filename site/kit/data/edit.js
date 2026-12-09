/* UST launch kit: the editor's settings. Everything here changes how a video is cut, and nothing here changes the record.
 *
 * Written by editor.html through tools/studio.mjs. By hand it can be changed too: keep what the last statement
 * of this file assigns plain JSON (double quotes, no comments), because the tools read it as JSON.
 *
 *   rates     how fast each voice speaks: 1 is as recorded, 1.2 is a fifth faster, at the same pitch.
 *             One number for each speaker of data/narration.js (narrator, user, claude, gpt, gemini, grok, kimi, judge,
 *             and friend: the second person in the video of the rules).
 *   pauses    the least silence, in seconds, after a comma, after a colon or semicolon, and after a full stop,
 *             question mark or exclamation mark, where a message of game words is read aloud. A voice runs such
 *             words together ("apple, apple, apple"), so the pause is made longer here. 0 leaves a mark as recorded.
 *             lines: "messages" (only the explainer's message), "all" (every line) or "none".
 *   pace      the silent steps of a scene: read (a guesser reads the message), think (thinking), gaps (the waits
 *             between steps), place (placing things: a mail's flight, a file opening, the next figure coming on).
 *             1 is as built, 0.5 takes half the time, 2 twice.
 *   defaults  what every scene does unless it says otherwise:
 *             explain   "short" (each guesser reads one passage of its explanation aloud), "full" (all of it), "off"
 *             diagram   true: the picture of the game's setup comes before the game
 *             scores    true: the judge, its knocks and the scores
 *             flow      "ltr": the judge and the explainer stand on the left and the mail goes to the right;
 *                       "rtl": they stand on the right and the mail goes to the left
 *             quiz      true: the secret is a blank and the viewer is asked to guess before the models do
 *             timer     in a quiz, how many seconds the countdown runs after "Do you get it?" (3; 0 for none)
 *             mark_edits  true, and also when it is not there: the page of an explanation that has other words than
 *                       the record's (`explanations`, below) says so beside its length, "abridged" or "edited".
 *                       false leaves the word out, and a viewer then takes the page for the model's own words.
 *   labels    the setup picture's words under the players, for every video (the editor's Words panel, "The setup
 *             picture"): giver, writer, reader (when one model reads), readers, judge; {words} in writer stands for
 *             the number of allowed words. name_size and role_size: the size of the names and of the words under
 *             them, in pixels (12 to 60; 25 when left out). gap: the space between a name and the words under it (0 to
 *             80; 22). Leave a key out for the kit's own.
 *   scenes    the same settings for one scene, by its key (plato, theseus, ...), and three more:
 *             passages  which words of a guesser's explanation are read aloud when explain is "short":
 *                       { "1": { "from": 12, "count": 30 } } is guesser 1, 30 words from word 12 (the first word is 0).
 *                       The words are counted in the explanation as it is now, with its other words if it has any.
 *                       A passage that reaches past the end is moved back to fit, and cut when it is longer than
 *                       the whole text. Without it: the passage chosen in data/narration.js, or else the opening.
 *             copy      other words for the title card or for a line of this scene: any of title, subtitle, request,
 *                       intro, rule, lead, readers, explains (the line before the explanations), outro, reveal; for
 *                       the video of the rules, any of its lines by its id (intro, r1, ... outro). One line of text
 *                       each. A changed line has to be recorded again.
 *             explanations  other words for what a guesser wrote: { "1": "the whole text" } is guesser 1. The text
 *                       may have line breaks. It is shown on the explanation's page and read aloud in place of the
 *                       record's. The record files (data/games.js, data/short_games.js) are never changed. In
 *                       data/narration.js both lines of such an explanation carry `edited`: "abridged" when words
 *                       were only taken out (what is left stands in the record in the same order; marks and capital
 *                       letters do not count), "edited" otherwise. A text that says the same as the record is not
 *                       used. A changed explanation has to be recorded again where it is read.
 *   shared    other words for a line that several videos say, by the line's id: setup.1 to setup.4 (the picture of
 *             the setup), quiz.hidden and quiz.ask (a quiz; the banner shows the words of quiz.ask).
 *             { "setup.1": "..." } changes that line in EVERY video, and its one recording has to be made again.
 *
 * After a change to rates, pauses or passages run `node tools/pace_audio.mjs` (the editor does), which makes the
 * paced sound files in assets/audio/paced/ from the recordings. Nothing is recorded again for those three.
 * A passage is cut out of the recording of a whole explanation only while that recording says the words the
 * explanation has now; once it has other words, the passage is a line to record by itself.
 *
 * mark_edits, explanations and shared were added on 24 November 2026. A server (tools/studio.mjs) that was started
 * before that keeps them as it keeps every key it does not know; it checks them once it has been started again.
 */
window.UST_EDIT = {
  "version": 1,
  "rates": { "narrator": 1, "user": 1, "claude": 1, "gpt": 1, "gemini": 1, "grok": 1, "kimi": 1, "friend": 1, "judge": 1 },
  "pauses": { "lines": "messages", "comma": 0.32, "colon": 0.45, "stop": 0.6 },
  "pace": { "read": 1, "think": 1, "gaps": 1, "place": 0.7 },
  "defaults": { "explain": "short", "diagram": true, "scores": true, "flow": "ltr", "quiz": false, "timer": 3 },
  "scenes": {
    "theseus": { "passages": { "1": { "from": 41, "count": 78 } }, "quiz": true },
    "plato": { "diagram": false },
    "shame_brainrot": { "quiz": true, "diagram": false },
    "shame_bear": { "quiz": true },
    "climate_all": { "flow": "rtl" },
    "survivorship": { "quiz": true },
    "q_evaluation": { "quiz": true }
  }
};
