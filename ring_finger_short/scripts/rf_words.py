"""Word timings (VOICE time, s) for ring_finger_short -> ring_finger_short/rf_words.json.
Measured from Solo's voice.mp3 (21.39 s). No speech recogniser can be downloaded here: sentence edges from 10 ms
loudness gaps, words placed by the syllable peaks (300-2500 Hz energy) inside each chunk. Words were not heard:
+-0.15 s. (Solo: the recording does not say "storyteller".)"""
import sys, json, re, os
CHUNKS = [(0.06, 0.62, "If you can"), (0.62, 0.86, "touch"), (0.86, 1.10, "your"), (1.10, 1.30, "nose"),
          (1.30, 1.50, "with your"), (1.50, 1.88, "tongue,"),
          (1.97, 2.55, "you're one in"), (2.55, 3.03, "ten."),
          (3.42, 3.90, "If you have"), (3.90, 4.20, "grey"), (4.20, 4.60, "eyes,"), (4.62, 4.95, "you're one in"),
          (4.95, 5.66, "thirty."),
          (6.08, 6.55, "If you have"), (6.55, 6.80, "green"), (6.80, 7.20, "eyes,"), (7.22, 7.85, "you're one in"),
          (7.88, 8.31, "fifty."),
          (8.79, 9.25, "If you have"), (9.25, 9.50, "two"), (9.50, 9.95, "different"), (9.95, 10.25, "colored"),
          (10.25, 10.45, "eyes,"), (10.45, 10.95, "you're one in"), (11.00, 11.20, "two"), (11.20, 11.59, "hundred."),
          (12.02, 12.40, "If you have"), (12.40, 12.60, "three"), (12.60, 13.00, "nipples,"),
          (13.05, 13.45, "you're one in a"), (13.45, 13.92, "thousand."),
          (13.95, 14.20, "If you're"), (14.20, 14.65, "subscribed"), (14.65, 14.82, "to this"), (14.82, 15.11, "channel,"),
          (15.51, 16.00, "you're one in"), (16.00, 16.20, "three"), (16.20, 16.62, "million."),
          (16.66, 17.20, "And if you can"), (17.20, 17.40, "lift"), (17.40, 17.55, "your"), (17.55, 17.72, "ring"),
          (17.72, 18.05, "finger"), (18.05, 18.30, "while your"), (18.30, 18.62, "middle"), (18.62, 18.95, "finger"),
          (18.95, 19.10, "is"), (19.10, 19.49, "folded"), (19.79, 19.98, "under"), (19.98, 20.20, "your palm,"),
          (20.22, 20.50, "you"), (20.50, 20.75, "probably"), (20.75, 20.95, "aren't"), (20.95, 21.27, "human.")]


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
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'rf_words.json')
    json.dump(W, open(out, 'w'))
    print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
