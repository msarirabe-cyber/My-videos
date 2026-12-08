"""Owner 12-08: real CCTV clip tacked on the end, 3 s of the thief throwing the brick and hitting the other guy (source 5.8-8.8 s),
played at 0.65x so the 3 s cover the owner's ElevenLabs line (4.44 s). Timestamp/"Camera 01" strips cropped off (no on-screen text).
Vertical: clip fitted to width over a blurred, darkened copy. Subs style B (yellow Unifont, hard shadow) on the 270x480 grid.
Output ending.mp4 (1080x1920, 30 fps)."""
import os, subprocess, numpy as np, wave
from PIL import Image, ImageDraw, ImageFont
H = os.path.dirname(os.path.abspath(__file__)); os.chdir(H)
T0, CL, SP, DUR = 5.8, 3.0, 0.65, 5.8
# owner 12-08: PS1-style SUBSCRIBE button: pops in, pixel cursor clicks it, turns grey 'SUBSCRIBED' (generic button, no real logo)
B_IN, C_IN, CLICK = 2.7, 3.5, 4.25
IMPACT = (7.85 - T0) / SP
font = ImageFont.truetype('/usr/share/fonts/opentype/unifont/unifont.otf', 16)
SUBS = [(0.0, 0.72, 'These idiots'), (0.74, 1.36, 'in China'), (1.38, 3.2, 'followed this tutorial'), (3.24, 4.6, 'and so should you.')]  # Whisper small.en word times
def bold(d, xy, t, fill):
    for dx in (0, 1): d.text((xy[0] + dx, xy[1]), t, font=font, fill=fill)
def button(done, pressed):
    w, h = 112, 26; B = Image.new('RGBA', (w + 2, h + 2), (0, 0, 0, 0)); d = ImageDraw.Draw(B); d.fontmode = '1'
    c, hi, lo = ((120, 120, 120), (175, 175, 175), (70, 70, 70)) if done else ((200, 24, 24), (250, 110, 110), (110, 0, 0))
    if pressed: hi, lo = lo, hi
    d.rectangle([1, 1, w, h], fill=c); d.line([(2, 2), (w - 1, 2)], fill=hi); d.line([(2, 2), (2, h - 1)], fill=hi)
    d.line([(2, h - 1), (w - 1, h - 1)], fill=lo); d.line([(w - 1, 2), (w - 1, h - 1)], fill=lo)
    d.rectangle([0, 0, w + 1, h + 1], outline=(0, 0, 0)); t = 'SUBSCRIBED' if done else 'SUBSCRIBE'
    x = (w + 2 - font.getlength(t) - 1) // 2 + (1 if pressed else 0); y = 5 + (1 if pressed else 0)
    d.text((x + 1, y + 1), t, font=font, fill=(0, 0, 0)); bold(d, (x, y), t, (255, 255, 255)); return B
ARROW = ["X", "XX", "X.X", "X..X", "X...X", "X....X", "X.....X", "X......X", "X.......X", "X....XXXX", "X..X..X", "X.X X..X", "XX  X..X", "X    X..X", "     X..X", "      XX"]
def cursor(sc=1.0):
    C = Image.new('RGBA', (10, 16), (0, 0, 0, 0))
    for y, r in enumerate(ARROW):
        for x, ch in enumerate(r):
            if ch == 'X': C.putpixel((x, y), (0, 0, 0, 255))
            elif ch == '.': C.putpixel((x, y), (255, 255, 255, 255))
    return C if sc == 1 else C.resize((max(1, int(10 * sc)), max(1, int(16 * sc))), Image.NEAREST)
BX, BY = 135, 118   # button centre on the 270x480 grid (over the blurred top)
os.makedirs('ov', exist_ok=True)
for fi in range(int(DUR * 30)):
    t = fi / 30; L = Image.new('RGBA', (270, 480), (0, 0, 0, 0)); d = ImageDraw.Draw(L); d.fontmode = '1'
    for s0, e0, txt in SUBS:
        if s0 <= t < e0:
            x = (270 - font.getlength(txt)) // 2; d.text((x + 1, 371), txt, font=font, fill=(0, 0, 0, 255)); d.text((x, 370), txt, font=font, fill=(255, 230, 60, 255))
    if t >= B_IN:
        k = int((t - B_IN) * 30); sc = [0.3, 0.7, 1.15, 1.05, 1.0][min(k, 4)]
        pressed = CLICK <= t < CLICK + 0.12; Bt = button(t >= CLICK + 0.12, pressed)
        if t >= CLICK + 0.12:
            k2 = int((t - CLICK - 0.12) * 30); sc = [1.1, 1.05, 1.0][min(k2, 2)]
        Bt = Bt.resize((max(1, int(Bt.width * sc)), max(1, int(Bt.height * sc))), Image.NEAREST)
        L.alpha_composite(Bt, (BX - Bt.width // 2, BY - Bt.height // 2))
    if t >= C_IN:
        u = min(1, (t - C_IN) / 0.6); u = 1 - (1 - u) ** 3
        cx = int(235 + (BX + 18 - 235) * u); cy = int(250 + (BY + 2 - 250) * u)
        L.alpha_composite(cursor(0.85 if CLICK <= t < CLICK + 0.12 else 1.0), (cx, cy))
    L.resize((540, 960), Image.NEAREST).save(f'ov/o_{fi:04d}.png')
# thud SFX at the impact
SR = 48000; n = int(DUR * SR); a = np.zeros(n); k = int(IMPACT * SR); tt = np.arange(int(0.35 * SR)) / SR
th = (np.sin(2 * np.pi * (90 - 40 * tt) * tt) * np.exp(-tt * 14) + np.random.default_rng(1).normal(0, 1, len(tt)) * np.exp(-tt * 40) * 0.35)
a[k:k + len(th)] += th[:n - k] * 0.5
kc = int(CLICK * SR); tc = np.arange(int(0.06 * SR)) / SR; a[kc:kc + len(tc)] += np.sign(np.sin(2 * np.pi * 1400 * tc)) * np.exp(-tc * 70) * 0.25   # square-wave menu click
kp = int(B_IN * SR); tp = np.arange(int(0.12 * SR)) / SR; a[kp:kp + len(tp)] += np.sign(np.sin(2 * np.pi * (600 + 3000 * tp) * tp)) * np.exp(-tp * 25) * 0.15   # pop-in blip
with wave.open('thud.wav', 'w') as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype('<i2').tobytes())
fc = (f"[0:v]trim={T0}:{T0+CL},setpts=(PTS-STARTPTS)/{SP},crop=576:232:0:52,fps=30,tpad=stop_mode=clone:stop_duration=1,trim=0:{DUR},split[a][b];"
      f"[a]scale=-2:960,crop=540:960,boxblur=20:2,eq=brightness=-0.15[bg];[b]scale=540:-2[fg];[bg][fg]overlay=0:(H-h)/2-40[v0]")
fc += ";[v0][3:v]overlay=0:0:shortest=1[v1]"; prev = 'v1'
fc += f";[{prev}]scale=1080:1920:flags=neighbor,format=yuv420p[vo];[1:a]apad,atrim=0:{DUR}[va];[va][2:a]amix=inputs=2:normalize=0,loudnorm=I=-12:TP=-1:LRA=9[ao]"
cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-i', 'cctv_source.mp4', '-i', 'ending_voice_ps1.wav', '-i', 'thud.wav'] + ['-framerate', '30', '-i', 'ov/o_%04d.png'] + \
      ['-filter_complex', fc, '-map', '[vo]', '-map', '[ao]', '-r', '30', '-c:v', 'libx264', '-preset', 'slow', '-crf', '16', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-ac', '2', '-t', str(DUR), 'ending.mp4']
subprocess.run(cmd, check=True); print('ending.mp4', DUR, 's, impact at', round(IMPACT, 2))
