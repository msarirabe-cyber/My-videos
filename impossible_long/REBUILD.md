# Rebuilding the impossible things final (v3)

Everything the final needs is in the project files plus this branch (claude/impossible-long):
- Frames: /mnt/project-files/impossible_long/chunks/ (95 chunks, first pass), then chunks_cam/ (4), chunks_v2/ (17) and
  chunks_v3/ (32) on top, in that order (later folders replace earlier chunks with the same first frame).
- Red line/arrow positions: impossible_long/il_points_v3.json (made by il_points.py from the v3 scene; matches chunks_v3's camera).
- Subtitles: impossible_long/il_words.json. Sound: impossible_long/audio/voice.mp3 + make_audio.py (SFX and music made in code).

Needs: bpy venv at /root/bvenv (bpy==4.2.0 numpy pillow scipy), ffmpeg, the repo at /home/user/My-videos, about 6 GB of /tmp.

    cd /home/user/My-videos && OUT=/tmp/impossible_long_final_v3_big.mp4 bash impossible_long/scripts/finish.sh
    ffmpeg -y -loglevel error -i /tmp/impossible_long_final_v3_big.mp4 -c:v libx264 -preset slow -crf 21 -pix_fmt yuv420p \
      -movflags +faststart -c:a copy /tmp/impossible_long_final_v3.mp4

About 20 minutes. Result: 1920x1080, 24 fps, 1,897 frames, 79.04 s, about 50 MB, -9 LUFS. Copy it to
/mnt/project-files/impossible_long/ only after the old replaced chunks have been deleted (needs Solo's yes; storage is full).
