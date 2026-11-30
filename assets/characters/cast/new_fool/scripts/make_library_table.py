"""LIBRARY.md: one row per library action from the final verify (lib_verify.py) + build report (sections).
    python3 make_library_table.py <VERIFY_all.json> <LIBRARY_build.json> <clips.csv> <out.md>"""
import sys, json, csv
ver, build, clips_csv, out = sys.argv[1:5]
V = json.load(open(ver)); B = json.load(open(build))
rows = {r["name"]: r for r in csv.DictReader(open(clips_csv))}
order = list(rows) + ["idle_stand", "idle_sit"]


def reason(v):
    f = v["fails"]; parts = []
    if f["floor"]:
        parts.append(f"body below the floor on {f['floor']} frames (max {max(d for _, d in v['floor'])} cm)")
    if f["joints"]:
        parts.append("knee bends backward (mocap.check) on " + ", ".join(f"{k}: {len(x)} fr" for k, x in v["knees_elbows"].items()))
    if f["joint10.2"]:
        fr = v["joint_scan"]["first"]
        parts.append(f"CLAUDE 10.2 joint limit exceeded on {f['joint10.2']} frames (e.g. {fr[0][1][0]} {fr[0][1][1]} deg)")
    if f["jitter"]:
        b = v["jitter_bad"]
        worst = max(b.items(), key=lambda kv: max(kv[1]["shake_mm"] / 2, kv[1]["shake_deg"] / 2, kv[1]["acc_deg"] / 2))
        parts.append(f"{f['jitter']} jitter frame(s) ({worst[0]}: buzz {worst[1]['shake_mm']} mm / {worst[1]['shake_deg']} deg)")
    if f["self"]:
        parts.append("body parts overlap: " + ", ".join(f"{k} {x[0]} fr (mesh {v['self_mesh_depth_cm'].get(k, '?')} cm)" for k, x in v["self"].items()))
    if f["feet"]:
        ft = v["feet"]
        if ft["float"]:
            parts.append(f"planted foot hovers up to {max(z for _, _, z in ft['float'])} cm")
        if ft["sink"]:
            parts.append(f"planted foot sinks {min(z for _, _, z in ft['sink'])} cm")
        if ft["slide_cm"] > 1.0:
            parts.append(f"planted foot slides {ft['slide_cm']} cm (pivot/shuffle)")
    return "; ".join(parts)


def major(v):
    f = v["fails"]
    fl = max([z for _, _, z in v["feet"]["float"]] or [0])
    return f["floor"] or f["joints"] or f["joint10.2"] or f["jitter"] > 3 or fl > 5 or f["self"] > 10


# findings of the independent visual review that the scripted scans can't see
MANUAL = {
    "climb_ladder": "BROKEN - visual review: the fitted ladder sits under/through the body (rungs cross the torso) and the hands reach into the air instead of gripping rungs; the scan only tests the body INSIDE the thin rails/rungs",
    "climb_ladder_2": "BROKEN - visual review: same as climb_ladder (ladder through the torso, hands not on the rungs)",
    "climb_stairs_2": "BROKEN (minor) - visual review: the fitted step blocks form a jumbled pile, not a staircase; build real stairs from the contact heights before use",
}
lines = ["| clip | CMU take | section (s) | frames | mocap.check | jitter scan | 10.2 joints | feet | props | status |",
         "|---|---|---|---|---|---|---|---|---|---|"]
n_ok = n_minor = n_major = 0
for c in order:
    if c not in V:
        continue
    v = V[c]; b = B.get(c, {})
    f = v["fails"]
    chk = f["floor"] + f["props"] + f["self"] + f["joints"]
    cmu = rows[c]["cmu_id"] if c in rows else ("141_17/113_21" if c == "idle_stand" else "111_09")
    cmu = {"idle_stand": "113_21 (idle_still, 0.85x)", "idle_sit": "111_09 (seated start, 0.55x, ping-pong)"}.get(c, cmu)
    sec = b.get("section", ["", ""])
    if c in MANUAL:
        st = MANUAL[c]
        if "BROKEN (minor)" in st:
            n_minor += 1
        else:
            n_major += 1
    elif v["total"] == 0:
        st = "OK"; n_ok += 1
    elif major(v):
        st = "BROKEN - " + reason(v); n_major += 1
    else:
        st = "BROKEN (minor) - " + reason(v); n_minor += 1
    sys.path.insert(0, __import__("os").path.dirname(__file__)); import clip_sections as CS
    props = "" if not v["props_used"] else ("ladder" if c in CS.LADDER else "step blocks" if c in CS.STAIRS else
                                           "seat + rung blocks" if c in CS.STOOL else "chair (seat)")
    lines.append(f"| `new_fool__{c}` | {cmu} | {sec[0]}-{sec[1]} | {v['frames']} | {'0' if chk == 0 else chk} | "
                 f"{'pass' if f['jitter'] == 0 else str(f['jitter']) + ' fr'} | {'pass' if f['joint10.2'] == 0 else str(f['joint10.2']) + ' fr'} | "
                 f"{'pass' if f['feet'] == 0 else str(f['feet']) + ' fr'} | {props} | {st} |")
head = (f"**{n_ok} OK, {n_minor} BROKEN (minor), {n_major} BROKEN** of {n_ok + n_minor + n_major} actions "
        f"(all checks run on the final rig, evaluated pose, every frame).\n\n")
open(out, "w").write(head + "\n".join(lines) + "\n")
print(head)
