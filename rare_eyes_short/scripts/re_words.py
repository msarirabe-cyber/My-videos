"""Word timings (VOICE time, s) for rare_eyes_short -> rare_eyes_short/re_words.json.
Measured from Solo's voice.mp3 (21.32 s). No speech recogniser can be downloaded here, so: sentence edges from 20 ms
loudness gaps, comma pauses from short dips, word edges from hiss bursts (the s/f/sh/th/x sounds: "eyes", "thirty",
"six", "fingers", "subscribed", "this channel", "four", "shoulder", "extremely"); inside a chunk each word gets time by
syllables. Words were not heard: +-0.15 s."""
import sys, json, re, os
CHUNKS = [(0.04, 0.58, "If you have"), (0.60, 1.10, "amber"), (1.10, 1.36, "eyes,"), (1.44, 2.05, "you're one in"),
          (2.05, 2.60, "twenty."),
          (2.82, 3.45, "If you have"), (3.45, 3.75, "grey"), (3.75, 4.08, "eyes,"), (4.10, 4.60, "you're one in"),
          (4.60, 5.05, "thirty."),
          (5.30, 5.85, "If you have"), (5.85, 6.15, "two"), (6.15, 6.65, "different"), (6.65, 7.05, "colored"),
          (7.05, 7.30, "eyes,"), (7.32, 7.90, "you're one in"), (7.90, 8.14, "two"), (8.14, 9.04, "hundred."),
          (9.40, 10.05, "If you were born"), (10.05, 10.20, "with"), (10.20, 10.45, "six"), (10.45, 11.00, "fingers,"),
          (11.04, 11.74, "you're one in a"), (11.74, 12.46, "thousand."),
          (12.76, 13.00, "If you're"), (13.00, 13.55, "subscribed"), (13.55, 13.80, "to this"), (13.80, 14.25, "channel,"),
          (14.25, 15.00, "you're one in"), (15.00, 15.25, "four"), (15.25, 15.95, "million."),
          (16.26, 17.00, "And if you can"), (17.00, 17.30, "touch"), (17.30, 17.65, "your left"), (17.65, 18.05, "shoulder"),
          (18.05, 18.55, "with your"), (18.55, 18.80, "left"), (18.80, 19.20, "palm..."),
          (19.40, 20.00, "you are"), (20.00, 20.62, "extremely"), (20.62, 21.10, "rare.")]


def syl(w):
    w = re.sub(r"[^a-z]", '', w.lower()); s = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee', 're')) and s > 1: s -= 1
    return max(1, s)


W = []
for a, b, txt in CHUNKS:
    ws = txt.split(); s = [syl(w) for w in ws]; t = a
    for w, k in zip(ws, s):
        e = t + (b - a) * k / sum(s); W.append([round(t, 3), round(e, 3), w]); t = e
if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 're_words.json')
    json.dump(W, open(out, 'w'))
    print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
