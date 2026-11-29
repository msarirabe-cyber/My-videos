#!/bin/bash
# Poly Haven (CC0) textures, HDRI and models used by turkey_short -> ~/work/ph
set -e; mkdir -p ~/work/ph; cd ~/work/ph
for t in aerial_grass_rock concrete_floor_worn_001 plywood painted_plaster_wall asphalt_02; do for m in diff nor_gl rough; do
  [ -f ${t}_$m.jpg ] || curl -sf -o ${t}_$m.jpg "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/$t/${t}_${m}_2k.jpg" || echo "miss $t $m"; done; done
[ -f sky.exr ] || curl -sf -o sky.exr "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/kloofendal_48d_partly_cloudy_puresky_2k.exr"
for a in Shelf_01 metal_tool_chest cardboard_box_01 ladder_sectioned_01 WoodenTable_03 metal_trash_can metal_jerrycan_green garden_sprinkler_01 island_tree_01 shrub_01 shrub_02 Barrel_02 can_rusted cleaner_tin_01 drill_01 Drill_01; do
python3 - $a <<'PY' || echo "miss $a"
import json,sys,os,urllib.request
o=urllib.request.build_opener(); o.addheaders=[("User-Agent","curl/8.0")]; urllib.request.install_opener(o)
a=sys.argv[1]
if os.path.exists(f"{a}/{a}.gltf"): sys.exit(0)
d=json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{a}"))
g=d['gltf']['1k']['gltf']; os.makedirs(a,exist_ok=True)
urllib.request.urlretrieve(g['url'],f"{a}/{a}.gltf")
for p,v in g['include'].items():
    os.makedirs(os.path.dirname(f"{a}/{p}"),exist_ok=True); urllib.request.urlretrieve(v['url'],f"{a}/{p}")
PY
done; echo ph ok
