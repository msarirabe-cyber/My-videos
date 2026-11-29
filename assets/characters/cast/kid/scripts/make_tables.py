"""Write library_report.json + the README clip table (markdown) from the library run results.
python3 make_tables.py <all.json> <timeline.json|-> <out.md>"""
import json, sys, csv, os
R = json.load(open(sys.argv[1]))
tl = json.load(open(sys.argv[2])) if sys.argv[2] != "-" else []
start = {c: f / 15.0 for c, f, s0, s1 in tl}
HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "..", "..", "mocap", "clips.csv"))))
names = [r["name"] for r in rows] + ["idle_stand", "idle_sit"]
ADULT = {"walk_drunk": "not suitable for a child (drunk walk)", "walk_drunk_2": "not suitable for a child (drunk walk)",
         "drive": "not suitable for a child (driving a car)"}
BROKEN = json.load(open(os.path.join(HERE, "broken.json"))) if os.path.exists(os.path.join(HERE, "broken.json")) else {}
out = ["| clip | frames | mocap.check | shake scan | joint limits | feet: slide cm (L/R) / sink / hover>1cm frames | head lean >10° frames | status | library video at |",
       "|---|---|---|---|---|---|---|---|---|"]
n_ok = n_minor = n_broken = 0
for n in names:
    v = R.get(n)
    if v is None:
        out.append(f"| {n} | - | - | - | - | - | - | MISSING | |"); continue
    c, s = v.get("check", {}), v.get("scan", {})
    fails = c.get("failures", 0)
    shake = s.get("jitter_fail_frames", 0)
    joints = len(s.get("joint_fail", {})) + s.get("knee_backward_frames", 0) + s.get("elbow_over150_frames", 0)
    sl = s.get("slide_cm", {})
    slide = max(sl.values()) if sl else 0
    flo = s.get("float_frames", 0); sink = s.get("sink_frames", 0); roll = s.get("head_roll_frames", 0)
    detail = []
    if fails:
        detail.append("check: " + ", ".join(f"{k} {v_}" for k, v_ in list(c.get("self", {}).items()) + list(c.get("props", {}).items())[:3]))
    minor = []
    if slide >= 1.0:
        minor.append(f"foot slide {slide:.1f} cm")
    if flo > 0.02 * v["frames"]:
        minor.append(f"foot hovers >1 cm on {flo} frames (max {s.get('float_max_cm')} cm)")
    if roll > 0.02 * v["frames"]:
        minor.append(f"head lean >10° on {roll} frames")
    if n in BROKEN:
        status = "BROKEN: " + BROKEN[n]; n_broken += 1
    elif fails or shake or joints or sink:
        status = "BROKEN: " + "; ".join(detail + ([f"shake {shake} fr"] if shake else []) + ([f"joints {joints}"] if joints else []) + ([f"sinks {sink} fr"] if sink else [])); n_broken += 1
    elif minor:
        status = "OK (minor: " + "; ".join(minor) + ")"; n_minor += 1
    else:
        status = "OK"; n_ok += 1
    if n in ADULT:
        status += " - " + ADULT[n]
    tt = f"{start[n]:.1f} s" if n in start else ""
    out.append(f"| kid__{n} | {v['frames']} | {fails} | {shake} | {joints} | {sl.get('Left', 0):.1f}/{sl.get('Right', 0):.1f} / {sink} / {flo} | {roll} | {status} | {tt} |")
out.append("")
out.append(f"**{n_ok} OK, {n_minor} OK with minor notes, {n_broken} BROKEN, of {len(names)} actions.**")
open(sys.argv[3], "w").write("\n".join(out) + "\n")
print(n_ok, n_minor, n_broken)
