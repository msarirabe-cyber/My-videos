import json,urllib.request,urllib.parse,time,re,sys
UA={"User-Agent":"VideoCredits/1.0 (personal project; contact via github msarirabe-cyber)"}
def api(params):
    u="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)
    for k in range(5):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
        except Exception as e: print("api retry",str(e)[:50]); time.sleep(20)
out=json.load(open(sys.argv[1])) if len(sys.argv)>3 else {}
for item in sys.argv[2].split(";;"):
    n,f=item.split("=>")
    r=api({"action":"query","format":"json","titles":f,"prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":"960"})
    pg=list(r["query"]["pages"].values())[0]; ii=pg["imageinfo"][0]; md=ii["extmetadata"]
    x={"file":pg["title"],"lic":md.get("LicenseShortName",{}).get("value",""),"artist":re.sub("<[^>]+>","",md.get("Artist",{}).get("value",""))[:150],"desc":ii["descriptionurl"],"w":ii["width"],"h":ii["height"]}
    u=ii.get("thumburl") or ii["url"]; d=None
    for k in range(5):
        try: d=urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=40).read();break
        except Exception as e: print("dl retry",n,str(e)[:50]); time.sleep(25)
    if d: fn="raw/"+n.replace(" ","_")+".jpg"; open(fn,"wb").write(d); x["local"]=fn; out[n]=x; print(n,"|",x["file"],"|",x["lic"],"|",x["artist"][:70])
    time.sleep(5)
json.dump(out,open(sys.argv[3] if len(sys.argv)>3 else sys.argv[1],"w"),indent=1)
