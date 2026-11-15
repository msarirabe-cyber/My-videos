"""Edit timing of the bullet Short (24 fps). After review the video starts at "In 1883" (no bullet opening):
the voice is cut at 4.29 s (bullet_voice_from1883.mp3) and every scene moved 103 frames earlier.
Scene boundaries sit in the voice's measured pauses (silencedetect + forced word alignment)."""
FPS = 24
VOICE = 'bullet_short/bullet_voice_fast1.mp3'     # first line sped up 1.71x (9.67 s -> 5.67 s)
WORDS = 'words_fast1.json'
VOICE_LEN = 28.51
TOTAL_FRAMES = 720                    # 28.51 s voice + 1.5 s tail = 30.0 s
FRAME_OFFSET = 96                     # rendered frames: the cut starts 4 s (96 frames) into the farmhouse animation
SHOTS = {
    'BC': (0, 135),     # 0.00-9.66  farmhouse argument -> out of the window -> the brother (one continuous move)
    'D': (136, 205),    # 9.66-12.61 brother marches, shoots
    'E': (206, 297),    # 12.61-16.41 bullet grazes Henry, lodges in the tree
    'F': (298, 329),    # 16.41-17.76 Henry survived
    'G': (330, 406),    # 17.76-20.96 twenty years later, old Henry at the tree
    'H': (407, 489),    # 20.96-24.41 axe, then dynamite
    'I': (490, 609),    # 24.41-29.41 explosion, x-ray, bullet into Henry
    'J': (610, 719),    # 29.41-34.00 aftermath, bullet in the dirt
}
CUTS = [136, 206, 298, 330, 407, 490, 610]
POPUPS = [
    ('1883', 2, 34, 'big'),
    ('NOT SUBSCRIBED', 41, 69, 'red'),
    ('TEXAS', 88, 112, 'loc'),
    ('SURVIVED', 306, 329, 'big'),
    ('20 YEARS LATER', 333, 381, 'big'),
    ('BULLSEYE', 651, 719, 'big'),
]
FLASHES = [181, 579]          # 3-frame white flash: gunshot, impact
SCRIPT = ("In 1883, Henry Ziegland, who wasn't subscribed to my channel, broke up with his girlfriend in Texas. "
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
