"""Edit timing of the plane Short (24 fps), from the voice's measured pauses and word alignment."""
FPS = 24
VOICE = 'plane_short/plane_voice.mp3'
VOICE_LEN = 36.911
TOTAL_FRAMES = 922                    # 36.91 s voice + 1.5 s tail = 38.41 s
SHOTS = {
    'A': (0, 102),      # 0.00-4.30  1989 touchdown
    'B1': (103, 160),   # 4.30-6.70  1954 take-off (whip up into B2)
    'B2': (161, 225),   # 6.70-9.40  above the clouds, map line Germany -> Brazil
    'C': (226, 302),    # 9.40-12.60 over the ocean, vanishes
    'D': (303, 372),    # 12.60-15.55 no crash / no wreckage / nothing
    'E1': (373, 420),   # 15.55-17.50 1989 tower: radar beeps, controller leans in, shocked
    'E2': (421, 508),   # 17.50-21.20 out the window: the plane bursts out of the clouds and lands (~20.4 s)
    'F': (509, 566),    # 21.20-23.60 workers run to the doors
    'G1': (567, 584),   # 23.60-24.35 the door swings open, camera flies in
    'G2': (585, 692),   # 24.35-28.85 down the aisle in slow motion; whip-around reveal: skeletons
    'H': (693, 757),    # 28.85-31.55 the captain at the controls
    'I': (758, 921),    # 31.55-38.41 the newspaper, FAKE stamp, subscribe
}
CUTS = [103, 161, 226, 303, 373, 421, 509, 567, 585, 693, 758]
POPUPS = [
    ('35 YEARS LATE', 60, 100, 'big'),
    ('1954', 108, 150, 'big'),
    ('NO WRECKAGE', 330, 356, 'red'),
    ('1989', 386, 430, 'big'),
    ('92', 664, 692, 'big'),
]
FLASHES = []
SCRIPT = ("The plane landed in Brazil... thirty-five years after it took off. "
          "In 1954, Santiago Flight 513 left Germany for Brazil. "
          "And somewhere over the ocean... it vanished. "
          "No crash. No wreckage. Nothing. "
          "Then, in 1989, the same plane suddenly appeared over Brazil... and landed. "
          "Airport workers ran up to the doors. "
          "Inside, all ninety-two passengers were still in their seats... as skeletons. "
          "Even the captain was still holding the controls. "
          "This story was made up... by a 1989 newspaper that wasn't subscribed to my channel.")
MUSIC = 'mystery'
OVERLAYS = [('map', 168, 223), ('crashx', 306, 330), ('radar', 350, 372), ('subscribe', 840, 921)]
