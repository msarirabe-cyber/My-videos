"""Two pipeline variants exist per clip (A: hips to the higher planted sole + horizontal foot lock; B: hips to the
lower sole, vertical-only plant). Keep, per clip, the variant with fewer failing scans (ties: smaller worst values).
python pick_best.py <libA> <libB> <out_lib>   (copies .json/.blend of the winner, records "variant")"""
import json, glob, os, shutil, sys
A, Bd, out = sys.argv[1:4]
os.makedirs(out, exist_ok=True)


def score(j):
    s = j["scan"]; fe = s["feet"]
    self_bad = sum(v["mesh_frames"] for v in j.get("self_mesh", {}).values()) if "self_mesh" in j else sum(j["check"]["self"].values())
    chk = j["check"]["floor"] + sum(j["check"]["props"].values()) + sum(j["check"]["joints"].values()) + self_bad
    fails = (fe["float_frames"] > 0) + (fe["max_slide_cm"] > 1) + (s["jitter"]["bad_frames"] > 0) + (chk > 0) + (s["floor"]["bad_frames"] > 0)
    mag = fe["max_float_cm"] + fe["max_slide_cm"] + s["jitter"]["bad_frames"] / 10 + chk / 10
    return (fails, mag)


n = {"A": 0, "B": 0}
for pa in glob.glob(os.path.join(A, "*.json")):
    c = os.path.basename(pa)[:-5]
    pb = os.path.join(Bd, c + ".json")
    win, d = "A", A
    if os.path.exists(pb) and score(json.load(open(pb))) < score(json.load(open(pa))):
        win, d = "B", Bd
    n[win] += 1
    j = json.load(open(os.path.join(d, c + ".json"))); j["variant"] = win
    json.dump(j, open(os.path.join(out, c + ".json"), "w"), indent=1)
    shutil.copy(os.path.join(d, c + ".blend"), os.path.join(out, c + ".blend"))
print(n)
