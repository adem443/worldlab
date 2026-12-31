#!/usr/bin/env bash
# Record a production stage from a clean copy of main, so render files in the work folder cannot get in the way.
set -euo pipefail
[ "${SMOKE:-}" = true ] && exit 0
D=$(mktemp -d)/c; git fetch -q --depth 1 origin main; git worktree add -q --detach "$D" FETCH_HEAD; trap 'git worktree remove --force "$D"' EXIT
(cd "$D" && python3 catalog_db.py set "$1" "$2" "$3" && bash ci_save.sh)
