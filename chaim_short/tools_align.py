import wave, json
from pocketsphinx import Decoder
txt=open('tx.txt').read().split()
d=Decoder(samprate=16000, bestpath=False)
for wd,pr in [("chaim","HH AY M"),("weiss","V AY S"),("talmudic","T AE L M UW D IH K")]:
    if d.lookup_word(wd) is None: d.add_word(wd,pr,True)
for t in txt:
    if d.lookup_word(t) is None: print("MISSING",t)
d.set_align_text(" ".join(t.replace("didn't","didn't") for t in txt))
w=wave.open('v.wav','rb'); d.start_utt(); d.process_raw(w.readframes(w.getnframes()), full_utt=True); d.end_utt()
out=[]
for s in d.seg():
    if s.word in ('<s>','</s>','<sil>','(NULL)'): continue
    out.append((s.word, s.start_frame/100, (s.end_frame+1)/100))
json.dump(out,open('words.json','w'))
print(len(out),len(txt)); print(" ".join(f"{a}@{b:.2f}" for a,b,c in out))
