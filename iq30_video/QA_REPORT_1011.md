# QA report - iq30 scenes 10-11

**Status: NOT READY.** The automated scans pass, but the independent review fails several shots.

## 1. Automated scans: PASS (0 failures)
All 11 shots pass every scan. The full table is in `QA_REPORT_1011_scans.md`.
- Coverage: 787 frames and 31 characters.
- Scans run: shaking, heights, joints, intersections, grips 0-3 mm, feet, and spacing.
- Contacts are measured before the PS1 vertex snap.

## 2. Independent review: NOT READY
The review was done by a fresh session (`review1011/REVIEW.md`). It looked at every frame, the key poses and the grip close-ups.
- **Passes:** the s10 4a thumbs-up and grin, and the s11 1 head-scratch.
- **Partly passes:** most other shots.
- **Fails:** s10 2 (the change brick is in hand before he is paid; the gum can't be read), s10 3 (the queue is at the empty register; the fan and the roll are never handed over), s10 4b (head cut off; cashier B looks like cashier A), and s11 4 (vertical tray; pairs not talking at their tables).
- **Common causes:**
  1. Objects that touch the hand (within 0-3 mm) still don't *look* held. The PS1 mitten hands rarely wrap around anything.
  2. The staging doesn't show the hand-overs.
  3. Some faces read as the wrong emotion.
  4. Heads are cut off by the frame.
- **Things the scans can't measure:** the review found problems the scans miss, such as overlaps in silhouette and objects pressed against clothes. Those are now on the fix list.

## 3. Timing
Whisper is blocked here (the model host is refused), so beats follow the plan times checked against the voice envelope. The review's silence-detect agrees, except for one item: the s11 nonsense phrase runs to 7.38 s, which is past the 2a/2b cut at 6.60 s.

## 4. Next
Work through the fix list in `review1011/REVIEW.md` in priority order, re-scan, re-render, then run a second independent review.
