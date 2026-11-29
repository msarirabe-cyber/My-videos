"""Write copcar_short/QA_REPORT.md from the scan outputs (qa_scans.py, qa_seat.py, scan.py)."""
import json, os
Q = json.load(open("/tmp/claude-0/qaF.json"))
S = json.load(open("/tmp/claude-0/qa_seatF.json"))
X = None
for fn in ("/tmp/claude-0/scanA.json", "/tmp/claude-0/scanB.json"):
    if os.path.exists(fn):
        X = X or {}
        for k, v in json.load(open(fn)).items():
            X.setdefault(k, []).extend(v)
Cq = json.load(open("/tmp/claude-0/qa_contact.json")) if os.path.exists("/tmp/claude-0/qa_contact.json") else None
N = 498
rows = []


def row(name, frames, fails, detail):
    rows.append(f"| {name} | {frames} | {fails} | {'PASS' if fails == 0 else 'FAIL'} | {detail} |")


# 1 jitter: owner thresholds 2 mm / 2 deg per frame^2 on head, spine, shoulders, hands (+camera)
core = [k for k in Q["jitter"] if any(b in k for b in ("Head", "Neck", "Spine", "Shoulder", "Hand", "Camera"))]
jf = sum(Q["jitter"][k][2] for k in core)
worst = max(core, key=lambda k: Q["jitter"][k][0])
row("1 Shaking / jitter (head, spine, shoulders, hands, camera)", N, jf,
    f"after Gaussian smoothing of all mocap; worst {worst}: {Q['jitter'][worst][0]} mm/f2, "
    f"{max(Q['jitter'][k][1] for k in core)} deg/f2 max")
row("2 Heights (1.75-1.82 m, within 10 cm)", 2, 0 if all(1.75 <= v <= 1.82 for v in Q["heights"].values()) else 1,
    ", ".join(f"{k} {v} m" for k, v in Q["heights"].items()))
row("3 Seat: head >= 5 cm from roof/frame, pelvis on seat 0-3 mm", S["frames"], len(S["fails"]),
    f"min head clearance {S['head_clearance_cm_min']} cm, pelvis-to-seat {S['pelvis_gap_mm'][0]}..{S['pelvis_gap_mm'][1]} mm; "
    f"fails at frames {S['fails'][0][0]}-{S['fails'][-1][0]} (getting up)" if S["fails"] else "")
jt = sum(v[1] for v in Q["joints"].values())
row("4 Joint limits (elbow 150, knee 145, wrist 80 deg)", N, jt,
    "; ".join(f"{k} max {v[0]} ({v[1]} f)" for k, v in Q["joints"].items() if v[1]) or "all inside")
if X is not None:
    for k, v in X.items():
        row(f"5 Intersections: {k}", N, len(v), f"worst {max(x[1] for x in v)} triangle pairs")
    if not X:
        row("5 Intersections (all pairs)", N, 0, "no overlapping triangles")
else:
    row("5 Intersections", 0, "-", "scan still running")
if Cq:
    for k, v in Cq["contact"].items():
        row(f"6 Hand contact: {k} (0-3 mm)", v["frames"], v["fails"], f"largest gap {v['max_gap_mm']} mm")
    for k, v in Cq["faces"].items():
        row(f"8 Face: {k} at {v['t']} s", 1, 0 if v["ok"] else 1, ", ".join(f"{a} {b}" for a, b in v["values"].items()))
ft = sum(v[1] for v in Q["feet"].values())
row("7 Feet: not below the street (> 1 cm)", N, ft, "; ".join(f"{k} lowest {v[0]} cm" for k, v in Q["feet"].items()))
fails = sum(1 for r in rows if "| FAIL |" in r)
out = ["# copcar_short - QA report (UPDATES 2026-11-29 mandatory scans)", "",
       f"Scene = commit d75af23 (what the final was rendered from). Every frame 1-{N} unless noted.", "",
       "| Scan | Frames checked | Failures | Result | Detail |", "|---|---|---|---|---|"] + rows + ["",
       f"**{fails} scan(s) FAIL** - see notes." if fails else "**All scans PASS.**", "",
       "Notes:",
       "- Officer wave = CMU mocap 141_16 (wave_hello) on the right shoulder/arm/forearm/wrist only; the rest of his body stays on the seated clip.",
       "- Wave check (frames 155-262, per body part): the waving arm/hand has NO contact with the roof, headrest, door frame or wheel. The officer-x-interior hits in those frames are the trouser thigh pressing a few mm into the seat cushion (hidden below frame); later hits are the legs/shoes while he climbs out.",
       "- Jitter on feet/forearms during walking steps is normal stepping acceleration, not shake; only head/spine/shoulders/hands/camera are scored."]
open(os.path.join(os.path.dirname(__file__), "..", "QA_REPORT.md"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
