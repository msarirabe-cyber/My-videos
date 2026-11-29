#!/bin/bash
# downloads the Poly Haven (CC0) files swing_short uses into ~/work/ph
set -e; mkdir -p ~/work/ph; cd ~/work/ph
for t in grass_path_2 aerial_grass_rock brown_mud_leaves_01 concrete_floor_worn_001 asphalt_02 forest_leaves_02; do for m in diff nor_gl rough; do
  [ -s ${t}_$m.jpg ] || curl -sf -o ${t}_$m.jpg "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/$t/${t}_${m}_2k.jpg" || echo "miss $t $m"; done; done
for h in kloofendal_48d_partly_cloudy_puresky evening_road_01_puresky; do
  [ -s $h.exr ] || curl -sf -o $h.exr "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/${h}_2k.exr" || echo "miss $h"; done
for a in bolt_cutters_01 street_lamp_01 street_lamp_02 painted_wooden_bench island_tree_01 island_tree_02 jacaranda_tree tree_small_02 multi_cleaner_5_litre plastic_bottle_gallon wooden_stool_02 folding_wooden_stool wooden_picnic_table fir_tree_01; do
  [ -s $a/$a.gltf ] && continue
  curl -s "https://api.polyhaven.com/files/$a" > $a.json
python3 - $a <<'PY'
import json,sys,os,urllib.request
a=sys.argv[1]; d=json.load(open(a+'.json')); g=d['gltf']['1k']['gltf']; os.makedirs(a,exist_ok=True)
urllib.request.urlretrieve(g['url'],f"{a}/{a}.gltf")
for p,v in g['include'].items():
    os.makedirs(os.path.dirname(f"{a}/{p}"),exist_ok=True); urllib.request.urlretrieve(v['url'],f"{a}/{p}")
PY
done; echo ph ok
