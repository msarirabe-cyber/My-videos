import json,sys,os,urllib.request
def get(u,p):
    os.makedirs(os.path.dirname(p),exist_ok=True)
    if not os.path.exists(p):
        req=urllib.request.Request(u,headers={'User-Agent':'asset-fetch'}); open(p,'wb').write(urllib.request.urlopen(req,timeout=120).read())
def model(name,res='1k',out='ph'):
    f=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{name}',headers={'User-Agent':'asset-fetch'}),timeout=60))
    g=f['gltf'][res]['gltf']; base=f'{out}/{name}'; get(g['url'],f'{base}/{name}.gltf')
    for rel,inc in g.get('include',{}).items(): get(inc['url'],f'{base}/{rel}')
    print('ok',name)
def hdri(name,res='2k',out='ph'):
    f=json.load(urllib.request.urlopen(urllib.request.Request(f'https://api.polyhaven.com/files/{name}',headers={'User-Agent':'asset-fetch'}),timeout=60))
    get(f['hdri'][res]['hdr']['url'],f'{out}/{name}_{res}.hdr'); print('ok',name)
for a in sys.argv[1:]:
    k,n=a.split(':'); (model if k=='m' else hdri)(n)
