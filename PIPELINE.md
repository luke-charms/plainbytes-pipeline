# PlainBytes Short: automated pipeline (read this first, every run)

Channel: **PlainBytes**, "tech explained simply" YouTube Shorts. Owner: Lukas.
Goal of a run: pick a trending tech topic, make a ~45-50s vertical explainer Short (animation + natural voice + music), and deliver the final MP4 plus an upload package in chat. **Do not upload to YouTube**; the owner uploads manually.

Files in this folder:
- `setup.sh` installs deps and downloads the offline Kokoro v1.0 voice (run once per session, ~1 min).
- `tts_v1.py` text to speech (Kokoro v1.0, offline, default). `tts.py` old v0.19 voice (fallback). `music.py` music bed. `assemble.sh` final mix + loudness.
- `template_chatgpt_video.py` the working animation template (720x1280, 30fps, PIL frames piped to ffmpeg). Copy and adapt it per topic.
- `used_topics.txt` topics already made. Never repeat one. Append the new topic at the end of a run.

## RETUNE (15 Dec 2026): read before every run, it overrides older rules below
Studio data (15 Dec): most Shorts get 10-320 views. The only two hits (~1,045 views each) were "AI image generators don't draw" and "Your OLED screen has NO backlight": both open by telling the viewer that something they believe about an everyday device or AI is wrong. The latest Short lost 51.5% of viewers (swiped away), with the big drop in the first ~3 seconds; average 47% viewed. Every video had the same dark-brown look and a mostly empty first frame. So:
1. **Topic = a myth about something the viewer uses daily** (phone, laptop, charger, headphones, Wi-Fi router, TV, car tech, smart speaker, browser, ChatGPT/AI assistants). Trending is a bonus, not a requirement. The topic must be stated as a false belief + the true fact, and the true fact must be accurate and checkable (find one solid source in step 2). Pick from `myth_ideas.txt` when nothing trending fits; tick off what you use. No fake myths, no clickbait you can't back up.
2. **Hook in the very first second, spoken AND on screen.** Narration starts at t=0 (trim any leading silence) with the myth claim, max ~9 words, second person: "Your phone isn't listening to you. It's worse.", "Airplane mode doesn't turn off your Wi-Fi.", "Closing your apps doesn't save battery." Do NOT follow it with "Here's what's actually happening": go straight to the proof/payoff in sentence 2.
3. **First frame must be loud.** Scene 1 uses `hook.py` (`hook.draw_hook`): bright full-bleed palette, the hook claim in huge type readable on frame 0 with the key word highlighted, MYTH stamp at 0.35s, and the familiar object drawn in `hook.OBJECT_BOX` with motion from frame 0 (shake, pulse, slide). No channel title bar during the hook. Preview t=0.0, 0.5, 1.5 and LOOK: frame 0 must be readable at thumbnail size with no empty screen.
4. **Vary the look.** Use `PAL = hook.pick_palette(slug)` and carry the palette's accent/background into the later scenes (background tint, panels, highlight colour), so consecutive videos don't share the brown style. Keep Inter ExtraBold, safe zones and the PlainBytes end card.
5. **Shorter and denser:** 70-95 spoken words (~22-32s). Something must change on screen at least every ~1.5s (new prop, zoom, colour flash, label pop). Captions: 1-4 words per chunk, centre, key word coloured.
6. **Loop ending:** drop the "Next up: ..." teaser (it promised videos that never came). End on a payoff line that calls back to the hook so the loop feels seamless, e.g. "...so next time you swipe your apps away, just don't." Then at most 2 words: "Follow PlainBytes." End card hold max 1.0s.
7. **Titles:** the hook claim itself, <=50 chars, e.g. "Airplane mode doesn't turn off Wi-Fi". Recommended title = the on-screen hook.

## SCHEDULE (28 Dec 2026): overrides older upload notes
Every day has two Shorts, and Monday and Thursday also have a long video (times in Copenhagen):
- 16:00 Mon and Thu: long video. 17:00 daily: a Short cut from the newest long video. Both come from the long-form runs (`longform/README.md`), not from this one.
- **23:00 daily: the separate myth Short that THIS run makes.** Run it in the morning as before; `publish_outbox.sh` uploads it right away as private and schedules it for the next 23:00. Say that time in the reply.
- Never pick a topic that is in `used_topics.txt`, including the parts of long videos listed there and the lines marked RESERVED.

## VOICE (27 Dec 2026): overrides step 4 and older voice notes
The owner chose a new voice: Supertonic 3, voice 9 (deep male, offline). Write one sentence per line in `script_<slug>_lines.txt` and run
`./venv_v1/bin/python tts_voice.py script_<slug>_lines.txt voiceover_<slug>.wav`. It also writes `voiceover_<slug>.wav.json` with the start and end time of each sentence, so use those times for the scenes and captions (no silencedetect needed). It reads every word, so there is no UNKNOWN WORDS step. Write `Myth{Mith}` whenever the word "myth" is spoken, or it sounds like "meth"; the same `Word{sounds like}` form fixes other names. Kokoro (`tts_v1.py`) is only the fallback if this fails.

## Run steps

1. **Setup.** Copy this folder to a working directory in the container, `bash setup.sh`. Create `TaskCreate` tasks for the steps below.
2. **Find the topic** (RETUNE rule 1 first: an everyday-device or AI myth). Use WebSearch (several queries, current date): most-searched and trending tech questions this week (Google Trends, YouTube trending tech, "how does X work" / "what is X" surges, big tech news explainers). Prefer a concept a beginner can learn in 45s that is both trending and evergreen (AI tools, Wi-Fi, Bluetooth, VPNs, 5G/6G, passwords, encryption, GPS, QR codes, CPU vs GPU, RAM, cloud, quantum, etc.). Skip anything already in `used_topics.txt`, breaking-news/politics, and anything you cannot explain accurately. Report the 2-3 candidates and why you picked one (with source links).
3. **Script.** 70-95 spoken words (~22-32s), per RETUNE rules 2, 5, 6. Structure: myth hook (t=0), the real fact in one sentence, one everyday analogy, 2-4 short punchy mechanism sentences, one surprise, loop-back payoff, "Follow PlainBytes." Accurate and simple; no claims you can't support. Write 5-6 scenes (hook card, the truth, analogy, mechanism, surprise, payoff + end card).
4. **Voice.** `./venv_v1/bin/python tts_v1.py script.txt voiceover.wav 3 1.0` (Kokoro v1.0, speaker 3 = af_heart, the owner's chosen voice; ~25s to generate). The wrapper auto-adds words missing from the dictionary; if it prints `UNKNOWN WORDS`, add them to the `CUSTOM` dict in `tts_v1.py` (phonemes like `'ip': 'ˈ I p ˈ i'`, copy the style of similar entries in `kokoro-multi-lang-v1_0/lexicon-us-en.txt`) and rerun, because skipped words silently vanish from the audio. Never use the system `sherpa-onnx` for this. Check duration is 30-52s (about 3.4 words/second at speed 1.0, so 105-125 words is ~31-37s; a longer script is fine if still accurate); trim/extend and rerun otherwise. Find sentence starts: `ffmpeg -i voiceover.wav -af silencedetect=noise=-35dB:d=0.25 -f null -` (pauses of ~0.4-0.5s are sentence ends; ~0.3s are commas). The old v0.19 voice (`tts.py`, speaker 5, `OLD=1 bash setup.sh`) is fallback only.
5. **Animation.** Copy `template_chatgpt_video.py` to `make_<slug>.py` and adapt:
   - Style (updated by RETUNE rules 3-4): scene 1 = `hook.draw_hook` card; later scenes tinted with the topic's `hook.pick_palette(slug)` instead of the fixed brown; flat 2D, friendly robot optional, Inter ExtraBold text, titles at top (y~60-120), captions at y~905 (centre), content region y 230-820 only (Shorts UI covers the bottom ~20% and sides).
   - Rewrite the scene functions and `TITLES`. Reuse helpers (`robot`, `bubble`, `phone`, `glow`, `chip_logo`, `ln`, `rr`, `tx`, ...). The first scene's hook text is the first sentence (no caption and no top title for it).
   - **Sync:** use the time-warp technique: scenes animate on an "old" timeline; `NEW_A`/`OLD_A` anchor lists map voiceover sentence starts (new, real time) to scene boundaries (old). Put captions in real voiceover time (`CAPS`), 1-3 short chunks per sentence. `DUR` = voiceover length + ~0.8s end hold; last scene holds the PlainBytes logo end card.
   - Render previews first (`python3 -I make_x.py preview dir t1 t2 ...`), build a contact sheet and LOOK at it. Fix overlaps with captions/title/safe zones before the full render. One full render only.
6. **Mix.** `python3 music.py bed.wav DUR`; `bash assemble.sh silent.mp4 voiceover.wav bed.wav DUR final.mp4`. Verify with ffprobe (720x1280, h264+aac, duration = DUR) and loudness (~-14 to -16 LUFS integrated, true peak below -1 dBFS).
7. **Deliver.** Write a ready-to-paste text file `PlainBytes_<slug>_upload.txt` next to the MP4 and `SendUserFile` both (MP4 display render, text file display attach). If the owner's Mac folder is connected, also commit both to `~/Desktop/plainbytes/`. File layout (plain text, copy blocks separated by `=====` lines with a label, nothing else inside a block so it pastes cleanly):
   - `TITLE (pick one)`: 3 options, <60 chars, curiosity hook, honest. Mark the recommended one.
   - `DESCRIPTION`: hook line, 2-sentence explanation, subscribe line, "Visuals and narration in this video are AI-generated.", 3 hashtags.
   - `TAGS`: one comma-separated line.
   - `PINNED COMMENT`: asks for topic requests.
   - `SETTINGS`: Not made for kids; **altered/synthetic content disclosure ON**; category Science & Technology; Shorts; visibility Public after a quick watch-through.
   In the chat reply give only: topic + why it was chosen (sources), the three titles, a note that the voice is offline Kokoro, and "upload manually in Studio: Create > Upload videos". Keep it short.
7b. **YouTube upload (GitHub Actions + YouTube Data API, replaced Zapier on 16 Dec 2026).** After delivering, write `description.txt` (DESCRIPTION block only) and run `bash publish_outbox.sh final.mp4 "<recommended title>" description.txt PlainBytes_<slug>_upload.txt` from the repo checkout. It force-pushes the `outbox` branch; that push starts the workflow `.github/workflows/youtube-upload.yml`, which runs `youtube_upload.py` with the owner's YouTube login (GitHub repository secrets, never in files). The upload is public, with the RECOMMENDED title, the DESCRIPTION + SOURCES links, the TAGS, Science & Technology, not made for kids, AI disclosure ON. The upload file IS the YouTube metadata now, so write it carefully. You cannot see the Actions result from the session; in the reply give the outbox commit SHA and the link https://github.com/luke-charms/plainbytes-pipeline/actions/workflows/youtube-upload.yml . The Zapier Zap is retired.
8. **Bookkeeping.** Append `<topic> (published <date>)` to `used_topics.txt` (write it back to the owner's folder if it is connected). Mark the tasks complete.

## Step 0 (always first): once-per-day lock
The same task has been seen to run the whole routine twice in one session (two videos). Before doing anything else, run `bash run_lock.sh check`. If it exits 3 ("ALREADY RAN TODAY"), STOP at once: reply with one line saying today's Short was already produced by an earlier run, and make no video, no hand-off, no commits. Otherwise run `bash run_lock.sh start`. After step 8 (bookkeeping pushed) run `bash run_lock.sh done`. Produce exactly ONE video per run, and never start a second one in the same session even if asked again by the same prompt.

## Lessons learned (do not relearn)
- The default voice is Kokoro v1.0 in its own venv (`venv_v1`, newest sherpa-onnx). It silently SKIPS words not in its lexicon (e.g. websites, explained, IP): `tts_v1.py` fixes most, read its output for UNKNOWN WORDS.
- The edge-tts (Microsoft) voice sounds good but is unreachable from the cloud container (DNS fails) and flaky on the Mac. Do not retry it.
- (old voice only) sherpa-onnx must be exactly 1.10.46 for Kokoro v0.19 (newer returns empty audio: "No lexicon available").
- Voice id 6 (am_michael) ran much slower than id 5; stick with 5 unless asked.
- The owner's Mac TTS (edge-tts) is unreliable, and the device shell is a Linux VM with no access to the TTS service. Use the offline Kokoro voice in the cloud container.
- Do not leave captions/labels near y>830: they collide with the caption block. Brand row on the end card goes at y~760.
- Pipe raw frames to ffmpeg (no PNG per frame); render to `*_tmp.mp4` then rename on success.
- API uploads are NOT an option: videos.insert from an unaudited Google Cloud project is locked private and cannot be made public (not even in Studio). Manual upload only.
- Browser tools cannot pick files in the native file dialog; do not try to automate the Studio upload.
- Be honest about quality: the animation is code-drawn, not generative video; the voice is synthetic and must be disclosed on upload.
