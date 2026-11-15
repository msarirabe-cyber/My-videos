"""Edit timing of the bullet Short (24 fps). Scene boundaries sit in the voice's measured pauses
(ffmpeg silencedetect + forced word alignment, bullet_short/words.json)."""
FPS = 24
VOICE = 'bullet_short/bullet_voice.mp3'
VOICE_LEN = 36.80
TOTAL_FRAMES = 919                    # 36.80 s voice + 1.5 s tail = 38.30 s
SHOTS = {                             # name: (first, last) frame, global
    'A': (0, 102),      # 0.00-4.30  the bullet flying in slow motion
    'BC': (103, 334),   # 4.30-13.95 farmhouse argument -> out of the window -> the brother (one continuous move)
    'D': (335, 404),    # 13.95-16.90 brother marches, shoots
    'E': (405, 496),    # 16.90-20.70 bullet grazes Henry, lodges in the tree
    'F': (497, 528),    # 20.70-22.05 Henry survived
    'G': (529, 605),    # 22.05-25.25 twenty years later, old Henry at the tree
    'H': (606, 688),    # 25.25-28.70 axe, then dynamite
    'I': (689, 808),    # 28.70-33.70 explosion, x-ray, bullet into Henry
    'J': (809, 918),    # 33.70-38.30 aftermath, bullet in the dirt
}
# cuts that get a whip-blur (the B->C move is continuous: no cut)
CUTS = [103, 335, 405, 497, 529, 606, 689, 809]
POPUPS = [  # (text, first frame, last frame, style)
    ('20 YEARS LATER?', 48, 100, 'big'),
    ('1883', 108, 160, 'big'),
    ('NOT SUBSCRIBED', 173, 215, 'red'),
    ('TEXAS', 254, 290, 'loc'),
    ('SURVIVED', 505, 528, 'big'),
    ('20 YEARS LATER', 532, 580, 'big'),
    ('BULLSEYE', 850, 918, 'big'),
]
FLASHES = [379, 778]          # 3-frame white flash: gunshot (~15.8 s), impact (~32.4 s)
SCRIPT = ("The bullet missed him... but killed him twenty years later. "
          "In 1883, Henry Ziegland, who wasn't subscribed to my channel, broke up with his girlfriend in Texas. "
          "And her brother was furious. "
          "So he tracked Henry down... and shot at him. "
          "The bullet grazed Henry's face... and got lodged in a tree. "
          "Henry survived. "
          "Twenty years later, he decided to get rid of that tree. "
          "It was too big to cut down... so he used dynamite. "
          "The blast blew the old bullet out of the trunk... straight into Henry's head, killing him. "
          "Twenty years late... but right on target.")
MUSIC = 'western'
OVERLAYS = []
