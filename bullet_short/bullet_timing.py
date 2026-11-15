"""Edit timing of the bullet Short (24 fps). After review the video starts at "In 1883" (no bullet opening):
the voice is cut at 4.29 s (bullet_voice_from1883.mp3) and every scene moved 103 frames earlier.
Scene boundaries sit in the voice's measured pauses (silencedetect + forced word alignment)."""
FPS = 24
VOICE = 'bullet_short/bullet_voice_from1883.mp3'
WORDS = 'words_from1883.json'
VOICE_LEN = 32.51
TOTAL_FRAMES = 816                    # 32.51 s voice + 1.5 s tail = 34.0 s
SHOTS = {
    'BC': (0, 231),     # 0.00-9.66  farmhouse argument -> out of the window -> the brother (one continuous move)
    'D': (232, 301),    # 9.66-12.61 brother marches, shoots
    'E': (302, 393),    # 12.61-16.41 bullet grazes Henry, lodges in the tree
    'F': (394, 425),    # 16.41-17.76 Henry survived
    'G': (426, 502),    # 17.76-20.96 twenty years later, old Henry at the tree
    'H': (503, 585),    # 20.96-24.41 axe, then dynamite
    'I': (586, 705),    # 24.41-29.41 explosion, x-ray, bullet into Henry
    'J': (706, 815),    # 29.41-34.00 aftermath, bullet in the dirt
}
CUTS = [232, 302, 394, 426, 503, 586, 706]
POPUPS = [
    ('1883', 5, 57, 'big'),
    ('NOT SUBSCRIBED', 70, 112, 'red'),
    ('TEXAS', 151, 187, 'loc'),
    ('SURVIVED', 402, 425, 'big'),
    ('20 YEARS LATER', 429, 477, 'big'),
    ('BULLSEYE', 747, 815, 'big'),
]
FLASHES = [277, 675]          # 3-frame white flash: gunshot, impact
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
