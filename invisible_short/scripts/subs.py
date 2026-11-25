"""Word-timed captions (2-3 words, white bold, black outline, lower-middle)
+ the opening IDIOT pop-up with an arrow -> subs.ass (PlayRes 1080x1920)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); VID = os.path.dirname(HERE)
W = json.load(open(os.path.join(VID, 'words.json')))


def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'


def chunks(words):
    out, cur = [], []
    for w in words:
        if cur and len(' '.join(x[2] for x in cur + [w])) > 17:
            out.append(cur); cur = []
        cur.append(w)
        txt = w[2]
        end_sent = txt.endswith(('.', ',', '?', '!'))
        if len(cur) == 3 or (len(cur) >= 2 and end_sent) or (end_sent and len(cur) == 1 and len(txt) > 6):
            out.append(cur); cur = []
    if cur: out.append(cur)
    return out


def main():
    # fix Whisper's numerals to how they are spoken
    words = []
    for a, b, w in W:
        if w.startswith(',') and words:          # "$18" ",000" -> "$18,000"
            words[-1][1] = b; words[-1][2] += w
            continue
        words.append([a, b, w])
    head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,DejaVu Sans,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,2,2,60,60,560,1
Style: Idiot,DejaVu Sans,190,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,4,0,1,12,4,5,0,0,0,1
Style: Arrow,DejaVu Sans,10,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,0,0,0,0,100,100,0,0,1,8,0,7,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    cs = chunks(words)
    for i, c in enumerate(cs):
        a = c[0][0]; b = c[-1][1]
        nxt = cs[i + 1][0][0] if i + 1 < len(cs) else b + 0.6
        b = min(max(b + 0.15, a + 0.4), nxt)
        txt = ' '.join(w[2] for w in c).upper()
        ev.append(f'Dialogue: 1,{ts(a)},{ts(b)},Cap,,0,0,0,,{{\\fad(40,0)}}{txt}')
    # IDIOT pop-up (the only allowed on-screen word) with an arrow at him
    ev.append('Dialogue: 2,0:00:00.05,0:00:00.95,Idiot,,0,0,0,,{\\pos(760,420)\\frz8\\t(0,120,\\fscx115\\fscy115)\\t(120,220,\\fscx100\\fscy100)\\c&H0000FF&\\3c&H000000&}IDIOT')
    # arrow: shaft + head, pointing down-left toward his face
    arrow = 'm 0 0 l 150 -20 l 150 -55 l 230 10 l 150 75 l 150 40 l 0 60'
    ev.append(f'Dialogue: 2,0:00:00.05,0:00:00.95,Arrow,,0,0,0,,{{\\pos(560,690)\\frz-140\\c&H0000FF&\\3c&H000000&\\fad(60,0)\\p1}}{arrow}{{\\p0}}')
    open(os.path.join(VID, 'subs.ass'), 'w').write(head + '\n'.join(ev) + '\n')
    print(len(cs), 'caption chunks')


if __name__ == '__main__':
    main()
