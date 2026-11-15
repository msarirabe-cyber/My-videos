"""Edit timing of the plane Short (24 fps), from the voice's measured pauses and word alignment."""
FPS = 24
VOICE = 'plane_short/plane_voice.mp3'
VOICE_LEN = 36.911
TOTAL_FRAMES = 922                    # 36.91 s voice + 1.5 s tail = 38.41 s
SHOTS = {
    'A': (0, 102),      # 0.00-4.30  1989 touchdown
    'B': (103, 225),    # 4.30-9.40  1954 take-off, above the clouds, map line
    'C': (226, 302),    # 9.40-12.60 over the ocean, vanishes
    'D': (303, 372),    # 12.60-15.55 no crash / no wreckage / nothing
    'E': (373, 508),    # 15.55-21.20 1989 tower, radar, the plane bursts out of the clouds and lands
    'F': (509, 566),    # 21.20-23.60 workers run to the doors
    'G': (567, 692),    # 23.60-28.85 inside: passengers... as skeletons
    'H': (693, 757),    # 28.85-31.55 the captain at the controls
    'I': (758, 921),    # 31.55-38.41 the newspaper, FAKE stamp, subscribe
}
CUTS = [103, 226, 303, 373, 509, 567, 693, 758]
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
