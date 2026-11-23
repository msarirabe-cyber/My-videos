"""download Poly Haven (CC0) models / textures / HDRIs into assets/polyhaven/"""
import json, os, sys, urllib.request
opener = urllib.request.build_opener(); opener.addheaders = [("User-Agent", "video-asset-fetch/1.0")]; urllib.request.install_opener(opener)
ROOT = os.path.join(os.path.dirname(__file__), '..', '..', 'assets', 'polyhaven')
def get(url, dst):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    if not os.path.exists(dst):
        urllib.request.urlretrieve(url, dst)
def model(aid, res='1k'):
    f = json.load(urllib.request.urlopen(f'https://api.polyhaven.com/files/{aid}'))['gltf'][res]['gltf']
    d = os.path.join(ROOT, 'models', aid)
    get(f['url'], os.path.join(d, os.path.basename(f['url'])))
    for rel, inc in f.get('include', {}).items():
        get(inc['url'], os.path.join(d, rel))
def texture(aid, res='1k'):
    f = json.load(urllib.request.urlopen(f'https://api.polyhaven.com/files/{aid}'))
    d = os.path.join(ROOT, 'textures', aid)
    for key, name in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough'), ('arm', 'arm')):
        if key in f and res in f[key]:
            u = f[key][res]['jpg']['url'] if 'jpg' in f[key][res] else f[key][res]['png']['url']
            get(u, os.path.join(d, f'{name}.' + u.rsplit('.', 1)[-1]))
def hdri(aid, res='2k'):
    f = json.load(urllib.request.urlopen(f'https://api.polyhaven.com/files/{aid}'))
    get(f['hdri'][res]['hdr']['url'], os.path.join(ROOT, 'hdris', aid + '.hdr'))
if __name__ == '__main__':
    kind = sys.argv[1]
    for a in sys.argv[2:]:
        try:
            {'model': model, 'texture': texture, 'hdri': hdri}[kind](a); print('ok', a)
        except Exception as e:
            print('FAIL', a, e)
