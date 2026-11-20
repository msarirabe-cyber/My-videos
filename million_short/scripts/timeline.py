"""Pop-ups and sound events, in seconds (verified against Whisper word times in build/words.json)."""
POPUPS = []   # user: no pop-up labels / pointers - captions only
SFX = [  # name, time(s), gain
    ("slap", None, 1.0),          # time filled from params.json (slap frame)
    ("doors", 9.35, 0.6),
    ("cart_rattle", 15.17, 0.45),
    ("record_scratch", 20.86, 0.8),
    ("phone_ring", 22.05, 0.55),
    ("police_radio", 25.76, 0.6),
    ("cuffs", 27.95, 0.8),
    ("click", 31.30, 0.9),
]
