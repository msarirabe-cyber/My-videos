"""PS2-style subtitles (owner 12-08): white bold sans, black outline + drop shadow, bottom-centre,
short phrases (max 3 words, split at punctuation) word-timed from brick_words.json (Whisper).
Rendered onto the 540x960 PS1 frames BEFORE the nearest-neighbour x2 upscale, so the edges are low-res like a PS2 game.
usage: python3 make_subs.py SPEED -> brick_subs.ass"""
import json, os, sys
H = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(H, '..')
SPEED = float(sys.argv[1]) if len(sys.argv) > 1 else 1.0
W = json.load(open(os.path.join(V, 'brick_words.json')))
# merge "15" + "-pound"
words = []
for w in W:
    t = w['w'].strip()
    if t.startswith('-') and words: words[-1]['w'] += t; words[-1]['e'] = w.get('e', w['s']); continue
    words.append(dict(w=t, s=w['s'], e=w.get('e', w['s'] + 0.3)))
groups, cur = [], []
for w in words:
    cur.append(w)
    if w['w'][-1] in '.,!?' or len(cur) == 3: groups.append(cur); cur = []
if cur: groups.append(cur)
def ts(t):
    t = max(0, t / SPEED); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
lines = []
for i, g in enumerate(groups):
    st = g[0]['s']; en = g[-1]['e'] + 0.25
    if i + 1 < len(groups): en = min(en, groups[i + 1][0]['s'] - 0.02)
    en = max(en, st + 0.35)
    txt = ' '.join(w['w'] for w in g).rstrip(',').replace('1.', '1').replace('2.', '2')
    lines.append(f'Dialogue: 0,{ts(st)},{ts(en)},PS2,,0,0,0,,{{\\fad(40,40)}}{txt}')
hdr = """[Script Info]
ScriptType: v4.00+
PlayResX: 540
PlayResY: 960
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: PS2,DejaVu Sans,36,&H00F2F2F2,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,2.6,2.2,2,30,30,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(os.path.join(V, 'audio', 'brick_subs.ass'), 'w').write(hdr + '\n'.join(lines) + '\n')
print('\n'.join(lines))
