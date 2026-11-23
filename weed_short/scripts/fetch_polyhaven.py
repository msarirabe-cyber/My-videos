"""Download the CC0 Poly Haven assets used by this video into weed_short/polyhaven (+ HDRIs into weed_short/hdri).
Usage: python3 fetch_polyhaven.py metal_office_desk desk_lamp_arm_01 drawer_cabinet tree_small_02 island_tree_01 street_lamp_01 asphalt_02 grass_ground concrete_pavement
HDRIs: kloofendal_48d_partly_cloudy_puresky (sky.hdr), suburban_parking_area (street.hdr), 2k."""
import json,urllib.request,os,sys
o=urllib.request.build_opener();o.addheaders=[("User-Agent","asset-fetch/1.0")];urllib.request.install_opener(o)
def get(u): return json.load(urllib.request.urlopen(u))
for aid in sys.argv[1:]:
    f=get(f'https://api.polyhaven.com/files/{aid}')
    os.makedirs(aid,exist_ok=True)
    if 'gltf' in f:
        g=f['gltf']['1k']['gltf']
        urllib.request.urlretrieve(g['url'],f'{aid}/{aid}.gltf')
        for rel,v in g['include'].items():
            os.makedirs(os.path.join(aid,os.path.dirname(rel)),exist_ok=True); urllib.request.urlretrieve(v['url'],os.path.join(aid,rel))
    else:
        for m in ['Diffuse','nor_gl','Rough','AO','Displacement']:
            if m in f:
                d=f[m]['1k'].get('jpg') or f[m]['1k'].get('png'); ext=d['url'].split('.')[-1]
                urllib.request.urlretrieve(d['url'],f'{aid}/{m}.{ext}')
    print(aid,'ok')
