"""QA_REPORT.md scan part from library_results.json + mocap_test_qa.json + hands_report.json.
python3 make_qa_report.py > ../QA_SCANS.md   (QA_REPORT.md includes it)"""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(HERE, "..")
R = json.load(open(os.path.join(D, "library_results.json")))
n = len(R)
fr = sum(r["frames"] for r in R.values())
rows = [("mocap.check (floor / props / self-intersection / knee-elbow)", "check_fail"),
        ("jitter (> 2 mm or > 2 deg per frame^2 above 6 Hz; head, neck, spine, shoulders, arms, hands, hips)", "jitter_fail"),
        ("joints (geometric elbow <=150, knee -5..145 about its own hinge axis, wrist 80/70, side 32)", "joint_fail"),
        ("feet (any shoe point > 1 cm below the floor)", "feet_fail")]
print(f"### Mocap library: {n} actions, {fr} frames, every frame scanned (re-scanned on the shipped files)\n")
print("| scan | clips with failures | failing frames | clips clean |")
print("|---|---|---|---|")
for name, k in rows:
    bad = [c for c, r in R.items() if r[k]]
    print(f"| {name} | {len(bad)} ({', '.join(bad) or '-'}) | {sum(R[c][k] for c in bad)} | {n - len(bad)} / {n} |")
allok = [c for c, r in R.items() if not (r['check_fail'] or r['jitter_fail'] or r['joint_fail'] or r['feet_fail'])]
print(f"\n**{len(allok)} / {n} actions pass every scan.** Foot slide after planting (mocap.check): max "
      f"{max(max(v[1] for v in r['check']['slide_cm'].values()) for r in R.values())} cm.\n")
p = os.path.join(D, "mocap_test_qa.json")
if os.path.exists(p):
    q = json.load(open(p))
    print("### mocap_test.mp4 scene (walk -> wave + smile + blink -> sit on the Poly Haven chair)\n")
    print(f"frames {q['frames']}; mocap.check: floor {q['check']['floor']}, props {sum(q['check']['props'].values()) if q['check']['props'] else 0}, "
          f"self {len(q['check']['self'])}, joints {len(q['check']['joints'])}; jitter fails {q['jitter_fail']}; joint fails {q['joint_fail']}; "
          f"feet: min sole {min(v['min_sole_cm'] for v in q['feet'].values())} cm, sink frames {sum(v['sink_frames'] for v in q['feet'].values())}\n")
p = os.path.join(D, "hands_report.json")
if os.path.exists(p):
    h = json.load(open(p))
    print("### Grips (hands.png / hands_grips_3angles.png)\n")
    for k, v in h.items():
        gaps = {x: y for x, y in v.items() if "gap" in x}
        print(f"- {k}: {gaps}")
