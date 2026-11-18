"""Shared timing (seconds, from the Whisper-verified voice track)."""
FPS = 30
TOTAL = 48.5

# pop-ups: (t_in, t_out, text, colour, size, style)
POPUPS = [
    (1.10, 2.55, '$8,000,000', (60, 220, 90), 150, 'crash'),
    (3.05, 4.15, 'SIMPLE TRICK', (255, 214, 0), 120, 'crash'),
    (6.62, 7.30, 'PROBLEM', (255, 60, 50), 140, 'crash'),
    (10.25, 11.40, 'EMPTY!', (255, 60, 50), 170, 'crash'),
    (14.30, 16.10, 'FANCY ENGINEERS', (255, 255, 255), 100, 'crash'),
    (21.35, 23.00, 'ALARM!', (255, 40, 40), 170, 'shake'),
    (23.40, 25.55, '0', (60, 230, 90), 420, 'crash'),
    (23.40, 25.55, 'EMPTY BOXES', (60, 230, 90), 90, 'crash_low'),
    (25.65, 27.40, 'A FEW WEEKS LATER', (255, 255, 255), 90, 'fade'),
    (30.40, 30.95, '0', (255, 40, 40), 520, 'crash'),
    (46.30, 48.50, '$20 FAN', (60, 220, 255), 120, 'crash'),
    (46.60, 48.50, 'vs', (255, 255, 255), 80, 'crash_mid'),
    (46.90, 48.50, '$8,000,000', (255, 80, 60), 120, 'crash_low2'),
]
# money counter in scene F: (t0, t1, from, to)
COUNTER = (16.3, 18.4, 1_000_000, 8_000_000)
# cartoon noodle/brain icon in M
NOODLE = (45.9, 48.5)

# sound effects: (time, kind, gain)
SFX = [
    (0.0, 'belt_on', 1.0), (1.10, 'boom', 0.9), (2.35, 'wink', 0.8), (2.47, 'whoosh', 0.8), (2.65, 'fan_on', 0.7),
    (3.05, 'pop', 0.8), (4.03, 'whoosh', 0.9), (4.2, 'wind', 0.6), (6.62, 'boom', 0.8),
    (7.3, 'robots', 0.8), (10.25, 'dundun', 1.0), (11.4, 'phone', 0.9), (13.55, 'snap', 1.0),
    (14.3, 'pop', 0.7), (16.3, 'cash', 1.0), (18.5, 'sparks', 0.8), (19.2, 'laser', 0.8),
    (21.3, 'siren', 1.0), (21.35, 'boom', 0.8), (23.4, 'ding', 0.9), (25.65, 'whoosh', 0.6),
    (30.40, 'spit', 1.0), (30.9, 'steps', 1.0), (33.1, 'fan_on', 0.9), (36.1, 'pop', 0.7),
    (38.0, 'siren', 0.9), (41.3, 'fan_on', 0.9), (42.4, 'whoosh', 1.0), (43.2, 'thud', 0.8),
    (46.2, 'ding', 1.0), (46.3, 'pop', 0.8),
]
# where the conveyor hum is audible (factory scenes)
HUM = [(0.0, 4.2), (5.8, 11.4), (13.5, 16.15), (18.5, 23.0), (30.9, 48.5)]
