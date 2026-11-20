import json,urllib.request,os,sys
H={'User-Agent':'video-tool/1.0'}
def get(u): return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=H)))
def dl(u,p):
    open(p,'wb').write(urllib.request.urlopen(urllib.request.Request(u,headers=H)).read())
for a in sys.argv[1:]:
    kind='gltf'
    f=get(f'https://api.polyhaven.com/files/{a}')
    if 'gltf' in f:
        g=f['gltf']['1k']['gltf']
        os.makedirs(a,exist_ok=True)
        dl(g['url'],f'{a}/{a}.gltf')
        for rel,v in g['include'].items():
            os.makedirs(os.path.dirname(f'{a}/{rel}'),exist_ok=True)
            dl(v['url'],f'{a}/{rel}')
        print('model',a)
    elif 'hdri' in f:
        u=f['hdri']['2k']['hdr']['url']; dl(u,f'{a}.hdr'); print('hdri',a)
    else:
        os.makedirs(a,exist_ok=True)
        for m in ('Diffuse','nor_gl','Rough','arm'):
            if m in f:
                u=f[m]['1k']['jpg']['url'] if 'jpg' in f[m]['1k'] else f[m]['1k']['png']['url']
                dl(u,f'{a}/{m}.'+u.split('.')[-1])
        print('tex',a)
