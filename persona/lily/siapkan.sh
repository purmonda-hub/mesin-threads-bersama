#!/bin/sh
# Folder jalan LILY = git worktree terpisah (bukan ~/mesin-nicho, tidak punya timer). DB, profil, kanon, prompt sendiri.
set -eu
R=/home/kerja/proyek-affiliasi-kreana; L=/home/kerja/mesin-lily
git -C "$R" fetch -q origin
[ -d "$L" ] || { git -C "$R" worktree add -q --detach "$L" origin/main; ln -s "$R/alat/browser/node_modules" "$L/alat/browser/node_modules"; }
git -C "$L" checkout -q -f --detach origin/main      # -f: konfig/ dan prompt/penulis.md di folder jalan memang ditimpa salinan Lily
cp "$L/persona/lily/profil.json" "$L/konfig/profil.json"; cp "$L/persona/lily/kanon.json" "$L/konfig/kanon.json"; cp "$L/persona/lily/penulis.md" "$L/prompt/penulis.md"
git -C "$L" log --oneline -1
