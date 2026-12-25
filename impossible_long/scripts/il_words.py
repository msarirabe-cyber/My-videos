"""impossible_long - word times for Solo's recording (voice.mp3, 77.5 s). No speech recogniser here, so each phrase is
placed on the speech between the measured pauses (ffmpeg silencedetect -30 dB, 0.12 s) and its words share the phrase
time by syllable count (+-0.15 s).  python3 il_words.py -> impossible_long/il_words.json [[start, end, word], ...]"""
import json, re, os
PH = [  # (text, start, end): speech between pauses
    ("Here are things", 0.14, 2.01), ("which sound easy", 2.13, 2.33 + 0.0), ("but are actually impossible for humans to do.", 2.46, 4.79),
    ("Put your left palm flat on your left shoulder.", 5.50, 8.12), ("Your elbow won't let you.", 8.69, 9.92),
    ("Pinch your nose shut", 10.63, 11.64), ("and hum.", 11.77, 12.33), ("You can't.", 12.92, 13.40),
    ("Humming needs air to come out of your nose.", 13.90, 15.89),
    ("Put your index finger on your nose,", 16.62, 18.35), ("then move it down toward the subscribe button", 18.50, 20.96),
    ("on your phone.", 21.09, 21.41), ("Many people find this extremely difficult.", 21.88, 24.33),
    ("Fold your middle finger under your palm and lift your ring finger.", 25.06, 28.28),
    ("It's stuck,", 28.75, 29.30), ("because it shares a tendon with your middle finger.", 29.50, 31.56),
    ("Try to tickle yourself.", 32.26, 33.34), ("Nothing happens.", 33.90, 34.71),
    ("Your brain knows the touch is coming,", 35.12, 36.97), ("so it ignores it.", 37.11, 37.92),
    ("Sit on a chair with your back straight", 38.58, 40.63), ("and your", 40.79, 40.95), ("feet flat.", 41.11, 41.39),
    ("Now stand up without", 41.83, 43.51), ("leaning forward.", 43.63, 44.01),
    ("You can't,", 44.44, 44.98), ("because your balance is still over the chair.", 45.18, 47.20),
    ("Breathe and swallow at the same time.", 47.84, 50.16), ("You can't.", 50.61, 51.14),
    ("A flap in your throat closes your airway every time you swallow.", 51.59, 54.95),
    ("Try to sneeze with your eyes open.", 55.52, 57.36), ("Your body shuts them almost every time.", 57.70, 59.85),
    ("Put your hands behind your back and touch your elbows together.", 60.44, 63.26),
    ("Your shoulders won't bend", 63.69, 64.87), ("that far.", 65.00, 65.21),
    ("Look in a mirror and move your eyes from left to right.", 65.82, 68.65), ("You'll never see them move.", 69.01, 70.25),
    ("Your brain blanks out your vision while your eyes jump.", 70.73, 73.49),
    ("And", 74.01, 74.34), ("try to kiss your elbow.", 74.58, 75.91), ("Nobody can.", 76.38, 77.32)]


def syl(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    if not w: return 1
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and n > 1: n -= 1
    return max(1, n)


def build():
    out = []
    for text, a, b in PH:
        ws = text.split(); s = [syl(w) + 0.6 for w in ws]; tot = sum(s); t = a
        for w, k in zip(ws, s):
            d = (b - a) * k / tot; out.append([round(t, 3), round(t + d, 3), w]); t += d
    return out


if __name__ == '__main__':
    W = build()
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'il_words.json')
    json.dump(W, open(p, 'w'), indent=0); print(len(W), 'words ->', os.path.abspath(p))
