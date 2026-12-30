# 10-beat 1 in N compilation timed to Solo's Dec 30 recording (voice.mp3). Times: "new" = recording time;
# "src" = time in the source final video. Source line/pause times come from each Short's own voice file
# (pauses, lined up with the finals' audio); new times from the recording's pauses and syllable peaks.
P = '/mnt/project-files/'
RING = 'ring_finger_short/ring_finger_final_v5.mp4'; HAZEL = 'hazel_eyes_short/hazel_eyes_final_v2.mp4'
RARE = 'rare_eyes_short/rare_eyes_final_v2.mp4'
VOICE_END = 33.57; TAIL = 1.55
CUTS = [2.62, 5.765, 8.53, 11.48, 14.72, 17.71, 21.445, 25.81, 29.82]   # midpoints of the pauses between lines
BEATS = [
 dict(name='blue eyes 1 in 10', kind='final', src='blue_eyes_short/blue_eyes_final_v3_1.2x.mp4', fps=30,
      a_src=[0.02, 1.066, 2.045], a_new=[0.02, 1.30, 2.45], lim=(0.0, 2.30)),
 dict(name="tongue 'also' 1 in 10", kind='clean', src=RING, fps=26.4, match='tongue.json', mt0=0.0,
      a_src=[0.01, 2.746], a_new=[2.79, 5.57], lim=(0.0, 3.08),
      parts=[(2.79, 4.25, "If your tongue can touch your nose"), (4.38, 5.57, "you're also one in ten")],
      caps=["IF YOUR TONGUE", "CAN TOUCH", "YOUR NOSE", "YOU'RE ALSO", "ONE IN TEN"]),
 dict(name='hazel 1 in 20', kind='final', src=HAZEL, fps=26.4,
      a_src=[0.01, 1.228, 2.465], a_new=[5.96, 7.255, 8.25], lim=(0.0, 2.74)),
 dict(name='three nipples 1 in 1000', kind='final', src=RING, fps=26.4,
      a_src=[10.983, 12.12, 13.355], a_new=[8.62, 9.885, 11.27], lim=(10.97, 13.70)),
 dict(name='six feet tall 1 in 9000', kind='final', src='six_million_short/six_million_final_v2.mp4', fps=26.4,
      a_src=[3.827, 5.06, 6.309], a_new=[11.69, 12.85, 14.40], lim=(3.65, 6.58)),
 dict(name='red hair 1 in 70,000', kind='final', src=HAZEL, fps=26.4,
      a_src=[5.765, 7.26, 8.901], a_new=[14.82, 15.86, 17.50], lim=(5.72, 9.20)),
 dict(name='subscribed 1 in 3 million', kind='final', src=RING, fps=26.4,
      a_src=[13.755, 15.19, 16.774], a_new=[17.92, 19.455, 21.23], lim=(13.60, 16.95)),
 dict(name='left palm on left shoulder', kind='clean', src=RARE, fps=26.4, match='palm.json', mt0=14.9,
      a_src=[15.20, 19.228], a_new=[21.66, 25.60], lim=(15.02, 20.68),
      parts=[(21.66, 23.47, "If you can put your left palm on your left shoulder")],
      fixed=[(23.60, "you're"), (23.90, "extremely"), (24.62, "rare")],
      caps=["IF YOU CAN", "PUT YOUR", "LEFT PALM", "ON YOUR LEFT", "SHOULDER", "YOU'RE", "EXTREMELY", "RARE"]),
 dict(name='ring finger lift', kind='clean', src=RING, fps=26.4, match='ring.json', mt0=16.98,
      a_src=[18.25, 21.25, 21.62, 22.018, 22.492], a_new=[26.02, 27.45, 28.09, 28.91, 29.64], lim=(18.20, 23.97),
      parts=[(26.02, 27.78, "If you can lift your ring finger like this"), (28.09, 29.64, "you probably aren't human")],
      caps=["IF YOU CAN", "LIFT YOUR", "RING FINGER", "LIKE THIS", "YOU PROBABLY", "AREN'T / HUMAN"],
      redx=('ring_finger_short_xpos_v4.json', "aren't", 499)),
 dict(name='hum with nose pinched (end)', kind='clean', src=HAZEL, fps=26.4, match='hum.json', mt0=12.77,
      a_src=[13.02, 16.255], a_new=[30.00, 33.57], lim=(12.95, 17.76),
      parts=[(30.00, 31.66, "And if you can hum with your nose pinched"), (32.10, 33.57, "you're definitely not human")],
      caps=["AND IF YOU", "CAN HUM", "WITH YOUR", "NOSE / PINCHED", "YOU'RE / DEFINITELY", "NOT HUMAN"],
      redx=('hazel_xpos.json', 'not', 389)),
]
SYL = {"if":1,"your":1,"tongue":1,"can":1,"touch":1,"nose":1,"you're":1,"also":2,"one":1,"in":1,"ten":1,"you":1,"put":1,
       "left":1,"palm":1,"on":1,"shoulder":2,"extremely":3,"rare":1,"lift":1,"ring":1,"finger":2,"like":1,"this":1,
       "probably":3,"aren't":1,"human":2,"and":1,"hum":1,"with":1,"pinched":1,"definitely":4,"not":1}
