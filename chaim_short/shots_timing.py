"""Edit timing (24 fps), derived from silencedetect + forced alignment of the voiceover.
Cuts sit inside measured pauses; video = voice (32.68 s) + 1.5 s tail = 821 frames."""
SHOTS = {
    's1': (0, 58),      # "The boy didn't show up for prayers"          0.00-2.30 (pause 2.30-2.66)
    's2': (59, 121),    # "So the dorm counselor went to wake him up."  2.61-4.93 (pause 4.93-5.26)
    's3': (122, 207),   # "He found him dead, with severe injuries..."  5.24-8.43 (pause 8.43-8.85)
    's4': (208, 295),   # "His feet were on the bed... while his head..." 8.84-12.13 (pause 12.13-12.54)
    's5a': (296, 365),  # "The student was Chaim Weiss, a top student at a" 12.53-15.40
    's5b': (366, 410),  # "Talmudic school in New York."                 -16.91 (pause 16.91-17.27)
    's6': (411, 525),   # "Sometime after midnight, the killer came in... and killed him without a struggle." -21.74
    's7': (526, 666),   # "Police searched for clues... except a candle burning next to him." 22.08-27.55
    's8': (667, 721),   # "They never figured out why it happened."   27.93-29.92
    's9': (722, 820),   # "And it remains a mystery... to this day."  30.19-32.46 + tail to 34.18
}
TOTAL_FRAMES = 821
POPUPS = [  # text, first frame, last frame, style
    ('TOP STUDENT', 347, 365, 'big'),
    ('LONG BEACH, NEW YORK', 374, 410, 'loc'),
    ('WHY?', 696, 721, 'big'),
]
