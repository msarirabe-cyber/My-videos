"""Word timings (VOICE time, s) for blue_eyes_short -> blue_eyes_short/be_words.json.
Measured from Solo's voice.mp3 (13.64 s). Whisper could not be downloaded here, so chunk edges come from ffmpeg
silencedetect (-35 dB, 0.12 s) and the dips of a 10 ms loudness envelope; each word gets time inside its chunk by
syllables. Everything (camera, glows, comment, subtitles) re-times itself from the anchors in be_scene.py.
usage: python3 be_words.py [out.json]"""
import sys, json, re, os
CHUNKS = [(0.00, 0.55, "If you have"), (0.55, 1.28, "blue eyes,"), (1.30, 2.00, "you're one in"), (2.02, 2.40, "ten."),
          (2.78, 3.24, "But if you have"), (3.26, 4.01, "green eyes,"), (4.03, 4.60, "you're one in"), (4.74, 5.06, "fifty."),
          (5.51, 5.90, "If you have"), (5.90, 6.64, "blonde hair"), (6.64, 7.46, "and blue eyes,"),
          (7.48, 8.31, "like this subscriber,"), (8.49, 9.25, "you're one in a"), (9.27, 9.67, "hundred."),
          (10.05, 10.59, "But if you're"), (10.59, 11.09, "subscribed"), (11.11, 12.19, "to this channel..."),
          (12.19, 12.66, "you're one in"), (12.66, 13.50, "eleven million.")]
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
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'be_words.json')
    json.dump(W, open(out, 'w'))
    print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
