import json, sys, os, urllib.request
OUT=sys.argv[1]
def get(u): 
    with urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'video-asset-fetcher/1.0'}), timeout=120) as r: return r.read()
def save(u, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    if not os.path.exists(p): open(p,'wb').write(get(u))
models=['CashRegister_01','wooden_display_shelves_01','Shelf_01','cardboard_box_01','clipboard','cross_pein_hammer','wall_clock','potted_plant_01','potted_plant_02','shrub_01','shrub_02','shrub_03','street_lamp_01','fire_hydrant','large_iron_gate','modern_wooden_cabinet','vintage_cabinet_01','wooden_crate_01','planter_box_01','digital_wrist_watch','metal_trash_can','modular_street_seating']
textures=['white_stucco','sparse_grass','patterned_concrete_pavers','wood_floor','painted_plaster_wall','clean_asphalt','concrete_pavers','marble_01']
for m in models:
    f=json.loads(get(f'https://api.polyhaven.com/files/{m}'))
    g=f['gltf']['1k']['gltf']; d=f'{OUT}/models/{m}'
    save(g['url'], f'{d}/{m}.gltf')
    for rel,inc in g.get('include',{}).items(): save(inc['url'], f'{d}/{rel}')
    print('model',m,flush=True)
for t in textures:
    f=json.loads(get(f'https://api.polyhaven.com/files/{t}'))
    for mp in ('Diffuse','nor_gl','Rough'):
        if mp in f: save(f[mp]['1k']['jpg']['url'], f'{OUT}/textures/{t}/{t}_{mp}.jpg')
    print('tex',t,flush=True)
for h in ['qwantani_noon_puresky']:
    f=json.loads(get(f'https://api.polyhaven.com/files/{h}'))
    save(f['hdri']['2k']['hdr']['url'], f'{OUT}/hdri/{h}_2k.hdr'); print('hdri',h)
