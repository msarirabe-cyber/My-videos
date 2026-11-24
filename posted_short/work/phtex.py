import json,sys,os,urllib.request
def get(u): return urllib.request.urlopen(urllib.request.Request(u,headers={"User-Agent":"Mozilla/5.0 (video-tool)"})).read()
for name in sys.argv[1:]:
    d=json.loads(get(f"https://api.polyhaven.com/files/{name}"))
    os.makedirs("tex",exist_ok=True)
    if 'hdri' in d:
        open(f"tex/{name}.hdr","wb").write(get(d['hdri']['2k']['hdr']['url'])); print("hdri",name); continue
    for k in ['Diffuse','nor_gl','Rough']:
        if k in d: open(f"tex/{name}_{k}.jpg","wb").write(get(d[k]['1k']['jpg']['url']))
    print("tex",name)
