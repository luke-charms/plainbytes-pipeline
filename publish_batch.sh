#!/usr/bin/env bash
# Upload several finished Shorts at once, each scheduled for its own time (they stay private until then).
# Usage: bash publish_batch.sh DIR     DIR holds batch.txt ("slug 2026-12-28T16:00:00Z" per line), slug.mp4 and slug.txt
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"; D="$(readlink -f "$1")"; REMOTE="$(git -C "$HERE" remote get-url origin)"
W="$(mktemp -d)"; mkdir -p "$W/.github/workflows"
cp "$HERE/.github/workflows/youtube-upload.yml" "$W/.github/workflows/"; cp "$HERE/youtube_upload.py" "$HERE/affiliate_links.json" "$D/batch.txt" "$W/"
while read -r SLUG _; do cp "$D/$SLUG.mp4" "$D/$SLUG.txt" "$W/"; done < "$D/batch.txt"
cd "$W"; git init -q -b outbox; git add -A
git -c user.name="luke-charms" -c user.email="luke-charms@users.noreply.github.com" commit -q -m "Scheduled Shorts: $(wc -l < batch.txt)"
git remote add origin "$REMOTE"; git push -q --force origin outbox; echo "pushed outbox $(git rev-parse HEAD)"
