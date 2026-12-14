"""word-timed captions (2-3 words, white bold, black outline, lower-middle) -> croc_short/audio/croc_subs.ass
times are on the 1.0x timeline; the video is sped up after burning."""
import json, os
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W = json.load(open(os.path.join(ROOT, 'croc_words.json')))
import math
phrases, cur = [], []
for w in W:
    cur.append(w)
    if w['word'][-1] in ',.!?' or w['word'].lower() == 'body': phrases.append(cur); cur = []
if cur: phrases.append(cur)
chunks = []
for ph in phrases:            # split each phrase into balanced chunks of 2-3 words
    k = max(1, math.ceil(len(ph) / 3)); n = len(ph)
    cuts = [round(i * n / k) for i in range(k + 1)]
    chunks += [ph[cuts[i]:cuts[i + 1]] for i in range(k)]
def ts(s):
    h = int(s // 3600); m = int(s % 3600 // 60); return '%d:%02d:%05.2f' % (h, m, s % 60)
hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Inter Black,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,1,0,0,0,100,100,0,0,1,4.5,1.5,2,30,30,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
lines = []
for i, c in enumerate(chunks):
    st = c[0]['start']
    en = chunks[i + 1][0]['start'] if i + 1 < len(chunks) else c[-1]['end'] + 0.6
    if en - c[-1]['end'] > 0.5: en = c[-1]['end'] + 0.35
    txt = ' '.join(w['word'] for w in c).upper()
    lines.append('Dialogue: 0,%s,%s,Cap,,0,0,0,,{\\fad(40,0)}%s' % (ts(st), ts(en), txt))
open(os.path.join(ROOT, 'audio', 'croc_subs.ass'), 'w').write(hdr + '\n'.join(lines) + '\n')
print('\n'.join(lines))
