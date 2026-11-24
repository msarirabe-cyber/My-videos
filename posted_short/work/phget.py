import json,sys,os,urllib.request
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (video-tool)"})).read()
for name in sys.argv[1:]:
    d=json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    res='1k' if '1k' in d['gltf'] else list(d['gltf'])[0]
    g=d['gltf'][res]['gltf']
    os.makedirs(name,exist_ok=True)
    open(f"{name}/{name}.gltf","wb").write(get(g['url']))
    for rel,v in g.get('include',{}).items():
        p=f"{name}/{rel}"; os.makedirs(os.path.dirname(p),exist_ok=True); open(p,"wb").write(get(v['url']))
    print("ok",name,res)
