"""Pop-ups and sound events, in seconds (verified against Whisper word times in build/words.json)."""
POPUPS = [
    # text, t0, t1, style, anchor-point (projected) or None, position (rel x,y)
    ("IDIOT", 0.38, 1.20, "red", "alice_head", (0.30, 0.20)),
    ("GROCERIES", 2.26, 2.60, "yellow", "cart_top", (0.50, 0.17)),
    ("$1,000,000 BILL", 3.34, 4.89, "green", "bill", (0.50, 0.20)),
    ("2004", 6.32, 7.50, "yellow", None, (0.50, 0.22)),
    ("ALICE PIKE", 8.60, 9.20, "nametag", "alice_head", (0.50, 0.24)),
    ("CHECKOUT", 16.08, 16.45, "yellow", None, (0.50, 0.20)),
    ("CHANGE: $998,400", 20.86, 21.47, "screen", None, (0.50, 0.22)),
    ("MANAGER?", 23.18, 23.60, "yellow", None, (0.50, 0.20)),
    ("POLICE", 24.92, 25.38, "red", None, (0.50, 0.20)),
    ("LAWYER", 28.82, 29.14, "yellow", None, (0.50, 0.20)),
]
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
