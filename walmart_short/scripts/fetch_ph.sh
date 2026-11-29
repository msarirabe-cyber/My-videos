#!/bin/bash
# downloads the Poly Haven (CC0) files the store uses into ~/work/ph
set -e; mkdir -p ~/work/ph; cd ~/work/ph
for t in large_grey_tiles box_profile_metal_sheet grey_plaster; do for m in diff nor_gl rough; do
  curl -sf -o ${t}_$m.jpg "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/$t/${t}_${m}_2k.jpg"; done; done
for a in steel_frame_shelves_02; do curl -s "https://api.polyhaven.com/files/$a" > $a.json
python3 - $a <<'PY'
import json,sys,os,urllib.request
a=sys.argv[1]; d=json.load(open(a+'.json')); g=d['gltf']['1k']['gltf']; os.makedirs(a,exist_ok=True)
urllib.request.urlretrieve(g['url'],f"{a}/{a}.gltf")
for p,v in g['include'].items():
    os.makedirs(os.path.dirname(f"{a}/{p}"),exist_ok=True); urllib.request.urlretrieve(v['url'],f"{a}/{p}")
PY
done; echo ph ok
