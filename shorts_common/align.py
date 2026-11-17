"""Forced word alignment (pocketsphinx; Whisper model hosts are blocked here).
usage: python align.py VOICE.mp3 TRANSCRIPT.txt OUT.json
Transcript: spoken words, numbers written as words. Each output entry: [word, start_s, end_s]."""
import sys, wave, json, subprocess, tempfile, os, re
from pocketsphinx import Decoder
voice, tx, out = sys.argv[1:4]
EXTRA = {'norton': 'N AO R T AH N', 'joshua': 'JH AA SH UW AH', 'ziegland': 'Z IY G L AH N D', 'santiago': 'S AE N T IY AA G OW', "henry's": 'HH EH N R IY Z',
         'skeletons': 'S K EH L AH T AH N Z', 'chaim': 'HH AY M', 'weiss': 'V AY S', 'adar': 'AH D AA R', 'rishon': 'R IY SH OW N', "two's": 'T UW Z', "one's": 'W AH N Z', 'jerome': 'JH ER OW M', 'legless': 'L EH G L AH S', 'scotia': 'S K OW SH AH'}
words = [w for w in re.sub(r"[^a-z' ]", ' ', open(tx).read().lower()).split()]
tmp = tempfile.mktemp(suffix='.wav')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', voice, '-ar', '16000', '-ac', '1', tmp], check=True)
d = Decoder(samprate=16000, bestpath=False)
for w in set(words):
    if d.lookup_word(w) is None:
        if w in EXTRA: d.add_word(w, EXTRA[w], True)
        else: print('MISSING', w)
d.set_align_text(' '.join(words))
wv = wave.open(tmp, 'rb'); d.start_utt(); d.process_raw(wv.readframes(wv.getnframes()), full_utt=True); d.end_utt()
res = [(s.word, s.start_frame / 100, (s.end_frame + 1) / 100) for s in d.seg() if s.word not in ('<s>', '</s>', '<sil>', '(NULL)')]
os.remove(tmp)
json.dump(res, open(out, 'w'))
print(len(res), 'of', len(words)); print(' '.join(f'{a}@{b:.2f}' for a, b, c in res))
