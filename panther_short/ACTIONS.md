# panther_short - action table (UPDATES 2026-11-29 rule 2)

All body motion = CMU mocap (mocap/clips.csv) via mocap.apply. Allowed by hand: face shape keys, eye direction, small head turns.
Timeline 24 fps, voice starts frame 1.

| Time (s) | Character | Action | Clip (CMU) | Bones | Hands touch |
|---|---|---|---|---|---|
| 0.0-1.8 | Jake | crouched, hands up, scared, looking around at the panthers | `scared` 142_16, 2.0-3.8 s | whole body | nothing (open, raised) |
| 1.6-2.4 | Jake | bolts forward a step ("don't run") | `run_start` 143_03, 1.1-1.75 s at 0.8x | whole body | nothing |
| 2.0-5.1 | Jake | stops, stands tall facing the front panther | `idle` 141_20 | whole body | hang relaxed |
| 4.6-8.6 | Jake | arms up wide ("raise your arms") -> arms spread wide ("open your jacket", no jacket) -> arms up again, held while yelling | `wave` 143_25, 3.1-4.4 s at 0.45x + hold | whole body | nothing (open hands) |
| 8.1-12.8 | Jake | walks backwards slowly, facing the panthers | `walk_backwards` 111_01 (new, CMU), 0.6-4.6 s at 0.85x | whole body | swing beside hips |
| 12.3-end | Jake | stands, eyes on the panthers | `idle_still` 113_21 | whole body | hang relaxed |
| all | Jake | face: scared -> focused -> YELL (mouth open ~2 cm, brows down) -> hard stare -> calm; blinks | CC face shape keys (by hand, allowed) | face | - |
| all | Panthers 2-4 | calm idle (breathing, small head moves), slowed | the panther model's own clip, frames 1-140 | panther rig | - |
| 1.5-11.5 | Panther 0 (front) | walks a step and drops into a stalking crouch on "don't run" | panther clip frames 150-300 | panther rig | - |
| 11.6-19 | Panther 1 | the lone hunter: stalks ("hunt alone") | panther clip frames 140-300 | panther rig | - |
| all | Visitors (2x MJ, 2x Jake re-coloured) | stand at the fence looking in | `idle_standing` 111_28 / `idle_still` 113_21 at 0.5x | whole body | hang relaxed |
