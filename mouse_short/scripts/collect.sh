#!/bin/bash
# collect.sh BRANCH_NUM FIRST LAST : take exactly frames FIRST..LAST from claude/mouse-rN (no stale frames from other ranges)
cd "$(dirname "$0")/../.."
git fetch -q origin claude/mouse-r$1 || exit 1
for f in $(seq $2 $3); do git checkout FETCH_HEAD -- mouse_short/frames/f$(printf %04d $f).png; done
git reset -q mouse_short/frames
