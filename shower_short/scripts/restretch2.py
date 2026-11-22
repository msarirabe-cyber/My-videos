"""Edit of the existing check video (no re-render).
 0.00-3.86 s : picture from its 1.0 s frame, slowed (motion-interpolated) so the pull-back through the wall starts on "the homeowner"
 3.86-8.26 s : 15% faster until picture and voice are back in sync
 8.26-end    : original timing; ends 2 s after the last word."""
import sys, os, json, subprocess, glob, numpy as np
sys.path.insert(0, "/home/user/My-videos/shower_short/scripts")
import post
from PIL import Image
post.OFF = 0
post.TAKE_ORDER = [('T1', 1, 147), ('T2', 141, 345), ('T3', 336, 389), ('T4', 380, 459), ('T5', 450, 602), ('T5b', 594, 681),
                   ('T6', 672, 933), ('T7', 924, 1167), ('T8', 1158, 1215), ('T9', 1206, 1281), ('T10', 1272, 1470)]
post.SPLIT = (post.fr(35.15), post.fr(36.40)); post.BRIDGES = [('T7', 944, 949)]
S = post.S; D = S + "render/low/"; FPS = 30; size = (340, 604)
C1 = S + "render/clean1/"                       # shot 1 without burned-in subtitles
_tf = post.take_frame
post.take_frame = lambda take, f, D_: C1 + f"s1_{f:04d}.png" if take == 'T1' else _tf(take, f, D_)
head = {int(k): v for k, v in json.load(open(C1 + "head_s1.json")).items()}
T_PULL, T_WORD = 3.2, 2.0                        # pull-back (old 3.2 s) now starts at 2.0 s
S2 = 0.85; T_SYNC = T_WORD + (T_WORD - T_PULL) / (S2 - 1)
END = 46.34 + 2.0


def old_time(t):
    if t < T_WORD: return 1.0 + t * (T_PULL - 1.0) / T_WORD
    if t < T_SYNC: return T_PULL + (t - T_WORD) * S2
    return t


# shot 1 is only available as finished frames: interpolate them (3x) for the slowed part
I = D + "interp_clean/"; os.makedirs(I, exist_ok=True)
if not glob.glob(I + "*.png"):
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-framerate", "30", "-start_number", "28", "-i", C1 + "s1_%04d.png", 
                           "-vf", "trim=end_frame=75,minterpolate=fps=90:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1", I + "i_%04d.png"])
words = json.load(open(S + "audio/words.json")); groups = post.caption_groups(words)
os.makedirs(D + "comp3", exist_ok=True)
N = int(round(END * FPS))
for i in range(N):
    t = i / FPS; T = old_time(t); of = int(round(T * FPS)) + 1
    if t < T_WORD:
        k = int(round((T - 27 / 30) * 90)) + 1                         # frame of the 90 fps interpolation (starts at old frame 28)
        im = Image.open(I + f"i_{k:04d}.png").convert('RGB')
    else:
        def get(of):
            if of <= 140: return Image.open(C1 + f"s1_{of:04d}.png").convert('RGB')
            return post.split_screen(of, D, size) if post.SPLIT[0] <= of <= post.SPLIT[1] else post.frame_image(of, D, size)
        x = T * FPS + 1; f0 = int(x); fr_ = x - f0
        im = get(f0) if fr_ < 0.15 or f0 >= 1470 else (get(f0 + 1) if fr_ > 0.85 else Image.blend(get(f0), get(f0 + 1), fr_))   # slowed part: blend neighbours, no stutter
    hk = int(round(T * FPS)) + 1
    if hk in head: im = post.draw_idiot(im, t, head[hk])
    im = post.draw_caption(im, groups, t)                              # every subtitle on the voice's own timing
    im.save(D + f"comp3/c_{i + 1:04d}.png")
out = S + "outputs/"
# sound effects: same warp as the picture (piecewise), built from the existing effects track
import wave
w = wave.open(out + "shower_sfx.wav"); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), '<i2').reshape(-1, 2).astype(float); w.close()
ts = np.arange(int(END * sr)) / sr; src = np.array([old_time(x) for x in ts[::64]]); src = np.interp(ts, ts[::64], src)
idx = np.clip((src * sr).astype(int), 0, len(a) - 1); b = a[idx]
w = wave.open(out + "shower_sfx_v6.wav", 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b.astype('<i2').tobytes()); w.close()
subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", D + "comp3/c_%04d.png", "-i", S + "shower_voice.mp3", "-i", out + "shower_sfx_v6.wav",
                       "-filter_complex", "[1:a]volume=1.0,apad[v];[2:a]volume=0.75[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]",
                       "-map", "0:v", "-map", "[a]", "-t", f"{N / FPS}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", out + "shower_check_low_v6.mp4"])
print("wrote", N, "frames; back in sync at", round(T_SYNC, 2), "s")
