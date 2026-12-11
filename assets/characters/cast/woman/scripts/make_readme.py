"""Writes README.md (static text + the mocap library table from library_report.json + idles json).
python make_readme.py <woman dir>"""
import json, sys, os, csv
D = sys.argv[1]
R = json.load(open(os.path.join(D, "library_report.json")))
I = json.load(open(os.path.join(D, "woman_idles.json"))) if os.path.exists(os.path.join(D, "woman_idles.json")) else {}
BROKEN = json.load(open(os.path.join(D, "broken.json"))) if os.path.exists(os.path.join(D, "broken.json")) else {}
order = [r["name"] for r in csv.DictReader(open(os.path.join(D, "..", "..", "..", "..", "mocap", "clips.csv")))]
STANDING_MIME = {"tv_channel_surf", "typing_laptop", "drive"}


def row(name, r):
    if "error" in r:
        return f"| {name} | - | ERROR | - | - | BROKEN: {r['error']} |"
    f = r.get("frames", [1, 1]); n = f[1] - f[0] + 1
    c = r.get("check", {})
    chk = (f"floor {c.get('floor', 0)}, props {sum(c.get('props', {}).values())}, self {sum(c.get('self', {}).values())}, "
           f"knee/elbow {sum(c.get('joints', {}).values())}, slide {max(r.get('slide_cm', {'a': 0}).values())} cm, "
           f"feet hovering 1-6 cm: {r.get('float_frames', '-')} frames")
    jit = f"{r.get('jitter_bad', 0)} shaky frames, limits {sum(r.get('joints', {}).values())}"
    notes = []
    if r.get("trimmed"):
        notes.append(f"take trimmed to {r['trimmed'][0]}-{r['trimmed'][1]} s (source glitch)")
    if r.get("cropped"):
        notes.append("edge frames cropped")
    if r.get("prop"):
        notes.append("checked on a fitted " + ("chair" if any("Chair" in k for k in r["prop"]) else "ladder") +
                     " (box sizes in action['prop_boxes'])")
    if name in STANDING_MIME:
        notes.append("CMU actor performs it standing (no seat)")
    ok = "OK" if r.get("fails", 1) == 0 else "BROKEN: " + BROKEN.get(name, "scan failures (see QA_REPORT)")
    return f"| woman__{name} | {n} | {chk} | {jit} | {'; '.join(notes)} | {ok} |"


rows = [row(n, R[n]) for n in order if n in R]
idle_rows = [row(k.replace("woman__", ""), v).replace("woman__woman__", "woman__") for k, v in I.items()]
ok = sum(1 for n in order if n in R and R[n].get("fails", 1) == 0)
txt = open(os.path.join(D, "scripts", "README_head.md")).read()
txt = txt.replace("{OK}", str(ok)).replace("{N}", str(len(rows)))
txt += "\n| action | frames (30 fps) | mocap.check (final pose) + foot scans | jitter / joint-limit scan | notes | result (excl. hover) |\n|---|---|---|---|---|---|\n"
txt += "\n".join(idle_rows + rows) + "\n"
txt += open(os.path.join(D, "scripts", "README_tail.md")).read()
open(os.path.join(D, "README.md"), "w").write(txt)
print("README rows", len(rows), "ok", ok)
