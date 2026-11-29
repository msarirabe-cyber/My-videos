# copcar_short - how to rebuild and render (any session)
1. `python3.11 -m venv ~/bvenv && ~/bvenv/bin/pip install bpy==4.2.0 numpy scipy` (download.blender.org is blocked; pip works)
2. Build the scene (deterministic, ~3 min): `cd copcar_short/scripts && ~/bvenv/bin/python scene.py -- --save /tmp/copcar.blend`
   (bpy segfaults at interpreter exit after saving - harmless; check the .blend exists)
3. Render frames: `~/bvenv/bin/python render_part.py -- /tmp/copcar.blend <outdir> <f0> <f1>` (720x1280, 16 spp)
4. Part 2 = frames 250-498 -> encode `ffmpeg -framerate 30 -start_number 250 -i <outdir>/f%04d.png -c:v libx264 -crf 14 -pix_fmt yuv420p parts/part2.mp4`
