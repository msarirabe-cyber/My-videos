import json, urllib.request, urllib.parse, urllib.error, time, sys, re
UA={"User-Agent":"VideoCredits/1.0 (personal project)"}
def get(url,params):
    u=url+"?"+urllib.parse.urlencode(params)
    for k in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(15*(k+1)); continue
            raise
ARTS=json.load(open(sys.argv[1]))
r=get("https://en.wikipedia.org/w/api.php",{"action":"query","format":"json","titles":"|".join(ARTS.values()),"prop":"images","imlimit":"max","redirects":1})
norm={}
for k in ("normalized","redirects"):
    for x in r["query"].get(k,[]): norm[x["from"]]=x["to"]
files={}
for pg in r["query"]["pages"].values():
    files[pg["title"]]=[i["title"] for i in pg.get("images",[]) if i["title"].lower().endswith((".jpg",".jpeg",".png"))]
allf=sorted({f for v in files.values() for f in v})
info={}
for i in range(0,len(allf),40):
    time.sleep(2)
    rr=get("https://commons.wikimedia.org/w/api.php",{"action":"query","format":"json","titles":"|".join(allf[i:i+40]),"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":"900"})
    nm={x["from"]:x["to"] for x in rr["query"].get("normalized",[])}
    for pg in rr["query"]["pages"].values():
        ii=pg.get("imageinfo")
        if ii:
            ii=ii[0];md=ii.get("extmetadata",{})
            info[pg["title"]]={"lic":md.get("LicenseShortName",{}).get("value",""),"url":ii.get("thumburl") or ii["url"],"desc":ii.get("descriptionurl"),
              "artist":re.sub("<[^>]+>","",md.get("Artist",{}).get("value",""))[:150],"w":ii["width"],"h":ii["height"]}
out={}
for name,art in ARTS.items():
    t=art
    while t in norm: t=norm[t]
    out[name]=[dict(file=f,**info[f]) for f in files.get(t,[]) if f in info]
    print(name,"|",[(x["file"][5:55],x["lic"]) for x in out[name]],flush=True)
json.dump(out,open(sys.argv[2],"w"),indent=1)
