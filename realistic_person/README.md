# Realistic person (Blender)

A realistic 3D man built in Blender with Python, rendered with Cycles.

- **Body:** MakeHuman's CC0 base mesh with the young-male shape applied, posed with the MakeHuman skeleton (arms lowered).
- **Skin:** random-walk subsurface scattering, colour variation (flushed cheeks, nose and ears, lips, under-eyes), stubble shadow, and pore and wrinkle bump detail.
- **Eyes:** MakeHuman high-poly eyes with an iris texture and a clear, glossy cornea.
- **Hair:** about 140,000 strands generated one by one, plus eyebrows and upper and lower eyelashes, all with a hair shader.
- **Clothes:** a crew-neck cotton t-shirt.

Files in `outputs/`:
- `realistic_person.blend`: the model, ready to open in Blender 5.x.
- `realistic_person_portrait.png` and `realistic_person_threequarter.png`: 1080x1920 renders.

## Rebuild
```
pip install bpy==5.3.0          # Blender as a Python module (needs Python 3.13)
./fetch_assets.sh               # downloads the CC0 MakeHuman assets into ./mh
python build.py mh out final 200 portrait 1080 1920       # or: threequarter
```
Arguments: data dir, output dir, `clay` or `final`, samples, shot, width, height.
