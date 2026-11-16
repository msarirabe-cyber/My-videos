"""Edit timing of the Norton Short (24 fps). Scene boundaries from silencedetect + forced word alignment
(norton_short/words.json); they match the PROMPT's times to within 0.1 s."""
FPS = 24
VOICE = 'norton_short/norton_voice.mp3'
VOICE_LEN = 44.28
TOTAL_FRAMES = 1099                   # 44.28 s voice + 1.5 s tail = 45.78 s
SHOTS = {
    'A': (0, 109),      # 0.00-4.58  1880 funeral crowd, crane up
    'B': (110, 222),    # 4.58-9.30  1859 street, Norton walks
    'C': (223, 322),    # 9.30-13.45 waterfront, rice, price crash
    'DE': (323, 464),   # 13.45-19.35 mirror: determined -> match cut to the emperor uniform
    'F1': (465, 509),   # 19.35-21.25 quill writes the proclamation
    'F2': (510, 534),   # 21.25-22.30 printing press slams, paper flies
    'G': (535, 639),    # 22.30-26.65 inspecting the city
    'H1': (640, 682),   # 26.65-28.45 banknotes close-up
    'H2': (683, 731),   # 28.45-30.50 shop counter
    'I1': (732, 786),   # 30.50-32.75 arrested
    'I2': (787, 823),   # 32.79-34.35 the city gets mad
    'J1': (824, 864),   # 34.35-36.05 police station: unlocked, let go
    'J2': (865, 924),   # 36.05-38.55 officers salute
    'K': (925, 994),    # 38.55-41.45 orders a bridge across the bay
    'L1': (995, 1028),  # 41.45-42.85 everyone laughed
    'L2': (1029, 1098), # 42.85-45.78 present day: the bridge
}
CUTS = [110, 223, 323, 465, 510, 535, 640, 683, 732, 787, 824, 865, 925, 995, 1029]
POPUPS = [  # (text, first, last, style)
    ('1880', 18, 54, 'big'),
    ('THE EMPEROR?', 70, 108, 'big'),
    ('1859', 117, 160, 'big'),
    ('SAN FRANCISCO', 196, 222, 'loc'),
    ('BROKE', 302, 322, 'red'),
    ('EMPEROR NORTON I', 412, 464, 'gold'),
    ('OUTRAGE!', 782, 823, 'red'),
    ('1936', 1050, 1098, 'loc'),
]
FLASHES = []
SCRIPT = ("Thousands of people showed up to bury the Emperor of the United States. "
          "In 1859, Joshua Norton was a businessman in San Francisco. "
          "One day, he made a bad bet on rice... and lost everything. "
          "So he did the only reasonable thing. "
          "He declared himself Emperor of the United States. "
          "He wrote about it to a newspaper... and they printed it. "
          "He wore a fancy military uniform, walked the streets inspecting the city... "
          "and printed his own money. Some shops actually accepted it. "
          "When a police officer later arrested him, the city got mad. "
          "The police chief let him go, and officers started saluting him on the street. "
          "He even ordered a bridge built across the bay. "
          "Everyone laughed... until they built it.")
MUSIC = 'piano'
OVERLAYS = [('bridgeline', 945, 994)]
