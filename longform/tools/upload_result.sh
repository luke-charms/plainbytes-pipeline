#!/usr/bin/env bash
# After a push to outbox: wait up to 90 s for its GitHub Actions run and print what YouTube answered.
R=luke-charms/plainbytes-pipeline; S=$(git -C "$(dirname "$0")" ls-remote origin outbox | cut -f1)
for i in $(seq 13); do sleep 7; L=$(gh api "repos/$R/actions/runs?branch=outbox&per_page=1" --jq '.workflow_runs[0]|[.id,.status,.conclusion,.head_sha]|@tsv'); grep "$S" <<<"$L" | grep -q completed && break; done; echo "$L"
J=$(gh api "repos/$R/actions/runs/${L%%$'\t'*}/jobs" --jq '.jobs[0].id'); gh api "repos/$R/actions/jobs/$J/logs" | grep -E "Z (uploaded|VIDEO_ID|thumbnail|subtitles|channel trailer|stored:|text updated|rescheduled|OK:|WARN|ERROR|Traceback|\w*Error)" | cut -c30-500
