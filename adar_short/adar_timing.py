"""Edit timing of the Adar Short (24 fps). Scene boundaries from silencedetect + forced word alignment
(adar_short/words.json); they match the PROMPT's times to within 0.1 s."""
FPS = 24
VOICE = 'adar_short/adar_voice.mp3'
VOICE_LEN = 41.33
TOTAL_FRAMES = 1030                   # 41.33 s voice + 1.6 s tail = 42.92 s
SHOTS = {
    'A': (0, 82),       # 0.00-3.45  the race to the "13" banner
    'B1': (83, 110),    # 3.45-4.60  Boy 1 stops short, Boy 2 celebrates
    'B2': (111, 178),   # 4.60-7.45  month blocks: ADAR I drops in
    'C': (179, 254),    # 7.45-10.60 push in on ADAR I, RISHON = FIRST
    'D': (255, 335),    # 10.60-14.00 ADAR I page, day 21 blue, baby Boy 1
    'E': (336, 437),    # 14.00-18.25 glide to ADAR II, +11 days, day 2 orange, baby Boy 2
    'F': (438, 504),    # 18.25-21.05 both babies, OLDER arrow
    'G': (505, 523),    # 21.05-21.85 NO.
    'H': (524, 662),    # 21.85-27.60 regular year: pages merge into one ADAR, both marks on it
    'I': (663, 756),    # 27.60-31.55 day 2 then day 21
    'J1': (757, 837),   # 31.55-34.90 age bars fill to 13
    'J2': (838, 905),   # 34.90-37.75 the shul: Boy 2's bar mitzvah
    'K': (906, 1029),   # 37.75-42.92 both boys, subscribe
}
CUTS = [83, 111, 179, 255, 336, 438, 505, 524, 663, 757, 838, 906]
NOCUT_WHIP = [255, 524]               # continuous moves (the block opens into the page; the page wobble into the merge)
# key word moments (frames)
T_LEAP = 114; T_DROP = 146; T_ADAR2 = 163
T_RISHON = 205
T_DAY21 = 291; T_BABY1 = 297
T_ELEVEN = 341; T_DAY2 = 398; T_BABY2 = 400
T_OLDER = 464; T_SIMPLE = 480
T_NO = 509
T_MERGE0, T_MERGE1 = 542, 578; T_MARKS = 602
T_2ND = 690; T_21ST = 710
T_TEEN = 770
T_SUB = 948
POPUPS = [  # (text, first, last, style)
    ('LEAP YEAR', T_LEAP, 150, 'gold'),
    ('+1 MONTH', T_DROP + 2, 178, 'big'),
    ('BOY 1 BORN', 300, 335, 'blue'),
    ('BOY 2 BORN', 404, 437, 'orange'),
    ('SIMPLE, RIGHT?', T_SIMPLE, 504, 'loc'),
    ('NO.', T_NO, 523, 'slam'),
    ('REGULAR YEAR', 530, 566, 'loc'),
    ('ONLY ONE ADAR', 569, 600, 'gold'),
    ('SAME MONTH', 638, 662, 'big'),
    ('2ND', T_2ND, 709, 'orangebig'),
    ('21ST', 733, 756, 'bluebig'),
    ('BAR MITZVAH!', 851, 905, 'gold'),
    ('YOUNGER = FIRST', 886, 905, 'orange2'),
    ("YOU'RE SMART ENOUGH", T_SUB, 1029, 'loc'),
]
FLASHES = []
SCRIPT = ("The younger boy turned thirteen before the older boy did. "
          "You see, a Jewish leap year adds an extra month before Adar. "
          "It's called Adar Rishon, the first Adar. "
          "Boy one was born on the twenty-first of Adar One. "
          "Eleven days later, boy two was born on the second of Adar Two. "
          "So boy one is older. Simple, right? "
          "No. "
          "Because in a regular year, there's only one Adar... so both birthdays land in the same month. "
          "Boy two's is on the second. Boy one's is on the twenty-first. "
          "So when they turn thirteen, which is when a Jewish boy becomes a man... the younger one becomes a man first. "
          "If you followed that... you're smart enough to subscribe.")
MUSIC = 'playful'
OVERLAYS = [('labels', 2, 110), ('elevendays', T_ELEVEN, 396), ('olderarrow', T_OLDER, 504), ('togo', 862, 905), ('subscribe', T_SUB, 1029)]
