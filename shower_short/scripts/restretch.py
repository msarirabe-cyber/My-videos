"""Edit of the existing check video (no re-render): the picture starts at its 1 s frame and plays ~2% slower so it
still fills the voice (voice starts at 0 s, ends ~2 s before the end). New time t shows old time 1 + t/K."""
import sys, os, json, subprocess
sys.path.insert(0, "/home/user/My-videos/shower_short/scripts")
import post
from PIL import Image
post.OFF = 0
post.TAKE_ORDER = [('T1', 1, 147), ('T2', 141, 345), ('T3', 336, 389), ('T4', 380, 459), ('T5', 450, 602), ('T5b', 594, 681),
                   ('T6', 672, 933), ('T7', 924, 1167), ('T8', 1158, 1215), ('T9', 1206, 1281), ('T10', 1272, 1470)]
post.SPLIT = (post.fr(35.15), post.fr(36.40)); post.BRIDGES = [('T7', 944, 949)]
S = post.S; D = S + "render/low/"; FPS = 30; size = (340, 604)
OLD_N = 1470; START = 1.0; K = 49.0 / 48.0
N = int(round((OLD_N / FPS - START) * K * FPS))               # 49.0 s
words = json.load(open(S + "audio/words.json")); groups = post.caption_groups(words)
os.makedirs(D + "comp2", exist_ok=True)
for i in range(N):
    t = i / FPS
    of = min(OLD_N, int(round((START + t / K) * FPS)) + 1)        # old frame number
    if of <= 147:
        im = Image.open(D + f"comp/c_{of:04d}.png").convert('RGB')     # shot 1: the finished frames (with their own subtitles / IDIOT)
    else:
        im = post.split_screen(of, D, size) if post.SPLIT[0] <= of <= post.SPLIT[1] else post.frame_image(of, D, size)
        im = post.draw_caption(im, groups, t)                          # subtitles on the voice's own timing
    im.save(D + f"comp2/c_{i + 1:04d}.png")
dur = N / FPS; out = S + "outputs/"
subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-i", out + "shower_sfx.wav", "-af", f"atrim=start={START},asetpts=PTS-STARTPTS,atempo={1 / K:.6f}", out + "shower_sfx_v2.wav"])
subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", D + "comp2/c_%04d.png", "-i", S + "shower_voice.mp3", "-i", out + "shower_sfx_v2.wav",
                       "-filter_complex", "[1:a]volume=1.0,apad[v];[2:a]volume=0.75[s];[v][s]amix=inputs=2:normalize=0:duration=longest[a]",
                       "-map", "0:v", "-map", "[a]", "-t", f"{dur}", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-c:a", "aac", "-b:a", "192k", out + "shower_check_low_v2.mp4"])
print("wrote", N, "frames", dur)
