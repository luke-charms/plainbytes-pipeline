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

- `script.txt` holds the narration: `== section`, `-- beat`, one sentence per line. `Word{sounds like}` fixes a pronunciation (`Myth{Mith}`) without changing the subtitles.
- `scenes.js` draws each beat. Timing comes from the narration (`cues.json`), so changing the voice or script re-syncs the picture.
- Voices: `supertonic:0-4` female, `supertonic:5-9` male, `kokoro:3 --speed 1.0` is the daily Shorts voice.
- `sound_long.py` prints the chapter times and writes `subtitles.srt`. Copy new chapter times into the upload text.
- Supertonic 3 weights use the OpenRAIL-M licence: commercial use is allowed, and the narration must be disclosed as AI-generated.
- The deep male voice (`supertonic:9`) is the channel voice.
- Shorts cut from a long video: `longform/battery_shorts/` has one script per Short and vertical scenes. Use `tts_long.py ... --speed 1.12 --short`, then `SIZE=1080x1920 node longform/render.js ...`, then `sound_long.py`. `publish_batch.sh` uploads them all, each scheduled for its own day. `pause_until.txt` stops the daily Short while they run.
- Sending Short viewers to the long video, without manual steps: web addresses can't be tapped in a Short, but an @mention can. So each Short's
  description starts with "Full video: tap @plainbytes1, it is at the top of the channel.", its last line says "Tap our name for the full video.",
  and `youtube_upload.py --long` makes the new long video the channel trailer (needs the wider login, see YOUTUBE_SETUP.md).
- The "Related video" link can only be set by hand in YouTube Studio; YouTube's API has no field for it. The owner doesn't want to do that per Short.
- Nothing in this folder publishes. A push to the `outbox` branch (`publish_outbox.sh`, `publish_batch.sh`) uploads to YouTube.
- Affiliate links (long videos only; links in Shorts descriptions can't be tapped): add a `===== GEAR =====` block to the upload text with
  up to three item keys from `affiliate_links.json`, one per line, that truly fit the video. The uploader puts the advertisement label first
  and the links above the sources. Items with an empty `url` are skipped, and with no links the description is unchanged.
  Never write prices, or claim that we tested or recommend a product. Check with `python3 youtube_upload.py x.mp4 FILE --dry-run`.
