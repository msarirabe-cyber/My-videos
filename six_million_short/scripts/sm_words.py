"""Word timings (VOICE time, s) for six_million_short -> six_million_short/sm_words.json.
Measured from Solo's voice.mp3 (15.49 s). Whisper can't be downloaded here (huggingface is blocked), so chunk edges
come from the silences (ffmpeg silencedetect / 10 ms loudness gaps) and the syllable peaks of a 300-2500 Hz envelope;
each word gets time inside its chunk by syllables. Camera, numbers, subtitles all re-time from these anchors."""
import sys, json, re, os
CHUNKS = [(0.00, 1.10, "If you have green eyes"), (1.10, 1.95, "with brown hair,"), (1.95, 2.80, "you're one in four"),
          (2.94, 3.77, "hundred fifty."),
          (4.23, 5.62, "If you're six feet tall,"), (5.62, 6.24, "you're one in nine"), (6.38, 6.85, "thousand."),
          (7.28, 9.25, "But if you're subscribed to my channel,"), (9.25, 10.69, "you're one in six million."),
          (11.06, 12.74, "And if you can lift your ring finger"), (12.74, 13.25, "like this..."),
          (13.40, 13.98, "you're not"), (14.11, 15.22, "human.")]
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
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sm_words.json')
    json.dump(W, open(out, 'w'))
    print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
