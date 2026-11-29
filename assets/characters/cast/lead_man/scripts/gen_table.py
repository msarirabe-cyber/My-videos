"""Library table for README / QA_REPORT from the per-clip scan JSONs.
python gen_table.py <libdir> <README.md> [broken.json]   (replaces the CLIP_TABLE marker / previous table)"""
import json, glob, os, sys, csv
lib, readme = sys.argv[1], sys.argv[2]
notes = json.load(open(sys.argv[3])) if len(sys.argv) > 3 and os.path.exists(sys.argv[3]) else {}
HERE = os.path.dirname(os.path.abspath(__file__))
order = [r["name"] for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "..", "..", "mocap", "clips.csv")))]
order += ["idle_stand", "idle_sit"]
rows, n_ok, n_broken = [], 0, 0
for c in order:
    p = os.path.join(lib, c + ".json")
    if not os.path.exists(p):
        rows.append(f"| `lead_man__{c}` | - | - | - | - | - | - | - | **BROKEN**: not produced |"); n_broken += 1
        continue
    j = json.load(open(p))
    s = j["scan"]; ch = j["check"]
    self_real = sum(v["mesh_frames"] for v in j.get("self_mesh", {}).values()) if "self_mesh" in j else None
    capsule = sum(ch["self"].values())
    chk_fail = len([1 for _ in range(0)]) + ch["floor"] + sum(ch["props"].values()) + sum(ch["joints"].values())
    self_fail = capsule if self_real is None else self_real
    chk_txt = f"{chk_fail + self_fail}"
    if capsule and self_real == 0:
        chk_txt += f" (capsule {capsule} fr, mesh 0)"
    jit = s["jitter"]["bad_frames"]
    feet = s["feet"]
    bad = []
    if chk_fail + self_fail:
        bad.append("mocap.check")
    if jit:
        bad.append(f"jitter {jit} fr ({s['jitter']['bone']})")
    if s["floor"]["bad_frames"]:
        bad.append(f"floor {s['floor']['min_cm']} cm")
    if feet["float_frames"]:
        bad.append(f"foot float {feet['max_float_cm']} cm")
    if feet["max_slide_cm"] > 1.0:
        bad.append(f"foot slide {feet['max_slide_cm']} cm")
    if c in notes:
        bad.append(notes[c])
    ok = not bad
    n_ok += ok; n_broken += (not ok)
    res = "OK" if ok else "**BROKEN**: " + "; ".join(bad)
    src = j.get("source", c)
    sec = j["section_s"]
    prop = j["prop"] if j["prop"] and not j["prop"].startswith("no prop") else ("-" if not j["prop"] else "none (no seated/raised frames)")
    rows.append(f"| `lead_man__{c}` | {src} {sec[0]:g}-{sec[1]:g} s | {j['frames']} | {prop} | {chk_txt} | "
                f"{jit} ({s['jitter']['worst_mm']} mm / {s['jitter']['worst_deg']} deg) | "
                f"{feet['max_float_cm']} / {feet['max_slide_cm']} | {s['floor']['min_cm']} | {res} |")
head = (f"### Library table ({n_ok} OK, {n_broken} BROKEN of {len(order)})\n"
        "Columns: action | source clip + section | frames | fitted prop | mocap.check failures | jitter bad frames "
        "(worst position mm / rotation deg per frame^2) | planted foot max float / slide (cm) | lowest vertex vs floor (cm) | result\n\n"
        "| action | source | frames | prop | check | jitter | feet float / slide | floor | result |\n|---|---|---|---|---|---|---|---|---|\n")
table = head + "\n".join(rows) + "\n"
txt = open(readme).read()
a = txt.find("### Library table")
if a >= 0:
    b = txt.find("\n## ", a)
    txt = txt[:a] + table + txt[b:]
else:
    txt = txt.replace("CLIP_TABLE", table)
open(readme, "w").write(txt)
print(n_ok, "OK", n_broken, "BROKEN")
