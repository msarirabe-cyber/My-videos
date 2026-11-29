import json, urllib.request, os, sys
op=urllib.request.build_opener(); op.addheaders=[("User-Agent","video-build-script/1.0")]; urllib.request.install_opener(op)
def files(a): return json.load(urllib.request.urlopen(f"https://api.polyhaven.com/files/{a}"))
def dl(url, out):
    os.makedirs(os.path.dirname(out) or '.', exist_ok=True)
    if not os.path.exists(out): urllib.request.urlretrieve(url, out)
    print("OK", out)
# HDRI
for h in ["bloem_field_sunrise"]:
    f=files(h); dl(f["hdri"]["2k"]["hdr"]["url"], f"{h}.hdr")
# models (gltf + includes)
for m in ["grass_medium_01","grass_medium_02","stone_01","namaqualand_stones_01"]:
    f=files(m)["gltf"]["1k"]["gltf"]; dl(f["url"], f"{m}/{m}.gltf")
    for rel,v in f.get("include",{}).items(): dl(v["url"], f"{m}/{rel}")
# ground texture
for t in ["aerial_grass_rock","dry_ground_rocks"]:
    try:
        f=files(t)
        for mp in ["Diffuse","nor_gl","Rough"]:
            if mp in f: dl(f[mp]["2k"]["jpg"]["url"], f"{t}/{t}_{mp}.jpg")
    except Exception as e: print("ERR",t,e)
