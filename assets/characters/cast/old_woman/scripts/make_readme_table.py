"""Clip table for README.md / QA_REPORT.md from the library results JSON files.
python3 make_readme_table.py results1.json [results2.json ...] > table.md"""
import json, sys, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {}
for f in sys.argv[1:]:
    R.update(json.load(open(f)))
idx = {r["name"]: r for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "..", "..", "mocap", "clips.csv")))}
# clips that retarget cleanly but make no sense for a frail ~75-year-old (kept, but don't use them for her)
NOT_SUITABLE = {
    "run": "athletic run", "run_short": "athletic run", "walk_to_run": "athletic run", "run_jog": "athletic jog",
    "run_to_stop": "athletic run", "run_start": "athletic sprint start", "jump_forward": "athletic jump",
    "jump_up": "athletic jump", "jump_vertical": "athletic jump", "jockey_ride": "crouched motorbike pose",
    "climb_ladder": "ladder climbing", "climb_ladder_2": "ladder climbing", "high_five": "sporty gesture",
    "walk_excited": "bouncy young walk", "walk_happy": "bouncy young walk", "dig_hole": "heavy shovel work",
    "dig": "heavy shovel work", "drag_heavy": "heavy pulling", "point_direct_traffic": "traffic-cop gestures",
}
REASONS = {
    "walk_stumble": "4 frames of hand shake (> 2 mm/frame^2 above 6 Hz) in the fast catch-reflex of the stumble survive "
                    "even the strongest local smoothing; use the walk part (first ~2.5 s) or cover the hands",
    "lay_down": "mocap.check flags the left knee 'backwards' on 3 frames (113-115) while she sits on the floor turning "
                "to lie down; the hinge-axis knee scan says >= -3 deg there - treat as unverified, frame those 0.1 s "
                "away from the knee",
}
order = list(idx) + [k for k in R if k not in idx]
print("| # | clip | frames | mocap.check fails | jitter fails | joint fails | feet fails | status |")
print("|---|---|---|---|---|---|---|---|")
n = 0
for c in order:
    if c not in R:
        continue
    n += 1
    r = R[c]
    fails = r["check_fail"] + r["jitter_fail"] + r["joint_fail"] + r["feet_fail"]
    st = "OK" if fails == 0 else "BROKEN: " + "; ".join(
        [f"{k} {v}" for k, v in (("check", r["check_fail"]), ("jitter", r["jitter_fail"]), ("joints", r["joint_fail"]),
                                  ("feet", r["feet_fail"])) if v])
    if c in REASONS:
        st += " (" + REASONS[c] + ")"
    if c in NOT_SUITABLE:
        st += f" - not suitable for her ({NOT_SUITABLE[c]})"
    print(f"| {n} | `old_woman__{c}` | {r['frames']} | {r['check_fail']} | {r['jitter_fail']} | {r['joint_fail']} | {r['feet_fail']} | {st} |")
