# 1 in N compilation (cut from finished Shorts)

Rebuild: `python3 one_in_compilation/build.py /tmp/one_in_compilation.mp4` (needs ffmpeg and the finals in /mnt/project-files).
beats.py lists each beat: source final, cut in/out, and the voice line's in/out (from the voice files' pauses, lined up
with the finals' audio; caption changes checked frame by frame). Joins: 5-frame dissolve; the outgoing beat's sound fades
over the same 5 frames, the incoming voice starts at full level. Each beat gain-matched to -8.5 LUFS, limiter at -1.4 dBFS.
Output 1080x1920, 30 fps (26.4 fps sources get repeated frames).

Order (Solo's script): blue eyes 1/10, tongue 1/10, hazel 1/20, [over six feet 1/25, red hair 1/50: missing, see below],
three nipples 1/1000 + subscribed 1/3 million, left palm on left shoulder, ring finger lift, hum with nose pinched (end).

Missing: over six feet and red hair exist only in rare_traits_long (16:9), and those two lines have no voice there
(captions only, "taller than six feet" and "you're also one in fifty"). They need two recorded lines.
