#!/usr/bin/env bash
# Preview every beat before a full render: bash longform/tools/stills.sh VIDEO_DIR WORK_DIR   (SIZE=1080x1920 for a Short)
# Prints scene errors, then writes contact sheets WORK_DIR/sheets/*.jpg. Look at them all.
cd "$(dirname "$0")/../.."; V=$1; W=$2; rm -rf "$W/prev" "$W/sheets"; mkdir -p "$W/sheets"
T=($(python3 longform/tools/beats.py "$W")); N=${#T[@]}; H=$((N/4+1))
for k in 0 1 2 3; do node longform/render.js "$V" "$W" frames ${T[@]:$((k*H)):$H} > "$W/err$k" 2>&1 & done; wait
grep -hiE "error|not in|no scene" "$W"/err? | sort | uniq -c
ls "$W"/prev/*.jpg > "$W/list"; split -l 30 "$W/list" "$W/sheets/s"; [ "${SIZE:-}" = 1080x1920 ] && G="9x -geometry 216x384+3+3" || G="5x -geometry 480x270+3+3"
for f in "$W"/sheets/s??; do montage $(cat "$f") -tile $G "$f.jpg"; rm "$f"; done; echo "$(wc -l < "$W/list") of $N stills"; ls "$W"/sheets/*.jpg
