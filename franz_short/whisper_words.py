import whisper, json, sys
m = whisper.load_model("small.en")
r = m.transcribe(sys.argv[1], word_timestamps=True, language="en")
words = [dict(w=w["word"].strip(), s=round(w["start"], 3), e=round(w["end"], 3)) for seg in r["segments"] for w in seg["words"]]
json.dump(dict(text=r["text"], words=words), open(sys.argv[2], "w"), indent=1)
print(r["text"]); [print(f'{w["s"]:6.2f}-{w["e"]:6.2f} {w["w"]}') for w in words]
