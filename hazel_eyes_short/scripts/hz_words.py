"""Word timings (VOICE time, s) for hazel_eyes_short -> hazel_eyes_short/hz_words.json.
Measured from Solo's voice.mp3 (13.87 s). Whisper can't be downloaded here, so chunk edges come from 10 ms loudness gaps
(-32 dB) and syllable peaks of a 300-2500 Hz envelope; inside a chunk each word gets time by syllables."""
import sys, json, re, os
CHUNKS = [(0.06, 0.62, "If you have"), (0.71, 1.35, "hazel"), (1.45, 1.80, "eyes,"), (1.82, 2.30, "you're one in"),
          (2.37, 2.79, "twenty."),
          (3.18, 4.12, "If you also have"), (4.22, 4.57, "red"), (4.65, 5.21, "hair,"), (5.36, 5.82, "you're one in"),
          (5.85, 6.30, "fourteen hundred."),
          (6.72, 7.40, "If you're also"), (7.45, 8.08, "subscribed"), (8.10, 8.52, "to this"), (8.57, 9.14, "channel,"),
          (9.30, 9.62, "you're one in"), (9.62, 10.19, "six million."),
          (10.53, 11.30, "And if you can"), (11.33, 11.50, "hum"), (11.50, 11.62, "with"), (11.62, 11.99, "your nose"),
          (12.05, 12.40, "pinched..."),
          (12.92, 13.12, "you're"), (13.12, 13.30, "not"), (13.30, 13.67, "human.")]
# Solo (Dec 20): new line after hazel, red hair now "one in seventy thousand"; the new recording comes later, so this is
# an ESTIMATE: the measured chunks above, the new line put in the 3.1 s it should take, everything after it shifted.
# When the new voice arrives, measure it the same way and replace CHUNKS_EST (then re-time in post: hz_retime.py).
SHIFT = 3.10
CHUNKS_EST = CHUNKS[:5] + [(3.18, 4.00, "If you also have"), (4.05, 4.80, "three nipples,"), (4.90, 5.36, "you're one in"),
                           (5.36, 5.95, "a thousand.")] + \
    [(a + SHIFT, b + SHIFT, t.replace("fourteen hundred", "seventy thousand")) for a, b, t in CHUNKS[5:]]
if os.environ.get('VOICE', 'est') == 'est': CHUNKS = CHUNKS_EST


def syl(w):
    w = re.sub(r"[^a-z]", '', w.lower()); s = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and s > 1: s -= 1
    return max(1, s)
W = []
for a, b, txt in CHUNKS:
    ws = txt.split(); s = [syl(w) for w in ws]; t = a
    for w, k in zip(ws, s):
        e = t + (b - a) * k / sum(s); W.append([round(t, 3), round(e, 3), w]); t = e
if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'hz_words.json')
    json.dump(W, open(out, 'w'))
    print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
