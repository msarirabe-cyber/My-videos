"""rare_traits_long - the timeline of the 19 lines (voice time, seconds).
No recording yet: new lines are timed at a steady 3.0 words a second (word length weighted), each with the number
rising on "one"; the 7 reused clips keep the timing of the Short they come from (their own voice times).
  python3 rt_timeline.py  -> writes rare_traits_long/timeline.json and prints the table"""
import json, os, re
REPO = '/home/user/My-videos/'
PACE = 3.0          # words a second (the Shorts read at about 3.3)
LEAD, TAIL, XF = 0.25, 1.15, 0.25          # before the first word, after the last word (pull back keeps going), cross-fade
LINES = [l.strip() for l in open(REPO + 'rare_traits_long/script.txt') if l.strip()]
# reused clips: (source, voice time in, voice time out, voice time of "one" in that Short)
STAR = {2: ('om', 0.0, 3.62, 2.42), 4: ('be', 0.0, 2.72, 1.533), 8: ('be', 2.72, 5.45, 4.22),
        11: ('be', 5.45, 10.0, 8.68), 14: ('om', 7.45, 11.55, 9.94), 16: ('be', 10.0, 15.0, 12.347),
        18: ('om', 15.85, 20.55, None)}
NUMS = ['', '1 in 4', '1 in 5', '1 in 10', '1 in 10', '1 in 15', '1 in 25', '1 in 25', '1 in 50', '1 in 50', '1 in 100',
        '1 in 100', '1 in 170', '1 in 250', '1 in 600', '1 in 10,000', '1 in 11 million', '1 in 160 million', '']
KEYS = ['opening', 'tooth', 'sneeze', 'lefty', 'blue', 'oneg', 'tall', 'colours', 'green', 'redhair', 'both', 'blonde',
        'abneg', 'twins', 'redblue', 'pitch', 'subscribed', 'golden', 'elbow']


def words_of(line, t0):
    ws = line.split(); wt = [0.55 + 0.11 * len(re.sub(r'\W', '', w)) for w in ws]
    k = len(ws) / PACE / sum(wt); out = []; t = t0
    for w, d in zip(ws, wt):
        d *= k
        out.append([round(t, 3), round(t + d * 0.92, 3), w]); t += d
        if w.endswith(','): t += 0.28
    return out, t


def build():
    segs = []; t = 0.0
    for i, (line, key) in enumerate(zip(LINES, KEYS)):
        if i in STAR:
            src, a, b, one = STAR[i]
            d = b - a
            segs.append(dict(i=i + 1, key=key, line=line, kind=src, src_in=a, src_out=b, t0=t, t1=t + d,
                             one=(t + one - a) if one is not None else None, num=NUMS[i], words=None))
        else:
            ws, end = words_of(line, t + LEAD)
            one = next((w[0] for w in ws if w[2].lower().strip(',.') == 'one'), None)
            t1 = end + TAIL
            segs.append(dict(i=i + 1, key=key, line=line, kind='new', t0=t, t1=t1, one=one, num=NUMS[i], words=ws))
        t = segs[-1]['t1'] - XF
    return segs


if __name__ == '__main__':
    S = build()
    json.dump(S, open(REPO + 'rare_traits_long/timeline.json', 'w'), indent=1)
    for s in S:
        print(f"{s['i']:2d} {s['key']:10s} {s['kind']:3s} {s['t0']:6.2f}-{s['t1']:6.2f} ({s['t1']-s['t0']:4.2f}s) one@{s['one'] if s['one'] is None else round(s['one'],2)} {s['num']}")
    print('total', round(S[-1]['t1'], 2))
