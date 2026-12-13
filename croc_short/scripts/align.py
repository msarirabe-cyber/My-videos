"""Word timing without Whisper (model download blocked by the network): speech segments from
ffmpeg silencedetect + the exact script, words spread inside each segment by syllable weight."""
import json, re
SEG = [(0.12, 3.37, "If a crocodile is eating your child, don't go for its body -"),
       (3.65, 4.83, "this will just get it mad."),
       (5.30, 5.70, "Rather,"),
       (5.83, 7.88, "take something sharp, like your car keys,"),
       (8.11, 9.49, "and gouge at its eyes,"),
       (9.66, 13.58, "because this is the only part of the croc that isn't protected by its thick skin."),
       (14.04, 14.97, "You're welcome by the way")]
def syl(w):
    w = re.sub(r'[^a-z]', '', w.lower()); n = len(re.findall(r'[aeiouy]+', w))
    if w.endswith('e') and n > 1 and not w.endswith('le'): n -= 1
    return max(n, 1) + (0.6 if re.search(r'[,.]$', w) else 0)
out = []
for a, b, text in SEG:
    ws = [w for w in text.split() if re.search(r'\w', w)]
    wt = [syl(w) for w in ws]; T = sum(wt); t = a
    for w, k in zip(ws, wt):
        d = (b - a) * k / T
        out.append({"word": w, "start": round(t, 2), "end": round(t + d, 2)}); t += d
json.dump(out, open("croc_short/croc_words.json", "w"), indent=1)
print(" ".join(f'{x["word"]}@{x["start"]}' for x in out))
