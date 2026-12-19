#!/usr/bin/env bash
# U169: source comparison on the Firebat build PC; NO merges, resets or checkout.
set -Eeuo pipefail
export LC_ALL=C
ROOT="/mnt/cb1-build/LibreELEC-ION-kernel7"
[ -d "$ROOT/.git" ] || ROOT="/mnt/cb1-build/LibreELEC-ION"
LOGDIR="${HOME}/Downloads"
mkdir -p "$LOGDIR"
LOG="$LOGDIR/U169-CB1-Hades-Abgleich-$(date +%Y%m%d-%H%M%S).log"
exec > >(tee -a "$LOG") 2>&1
trap 'rc=$?; echo "U169_EXIT=$rc"; echo "LOG=$LOG"' EXIT
echo "U169_START=$(date -Is)"
[ -d "$ROOT/.git" ] || { echo "ERROR: build checkout not found; set ROOT in script"; exit 2; }
cd "$ROOT"
echo "REPO=$PWD"
echo "BRANCH=$(git branch --show-current)"
[ "$(git branch --show-current)" = "ion-legacy-kernel7" ] || { echo "ERROR: wrong branch"; exit 3; }
git status --short
echo "HEAD=$(git rev-parse HEAD)"
mkdir -p "$ROOT/.git/ion-u169-sources"
# Fetch source commits as remote-tracking refs; never touch the worktree.
for entry in 'cb1 https://github.com/CroqueMr/libreelec-CB1.git main' 'hades https://github.com/hadesdevls/LibreELEC-Hades.git main'; do
  read -r name url branch <<< "$entry"
  if git remote get-url "u169-$name" >/dev/null 2>&1; then
    git remote set-url "u169-$name" "$url"
  else
    git remote add "u169-$name" "$url"
  fi
  git fetch --no-tags "u169-$name" "$branch"
  git rev-parse "refs/remotes/u169-$name/$branch"
done
for name in cb1 hades; do
  ref="refs/remotes/u169-$name/main"
  echo "===== $name: candidate files ====="
  git ls-tree -r --name-only "$ref" | grep -Ei '(^|/)(kodi|ffmpeg|libbluray|libdvdnav|libdvdread|mesa|linux|java|jdk|jre)|3d|mvc|hdr|dolby|bluray|bdj|stereo' | head -n 350 || true
  echo "===== $name: changed paths vs our HEAD (informational) ====="
  git diff --name-status HEAD "$ref" -- packages projects config | head -n 350 || true
done
echo "NO_WORKTREE_CHANGES_BY_SCRIPT=YES"
echo "U169_COMPLETE=$(date -Is)"
