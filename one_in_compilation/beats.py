P='/mnt/project-files/'
BEATS=[ # name, file, start, end, voice_start, voice_end (source times)
 ('blue eyes 1 in 10','blue_eyes_short/blue_eyes_final_v3_1.2x.mp4',0.00,2.22,0.02,2.04),
 ('tongue 1 in 10','ring_finger_short/ring_finger_final_v5.mp4',0.00,2.95,0.01,2.75),
 ('hazel 1 in 20','hazel_eyes_short/hazel_eyes_final_v2.mp4',0.00,2.70,0.01,2.46),
 ('three nipples 1 in 1000 + subscribed 1 in 3 million','ring_finger_short/ring_finger_final_v5.mp4',10.95,16.97,10.98,16.77),
 ('left palm on left shoulder','rare_eyes_short/rare_eyes_final_v2.mp4',14.76,19.55,14.78,19.23),
 ('ring finger lift','ring_finger_short/ring_finger_final_v5.mp4',16.98,22.80,17.17,22.49),
 ('hum with nose pinched (end)','hazel_eyes_short/hazel_eyes_final_v2.mp4',12.77,17.76,12.81,16.26),
]
# video starts later than the sound on these beats, so a number from the source's previous line
# doesn't show in the join; the first clean frame is held under the dissolve (index: video start)
VSTART={3:10.99, 4:14.95, 6:12.92}
