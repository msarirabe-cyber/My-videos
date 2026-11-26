"""v2 sound: microwave_voice_v2.mp3 cut at 13.62 s (before "Subscribe"), SFX re-timed to the v2 frames.
Writes build/v2/voice.wav, sfx.wav, mix.wav (13.65 s)."""
import os, subprocess, wave, numpy as np
import audio as A

OUT = A.VID + '/build/v2'
DUR = 13.65
T = lambda f: (f - 1) / 30


def main():
    os.makedirs(OUT, exist_ok=True)
    n = int(A.SR * DUR)
    s = np.zeros(n)
    A.add(s, 0.12, A.click(20, 4000), 0.35)                  # mouse click
    A.add(s, T(63) - 0.05, A.whoosh_pop(), 0.18)              # ad sound
    A.add(s, T(175), A.shuffle(), 0.25); A.add(s, T(188), A.shuffle(), 0.2)
    A.add(s, T(205), A.click(30, 2500), 0.3)                  # hand on the door handle
    A.add(s, T(224), A.clunk(), 0.7)                          # door shuts
    A.add(s, T(254), A.click(18, 3000), 0.55)                 # START pressed
    A.add(s, T(256), A.tone(1050, 0.11), 0.22); A.add(s, T(256) + 0.18, A.tone(1050, 0.11), 0.22)
    A.add(s, T(257), A.hum(T(299) - T(257)), 0.12)
    A.add(s, T(283), A.crackle(T(299) - T(283)), 0.5)         # sparks
    A.add(s, T(299), A.boom(), 0.9)                           # BOOM on "boom"
    A.add(s, T(300), A.hiss(3.0, 1.0), 0.18)
    A.add(s, T(318), A.hiss(DUR - T(318), 3.0), 0.06)         # smoke still hissing
    s = s / max(1e-6, np.abs(s).max()) * 0.6
    raw = OUT + '/voice_raw.wav'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', A.VID + '/microwave_voice_v2.mp3', '-ac', '1', '-ar', str(A.SR), raw], check=True)
    with wave.open(raw) as w:
        v = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    cut = int(A.SR * 13.62)          # "story." ends 13.50, "Subscribe" starts 13.80
    v = v[:cut].copy(); k = int(A.SR * 0.06); v[-k:] *= np.linspace(1, 0, k)
    voice = np.zeros(n); voice[:len(v)] = v
    voice = voice / np.abs(voice).max() * 0.9
    mix = voice + s * 0.55
    mix = mix / max(1.0, np.abs(mix).max() / 0.98)
    A.write(OUT + '/voice.wav', voice); A.write(OUT + '/sfx.wav', s * 0.55); A.write(OUT + '/mix.wav', mix)
    print('v2 audio written')


if __name__ == '__main__':
    main()
