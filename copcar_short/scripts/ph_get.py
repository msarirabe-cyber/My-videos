"""Download Poly Haven (CC0) assets: python ph_get.py <outdir> model:<id>:<res> tex:<id>:<res> hdri:<id>:<res>"""
import json, os, sys, urllib.request
out = sys.argv[1]
_o = urllib.request.build_opener(); _o.addheaders = [('User-Agent', 'blender-asset-fetch/1.0')]
urllib.request.install_opener(_o)


def get(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path):
        urllib.request.urlretrieve(url, path)


for spec in sys.argv[2:]:
    kind, aid, res = spec.split(":")
    files = json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{aid}"))
    d = os.path.join(out, aid)
    if kind == "model":
        g = files["gltf"][res]["gltf"]
        get(g["url"], os.path.join(d, os.path.basename(g["url"])))
        for rel, f in g.get("include", {}).items():
            get(f["url"], os.path.join(d, rel))
    elif kind == "tex":
        for m in ("Diffuse", "nor_gl", "Rough", "Displacement", "AO"):
            if m in files and res in files[m]:
                f = files[m][res].get("jpg") or files[m][res].get("png")
                get(f["url"], os.path.join(d, os.path.basename(f["url"])))
    elif kind == "hdri":
        f = files["hdri"][res]["hdr"]
        get(f["url"], os.path.join(d, os.path.basename(f["url"])))
    print("ok", spec)
