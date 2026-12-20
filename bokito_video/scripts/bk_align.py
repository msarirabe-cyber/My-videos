import sys, json, re, wave
from pocketsphinx import Decoder, get_model_path
wav, txtf, out = sys.argv[1:4]
text = open(txtf).read()
words = re.sub(r"[^a-z' ]", ' ', text.lower()).split()
d = Decoder(samprate=16000, bestpath=False, loglevel='ERROR')
EXTRA = {'bokito': 'B OW K IY T OW', 'yvonne': 'IY V AA N', 'horde': 'HH AO R D', 'rotterdam': 'R AA T ER D AE M',
         'silverback': 'S IH L V ER B AE K', 'zookeepers': 'Z UW K IY P ER Z', "didn't": 'D IH D AH N T', "here's": 'HH IH R Z',
         "wasn't": 'W AA Z AH N T', "isn't": 'IH Z AH N T', "it's": 'IH T S'}
for w in set(words):
    if d.lookup_word(w) is None:
        if w in EXTRA: d.add_word(w, EXTRA[w], True)
        else: print('OOV', w)
d.set_align_text(' '.join(words))
raw = wave.open(wav).readframes(10**9)
d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
d.set_alignment(); d.start_utt(); d.process_raw(raw, full_utt=True); d.end_utt()
res = []
for seg in d.get_alignment():
    res.append([round(seg.start / 100, 2), round((seg.start + seg.duration) / 100, 2), seg.name])
json.dump(res, open(out, 'w'))
print(' '.join(f'{w}@{a}' for a, b, w in res))
