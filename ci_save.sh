#!/usr/bin/env bash
# Commit the catalog from GitHub Actions.
set -euo pipefail
git diff --quiet -- catalog && exit 0
git config user.name worldlab-bot; git config user.email bot@users.noreply.github.com
git add catalog; git commit -qm "Update episode catalog"
for i in 1 2 3; do git pull -q --rebase origin main && git push -q origin HEAD:main && exit 0; sleep 3; done; exit 1
