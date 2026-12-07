#!/bin/sh
# Sync canonical docs/help to the GitHub Wiki (separate git repo).
# Default: build the wiki tree locally under ./wiki-out for review.
# Push only with: scripts/sync-wiki.sh --push   (requires an enabled Wiki
# and owner authorisation; never run otherwise).
set -eu
REPO=$(dirname "$(dirname "$0")")
OUT="$REPO/wiki-out"
rm -rf "$OUT"
mkdir -p "$OUT"
for f in "$REPO"/docs/help/*.md; do
  cp "$f" "$OUT/$(basename "$f" | sed 's/\.md$//;s/[^A-Za-z0-9-]/-/g').md"
done
# Home, sidebar, footer for the Wiki chrome.
cp "$REPO/docs/help/index.md" "$OUT/Home.md"
{
  echo "### AIRCE Help"
  echo
  echo "- [Home](Home)"
  for f in quickstart five-minute-demo assessment-workflow evaluation-lab cost-explorer architecture deployment limitations; do
    [ -f "$OUT/$f.md" ] || continue
    echo "- [$f]($f)"
  done
} > "$OUT/_Sidebar.md"
printf '_Built from docs/help/ in the main repository. Do not edit here; edit the source._\n' > "$OUT/_Footer.md"
echo "Wiki tree built at $OUT ($(ls "$OUT" | wc -l) pages)."
if [ "${1:-}" = "--push" ]; then
  if git ls-remote origin 2>/dev/null | grep -q 'refs/heads/wiki\|wiki.git'; then
    echo "Wiki remote detected; push intentionally left manual: clone the wiki repo, copy wiki-out, commit, push."
  else
    echo "No Wiki remote enabled on origin. Enable Wikis in repository settings first, then copy wiki-out manually."
  fi
fi
