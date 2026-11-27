"""word-timed beats (Whisper, words.json). Blender frame = round(t*30) + 1. Video = 588 frames (19.6 s)."""
def fr(t):
    return int(round(t * 30)) + 1

NF = 588
# beats
WEED = fr(1.36)        # "weed"
TEXTS = fr(2.44)       # "texts a buyer"
BUYER = fr(2.88)
POLICE = fr(4.88)      # "police officer"
OFFICER2 = fr(6.30)    # "the officer texts back"
SURE = fr(7.70)        # "Sure"
MEET = fr(8.48)        # "let's meet"
IDIOT_UP = fr(9.42)    # "the idiot shows up"
POUND = fr(11.38)      # "pound of weed"
DETECTIVES = fr(12.88) # "the detectives were waiting"
SEARCH = fr(14.34)     # "they search his house"
FIND = fr(15.58)       # "and find another pound"
POUND2 = fr(16.22)
ARREST = fr(17.12)     # "they then arrested the idiot"
# joins
J1 = 111               # room -> office (through the phone screens): last room frame 110
J2 = 253               # office -> room (through the screens): last office frame 252
CUT1 = 274             # CUT to the parking lot (frame 274 = 9.1 s)
CUT2 = 430             # CUT to his house (14.3 s)
WIPE = 512             # house -> arrest outside: foreground wipe (17.03 s)
