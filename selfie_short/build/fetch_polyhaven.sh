#!/bin/bash
# re-download the CC0 Poly Haven models/textures/sky used by this video into build/ph/
cd "$(dirname "$0")" && mkdir -p ph && cd ph
for a in metal_office_desk modern_arm_chair_01 office_notepads potted_plant_02 island_tree_01 drawer_cabinet mounted_fluorescent_lights clipboard; do
  [ -d $a ] && continue
  curl -s "https://api.polyhaven.com/files/$a" | python3 -c "
import json,sys
g=json.load(sys.stdin)['gltf']['1k']['gltf']; print(g['url'],'_')
for p,v in g['include'].items(): print(v['url'],p)" | while read u p; do mkdir -p $a/$(dirname "$p"); if [ "$p" = _ ]; then (cd $a; curl -s -O $u); else curl -s -o $a/$p $u; fi; done
done
for t in asphalt_02 concrete_floor_02 sparse_grass; do
  [ -d tex_$t ] && continue; mkdir -p tex_$t
  curl -s "https://api.polyhaven.com/files/$t" | python3 -c "
import json,sys
d=json.load(sys.stdin)
for k in ['Diffuse','nor_gl','Rough']: print(d[k]['1k']['jpg']['url'])" | (cd tex_$t; xargs -n1 curl -s -O)
done
[ -f sky.hdr ] || curl -s -o sky.hdr https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/2k/kloofendal_48d_partly_cloudy_puresky_2k.hdr
