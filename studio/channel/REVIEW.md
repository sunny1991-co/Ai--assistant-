# Review before a video goes public

Owner's rule (21 Dec 2026): "koi bhi video public karne se phele khud puri ache se check karoge, dusre ese channel se
compare karo, jab tumhe lagega ki haan puri video sahi hai … tab puri check kar k public karoge".

So Quiz 2 only makes the videos and puts them in the release `quiz-<date>`. Nothing is uploaded until a reviewer has
looked at every video with this list. Quiz 3 (`quiz-upload.yml`) runs only by hand, with the names that passed.

## Owner's rule for all three channels (23 Dec)

"Jaise hi koi video banegi, tum pehle use puri video ko dekhoge, phir hamare jaise channel se tulna karoge ki hamari
unse achhi hai ya nahi. Achhi hai to public karoge, nahi to us par aur achhi video ke liye kaam karoge."

The reviewer does this for every video of भजन और भाग्य, सच समझो and Exam Adda, without asking the owner each time:

1. Watch the whole video: frames from start to end, at least 2 a second, not a sample.
2. Sound: nobody here can listen, so Gemini must have heard it (भजन और भाग्य and सच समझो: `video-review.yml` with that channel's
   key; Exam Adda: `video_gate.py`), once per finished video, and final_check must be clean. Not
   heard means not public.
3. Facts, names, dates and scripture: checked against a real source, with the link kept in the review.
4. Side by side with the closest winner of a channel like ours, same topic and length, not older than 30 days.
5. Better or equal, and all of the above yes → public. Otherwise fix the cause and make it again; never "later".
6. Tell the owner every day what went public, what was held back and why.

### Curiosity and something new, in every video of all three channels (owner, 23 Dec)

"Koi bhi video banao, usmein curiosity, jigyasa ki is video mein kya hone wala hai, yah jarur … shuruaat damdaar ho."
"Roz yahi mat kah dena … hamesha naya, latest … aisi common baatein jo logon ke saath ghatit hoti hain, ki lage yah to hamare saath hota hai."

One no here means the video is not better than the winner, so it does not go public:

1. First 2 seconds: the strongest line or picture. No greeting, no introduction.
2. An open question the viewer wants answered, and the answer not at once.
3. A new turn or fact every 5 to 7 seconds.
4. The end really answers the question. No false suspense, no fear, no promise that cannot be kept.
5. Rashifal: begin with something that happens in ordinary life, so the viewer says "this happens to me". Never the same opening,
   order or advice as that channel's last 7 Rashifal videos ("day three …" every time is a no); look first at what channels like ours posted this week,
   learn the form, never copy the words. Take the next way from `rashifal-styles.md` and write it there. The days and planets come from the calculated sky.
6. Rashifal: the name letters of the sign large on the screen (from `panchang.NAME_LETTERS`), for people who do not know their sign.

### The order of every day (owner, 23 Dec)

1. **Keys**: `all-keys.yml` (06:10 IST) says which key works and what is left. A dead key is told to the owner the same day.
2. **Winners**: `winners.yml` when `studio/channel/winners/<channel>.json` is older than 14 days: voice, background, writing,
   motion and shot length of the videos that win now. The gate holds ours against these notes.
3. **Make**: one try. `review_lock.py attempt` stops a fourth make of the same video in a day.
4. **Repair, not remake**: Hanuman `redo: 3,5` makes only those shots again; voices and pictures of Khoj and Quiz are cached.
5. **Review**: the list above, then the pass (`review_lock.py`): the sha256 of the watched file, the winner it was held against, every check.
6. **Public**: `video-privacy.yml` (with tag, file and passes) or `quiz-upload.yml` (with passes). Both refuse a video without its pass, a pass with
   any "no", and a file that changed after its review.

The pass (input `passes` of both workflows). A check is true only when it was really done and the answer is yes:

```json
{"short.mp4": {"sha256": "<sha256sum of the release file that was watched>",
  "video_id": "<id of the private upload; only for video-privacy.yml>",
  "compared_with": "<11-character YouTube id of the winner>",
  "checks": {"watched_whole": true, "sound_heard": true, "background_ok": true, "text_ok": true,
             "facts_ok": true, "better_than_winner": true, "title_ok": true}}}
```

`video-privacy.yml` also needs `tag` (the release) and `file`. Making a video private needs no pass.
A Hanuman Short with bad shots: `daily-katha.yml` with `only=hanuman`, `remake=v2`, `redo=3,5`.

A Gemini score alone never decides: on 23 Dec it passed a Short with broken letters at 8/10.

## How

1. Download the day's release: `gh release download quiz-<date> -p '*.mp4' -p 'review.md' -D <dir>`.
2. `python studio/review_sheet.py <dir> <out>`: whole-video contact sheet, the first 3 s large with the Shorts
   overlay zones in red, and the final_check measures, in `<out>/review.json`.
3. Look at every sheet (every frame of it, not a sample) and read `review.md` (questions, answers and the
   "## वीडियो की जाँच" section).
4. Every point below must be yes. One no means the video does not go out.
5. Upload: dispatch `quiz-upload.yml` with `date=<date>` and `videos=<names that passed>` (at most 5 a day).
6. For a no: fix the cause in the code by a PR (prompt, layout, check), then remake the day (dispatch `quiz-approve.yml`
   for that date) and review again. Never upload a video that failed, and never upload "to fix later".

## The owner's four questions (22 Dec) — every one yes, or the video stays private

1. Awaaz saaf hai? Koi atakna ya kata shabd to nahi? (Sarvam Simran, listened to, review.md voice check clean)
2. Background sahi hai? Koi galat ya bigdi tasveer to nahi? (every sheet frame looked at)
3. Top video se compare karne par barabar ya behtar, Gemini score 8 se upar (gate.json / review.md "4 सवाल"
   section, made by studio/video_gate.py in Quiz 2), aur saari kamiyan theek?
4. Kya ye chalegi? Compare it with the day's closest winner; write in the 8 PM update what is better and what not.

## Limits (owner, 22 Dec)

"Jitni limit mili hui hai uske hisab se video bnao, limit khatm ho jaaye to us din mat bnao." Make only what the
day's limits allow (Sarvam credit, Gemini, Cloudflare, YouTube 5 uploads). When a limit is reached, stop for that
day: no remake, no other voice, no rerun until the limit renews.

## The list

Picture
- [ ] The background fits the topic (a train for train questions, a mountain for mountains) and is calm: one subject,
      no crowded shelves, no clutter that fights the text.
- [ ] No garbled AI text or fake letters/logos anywhere in the picture (e.g. "CAIS" on a box). If there is, change the
      prompt so the picture has no writing, and remake.
- [ ] Every line of text is readable on a phone: strong contrast, not over a busy part of the picture.
- [ ] Shorts: no text or answer in the red zones (top bar, bottom caption area, right buttons).
- [ ] Signs and numbers are right and visible (−, ×, ÷, %, ², ₹); no empty boxes.
- [ ] Every question has its picture (no plain frames in the middle), and no question is repeated.

Sound
- [ ] The voice is the owner's Sarvam Simran voice, never Microsoft Swara (22 Dec: Sarvam ran out of credit and
      Swara went out). Check the Quiz 2 log: no line "voice (Microsoft Swara)", and listen to the first seconds.
- [ ] The "## वीडियो की जाँच" section of review.md says nothing about the voice; final_check passed (no silence, no
      clipping, loudness about −14 to −18 LUFS).
- [ ] Listen to the hook and one answer: natural voice, no cut words, music under the voice.

Content
- [ ] Every answer is right (count the maths again; GK facts from the notes, no invented exam/year tags).
- [ ] Hook in the first 3 s: the question or the promise is on screen and spoken at once.
- [ ] Length like the winning videos: a Short 20–59 s; a long video 6–15 min with a timer of 5 s a question
      (maths/reasoning 10 s).
- [ ] Title in the series format, no clickbait beyond what the video gives.

Compare
- [ ] Put the hook sheet beside the competitors' Shorts described in `competitors.md` and `how-they-make-it.md`:
      is ours as clear and as quick to read? If ours looks worse, it does not go out.
