#!/bin/bash
# downloads the Poly Haven (CC0) files phone_short uses into ~/work/ph
set -e; mkdir -p ~/work/ph; cd ~/work/ph
for h in university_workshop white_studio_05 small_workshop; do
  [ -f ${h}_2k.hdr ] || curl -sf -o ${h}_2k.hdr "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/${h}_2k.hdr"; done
for t in concrete_floor_02 laminate_floor_02 brushed_concrete; do for m in diff nor_gl rough; do
  [ -f ${t}_$m.jpg ] || curl -sf -o ${t}_$m.jpg "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/$t/${t}_${m}_2k.jpg" || echo "miss $t $m"; done; done
for a in metal_office_desk desk_lamp_arm_01 bench_vice_01; do [ -d $a ] && continue; curl -s "https://api.polyhaven.com/files/$a" > $a.json
python3 - $a <<'PY'
import json,sys,os,urllib.request
a=sys.argv[1]; d=json.load(open(a+'.json')); g=d['gltf']['1k']['gltf']; os.makedirs(a,exist_ok=True)
urllib.request.urlretrieve(g['url'],f"{a}/{a}.gltf")
for p,v in g['include'].items():
    os.makedirs(os.path.dirname(f"{a}/{p}"),exist_ok=True); urllib.request.urlretrieve(v['url'],f"{a}/{p}")
PY
done; echo ph ok
