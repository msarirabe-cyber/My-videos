"""join part1 + part2 (720x1280, captions burned in) + voice/SFX -> outputs/selfie_final.mp4 (1080x1920),
plus outputs/selfie_voice_only.wav and outputs/selfie_sfx_only.wav"""
import subprocess, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import post
S = '/home/user/My-videos/selfie_short/'
out = S + 'outputs/'
os.makedirs(out, exist_ok=True)
voice, sfx, mix = post.audio(out, 0, 0)
os.replace(voice, out + 'selfie_voice_only.wav'); os.replace(sfx, out + 'selfie_sfx_only.wav')
lst = '/tmp/selfie_parts.txt'
open(lst, 'w').write(f"file '{S}part1.mp4'\nfile '{S}part2.mp4'\n")
subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-i', mix,
                '-vf', 'scale=1080:1920:flags=lanczos', '-c:v', 'libx264', '-crf', '18', '-preset', 'slow', '-pix_fmt', 'yuv420p',
                '-c:a', 'aac', '-b:a', '192k', '-map', '0:v', '-map', '1:a', '-shortest', out + 'selfie_final.mp4'], check=True)
os.remove(mix)
print('WROTE', out + 'selfie_final.mp4')
