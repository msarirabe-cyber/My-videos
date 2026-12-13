"""Word timings for the voice WITHOUT Whisper (Whisper's model downloads are blocked on this network).
How: ffmpeg silencedetect (-30 dB, >= 0.07 s) gives the pauses; a high-frequency (>4.5 kHz) scan finds the /s/ sounds
("stay" 5.56, "still" 5.92, "sound" 8.30, "burps" 11.86, "congratulations" 12.66/13.00) which pins each chunk to its words.
Inside a chunk each word gets time by its syllable count. Accurate to about +-0.1 s - enough for 2-3-word subtitles.
usage: python3 align_words.py out.json"""
import sys, json, re
CHUNKS = [(0.00, 1.49, "If a gorilla charges you,"), (1.65, 2.44, "don't run."), (2.80, 3.19, "Rather,"),
          (3.43, 4.33, "crouch down low,"), (4.52, 5.33, "look at the ground,"), (5.44, 6.02, "and stay"), (6.10, 6.35, "still."),
          (6.81, 7.16, "Then make"), (7.24, 7.49, "a deep"), (7.65, 7.88, "burp"), (8.07, 8.68, "sound."),
          (9.18, 9.74, "In gorilla,"), (9.85, 10.14, "that means"), (10.14, 10.40, "\"I'm calm,"), (10.52, 10.99, "I'm no threat.\""),
          (11.35, 11.89, "And if it burps"), (11.98, 12.22, "back..."), (12.39, 13.05, "congratulations,"), (13.05, 13.78, "you're friends now.")]
def syl(w):
    w = re.sub(r'[^a-z]', '', w.lower()); s = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and s > 1: s -= 1
    return max(1, s)
W = []
for a, b, txt in CHUNKS:
    ws = txt.split(); s = [syl(w) for w in ws]; t = a
    for w, k in zip(ws, s):
        e = t + (b - a) * k / sum(s); W.append([round(t, 2), round(e, 2), w]); t = e
json.dump(W, open(sys.argv[1], 'w'))
print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
