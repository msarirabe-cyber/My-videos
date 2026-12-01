"""Owner 2026-12-01: remove the 'You see, he lowkirk wanted to become famous' part with no gap in the voice, add subtitles.
Cut: keep source frames 1-120 (to 4.00 s, after 'process.'), 5-frame dissolve (street 121-125 x roof 228-232),
then 233-510. The voice/sfx mix is cut at the same point (4.00 s -> 7.567 s, both silent), 30 ms crossfade.
Pause left between 'process.' and 'so': 0.23 s. Subtitles: white bold, black outline, 2-3 words, lower-middle,
word-timed (Whisper word_times.json, shifted by the cut).
usage: python3 cut_subs.py MAIN FLASH MAINX OUT.mp4"""
import sys, os, json, wave, subprocess, tempfile
import numpy as np
from PIL import Image

HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
main, flash, mainx, out = sys.argv[1:5]
A_END, B_START, NX = 120, 228, 5            # last pre-cut frame, first post-cut source frame, dissolve frames
SHIFT = (B_START - (A_END + 1)) / 30.0       # 3.5667 s removed
CUT_T = A_END / 30.0                         # 4.00 s (output time of the cut)
tmp = tempfile.mkdtemp()

def img(f, prefer=None):
    for d in ([prefer] if prefer else []) + [main]:
        p = os.path.join(d, f'{f:04d}.png')
        if os.path.exists(p):
            return np.asarray(Image.open(p).convert('RGB'), np.float32)
    raise SystemExit(f'missing {f}')

seq = []
for f in range(1, A_END + 1):
    seq.append(img(f))
for k in range(NX):
    w = (k + 1) / (NX + 1)
    a = img(A_END + 1 + k)                                  # street, main camera (121-125)
    b = img(B_START + k, mainx if B_START + k < 230 else None)   # roof, main camera (228-229 from mainx)
    seq.append(a * (1 - w) + b * w)
for f in range(B_START + NX, 511):
    seq.append(img(f))
for i, a in enumerate(seq):
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8)).save(os.path.join(tmp, f'{i:04d}.png'))
n_out = len(seq)
print('frames', n_out, 'duration', n_out / 30)

# ---- audio: same cut, 30 ms crossfade
def read(p):
    w_ = wave.open(p); sr = w_.getframerate(); ch = w_.getnchannels()
    x = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32767
    return x, sr
x, sr = read(os.path.join(HERE, 'audio', 'mix.wav'))
i0 = int(round(CUT_T * sr)); i1 = int(round((CUT_T + SHIFT) * sr)); xf = int(0.03 * sr)
ramp = np.linspace(0, 1, xf)[:, None]
y = np.concatenate([x[:i0 - xf], x[i0 - xf:i0] * (1 - ramp) + x[i1 - xf:i1] * ramp, x[i1:]])
y = y[:int(round(n_out / 30 * sr))]
wav = os.path.join(tmp, 'mix_cut.wav')
w_ = wave.open(wav, 'wb'); w_.setnchannels(y.shape[1]); w_.setsampwidth(2); w_.setframerate(sr)
w_.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w_.close()

# ---- subtitles (ASS)
words = json.load(open(os.path.join(HERE, 'word_times.json')))
words = words['words'] if isinstance(words, dict) else words
cut0, cut1 = 4.0, CUT_T + SHIFT
kept = []
for wd in words:
    if wd['s'] >= cut1 - 0.01:
        kept.append(dict(w=wd['w'], s=wd['s'] - SHIFT, e=wd['e'] - SHIFT))
    elif wd['e'] <= cut0 + 0.01:
        kept.append(dict(w=wd['w'], s=wd['s'], e=wd['e']))
merged = []                                   # Whisper splits 'pull-ups', '1,000'
for wd in kept:
    if merged and (wd['w'].startswith('-') or wd['w'].startswith(',')):
        merged[-1]['w'] += wd['w']; merged[-1]['e'] = wd['e']
    else:
        merged.append(dict(wd))
FUNC = {'and', 'the', 'in', 'of', 'a', 'to', 'on', 'his'}
groups, cur = [], []
for wd in merged:
    cur.append(wd)
    if len(cur) == 3 and cur[-1]['w'].lower() in FUNC:     # never end a caption on 'and/the/in/of/a/to/on'
        groups.append(cur[:2]); cur = cur[2:]; continue
    if len(cur) == 3 or wd['w'][-1] in '.!?' or (wd['w'][-1] == ',' and not wd['w'][:-1].isdigit()) or (len(cur) == 2 and len(cur[0]['w']) + len(cur[1]['w']) > 13):
        groups.append(cur); cur = []
if cur:
    groups.append(cur)
def ts(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
ev = []
for gi, g in enumerate(groups):
    s = g[0]['s']; e = groups[gi + 1][0]['s'] if gi + 1 < len(groups) else g[-1]['e'] + 0.3
    e = min(e, g[-1]['e'] + 0.6)
    txt = ' '.join(w['w'] for w in g).strip(',.').upper()
    ev.append(f'Dialogue: 0,{ts(s)},{ts(e)},Cap,,0,0,0,,{txt}')
ass = os.path.join(tmp, 'subs.ass')
open(ass, 'w').write('\n'.join([
    '[Script Info]', 'ScriptType: v4.00+', 'PlayResX: 1080', 'PlayResY: 1920', 'WrapStyle: 2', '',
    '[V4+ Styles]',
    'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    'Style: Cap,Inter,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,7,0,2,60,60,560,1',
    '', '[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text'] + ev) + '\n')
open(os.path.join(HERE, 'outputs', 'subs.ass'), 'w').write(open(ass).read())
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-framerate', '30', '-i', os.path.join(tmp, '%04d.png'), '-i', wav,
       '-map', '0:v', '-map', '1:a', '-vf', f'scale=1080:1920:flags=lanczos,ass={ass}',
       '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', out]
subprocess.run(cmd, check=True)
print('WROTE', out)
