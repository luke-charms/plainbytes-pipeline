#!/usr/bin/env bash
# Hand the finished video to YouTube: force-push a single-commit orphan branch "outbox" of THIS repo.
# The push starts the GitHub Actions workflow .github/workflows/youtube-upload.yml, which uploads latest.mp4 with
# youtube_upload.py using the title/description/tags in upload.txt (repo secrets hold the YouTube login).
# Usage:  bash publish_outbox.sh final.mp4 "Video title" description.txt PlainBytes_<slug>_upload.txt
#         A Short is scheduled for the next 23:00 in Copenhagen. Other times: PUBLISH_AT="2026-12-31 16:00" (Copenhagen) or PUBLISH_AT=now
#         For a long video, prefix with:  LONG=1 THUMB=thumbnail_A.jpg SUBS=subtitles.srt
#         bash publish_outbox.sh --manage DIR   # change videos already up; DIR holds manage.txt and the files it names
#         bash publish_outbox.sh --check        # only test the YouTube login (no video)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
REMOTE="$(git -C "$HERE" remote get-url origin)"
W="$(mktemp -d)"
mkdir -p "$W/.github/workflows"
cp "$HERE/.github/workflows/youtube-upload.yml" "$W/.github/workflows/"
cp "$HERE/youtube_upload.py" "$HERE/affiliate_links.json" "$W/"
if [ "${1:-}" = "--check" ]; then
  TITLE="login check $(date -u +%FT%TZ)"
  echo "check" > "$W/check_only.txt"
elif [ "${1:-}" = "--manage" ]; then
  TITLE="channel update $(date -u +%FT%TZ)"
  cp "$2"/* "$W/"
else
  MP4="$(readlink -f "$1")"; TITLE="$2"; DESC="$(readlink -f "$3")"; UPL="$(readlink -f "${4:?give the PlainBytes_<slug>_upload.txt file as 4th argument}")"
  cp "$MP4" "$W/latest.mp4"; cp "$DESC" "$W/description.txt"; cp "$UPL" "$W/upload.txt"
  if [ -n "${THUMB:-}" ]; then cp "$THUMB" "$W/thumbnail.jpg"; fi
  if [ -n "${SUBS:-}" ]; then cp "$SUBS" "$W/subtitles.srt"; fi
  if [ "${LONG:-0}" = "1" ]; then echo long > "$W/long.txt"; fi
  AT="${PUBLISH_AT:-}"; TZID=Europe/Copenhagen
  if [ -z "$AT" ]; then   # default slot: 23:00 today, or tomorrow if that is less than 15 minutes away
    AT="$(TZ=$TZID date +%F) 23:00"
    if [ $(( $(date -d "TZ=\"$TZID\" $AT" +%s) - $(date +%s) )) -lt 900 ]; then AT="$(TZ=$TZID date -d "$(TZ=$TZID date +%F) 12:00 1 day" +%F) 23:00"; fi
  fi
  if [ "$AT" != "now" ]; then date -u -d "TZ=\"$TZID\" $AT" +%FT%TZ > "$W/publish_at.txt"; echo "goes public: $AT Copenhagen ($(cat "$W/publish_at.txt"))"; fi
fi
printf 'Daily video hand-off. Contents are replaced on every run.\n' > "$W/README.txt"
cd "$W"
git init -q -b outbox
git add -A
git -c user.name="luke-charms" -c user.email="luke-charms@users.noreply.github.com" commit -q -m "$TITLE"
git remote add origin "$REMOTE"
git push -q --force origin outbox
echo "pushed outbox: $TITLE ($(git rev-parse HEAD))"
echo "GitHub Actions now uploads it: https://github.com/luke-charms/plainbytes-pipeline/actions/workflows/youtube-upload.yml"
