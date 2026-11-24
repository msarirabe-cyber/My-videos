import json,sys,whisper
m=whisper.load_model('small.en')
r=m.transcribe(sys.argv[1],word_timestamps=True,language='en')
W=[dict(w=x['word'].strip(),s=round(x['start'],2),e=round(x['end'],2)) for s in r['segments'] for x in s['words']]
json.dump(W,open('words.json','w'),indent=0)
for w in W: print(w['s'],w['e'],w['w'])
