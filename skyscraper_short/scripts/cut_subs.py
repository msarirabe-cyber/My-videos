"""Owner 2026-12-01: remove only the word 'lowkirk' (voice 5.100-6.167 s) and keep the rest of the flashback; add subtitles.
Video: the same length (26 frames) is cut inside the flashback while a camera flash whites out the frame
(keep 1-151, drop 152-183, keep 184-510), so the jump in his pose is hidden by the flash. Both flashback
dissolves are kept. Audio: the voice/sfx mix is cut at 5.100-6.167 s (between 'he' and 'wanted'), 30 ms crossfade.
Subtitles: white bold, black outline, 2-3 words, lower-middle, word-timed (Whisper word_times.json, shifted).
usage: python3 cut_subs.py MAIN FLASH MAINX OUT.mp4"""
import sys, os, json, wave, subprocess, tempfile
import numpy as np
from PIL import Image

HERE = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
main, flash, mainx, out = sys.argv[1:5]
V_DROP = range(152, 184)                      # 32 frames (1.067 s)
SHIFT = len(V_DROP) / 30.0
A_CUT = 5.100                                 # audio cut 5.100-6.167 s: after "he" to the onset of "wanted" (the k release of "kirk" sits at 5.92-6.02)
D_IN, D_OUT = range(135, 140), range(228, 233)
tmp = tempfile.mkdtemp()

def img(d, f):
    p = os.path.join(d, f'{f:04d}.png')
    return np.asarray(Image.open(p).convert('RGB'), np.float32) if os.path.exists(p) else None

def frame(f):
    a = img(main, f)
    if f in D_IN or f in D_OUT:
        rng = D_IN if f in D_IN else D_OUT
        w = (f - rng[0] + 1) / 6.0
        so = img(main, f) if (f in D_IN and f < 137) or (f in D_OUT and f >= 230) else img(mainx, f)
        fl = img(main, f) if 137 <= f < 230 else img(flash, f)
        a = so * (1 - w) + fl * w if f in D_IN else fl * (1 - w) + so * w
    return a

n_out = 0
for f in range(1, 511):
    if f in V_DROP:
        continue
    Image.fromarray(np.clip(frame(f), 0, 255).astype(np.uint8)).save(os.path.join(tmp, f'{n_out:04d}.png')); n_out += 1
print('frames', n_out, 'duration', n_out / 30)
CUT_T = A_CUT

# ---- audio: same cut, 30 ms crossfade
def read(p):
    w_ = wave.open(p); sr = w_.getframerate(); ch = w_.getnchannels()
    x = np.frombuffer(w_.readframes(w_.getnframes()), np.int16).astype(np.float32).reshape(-1, ch) / 32767
    return x, sr
x, sr = read(os.path.join(HERE, 'audio', 'mix.wav'))
i0 = int(round(CUT_T * sr)); i1 = int(round((CUT_T + SHIFT) * sr)); xf = int(0.03 * sr)
ramp = np.linspace(0, 1, xf)[:, None]
y = np.concatenate([x[:i0 - xf], x[i0 - xf:i0] * (1 - ramp) + x[i1:i1 + xf] * ramp, x[i1 + xf:]])   # nothing before i1 comes back
y = y[:int(round(n_out / 30 * sr))]
wav = os.path.join(tmp, 'mix_cut.wav')
w_ = wave.open(wav, 'wb'); w_.setnchannels(y.shape[1]); w_.setsampwidth(2); w_.setframerate(sr)
w_.writeframes((np.clip(y, -1, 1) * 32767).astype(np.int16).tobytes()); w_.close()

# ---- subtitles (ASS)
words = json.load(open(os.path.join(HERE, 'word_times.json')))
words = words['words'] if isinstance(words, dict) else words
cut0, cut1 = A_CUT, A_CUT + SHIFT
kept = []
for wd in words:
    if wd['w'] == 'wanted':                   # Whisper starts it in the k release; real onset is at the cut end
        wd = dict(wd, s=cut1 + 0.01)
    if wd['s'] >= cut1 - 0.01:
        kept.append(dict(w=wd['w'], s=wd['s'] - SHIFT, e=wd['e'] - SHIFT))
    elif wd['e'] <= cut0 + 0.01:
        kept.append(dict(w=wd['w'], s=wd['s'], e=wd['e']))
for wd in kept:                               # Whisper gave 'he' zero length at 5.06; it is spoken just before
    if wd['w'] == 'he' and wd['e'] - wd['s'] < 0.05:
        wd['s'] = 4.95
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
