#!/bin/bash
# Publishes the web app to GitHub Pages: builds the site and pushes it as the gh-pages branch
# of github.com/connormeaton/sarumschola (served at eatonconnor.com/sarumschola/).
# The gh-pages branch is generated: it is replaced on every publish. Source lives on main.
set -euo pipefail
cd "$(dirname "$0")"
export GIT_SSH_COMMAND="ssh -o IdentitiesOnly=yes -i ~/.ssh/id_ed25519_git_2026"
REMOTE=git@github.com:connormeaton/sarumschola.git
OUT=$(mktemp -d)
mkdir -p "$OUT/fonts" "$OUT/icons" "$OUT/samples"
cp app/assets/index.html app/assets/chant.js app/assets/season.js app/assets/psalter.js app/assets/vulgate.js "$OUT/"
cp app/assets/samples/*.js "$OUT/samples/"
cp app/assets/fonts/*.ttf app/assets/fonts/OFL*.txt "$OUT/fonts/"
cp web/manifest.webmanifest "$OUT/"
cp web/icons/*.png "$OUT/icons/"
# the how-to videos (a page of its own, not part of the offline app)
cp -R web/howto "$OUT/howto"
# New cache name each publish so phones drop old cached files
sed "s/const CACHE = \"schola-[^\"]*\";/const CACHE = \"schola-$(date +%Y%m%d%H%M%S)\";/" web/sw.js > "$OUT/sw.js"
touch "$OUT/.nojekyll"
SRC=$(git rev-parse --short HEAD 2>/dev/null || echo "uncommitted")
(cd "$OUT" && git init -q -b gh-pages && git add -A && git commit -q -m "Publish site from $SRC" && git push -q -f "$REMOTE" gh-pages)
rm -rf "$OUT"
echo "Published to gh-pages ($SRC) → https://eatonconnor.com/sarumschola/"
