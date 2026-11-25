"""Download Poly Haven (CC0) models (glTF 1k) and textures into invisible_short/polyhaven/."""
import json, os, sys, urllib.request
UA = {'User-Agent': 'Mozilla/5.0 (asset-fetch)'}
def _open(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers=UA))
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'polyhaven')
def get(url, path):
    if os.path.exists(path): return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, 'wb').write(_open(url).read())
def files(aid):
    return json.load(_open(f'https://api.polyhaven.com/files/{aid}'))
def model(aid, res='1k'):
    f = files(aid)['gltf'][res]['gltf']
    get(f['url'], os.path.join(OUT, aid, os.path.basename(f['url'])))
    for rel, inc in f.get('include', {}).items():
        get(inc['url'], os.path.join(OUT, aid, rel))
def texture(aid, res='1k', maps=('Diffuse', 'nor_gl', 'Rough')):
    f = files(aid)
    for m in maps:
        if m in f and res in f[m]:
            u = f[m][res]['jpg']['url'] if 'jpg' in f[m][res] else f[m][res]['png']['url']
            get(u, os.path.join(OUT, 'tex', aid, os.path.basename(u)))
if __name__ == '__main__':
    for a in sys.argv[1:]:
        kind, aid = a.split(':')
        try:
            (model if kind == 'm' else texture)(aid); print('ok', aid)
        except Exception as e:
            print('FAIL', aid, e)
