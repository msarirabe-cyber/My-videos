"""Word timings for the joined voice (one_in_a_million_short/audio/voice_joined.mp3) WITHOUT Whisper (blocked here).
Chunks: ffmpeg silencedetect (-30 dB, >= 0.07 s) pauses, each pinned to its words by listening order; inside a chunk
each word gets time by its syllable count (about +-0.1 s, enough for 2-3-word subtitles). Times are VOICE (source) time;
the finished video plays at 1.1x.
usage: python3 om_words.py out.json"""
import sys, json, re
CHUNKS = [(0.00, 1.89, "If you sneeze when you look at the sun,"), (2.00, 2.84, "you are one in"), (2.96, 3.30, "five."),
          (3.73, 5.20, "But if you can touch your nose"), (5.28, 5.90, "with your tongue,"),
          (6.06, 6.71, "you are one in"), (6.78, 7.10, "ten."),
          (7.58, 9.30, "If you have red hair and blue eyes,"), (9.49, 10.62, "you are one in six"), (10.77, 11.19, "hundred."),
          (11.63, 11.96, "But if"), (12.04, 12.84, "you're subscribed"), (12.92, 13.35, "to this"),
          (13.44, 14.61, "channel, you are one in"), (14.73, 15.54, "twenty four million."),
          (15.99, 16.19, "And if"), (16.29, 17.04, "you can kiss your"), (17.13, 17.70, "elbow,"),
          (17.91, 18.11, "you"), (18.36, 19.09, "probably aren't"), (19.18, 19.55, "human.")]
def syl(w):
    w = re.sub(r"[^a-z]", '', w.lower()); s = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and not w.endswith(('le', 'ee')) and s > 1: s -= 1
    return max(1, s)
W = []
for a, b, txt in CHUNKS:
    ws = txt.split(); s = [syl(w) for w in ws]; t = a
    for w, k in zip(ws, s):
        e = t + (b - a) * k / sum(s); W.append([round(t, 2), round(e, 2), w]); t = e
if __name__ == '__main__':
    json.dump(W, open(sys.argv[1], 'w'))
    print(' '.join(f'{w}[{a}-{b}]' for a, b, w in W))
