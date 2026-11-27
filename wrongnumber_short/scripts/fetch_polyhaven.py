"""download Poly Haven CC0 assets into tex/ (plain python3)
usage: python3 fetch_polyhaven.py hdri:NAME tex:NAME model:NAME"""
import json, os, sys, urllib.request
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'tex')
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "asset-fetch/1.0"}), timeout=120).read()
def hdri(a):
    f = json.loads(get('https://api.polyhaven.com/files/' + a)); out = os.path.join(TEX, a + '_1k.hdr')
    if not os.path.exists(out): open(out, 'wb').write(get(f['hdri']['1k']['hdr']['url']))
def tex(a):
    f = json.loads(get('https://api.polyhaven.com/files/' + a))
    for k, short in (('Diffuse', 'diff'), ('Rough', 'rough'), ('nor_gl', 'nor_gl')):
        if k in f:
            out = os.path.join(TEX, '%s_%s_1k.jpg' % (a, short))
            if not os.path.exists(out): open(out, 'wb').write(get(f[k]['1k']['jpg']['url']))
def model(a):
    d = os.path.join(TEX, 'models', a); os.makedirs(d, exist_ok=True)
    g = json.loads(get('https://api.polyhaven.com/files/' + a))['gltf']['1k']['gltf']
    open(os.path.join(d, a + '.gltf'), 'wb').write(get(g['url']))
    for rel, inc in g.get('include', {}).items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, 'wb').write(get(inc['url']))
for x in sys.argv[1:]:
    k, n = x.split(':'); {'hdri': hdri, 'tex': tex, 'model': model}[k](n); print('ok', x)
