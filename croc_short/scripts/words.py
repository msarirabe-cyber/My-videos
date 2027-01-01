import whisper, json, sys
m = whisper.load_model("base.en")
r = m.transcribe(sys.argv[1], word_timestamps=True, language="en")
w = [{"word": x["word"].strip(), "start": round(x["start"], 2), "end": round(x["end"], 2)} for s in r["segments"] for x in s["words"]]
json.dump(w, open(sys.argv[2], "w"), indent=1)
print(" ".join(f'{x["word"]}@{x["start"]}' for x in w))
