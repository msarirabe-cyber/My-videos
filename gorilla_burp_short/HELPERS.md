# Gorilla burp Short - render helpers (K=2 and K=3)

Everything you need is in /mnt/project-files/gorilla_burp_short/build/ (shared folder). No repo checkout needed:
the scene is fully built and every texture is packed into final_scene.blend. Do NOT change the scene.

1. Wait until /mnt/project-files/gorilla_burp_short/build/READY exists.
2. Install Blender as a Python module (download.blender.org is blocked; pip works):
       python3.11 -m venv /tmp/bv && /tmp/bv/bin/pip install bpy==4.2.0
   (python3.11 must be used; bpy 4.2.0 needs it.)
3. Render your share (K is your helper number; the main thread renders K=1):
       cd /tmp && /tmp/bv/bin/python /mnt/project-files/gorilla_burp_short/build/render_part.py K 3
   It opens build/final_scene.blend, points the phone-screen image sequence at build/phone_seq/, and renders
   every frame f in 1..350 with (f-1) % 3 == K-1 (helper 2: frames 2,5,8,...; helper 3: frames 3,6,9,...),
   720x1280, Cycles 24 samples, to /mnt/project-files/gorilla_burp_short/frames/fNNNN.png. Frames that
   already exist are skipped, so it is safe to rerun after a restart. Run it in the foreground (one render at a
   time, no background tasks); it takes a while (~40-60 s per frame).
4. When it finishes it writes build/DONE_K. Then report "done K" with your frame count and seconds per frame.
If anything fails (missing file, crash), report the exact error instead of working around it.
