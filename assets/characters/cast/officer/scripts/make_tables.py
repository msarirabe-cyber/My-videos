"""merge the lib_worker JSON reports -> library_report.json + markdown table (README) + limits_data.json"""
import json, glob, sys, csv, os
HERE = os.path.dirname(os.path.abspath(__file__))
R = {}
for f in sorted(glob.glob(sys.argv[1] + "/part*.json")):
    R.update(json.load(open(f)))
json.dump(R, open(os.path.join(HERE, "..", "library_report.json"), "w"), indent=1)
# measured local euler ranges for the limits
E = {}
for c, r in R.items():
    for b, ax in r.get("euler", {}).items():
        e = E.setdefault(b, [[999, -999], [999, -999], [999, -999]])
        for i in range(3):
            e[i][0] = min(e[i][0], ax[i][0]); e[i][1] = max(e[i][1], ax[i][1])
json.dump(E, open(os.path.join(HERE, "..", "limits_data.json"), "w"), indent=0)
order = [r["name"] for r in csv.DictReader(open(os.path.join(HERE, "..", "..", "..", "..", "..", "mocap", "clips.csv")))] + ["idle_stand", "idle_sit"]
rows = ["| action | frames | needs | mocap.check (floor / props / self / knees+elbows) | joints 10.2 | jitter (bad frames, smoothing) | foot slide cm L/R | status |",
        "|---|---|---|---|---|---|---|---|"]
bad = []
for c in order:
    r = R.get(c)
    if r is None:
        rows.append(f"| officer__{c} | - | - | MISSING | | | | BROKEN (not built) |"); bad.append(c); continue
    sm = r.get("self_mesh", {})
    selfn = sum(v[0] for k, v in sm.items() if v[2] > 1.0)          # capsule flags confirmed on the mesh (> 1 cm deep)
    chk = r["floor"] + sum(v[0] for v in r["props"].values()) + selfn + sum(r["mjoints"].values())
    jn = sum(v[0] for v in r["joints"].values())
    ok = chk == 0 and jn == 0 and r["jitter_bad"] == 0 and max(r["slide_final_cm"].values()) < 1.0
    st = "OK" if ok else "BROKEN"
    if not ok:
        bad.append(c)
    rows.append(f"| officer__{c} | {r['frames']} | {r['needs'] or '-'} | {r['floor']} / {sum(v[0] for v in r['props'].values())} / "
                f"{selfn} (capsule {sum(v[0] for v in r['self'].values())}) / {sum(r['mjoints'].values())} | {jn} | {r['jitter_bad']} (sigma {r.get('smooth_upper', '-')}) | "
                f"{r['slide_final_cm']['Left']} / {r['slide_final_cm']['Right']} | {st} |")
open(os.path.join(HERE, "..", "library_table.md"), "w").write("\n".join(rows) + "\n")
print("clips", len(R), "not OK:", bad)
for c in bad:
    if c in R:
        r = R[c]
        print(c, "floor", r["floor"], "props", r["props"], "self", r["self"], "mj", r["mjoints"], "joints", r["joints"], "jit", r["jitter_bad"], r["jitter"], "slide", r["slide_final_cm"])
