"""Edit timing of the Jerome Short (24 fps). Scene boundaries from silencedetect + forced word alignment
(jerome_short/words.json); they match the PROMPT's times to within 0.1 s."""
FPS = 24
VOICE = 'jerome_short/jerome_voice.mp3'
VOICE_LEN = 43.31
TOTAL_FRAMES = 1076                   # 43.31 s voice + 1.5 s tail = 44.81 s
SHOTS = {
    'A': (0, 94),        # 0.00-3.95   the man on the beach; reveal of the legs (slow-mo ~2.8 s)
    'B1': (95, 183),     # 3.95-7.65   aerial over the fishing village
    'B2': (184, 273),    # 7.65-11.40  the boy runs, stops dead, jaw drops (slow-mo), over his shoulder
    'C': (274, 369),     # 11.40-15.40 the blanket slides aside: bandaged stumps
    'D': (370, 442),     # 15.40-18.45 macro: the bandage, stitches, his hand, his tired face
    'E': (443, 541),     # 18.45-22.55 villagers crouch around him; "Jerome" (slow-mo)
    'F': (542, 593),     # 22.55-24.75 he stares out to sea in silence
    'G': (594, 699),     # 24.75-29.15 farmhouse: visitors try languages
    'H1': (700, 745),    # 29.15-31.05 the official pays a family at their door
    'H2': (746, 811),    # 31.05-33.80 by the fireplace, the seasons change, 1863 -> 1912
    'I': (812, 886),     # 33.80-36.95 SEE JEROME - 5 CENTS
    'J': (887, 937),     # 36.95-39.05 the grave on the hill
    'K': (938, 1075),    # 39.05-44.81 the empty beach, the ghost ship
}
CUTS = [95, 184, 274, 370, 443, 542, 594, 700, 746, 812, 887, 938]
NOCUT_WHIP = [370]                    # C -> D is one continuous glide along the bandage
RAMPS = {'A': (60, 77, 0.25), 'B2': (209, 228, 0.3), 'E': (514, 533, 0.3)}     # slow-motion windows (frames, speed)
T_REVEAL = 67; T_SPOT = 206; T_SLIDE0, T_SLIDE1 = 304, 322; T_JEROME = 520
LANG_T = [(619, 'ENGLISH'), (635, 'FRENCH'), (648, 'LATIN'), (662, 'ITALIAN'), (681, 'SPANISH')]
POPUPS = [  # (text, first, last, style)
    ('NO LEGS', 70, 94, 'red'),
    ('1863', 102, 150, 'big'),
    ('NOVA SCOTIA', 159, 183, 'loc'),
    ('SKILLED SURGEON', 338, 369, 'loc'),
    ('$2 A WEEK', 722, 745, 'gold'),
    ('1912', 912, 937, 'big'),
    ('WHO WAS HE?', 973, 1075, 'red'),
]
FLASHES = []
SCRIPT = ("They found a man sitting on the beach... with both of his legs cut off. "
          "In 1863, in a tiny village in Nova Scotia, a little boy spotted a legless stranger on the rocks by the water. "
          "His legs had been cut off above the knees, by a skilled surgeon. "
          "His wounds were still healing, and still bandaged. "
          "When they asked his name, he mumbled one word: Jerome. "
          "That was almost all he ever said. "
          "He didn't respond in English, French, Latin, Italian or Spanish. "
          "So the government paid families to take care of him... for nearly fifty years. "
          "And one family even charged people to come see him. "
          "Jerome died in 1912... and no one ever found out who he was, or who left him on that beach.")
MUSIC = 'mystery'
OVERLAYS = [('saw', 338, 369), ('bubble_jerome', T_JEROME, 541), ('bubble_dots', 556, 593), ('langs', 600, 699), ('counter', 768, 811)]
