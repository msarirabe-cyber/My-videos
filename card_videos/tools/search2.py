import json, urllib.request, urllib.parse, urllib.error, time, re, sys
UA={"User-Agent":"VideoCredits/1.0 (personal project)"}
def get(params):
    u="https://commons.wikimedia.org/w/api.php?"+urllib.parse.urlencode(params)
    for k in range(6):
        try: return json.load(urllib.request.urlopen(urllib.request.Request(u,headers=UA),timeout=30))
        except urllib.error.HTTPError as e:
            if e.code==429: time.sleep(15*(k+1)); continue
            raise
Q={"Aliko Dangote":"Aliko Dangote","Prince Alwaleed bin Talal":"Alwaleed bin Talal","Shahid Khan":"Shahid Khan Jaguars","Sulaiman Al Habib":"Sulaiman Al Habib","Abdulla Al Futtaim":"Al Futtaim","Abdulla Al Ghurair":"Al Ghurair","Mohamed Mansour":"Mohamed Mansour Mansour Group","Issad Rebrab":"Issad Rebrab","Abdullah Al Rajhi":"Al Rajhi"}
out={}
for n,q in Q.items():
    time.sleep(6)
    r=get({"action":"query","format":"json","generator":"search","gsrsearch":q,"gsrnamespace":"6","gsrlimit":"12","prop":"imageinfo","iiprop":"url|extmetadata|size","iiurlwidth":"900"})
    res=[]
    for pg in (r.get("query",{}).get("pages",{}) or {}).values():
        ii=pg.get("imageinfo")
        if ii:
            ii=ii[0];md=ii.get("extmetadata",{})
            res.append({"file":pg["title"],"lic":md.get("LicenseShortName",{}).get("value",""),"url":ii.get("thumburl") or ii["url"],"desc":ii.get("descriptionurl"),"artist":re.sub("<[^>]+>","",md.get("Artist",{}).get("value",""))[:150],"w":ii["width"],"h":ii["height"]})
    out[n]=res; print(n,"|",[(x["file"][5:70],x["lic"]) for x in res],flush=True)
json.dump(out,open(sys.argv[1],"w"),indent=1)
