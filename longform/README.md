# Long-form videos (1920x1080, about 8 minutes)

Everything runs offline and free. Run from the repo root:

```bash
LONG=1 bash setup.sh                                    # once per machine
V=longform/battery_myths; W=work/battery_myths          # keep W out of git
./venv_v1/bin/python longform/tts_long.py $V/script.txt $W --voice supertonic:9
node longform/render.js $V $W frames 3 60 200           # preview stills in $W/prev
node longform/render.js $V $W full 4                    # about 3.5 minutes on 4 cores
./venv_v1/bin/python longform/sound_long.py $W $W/final.mp4
```

## One run, start to finish (scheduled twice a week; the owner approves nothing, so check carefully)

1. `git fetch origin main` and work on top of it. Read `calendar.txt` here. Build the first PLANNED line. If its date is more than 8 days away, stop: nothing to do.
   Check `../used_topics.txt` first. Swap the topic if something better fits, but keep it to everyday devices, which the channel's viewers watch most.
2. Research. Open every source yourself and use only facts you read there. Prefer makers, regulators, universities and named tests. Never say "we tested". Say when a test is old or small.
3. Write `NAME/script.txt`: 1,450 to 1,600 words gives about 8 minutes. Hook, 5 myths (m1 to m5) with a card, one everyday comparison, a real number and a verdict each, then the thing that really matters, 3 things to do, a scoreboard and the outro. Copy the shape of `wifi_myths`.
4. Write `NAME/scenes.js` (one function per beat) and `NAME/thumbs.js`. New look per video: another colour order and its own mascot (`globalThis.MASCOT`). Shared drawings are in `engine.js` and `props.js`; add reusable ones to `props.js`.
   `B.on(i)` counts script LINES, not sentences: two sentences on one line are one line, so use `B.w(0, 'words')` inside it.
5. `python3 longform/tools/line_check.py SCENES.js WORK_DIR` (finds wrong line numbers and words), then `tools/stills.sh`, look at every sheet, fix overlaps, then the full render, sound, `tools/speech_check.py`, loudness (about -14 LUFS) and about 20 stills from the finished file.
6. Shorts: 3 for a Monday video (Mon, Tue, Wed), 4 for a Thursday video (Thu to Sun). `NAME_shorts/SLUG.txt` plus `scenes.js`, 25 to 32 seconds, helpers in `short.js`. Last beat: "We checked five X myths. Tap our name for the full video."
7. Upload texts like the Wi-Fi ones (chapters from `sound_long.py`, sources, optional GEAR block). Check with `--dry-run`.
8. Schedule the long video first: `LONG=1 THUMB=... SUBS=... PUBLISH_AT="YYYY-MM-DD 16:00" bash publish_outbox.sh final.mp4 "Title" desc.txt upload.txt`. ALWAYS set PUBLISH_AT, or it takes the 23:00 slot.
   Then put its id in the Shorts texts and run `publish_batch.sh DIR` (times there are UTC: 17:00 Copenhagen is 16:00Z in winter, 15:00Z in summer).
   After each push run `tools/upload_result.sh`. Push the next one only after it finished. Never upload the same video twice: if unsure, check with `--manage` and `show`.
9. Update `calendar.txt`, `used_topics.txt` and RESERVED lines, commit, and push to `main` and `longform`. The channel trailer follows by itself (`channel-trailer.yml`).

## Details

- `script.txt` holds the narration: `== section`, `-- beat`, one sentence per line. `Word{sounds like}` fixes a pronunciation (`Myth{Mith}`) without changing the subtitles.
- `scenes.js` draws each beat. Timing comes from the narration (`cues.json`), so changing the voice or script re-syncs the picture.
- Voices: `supertonic:0-4` female, `supertonic:5-9` male, `kokoro:3 --speed 1.0` is the daily Shorts voice.
- `sound_long.py` prints the chapter times and writes `subtitles.srt`. Copy new chapter times into the upload text.
- Supertonic 3 weights use the OpenRAIL-M licence: commercial use is allowed, and the narration must be disclosed as AI-generated.
- The deep male voice (`supertonic:9`) is the channel voice.
- Shorts cut from a long video: `longform/battery_shorts/` has one script per Short and vertical scenes. Use `tts_long.py ... --speed 1.12 --short`, then `SIZE=1080x1920 node longform/render.js ...`, then `sound_long.py`. `publish_batch.sh` uploads them all, each scheduled for its own day. `pause_until.txt` can pause the daily separate Short (not needed normally).
- Sending Short viewers to the long video, without manual steps: web addresses can't be tapped in a Short, but an @mention can. So each Short's
  description starts with "Full video: tap @plainbytes1, it is at the top of the channel.", its last line says "Tap our name for the full video.",
  and `channel-trailer.yml` makes the newest public long video the channel trailer on Mondays and Thursdays (needs the wider login, see YOUTUBE_SETUP.md).
- The "Related video" link can only be set by hand in YouTube Studio; YouTube's API has no field for it. The owner doesn't want to do that per Short.
- Nothing in this folder publishes. A push to the `outbox` branch (`publish_outbox.sh`, `publish_batch.sh`) uploads to YouTube.
- Affiliate links (long videos only; links in Shorts descriptions can't be tapped): add a `===== GEAR =====` block to the upload text with
  up to three item keys from `affiliate_links.json`, one per line, that truly fit the video. The uploader puts the advertisement label first
  and the links above the sources. Items with an empty `url` are skipped, and with no links the description is unchanged.
  Never write prices, or claim that we tested or recommend a product. Check with `python3 youtube_upload.py x.mp4 FILE --dry-run`.
- Channel trailer: GitHub's timer for `channel-trailer.yml` can run many hours late (seen 28 Dec 2026). A scheduled Claude task, "PlainBytes channel page check" (Mon + Thu 16:06), starts the same workflow by hand and checks the result.
