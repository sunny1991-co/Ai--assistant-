# The daily routine of the three channels (owner, 24 Dec 2026: "teeno channel ke liye ek routine bana lo apne hisaab se")
All times IST. This file wins over older notes; the scheduled tasks read it first.

| Time | What |
|---|---|
| 09:21 | TREND FIRST (owner, 24 Dec: videos by what is running now, for all three channels): studio/lab/themes.py shows the last 7 days by views per hour. The trend chooses the subject, the weekday table is the fallback. Then look: competitors' fastest videos (all three), how our videos of the last days did, what other tasks already made. Pick today's subjects. |
| 09:45 | Make: voices, pictures, footage for all three at once (Kaggle takes one job at a time: Rashi pictures first, then the story). |
| 10:41 | The sign of the day (studio/lab/rashi/PLAN.md). |
| 18:00 | भजन और भाग्य public: tomorrow's Rashifal, all signs (no longer at 22:00) |
| 19:00 | सच समझो public (one "why" or secret of a household thing) |
| 19:30 | खुला पिटारा public (channel UC4j5WbHnOIwqDapfiiZAqmg, @khulapitarahindi): 3 a week: old India like a real film, storyteller behind (QUALITY.md). No quiz, no family stories. New characters only after the owner's yes. |
| 20:00 | only if ready and 2 hours after the first: भजन और भाग्य, weekly Rashifal of one sign |
| 19:36 | Pack for ChatGPT by 19:57, numbers, then the one report by 20:00 |
| after 21:00 | Tomorrow's slow work: free GPU clips, pictures, scripts. Two finished videos in hand per channel is the aim. |

(owner, 25 Dec evening: "teenon channelon mein pratidin video shaam 6 se 8 ke beech upload karna": one video a day per channel, between 18:00 and 20:00. Older hours in this file no longer count.)

A time is a target, never a reason to publish something weak: late or not at all is better.

## Subjects by weekday
| Day | भजन और भाग्य (story) | सच समझो | Exam Adda |
|---|---|---|---|
| Mon | Mahadev | things at home | animals and birds |
| Tue | Bal Hanuman | travel | India: states, rivers |
| Wed | Bal Ganesh | the body | science |
| Thu | a devotee's story | food | history |
| Fri | Lakshmi ji / Devi | phone and money | space |
| Sat | Hanuman ji | nature, weather | odd one out / reasoning |
| Sun | the week's best kind again | the week's best kind again | the week's best kind again |

A parv within two days comes before the table. What worked last week comes before the table too.

## Before a subject is chosen
Demand first: the most seen Short on that subject (lab-duel prints it as RIVAL). Under 50,000 views on every channel: choose another subject.

## Before anything is public
0. The duel (studio/lab/duel.py, owner 24 Dec: "competitor ki videos ko review kar ke, apni videos se compare kar ke, aur puri dekhkar tab dalo"): ours beside the two most seen
Shorts on the same subject, blind, in both orders. Ours must win or draw every time; write it in studio/lab/duel/results.md; the rival's id is compared_with. Fix what it names if it is cheap to fix.
1. Whole video watched in frames; every caption read. 2. final_check. 3. Gemini hears it, every word right. 4. Facts from two named sources.
5. First 2 to 3 seconds make one curious, something is about to happen; never the viewer's faults; no greeting. 6. Compared with a named fast video: equal or better.
7. Not a subject, sentence, first picture or tune used in the last 30 days.

## Limits
At most 5 uploads a day per channel in all, with those of other tasks; two Shorts of one channel 2 hours apart; each channel only its own keys;
free ways only; one video may not use up a day's limit: at most two rounds of remaking, then tomorrow.

## Sunday, in the evening report
Best and worst video of each channel, why, and one thing to do more of and one to stop. Change this table by it.

## Learned
- 24 Dec: LTX-Video 2B on the free Kaggle GPU: 28 minutes for 8 clips, but faces melt in 6 or 7 of 8. Not for gods or people, at all. Fit at most for landscapes. Motion comes from the Hugging Face way; else a still picture with camera motion.
- 24 Dec, voice (owner: "voice abhi bhi AI jaisi lag rahi hai"): the old way made it worse: line by line, breaths cut out, sped up by 5 to 12%. Now the whole script in ONE take, no speeding up, breaths stay. gemini-3.8-flash-tts is free on our keys (studio/lab/natural/voice.py); it read the English direction aloud first (about 27 to 32 s): cut it off and always check the first words. The light model's "how human" marks change with the order of the takes: the owner's ear decides, not the marks.
- 24 Dec, THE VOICE of भजन और भाग्य Rashifal, chosen by the owner after nine: "Pandit ji 3" = Google gemini-3.8-flash-tts, voice Iapetus, with the pandit profile in studio/lab/natural/say.json (AUDIO PROFILE / SCENE / DIRECTOR'S NOTES / TRANSCRIPT: this form is not read aloud). Condition of the owner: no word may sound like AI. So: spoken words only (not आरंभ, विराजेंगे, नए विचार, कमेंट में लिखिए; but शुरू, होंगे, नई सोच, नीचे लिख दीजिए), two or three takes, judge.py words_that_sound_like_AI in both orders, take the one nearest to the chosen take in pitch (median about 132 to 136 Hz), and only the full model, not flash-lite. Captions from word times (tools/words.py, HF_HUB_DISABLE_XET=1), builder tools/mesh3.py. Daily free limit of this model is small: at most 3 takes a video.

- 24 Dec, what goes (fair sample of ordinary Shorts of small channels, newest first): family story 25% reach 10,000 views and that for four months; quiz 10%; body 2%; one hit character (cat) went from 54% to 2% in three months: never build a channel on one borrowed character. Devotion: Shiv-Parvati-Ganesh at home 26%, Bal Krishna's mischief 24%, Bal Hanuman 17%, "why" of a custom 13%, Shiv's anger 4-10%, fights 10%. Their hits are 11 to 24 s long: ours 15 to 18 s.
- 24 Dec: no child's voice made by us was accepted (three rounds). Little gods answer without words (bubble, look, sound); an adult tells or the mother speaks.
- YouTube search has 100 searches a day for all workflows together (new at 13:30 IST): at most 30 a day for looking around.
- Trend of 24 Dec (about 600 Shorts of 75 small channels, 7 days): Laddu Gopal and Radha quarrelling over a small thing, 9-12 s (8,320 subscribers, 5.3 lakh in 8 hours; five more of 3-32 lakh); Parvati ji's anger 6.4 lakh; everyday winter "why" 17 lakh; family stories 36-46 s 18-20 lakh; village horror up to 27 lakh; Sheru still in the chart (foreign character, not ours).
- The owner dropped the laddoo Short (24 Dec). Not to be published.
- खुला पिटारा: icon = pitara-photo-3D-aankhen.jpg (owner's choice, 24 Dec), banner = pitara-banner-3D.jpg.
- Stories (owner, 24 Dec): the characters speak for themselves, no narrator, and their mouths must move: studio/lab/tools/talk.py opens the mouth with the voice, blinks and sways (needs the mouth line of each face measured once, table F); no GPU, no limit.
- The owner likes the speaking version of the papa story (24 Dec, 23:00) and wants this style on all three channels.
- Owner, 24 Dec 23:35: keep looking for new trends, keep improving the videos, make them for all three channels by what runs now, report at 20:00, and check every video completely before any upload.
- 25 Dec 00:20: three speaking Shorts finished and shown to the owner: krodh (28.5 s), kanha (12.6 s, wordless), dimaag (24.2 s, brain and hand; source in the description: PLOS ONE 2015, pmc PMC4398549). Before upload still: hearing by Gemini, the duel, title and description.
- Pictures: FLUX counts badly: check every hand (five fingers) and the trishul (three prongs). Big cartoon eyes get a painted lid (talk.py).

## 25 Dec: the look of the gods (owner)
- The owner sent his own picture of eight figures: Indian devotional calendar painting. This is THE look for भजन और भाग्य. References: `studio/lab/owner/` (c1-c8 his crops, o1 Krishna, o2 Radha, o5 Shiva, o6 Parvati, o7 Ganesha with one broken tusk, o8 Hanuman with the monkey face, shiv-parvati). **Approved by him on 25 Dec: these six.** Not yet: baby Krishna (feather), the lady in yellow (who is she?).
- New characters: first look at real pictures, then show him the photo, only after his yes a video.
- The old trishul and razai Shorts (24 Dec look) are never uploaded. Radha is always fully dressed. No laddoo story.
- What the most seen ones have: faces close, very big feelings (loud crying, laughing), rich jewellery, warm colours.

## Best hours (measured 25 Dec, owner: "dekh kar public karo ki log kab sabse zyada active hain")
Shorts of 30 days (at least 48 h old) of 70 channels like ours, by IST hour of upload, share that reached 5x the channel's own median. Correlation, not proof; measure again in January (studio/lab/themes.py prints HOUR).
- भजन और भाग्य: 18-19h (33%, 27%), 11-12h (30%, 29%); 20-22h is weak (6-11%).
- सच समझो: 19h (38%), 13h (26%).
- खुला पिटारा: 7h (38%), 19h (27%); 16-17h is weak (8-13%): moved from 16:30 to about 19:15.

## Where the subscribers of भजन और भाग्य came from (YouTube analytics, read 25 Dec; owner: "no subscriptions any more")
- 1 Oct to 22 Dec: 29 of 32 videos listed, about 30 subscribers gained, about 1 for every 240 views. They follow the views: 7 on 8 Dec (1,101 views), 0 on 22 Dec (64 views).
- The all-12-signs Rashifal for the NEXT day, uploaded about 22:00 to 22:30 IST: median 366 views (10 videos). The same kind of Rashifal uploaded in the morning: median 58 (9 videos). It moved to the morning about 21 Dec and was stopped on 24 Dec. "The daily Rashifal falls" (24 Dec) was read wrongly: the hour had changed, not only the wish of the viewers. Not proof: few videos, no test.
- Songs and aarti: 6 subscribers from 772 views (Lakshmi aarti 95% watched), about twice the rate of the Rashifal; few videos.
- 80% of the views came from the Shorts feed.
- सच समझो and खुला पिटारा are not in vidIQ: their subscribers by video are not known. 5 and 7 subscribers from 855 and 630 views is no worse a rate: too few views is the trouble.

## Few videos, many subscribers: what they do (25 Dec evening; owner: "check whether we are doing it wrong")
784 channels found by 21 searches; 336 of them have 5 to 80 videos: 148 with 1,000+ subscribers, 110 under 100. 66 winners and 54 stuck ones read video by video (few-videos-many-subscribers.txt), 9 winners' and 3 of our Shorts watched whole by Gemini. Found through the most seen videos, so winners are over-represented; it shows what they share, not proof of cause.
- Subscribers per 1,000 views: winners 2.7 to 2.9; ours 4.0 / 5.9 / 11.1 (tiny numbers). People who see us do subscribe. The reach is missing.
- ONE kind of video per channel, again and again, near the same hour: FactoProcessX (13 videos, 28,800: a thing at home, its hole or mark, 170 s), Radha Ki Kahani (16, 29,400: Radha finds a magic thing), Pandit Ajit Shastri ji (14, 4,750 in a month: one sign and 2027, 63 to 125 s; his all-12-signs videos: 57 and 236 views), Katha Kosh (13, 15,800: Vikram Betal part 1, 2, 3), Kahani Verse_45 (24, 136,000: the humiliated poor one turns out to be somebody). Ours mixed: rashifal, parv, aarti, katha, Hanuman / fort, cyber, dates as titles, lift, brain / quiz, lesson, story.
- Length, median: winners 75 / 82 / 132 s; stuck 40 / 40 / 45 s; our new ones 21 to 53 s. The rule "15 to 18 s" of 24 Dec is dropped.
- Not more uploads: winners 4 to 5 a week, stuck ones 7 to 12.
- The first video over 1 lakh comes at number 5 / 5 / 2 (median); three videos bring about two thirds of the views. Between hits they too have 400 to 3,000 views.
- Pictures are not what decides: Gemini gives the winners 3 to 6 for pictures in stories, ours 7. Subject and story first, polish second.
- Hardly any of them asks for a subscription: asking is not the lever.
Proposed to the owner on 25 Dec, not yet agreed: one kind per channel for 14 days (one sign and 2027 with Pandit ji; things at home; family story with a hidden truth), 60 to 150 s, one fixed hour, then judge.

## The gate (owner, 25 Dec evening): only what passes becomes public
`studio/lab/kasauti.py` holds it and lab-publish.yml runs it before every upload; pass.json needs a "kasauti" object:
demand {id, views >= 100000}, hearing >= 9 with wrong_words 0, duel {better, of >= 4} at least 3 of 4, sources (two, or "own story"), and true for hook, own_voice, motion, same_faces, feelings, text, honest, ending.
Fill it only from what was really measured or seen. What fails is made better, not argued through. First case: the cylinder Short v1 lost 2 of 2 and was held back.
48 hours after upload look at the numbers and write what to change in the next one.

## Clock times in the Rashifal, and the AI line (owner, 25 Dec evening IST)
- `studio/lab/tools/muhurt.py DATE` gives nakshatra, tithi, Moon sign with their end times, Abhijit, Rahu Kaal, Sarvartha Siddhi, Guru/Ravi Pushya (checked against two panchangs for 26 and 27 Dec: within a minute). When the day has a good muhurt, SAY its time and show it large on the screen ("दोपहर 12:01 से 12:42 तक"), with "दिल्ली का समय". Rahu Kaal calmly, no fear. No muhurt invented on a plain day. Compare with one panchang page before publishing.
- 27 Dec: Moon in Cancer till 18:05, then Leo; Abhijit 12:01 to 12:42; no special yoga. Give each sign more time than on 26 Dec.
- People should look and behave like real people: real motion, natural voices, everyday rooms.
- YouTube descriptions of new videos no longer carry our own sentence about AI. YouTube's own disclosure (containsSyntheticMedia) STAYS ON: voices sound real. Facebook captions keep the short line, because nothing else tells it there.
- (owner, 25 Dec evening) The Rashifal must sound PREPARED, not common: name the nakshatra, the house and the planet behind the advice, each with its plain meaning. Good AND bad for the signs, never "all is well" for everybody. Signs with a real yoga get time; signs without one get a few words or share one sentence. Everything out of `studio/lab/tools/gochar.py DATE`, nothing invented; no fear, no sure promises. Weakest first, strongest last. Whole, flowing sentences; never the words अच्छाई or कमी as labels, in the voice or on the screen. First script: `studio/lab/films/kal27.md`.
- (owner, 25 Dec evening) No sentence pattern twice in one Rashifal: every sign its own planet, its own subject (papers, temper, shopping, lent money, guests, a match, work, sleep) and its own way to begin (question, advice, a joke). The Moon's move only in the opening.
- (owner, 25 Dec evening) Not chatty and not childishly easy ("सिर पर बैठे हैं" is wrong). The language of a learned pandit: गोचर, भाव, नक्षत्र, वक्री, दृष्टि, संकेत, योग; then one clear piece of advice that everybody understands.
- (owner, 25 Dec evening) The planet or nakshatra stands at the beginning in some signs, in the middle in others, at the end in others; never the same place three times in a row.
- (owner, 25 Dec evening, he approved the text of 27 Dec) Every day all of it changes: the opening, the muhurt sentence, the ending, the order of the signs, the subject of each sign, and where the planet stands (random, no pattern). `studio/lab/tools/fresh.py studio/lab/films/kalNN.md` must say "fresh" before the voice is made.

## Muhurt videos and the weekly song (owner, 25 Dec evening)
"Jab bhi koi shubh muhurt ho uski video alag banegi, aur hafte mein ek bhakti song zaroor aayega." For भजन और भाग्य:
- Shubh muhurt (Pushya with Thursday or Sunday, Sarvartha Siddhi / Amrit Siddhi, parv puja times, purchase and wedding days): a Short of its own, public the evening before (20:00, two hours after the Rashifal; or the Rashifal waits). It says from when to when (IST, place named), what the time is good for, what to avoid. Times from studio/lab/tools/muhurt.py and compared with two panchang sites; differ by more than 2 minutes: not published. No muhurt on a plain day, never invented. Every Sunday look 14 days ahead and write the dates below.
- Every week one bhakti song, Sunday 20:00: own words, own tune, no famous melody, no child's voice, the approved six figures, words on the screen. Work starts on Wednesday; the owner hears the song first. The gate is the same.
- Next dates (muhurt.py, Delhi; still to be compared with two panchang sites before use): 30 Dec 15:37 to 31 Dec 07:13 Sarvartha Siddhi (video 29 Dec evening) · 2 Jan 07:14 to 19:20 Sarvartha Siddhi · 3 Jan Krishna Ekadashi · 4 Jan 07:14 to 00:15 Sarvartha Siddhi · 9 Jan from 12:16 Sarvartha Siddhi · 15 Jan 07:15 to 23:51 Sarvartha Siddhi · Makar Sankranti mid January. Kharmas until Makar Sankranti: never call a day good for a wedding or a house entry before it.
- First song: Sunday 3 Jan 2027 (work from 30 Dec).

## खुला पिटारा from now on (owner, 25 Dec evening)
Story videos full of curiosity: "what will have happened?", the answer only at the very end, so that people stay. Two kinds, whichever runs better that week: (a) spooky mystery stories, (b) how an ordinary person built a successful, profitable business (true ones: facts from two sources, no promise of income). Cinematic: at least 60% of the running time real motion clips (steps, trees in the wind, doors, smoke, faces), never the feeling of photos shown one after another; the remaining stills carry camera motion, fog, rain or light. Before publishing measure it: seconds of clips / length >= .6, written into pass.json's notes. Horror without blood, no children in danger, no real place or person called haunted.

## सच समझो from now on (owner, 25 Dec evening)
Things ordinary people see around them every day and do not know the reason of, like the hole in the aeroplane window (about 700 views, our best). What a common person wants to know, and what is in the trend. Not abstract science, not inside the body unless everybody feels it. Test for a subject: would a shopkeeper, a mother and a student all have seen it this week, and would each say "अरे हाँ, ये क्यों?"

## Acting and continuity (owner, 25 Dec evening, on the father story: movement good, keep it for every video)
- Every spoken line has a clip of its own whose face plays exactly that line; never one clip under three lines. Fewer tears: at most one shot in a film, else dry eyes.
- Who is in the scene stays in the scene: when two people talk, the shoulder or back of the listener stands in the picture. Nobody disappears, comes or walks between two lines. Who sits stays sitting, until we see him stand up. The sheet is read once only for this.
- (owner, 25 Dec evening: "ye galtiyan mujhe dikhane se pehle pakda karo, ye tumhara kaam hai") No story is shown to him before studio/lab/tools/scene_check.py says "continuity ok". film.py builds only draft*.mp4 while it does not. Then the sheet is read four times, each time for one thing only: 1 who is where, 2 faces and tears against the words, 3 hands, eyes, extra people, 4 captions.
- 26 Dec: Cloudflare's free pictures stayed at HTTP 429 for hours after 00:00 UTC. Second way without a daily limit: put the names in "todo" of `day/{khoj|quiz}.json`, write `quiz 3` (channel, any new number) into `day/gpu-pics.txt` and push: the same picture model (FLUX.2 klein 4B, Apache-2.0) runs on the free Kaggle GPU, ~1 minute a picture plus the queue, result `gpu-{channel}.tar` on `lab-channels`. Before queueing motion, lay all start pictures of a story side by side: face, moustache, clothes, the thing in the hand (tin, glass, truck) and how somebody sits must be the same.
- 26 Dec, owner on the Rashifal of 27 Dec: faster. Whole film at 1.2 times (126 s to 105 s), voice heard without a wrong word: keep this pace in the next ones.
- 26 Dec, owner on the Rashifal: still faster, and **the signs with good omens get more time (9 to 14 s: omen, planet, what to do), all others one short sentence (about 4 s)**. Voice asked for brisk (say.json), breaths over 0.2 s shortened, then tempo 1.2 with rubberband (films/fast.py): 86 s in all, 3 words a second. Pattern: films/day27c.py.
- 26 Dec, owner: cylinder video with the gas man and his customer (pair 2) instead of Dimaag and Ungli ("hath"). Refs day/ref/gas.jpg, gaswala2.jpg, grahak.jpg; film films/gaswala.py. New characters: always a labelled sheet with 2 or 3 choices first.
- 26 Dec: "success" of a lab-cine run does not mean clips: read its HEARD line. A run that stayed queued is fetched later without making it again: `"get": {"l": "RUNID"}` in day/{ch}-cine.json.
- 26 Dec, owner on the 86 s version: a little too fast now. Right pace = tempo 1.1, breaths 0.19 s (films/fast2.py), about 2.7 words a second: use this from now on.
- 26 Dec, owner on the Rashifal voice: "dabi dabi" (muffled). The Iapetus voice is heavy below 300 Hz. Always run the filter in films/fast3.py (atempo instead of rubberband, less bass, +5 dB at 2.7 kHz), music BED=.085. Check with a 450 Hz high pass (what a phone plays): about -18 LUFS.

- Lantern story keeps the OLD characters (owner, 26 Dec: "purani he rakho"). Rashifal of 27 Dec: YouTube at 18:00, not Facebook unless he says so.
- Before a start picture goes to the motion model, look at it at full size and count hands and people (26 Dec: the lantern woman had three hands, a second man sat in the truck; the lunch box was round in one scene and square in another).
- Music under a story: FXV=.55 in the film file when the hearing calls the music heavy.

- Mouths (owner, 26 Dec: "muh kholta hai to blur ho jata hai", "muh ese khole jaise word k according"): lips.py draws the opened mouth sharp (teeth, tongue, edge); align.py finds the moment of every word; o/u round and narrow, ee thin and wide, aa open, m/p/b closed. Look at every speaker with tools/words_look.py before showing him.
- Sharp picture (owner, 26 Dec: "ab bhi thoda lag raha hai, aur saaf karo"): every motion clip goes through tools/srx.py (Real-ESRGAN, free, 25 s a clip with BF=1) before film.py; film.py takes clips_hd/ by itself. No soft enlargement of 480x832 clips any more.

- 26 Dec, owner on the father story (papa ka tiffin): "Ye khani hta do mja nahi aa rha aur koi dekho". It must never be published (kept in pub/hataya-baap). No predictable tear-and-lesson stories for खुला पिटारा; a story needs a question from the first second and a turn nobody guesses.

## 26 Dec evening: what the owner caught and must never catch again
- **Every picture is looked at full size before it goes into a film**: clothes right for a man / a woman / a puja (a man in a saree went public), two arms and two hands for each person, stray fingers behind doors, clocks, things floating while the hands move, water flowing out of the pot's mouth. The same look again at the moving clip.
- **No line comes twice.** Every sentence of every script is new: opening, muhurt, every sign, farewell, also when it "still fits". Compare with the last seven scripts in studio/lab/films before the voice is made. The same holds for सच समझो and खुला पिटारा openings and endings.
- **Mouths**: sheet of 24 frames for every speaking shot (24 frames, every third). No smear, no black strip under the tongue, no second mouth. lips.py: `clean` takes a wide open mouth of the clip away first, `low` moves the lower lip; between.py makes the 30 frames without ghosts (kal.py and film.py).
- A film that was corrected after his remark is shown to him again before it becomes public.
- (owner, 26 Dec: "I made parameters for everything, you forget them, so every video will have some mistake") **All his parameters now stand in `studio/lab/owner_rules.json`; kasauti.py refuses the upload while one of them has no written finding in pass.json (`owner`), or while one spoken sentence stands in an older script (`script`, file in studio/lab/scripts/CHANNEL/).** Read that list BEFORE the script is written and again before the film is shown to him. A new wish of his goes into the list the same minute.
- Captions (seen in the owner's screenshot, 26 Dec): at y 1355 the channel name and title of the Shorts player lay over our words. Captions now stand at y 1190 (kal.py, film.py) and must end above 1300; look that no face is covered.
- Owner, 26 Dec evening: "Yah bhutiya kahani abhi rehne do": NO ghost stories for now. Lantern film (draft3 finished, not checked) and train film (pictures, voices ready) are on hold: do not work on them, do not publish, until he asks again.
- Owner 26 Dec night: सच समझो also gets a fixed cast of 3–4. Kept, already approved: gas man (ref gaswala2.jpg, voice Fenrir), worried young man (ref grahak.jpg, voice Puck). New, photo first: a clever young woman, an uncle who is always sure and always wrong. Names proposed: बबलू भैया, चिंटू, पिंकी, गप्पू चाचा; he has not said yes yet.
- Owner 26 Dec night, FINAL for सच समझो: NO characters any more (this replaces the fixed cast of 3-4 proposed the same evening; pinky.jpg, gappu.jpg stay unused). Films like our best one, the airplane window (H5OIEIoyGJ8, 1,385 views against 15-32 of the cartoon ones): the real thing in the first second, real footage, about 35 s, the inside opened up in a clear moving drawing, one clear voice behind, the end runs into the start. Characters and stories only on खुला पिटारा, and there it must feel like a story.
- 26 Dec 23:40 IST, owner's yes for this one evening only: the three characters of the bread story are made with the free picture key of सच समझो. Not a rule for other days.
- 27 Dec (owner: 'teeno channel ka soch ke banao'): one profile per channel in studio/lab/channels.json (look, voice, cast, hour, workflows, own keys). Read it before making anything; after any change of keys or cast run `python3 studio/lab/setup.py`: it must end without WRONG. A new thing for one channel: ask at once what the other two need.
- 27 Dec (owner: 'har baar mujhe kyon batana padta hai'): the order of the free services is fixed in studio/lab/limits.json and built into lab-day-*.yml and lab-cine-*.yml. Before any slow job look there; if one line is long, use the next at the same time. Bhajan pictures now by day/sanatan.json -> lab-day-sanatan.yml.
- 27 Dec, three channels the owner sent (own look at frames, Gemini watched 4-6 of each whole; studio/lab/onechannel.py):
  FactZaara (model for सच समझो): since Oct 2025, 1.92 lakh subs, 39 videos, median 10.4 lakh. Began with Shorts of 55-84 s about ONE world (ships): "क्या आप जानते हैं इतनी बड़ी...", huge real thing first, about 21 shots of 2-6 s, inside opened in a cutaway, one voice; top 1.1 crore. Now 10-20 min films.
  Jayansh Insight (model for खुला पिटारा): since 23 Jun 2026, 13,900 subs, only 11 videos, 1.69 crore views, all 10-23 min. Real-film AI look, India's history, an insult or a wrong in the first minute, storyteller behind; best 52 lakh.
  Hungry Tales: since 31 Jul 2026, 25,000 subs, 1.52 crore views; 25-30 min flat cartoons of the SAME two sisters and grandmother who start with one food; best 39 lakh. From mid November games, jingle bells, dinosaurs: median of the last 20 videos 229. Lesson: never leave the one subject and the fixed characters.
- 27 Dec, two more channels the owner sent: Bajao Bhakti (7.22 lakh subs, 46.6 crore views, since Aug 2025): one own song of 4-5 min with a hook line sung again and again, made before the festival (Lakshmi, Tulsi vivah: 30-36 lakh each), the hook then cut into many 25 s Shorts with other pictures (best of the newest 1.4 lakh, median 8,400). Pictures bright, photo-real women who sing and clap, gods in rich clothes. Plan for our weekly song: one hook line, full song + 25 s Shorts of it.
  Vichitra 4u (46 lakh subs, since 2017): 8-20 min mystery with stock footage and one voice; last 20 median 32,600 in spite of 46 lakh subs. We can make this today, but it is no longer the strong form.
- 27 Dec 00:45 IST, owner: "राशि फल वाली ऐसे ही चलते रहने देना": the daily Rashifal stays exactly as it is (voice, look, pace, 18:00). The new forms learned from Bajao Bhakti, FactZaara and Jayansh Insight are for the other videos only. The song: not now ("Abhi mat bnao"); wait until he says so.
- 27 Dec: studio/lab/daily/QUALITY.md = the kind of videos the owner wants, by the channels he sent. Read it first.
- 27 Dec night, सच समझो "रानी चींटी": what worked. Pixabay "flying ant wings / queen ant / ant macro" and Wikimedia Commons (CC0 film of a queen digging, asked slowly: 429 when quick) give real scenes; only what no free film shows is made with the picture model, with a frame of the real film as reference (studio/lab/day/ref/queen.jpg), then moved on the channel's own Hugging Face seconds: 6 good clips of 3 s in 190 s; runs limit after 6 to 7. A clip that goes the wrong way round (wing comes back) is played backwards. Inside view: fibres warped onto the right part of the body (mus.py), never trust the model with anatomy.
- Narrator of सच समझो from now on, always the same: Gemini voice Charon, tempo 1.06.
- 27 Dec 01:25 IST, owner wants less time ("time kam kar do taki har channel par ek ek video daal sakein"), said in answer to the question about the idle Kaggle GPU: the bread clips run on the GPU account of सच समझो (told him so). Idle GPU time may be shared between his three channels; pictures, voices and Hugging Face stay with the own channel. Films of 5-6 minutes: one a week per channel is the plan told to him, first one shown to him.
- 27 Dec 01:45 IST, owner: "quantity chahiye ab mujhe" and "voice background mein bhi chalegi": more films, and a storyteller behind the pictures is enough in the stories (no lip work needed; that saves the most time). The quality of QUALITY.md stays the floor.
- 27 Dec 01:35 IST, owner on the ant film (rani-cheenti): "Mast hai, ye quality chahiye thi". This film is THE measure for all three channels from now on. Yes given: public on सच समझो in the morning (09:00 IST).
- 27 Dec 01:50 IST, owner on the ant film: too fast. Keep the number of scenes, but every scene stays about 3 to 4 seconds, no sudden change (soft dissolve), and the voice is as calm: one spoken line for each scene, about a second of quiet between them. From now on for all films of this kind.
- 27 Dec 01:58 IST, owner: no "shhh" (whoosh, sfx.puff) at scene changes, in no film any more. Quiet music and sounds of the thing itself only.
- 27 Dec 02:05 IST: calm ant film (90 s, 29 scenes, one line each, soft changes, no hiss: single drops in place of rain) sent to the owner; public in the morning (09:00 IST) after his yes for THIS version. Package (thumbnail, text, pass) not made yet.
- 27 Dec 06:00 IST: a new free way without any limit: own 3D shots with Blender (pip bpy) for what no camera shows (inside, glue drops, hairs): studio/lab/tools/web3d.py, rendered on ten free machines by lab-render3d.yml. First choice for सच समझो before pictures + motion.
- 27 Dec 07:00 IST: spider film (सच समझो) finished and shown to him, waits for his yes (not public). File makdi/film/makdi-1.mp4 in the scratchpad, script studio/lab/films/makdi_script.py + makdi-voice.wav. Hearing 10/10; beside S6bQUjOrJeQ (13.7 lakh) 2 of 2 better; beside -RoADCYgBb4 (73 lakh) one equal, one behind.
- 27 Dec 09:00 IST: "रानी चींटी" public on सच समझो, T2LLtJm9Uck (thumbnail set, comment written). Look at its numbers 24 h and 48 h later.
- 27 Dec, owner: ChatGPT is to report every day what is right and what is wrong on the three channels. Branch ai-handoff: handoff/DAILY.md (its steps), handoff/data/TODAY.md (made by tools/handoff_pack.py BEFORE the evening report, by 19:57 IST), its report handoff/inbox/YYYY-MM-DD-roz.md (20:00), read and checked by us 20:43 IST; its other work: handoff/TASKS.md (trig_01WZnNCuZ3eidQmwH1U7aigL), answer in handoff/done. Suggestions only.
- 27 Dec 17:35 IST, owner said yes ("ye 5 baatein jod do aur purane faisle hi rakho"). For every new video pass.json needs "card" (kasauti.py refuses without it): marks of 100 with the reason for each lost mark, 85 needed; three own titles and two thumbnail ideas, one chosen; why this subject, with numbers; at most two rounds of repair; and the week stands in daily/calendar.md, made every Sunday. Old decisions stay: खुला पिटारा old India only, सच समझो everyday secrets without characters, Rashifal as it is. The card is a guard against faults, no promise of views. The rule "do not touch the branch or workflows" is for ChatGPT only. The owner sees the marks with every video he is asked about.
- 27 Dec 17:45 IST, owner: "Abhi topic mat chuno kya pata Ham topic change bhi kar sakte hain." NO new subject is chosen or begun (script, voice, pictures) on any channel until he says so; daily/calendar.md is on hold, also the sugar and fire films. Goes on: daily Rashifal, videos he has already said yes to, research and reports (ideas only). Ask him about the muhurt video of 29 Dec before making it.
- 27 Dec 17:42 IST, owner: "Aur ham Ram Charitra Manas ko bhi ISI quality mein dobara upload karenge shuruaat se." SUBJECT CHOSEN BY HIM for भजन और भाग्य: Ramcharitmanas again from the beginning, in the film quality of QUALITY.md. Old parts: MXMKiPs79xs (131 views, 653 s), egq9F539pXk (part 3, 202 views, 664 s); no part 2 is public; still pictures, long introduction. They stay until he says otherwise. Seen (search, 120 days): Tulsidas' life 7i27WxXWMu8 15.2 lakh (5,360 subs), Tadaka "Ramayana Episode 1" lgoSVfPMElo 19.8 lakh (29,900), Ravan and Jatayu r58AmXwHDzc 3.2 lakh (481), Shurpanakha Short NDBQVHlbgtI 28.2 lakh (16,300). Proposal waiting for his yes: one part a week of 3 to 5 minutes, each a complete strong scene, 2 Shorts out of it; part 1 Tulsidas; first the faces (Tulsidas, Ram, Sita, Lakshman) as photos for his yes. Every part checked against the text of the Manas; what is only tradition is called tradition.
- 27 Dec 17:53 IST, owner: photos may also be made by ChatGPT ("ab tumhen ChatGPT se bhi photo banvane ho to vahan se banva sakte ho, use bhi likh lena apne memory mein"). Way: write the wish (exact scene, size, what must not be in it) into handoff/TASKS.md on ai-handoff; he starts it there and the pictures come back through him or the inbox; look at each like our own. Good for faces, thumbnails and hard scenes; the daily bulk stays with our own free services.
- 27 Dec 17:57 IST: Rashifal of 28 Dec PUBLIC https://youtube.com/shorts/K4OFCUvcb4s , Facebook 18:04 IST after his yes https://www.facebook.com/reel/1529142689150743.
- 27 Dec 18:05 IST, owner: such work shall go to ChatGPT by itself ("aise kam tum ChatGPT se automatic karao"). We have no line to ChatGPT and its picture API costs money: all wishes go into handoff/TASKS.md, its own daily task there reads them; look into handoff/inbox and inbox/pics at every check. Never wait for it: our own free services make the same thing in parallel.
- 27 Dec 18:08 IST, owner: ONE THING AT A TIME: "Ek sath ek kam mat karo, pahle jo kam chal raha hai use pura kiya karo, pahle sone wali puri video bhejo mujhe." Gold film first, nothing new beside it (Ramcharitmanas faces wait), only the public slots of the day go on.
- 27 Dec 18:20 IST: he pasted a long plan (ChatGPT) for a fully automatic bridge with the paid Anthropic API: only a plan and costs asked, nothing to be built before his yes. Answer: possible free of charge with our own hourly look into ai-handoff; API not needed; pictures are the unsure part.
- 27 Dec 18:25 IST, owner: YES to the free bridge (hourly look into ai-handoff, task numbers and state, a test report and test picture first), to be started AFTER the gold film is done and shown: "Haan, sone wali video ke baad muft wala tareeka chalu kar do".
- 27 Dec 18:37 IST, owner said "donon ko public kar do" (18:28), so earlier than the slots: सच समझो spider https://youtube.com/shorts/YHzJDzr3bp0 · खुला पिटारा bread film https://youtube.com/shorts/vqZvjuec6s8, both PUBLIC; the two scheduled tasks for them deleted.
- 27 Dec 18:50 IST, owner: "Jab do videos channel ke takkar ki nahin thi to tumne use pass kaise kar diya?" True: the ant went out before that comparison, the spider AFTER it (1 of 6) and he was not told before he said yes. Now kasauti.py needs "model": blind rounds beside the channel he named; under 3 of 4 = repair, or he is told the number BEFORE he is asked. The gecko film of 28 Dec 19:00 is compared now and must have "model" too; if it is weak, tell him before it goes out.
- 27 Dec 19:00 IST: gecko film beside Jayansh EH8rYPDqUfM: 1 usable round, equal; the others gave no verdict. Repeat before 28 Dec 18:55 (4 rounds needed) and tell the owner the number.
- 27 Dec 19:05 IST, owner: spider film stays public ("Koi nahin"), but from now on NO video may be weaker than the videos of the channel he named, and every single thing is looked at closely, "kaun sa hath utha raha hai, kaun sa nahin"; he has explained this many times. kasauti.py: "model" at least 3 of 4, no waving; "scenes" = every scene of the film with from, to, seen, hands, moves, ok, no hole in the list, plus "seconds". Rashifal: its form stays by his earlier word, but its scenes list is needed too.
- 27 Dec 19:45 IST, owner's idea: भजन और भाग्य Ramcharitmanas from the beginning, खुला पिटारा "भारत की खोज" in episodes, the important events. Asked for advice; proposal: yes, both; no dry chronology, each episode one person, one event, complete in itself. Seen (150 days): early humans of India 8BFULOM1IpQ 30.5 lakh (2,350 subs); Jallianwala 0Td2TLvKu-M 35.1 lakh (4,260); 1857 FbKMwfX1x60 19.7 lakh (1,190); Harappa 6xDH_RPUpnU 18.3 lakh (1,090); winter 100 years ago t7PObl9PSg8 1.66 crore (36,400), eRPr2JJLs68 29.2 lakh (1,450); first bread Short kQXB_gPxzBI 39.9 lakh. "Bharat ek Khoj" is a known TV series: other name. Nothing begun before his yes and the gold film.
- 27 Dec, week 24-27: best window film 1,753, worst new ones ant 8 after 15 h, father story 10. More: one series per channel. Stop: changing the subject, quiz.
- 27 Dec 19:50 IST, owner: YES. After the gold film start both series: भजन और भाग्य Ramcharitmanas from the beginning, खुला पिटारा "हिंदुस्तान की कहानी" (this name; one person, one event an episode; 1 episode a week each and 2 Shorts out of it). The hold on subjects ends for these two; सच समझो still open. "chatgpt se kuch bhi lo to GitHub par lo": everything from ChatGPT, pictures too, comes over ai-handoff (handoff/inbox, inbox/pics), not through his hands. He allows the pictures there; the repo is public.
- 27 Dec 20:00 IST, owner: "Sach samjho m bhi esi koi series chalao, dekho pure youtube par kaunsi series achhi chal rahi hai." Seen (7 searches, 75 days, 350 videos): the inside of everyday things in 3D runs best: needle jZLM8G-N5Xk 1.21 crore (11,100 subs), brake fK8NxpbC0os 54.9 lakh in 7 days (2,750), gear cycle iE6fZz4f-no 60.6 lakh (28,500), first bicycle wKNKxyMcoro 92.7 lakh (18,400), borewell 7R853Tll4s8 19.7 lakh (3,230), sewing machine CVDchev1-I8 17.3 lakh in 6 days (8,340), bone plaster Pp-Nuf-Me-A 10.5 lakh (1,610). But channels with the same kind also stay at 14 to 592 views ("Antenna Facts", "Andar Ki 3d Duniya"). Our own window film (same kind) 1,753. Proposal waiting for his yes: series "अंदर क्या है?", one everyday thing opened in 3D, real footage + own Blender (ten GitHub machines, no daily limit, no Kaggle queue); no body, no medicine, no weapons.
- 27 Dec 20:05 IST, owner: YES, सच समझो runs the series "अंदर क्या है?" "or uske sath science, technology etc pr": everyday things, science and technology, all under this one name and form (real thing and question in 2 s, then opened in 3D). First: the whistle of the pressure cooker. Starts after the gold film. No characters.
- 27 Dec 22:15 IST, owner: "ek baat yad rakhna jo maine tumhen channel dikhaya tha mujhe uska competitor banna hai" = the aim of "हिंदुस्तान की कहानी" on खुला पिटारा: to stand beside Jayansh Insight (13,900 subs, 11 films of 10-23 min, 1.69 crore views since 23 Jun 2026, best 52 lakh). No copying of pictures, script or name. His strength is length and grand scale: grow our episodes towards 10 min as soon as the pictures allow it.
- 27 Dec 23:00 IST, owner: "Mujhe kuchh nahin pata mujhe uski Takkar ki video chahie": no more explaining of limits; bring films of the level of Jayansh Insight.
