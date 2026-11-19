# Video projects (made with Claude)

Everything here is drawn and animated with Python code (Pillow + NumPy), music and sound effects are generated with NumPy, and videos are put together with ffmpeg.

## Setup (run once per session)
pip install pillow numpy
ffmpeg must be installed (apt-get install -y ffmpeg if missing).

## Projects
- last_donut_3d/  : 10s vertical 3D story, glossy vinyl-toy style.
  eng3d.py = small 3D engine (meshes, camera, lighting). donut3d.py = characters, world, camera shots.
  Render frames:  python donut3d.py      (writes framesD3/)
  Sound:          python donut_audio3d.py (writes donut3d.wav)
  Video:          ffmpeg -framerate 30 -i framesD3/%04d.jpg -i donut3d.wav -vf scale=1080:1920 -c:v libx264 -pix_fmt yuv420p -shortest the_last_donut_vinyl.mp4
- realistic_model/ : realistic-proportion 3D model (still image).  python realistic.py 1080 1920 out.png
- sam_vs_max/ : money Short (flat cartoon). Needs the ElevenLabs voiceover mp3 placed in the folder.
- i_disappeared/ : dark motivational film + vertical Short (char.py = character rig, vf.py = long video, vshort.py = Short).

## Notes for Claude Code
- Renders save one image per frame so they can resume; nothing needs to finish in one go.
- Keep all characters and stories original. Output vertical 1080x1920 for Shorts.
- Put finished videos in an outputs/ folder and commit them so they can be downloaded from GitHub.
