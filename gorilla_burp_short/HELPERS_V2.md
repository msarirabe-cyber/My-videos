# Gorilla burp Short v2 - render helpers

Wait until `/mnt/project-files/gorilla_burp_short/build_v2/READY` exists (the main thread writes it).

Setup (once per machine, same as v1):

    python3.11 -m venv /tmp/bv && /tmp/bv/bin/pip install bpy==4.2.0

Run (your K: helper 1 -> K=2, helper 2 -> K=3):

    /tmp/bv/bin/python /mnt/project-files/gorilla_burp_short/build_v2/render_any.py K 3

It renders your third of the 350 frames first, then any other frame still missing (each claimed with a .lock file,
so nobody doubles up), into /mnt/project-files/gorilla_burp_short/frames_v2/fNNNN.png, and writes build_v2/DONE_ANY_K.
If your machine restarts, run the same command again: finished frames are skipped.
Report "done K" when it prints ALL DONE.

Pass 2 (later, only if the main thread asks): the phone shots get re-rendered with the finished video on the screen.
The main thread will delete those frames and write build_v2/READY2; then run the same command again.
