"""Shared timing: Whisper word marks -> shot boundaries (no bpy)."""
import os, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FPS = 30
def F(t): return int(round(t * FPS)) + 1

# ---------------- timing (Whisper word times when available) ----------------
WORDS = os.path.join(ROOT, "build", "words.json")
APPROX = {   # plan times, replaced by Whisper word starts once the voice is in
    "idiot": 0.35, "rob": 1.2, "bar": 1.75, "calling": 2.6, "police": 3.15, "himself": 3.55,
    "seventeen": 5.2, "california": 6.0, "jesse": 6.8, "subscribed": 8.4, "channel": 8.9, "break": 9.8,
    "door": 11.2, "window": 11.9, "roof": 13.2, "slid": 14.5, "problem": 16.5, "eighteen": 19.2, "belly": 20.8,
    "halfway": 22.2, "stuck": 23.6, "upside": 24.2, "dark": 25.3, "up": 26.3, "down": 27.1, "only": 28.6,
    "phone": 30.3, "911": 31.1, "himself2": 32.2, "firefighters": 33.4, "arrested": 35.0, "posted": 36.5,
    "santa": 38.3, "encounter": 40.5, "comments": 42.3, "best": 44.0, "end": 44.5,
}
T = dict(APPROX)
if os.path.exists(WORDS):
    T.update(json.load(open(WORDS)).get("marks", {}))
DUR = T["end"] + 1.5
NF = F(DUR) - 1

# shot boundaries (seconds) - each starts where the voice moves to its FOCUS
def shots():
    return [
        ("s01", 0.0, T["seventeen"] - 0.9), ("s02", T["seventeen"] - 0.9, T["jesse"] - 0.35),
        ("s03", T["jesse"] - 0.35, T["subscribed"] - 0.3), ("s04", T["subscribed"] - 0.3, T["break"] - 0.25),
        ("s05", T["break"] - 0.25, T["door"] - 0.35), ("s06", T["door"] - 0.35, T["slid"] - 0.4),
        ("s07", T["slid"] - 0.4, T["problem"] - 0.3), ("s08", T["problem"] - 0.3, T["belly"] - 0.5),
        ("s09", T["belly"] - 0.5, T["halfway"] - 0.2), ("s10", T["halfway"] - 0.2, T["upside"] - 0.15),
        ("s11", T["upside"] - 0.15, T["dark"] - 0.15), ("s12", T["dark"] - 0.15, T["up"] - 0.05),
        ("s13", T["up"] - 0.05, T["down"] - 0.2), ("s14", T["down"] - 0.2, T["only"] - 0.3),
        ("s15", T["only"] - 0.3, T["911"] - 0.35), ("s16", T["911"] - 0.35, T["firefighters"] - 0.3),
        ("s17", T["firefighters"] - 0.3, T["arrested"] - 0.4), ("s18", T["arrested"] - 0.4, T["posted"] - 0.4),
        ("s19", T["posted"] - 0.4, T["santa"] - 0.7), ("s20", T["santa"] - 0.7, T["encounter"] - 1.0),
        ("s21", T["encounter"] - 1.0, DUR),
    ]
SH = {n: (a, b) for n, a, b in shots()}
def fr(name): a, b = SH[name]; return F(a), F(b) - 1

if __name__ == "__main__":
    json.dump(SH, open(os.path.join(ROOT, "build", "shots.json"), "w"), indent=1)
    for n, a, b in shots(): print(n, round(a, 2), round(b, 2), F(a), F(b) - 1)
    print("DUR", DUR, "NF", NF)
