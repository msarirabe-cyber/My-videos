"""download Poly Haven CC0 textures / hdri / models into build/tex (run with plain python3)"""
import json, os, sys, urllib.request
TEX = os.path.join(os.path.dirname(__file__), '..', 'build', 'tex')
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "video-asset-fetch/1.0"})
    return urllib.request.urlopen(req, timeout=120).read()
def tex(aid, res='1k'):
    d = os.path.join(TEX, aid); os.makedirs(d, exist_ok=True)
    f = json.loads(get('https://api.polyhaven.com/files/' + aid))
    for kind in ['Diffuse', 'Rough', 'nor_gl']:
        if kind in f:
            u = f[kind][res]['jpg']['url']; out = os.path.join(d, os.path.basename(u))
            if not os.path.exists(out): open(out, 'wb').write(get(u))
    print('ok', aid)
def hdri(aid, res='2k'):
    d = os.path.join(TEX, 'hdri'); os.makedirs(d, exist_ok=True)
    f = json.loads(get('https://api.polyhaven.com/files/' + aid))
    u = f['hdri'][res]['hdr']['url']; out = os.path.join(d, aid + '.hdr')
    if not os.path.exists(out): open(out, 'wb').write(get(u))
    print('ok', aid)
def model(aid, res='1k'):
    d = os.path.join(TEX, 'models', aid); os.makedirs(d, exist_ok=True)
    f = json.loads(get('https://api.polyhaven.com/files/' + aid))
    g = f['gltf'][res]['gltf']
    open(os.path.join(d, aid + '.gltf'), 'wb').write(get(g['url']))
    for rel, inc in g.get('include', {}).items():
        p = os.path.join(d, rel); os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, 'wb').write(get(inc['url']))
    print('ok', aid)
if __name__ == '__main__':
    for a in sys.argv[1:]:
        k, n = a.split(':')
        {'tex': tex, 'hdri': hdri, 'model': model}[k](n)
