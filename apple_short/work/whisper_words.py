import sys, json, whisper
m = whisper.load_model("small.en")
r = m.transcribe(sys.argv[1], word_timestamps=True, language="en")
words = [{"w": w["word"].strip(), "s": round(w["start"], 2), "e": round(w["end"], 2)} for s in r["segments"] for w in s["words"]]
json.dump(words, open(sys.argv[2], "w"), indent=1)
print(" ".join(f"{x['w']}[{x['s']}-{x['e']}]" for x in words))
