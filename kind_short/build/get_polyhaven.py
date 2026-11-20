"""download Poly Haven (CC0) models as glTF + 1k textures into assets/polyhaven/<id>/"""
import json, os, sys, urllib.request
OUT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'polyhaven')
def get(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0'})
    return urllib.request.urlopen(req, timeout=120).read()
for a in sys.argv[1:]:
    d = os.path.join(OUT, a)
    if os.path.exists(os.path.join(d, a + '.gltf')): print('have', a); continue
    f = json.loads(get('https://api.polyhaven.com/files/' + a))
    g = f['gltf']['1k']['gltf']
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, a + '.gltf'), 'wb').write(get(g['url']))
    tot = 0
    for rel, inc in g.get('include', {}).items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        b = get(inc['url']); tot += len(b); open(p, 'wb').write(b)
    print('got', a, tot // 1024, 'KB')
