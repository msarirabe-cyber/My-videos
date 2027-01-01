"""QA_REPORT.md for cast/woman from the scan json files + the review texts (reviews/*.md).
python make_qa.py <woman dir>"""
import json, os, sys, glob
D = sys.argv[1]
R = json.load(open(os.path.join(D, "library_report.json")))
I = json.load(open(os.path.join(D, "woman_idles.json")))
T = json.load(open(os.path.join(D, "mocap_test_scans.json"))) if os.path.exists(os.path.join(D, "mocap_test_scans.json")) else {}
B = json.load(open(os.path.join(D, "broken.json")))
H = open(os.path.join(D, "heights.txt")).read() if os.path.exists(os.path.join(D, "heights.txt")) else ""


def frames(r):
    f = r.get("frames", [1, 1]); return f[1] - f[0] + 1


allr = {**{k: v for k, v in I.items()}, **{"woman__" + k: v for k, v in R.items()}}
nfr = sum(frames(r) for r in allr.values())
ok = [k for k, r in allr.items() if r.get("fails", 1) == 0]
ver_ok = [k for k, r in allr.items() if (r.get("verify") or {}).get("fails", 1) == 0]
L = []
L.append("# QA REPORT - cast/woman\n")
L.append("Character: adult woman ~30, 1.66 m, MakeHuman/MPFB2 (CC0). Scans per UPDATES 2026-11-29 (MANDATORY AUTOMATED SCANS) "
         "and CAST_TASK.md; independent reviews by a fresh agent that did not build her (below).\n")
L.append("## 1. Automated scans - mocap library + idles (every frame of every saved action)\n")
L.append(f"Actions: {len(allr)} ({len(R)} library clips + 2 idles), frames checked: {nfr} (x2: once in the build pipeline, "
         f"once more by `verify_library.py` on the SAVED files).\n")
L.append("| scan | what | actions passing (pipeline) | actions passing (re-check of saved files) |")
L.append("|---|---|---|---|")


def count(pred, src="pipe"):
    n = 0
    for k, r in allr.items():
        rr = r if src == "pipe" else (r.get("verify") or {})
        try:
            n += bool(pred(rr))
        except Exception:
            pass
    return n


L.append(f"| 1 jitter / shaking | every watched bone, 2 mm / 2 deg (head, neck, spine, shoulders, hands), 4 deg limbs, zig-zag on >= 4 frames | "
         f"{count(lambda r: r['jitter_bad'] == 0)} / {len(allr)} | {count(lambda r: r['jitter_bad'] == 0, 'v')} / {len(allr)} |")
L.append(f"| 4 joint limits | every limited joint incl. wrists + fingers vs CLAUDE 10.2 (2 deg tol.) | "
         f"{count(lambda r: sum(r['joints'].values()) == 0)} / {len(allr)} | {count(lambda r: sum(r['joints'].values()) == 0, 'v')} / {len(allr)} |")
L.append(f"| 4b knees / elbows bending backwards | mocap.check on the final pose | "
         f"{count(lambda r: sum(r['check']['joints'].values()) == 0)} / {len(allr)} | {count(lambda r: sum(r['kneeelbow'].values()) == 0, 'v')} / {len(allr)} |")
L.append(f"| 5 body self-intersection | capsules (mocap.check) | "
         f"{count(lambda r: sum(r['check']['self'].values()) == 0)} / {len(allr)} | {count(lambda r: sum(r['self'].values()) == 0, 'v')} / {len(allr)} |")
L.append(f"| 5b props (chair / ladder) | skinned mesh vs fitted props, > 2 cm | "
         f"{count(lambda r: sum(r['check']['props'].values()) == 0)} / {len(allr)} | (chairs rebuilt from stored boxes; ladders skipped) |")
L.append(f"| 7 feet: floor | skinned mesh below the floor > 1 cm | "
         f"{count(lambda r: r['check']['floor'] == 0)} / {len(allr)} | {count(lambda r: r['floor'] == 0, 'v')} / {len(allr)} |")
L.append(f"| 7 feet: sliding | shoe vertex on the floor >= 4 frames travels < 1 cm | "
         f"{count(lambda r: max(r['slide_cm'].values()) <= 1.0)} / {len(allr)} | {count(lambda r: max(r['slide_cm'].values()) <= 1.0, 'v')} / {len(allr)} |")
L.append(f"| 7 feet: hovering | still supporting foot 1-6 cm above the floor >= 4 frames (added after review 2) | "
         f"{count(lambda r: not r.get('float_frames'))} / {len(allr)} | KNOWN ISSUE - see README (library hover 1-2 cm; idles grounded) |")
L.append(f"\n**All scans pass (hover excluded): {len(ok)} of {len(allr)} actions (pipeline), {len(ver_ok)} of {len(allr)} (independent re-check).** "
         f"The {len(B)} clips that still fail are marked BROKEN in README.md with the reason:\n")
for k, v in B.items():
    L.append(f"- `woman__{k}`: {v}")
L.append("\n## 2. Heights (UPDATES scan 2)\n")
L.append("Soles to the top of the hair, rest pose, per outfit (rig moved per outfit so every pair of shoes stands on the floor):\n")
L.append("```\n" + H.strip() + "\n```\n")
L.append("## 3. mocap_test.mp4 scans (wave -> sit down on the chair -> stand up -> walk away, smile + blinks)\n")
if T:
    L.append("```\n" + json.dumps(T.get("final", {}), indent=1) + "\n```\n")
L.append("## 4. Independent reviews\n")
for f in sorted(glob.glob(os.path.join(D, "reviews", "*.md"))):
    L.append(open(f).read().strip() + "\n")
open(os.path.join(D, "QA_REPORT.md"), "w").write("\n".join(L) + "\n")
print("QA_REPORT written", len(ok), len(ver_ok))
