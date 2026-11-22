"""python whisper_words.py in.mp3 out.json [model] -> word-level timings (openai-whisper)."""
import sys, json, whisper
m = whisper.load_model(sys.argv[3] if len(sys.argv) > 3 else 'small.en')
r = m.transcribe(sys.argv[1], word_timestamps=True, fp16=False, condition_on_previous_text=False)
words = [dict(w=w['word'].strip(), s=round(float(w['start']), 3), e=round(float(w['end']), 3))
         for s in r['segments'] for w in s['words']]
json.dump(words, open(sys.argv[2], 'w'), indent=0)
print(' '.join(w['w'] for w in words))
