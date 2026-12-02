import cv2, numpy as np, json, sys
D='/home/user/My-videos/assets/characters/psx/approved_faces/'
NAMES10=['neutral','blink','smile','big grin','scared','scream','shocked','sad','angry','eyes closed']
sheets={'walk':('sheet_bearded_man.jpg',[n for n in NAMES10 if n!='scared']),
 'girl':('sheet_blond_man.jpg',NAMES10),'man':('sheet_dark_hair_stubble_man.jpg',NAMES10),'hs':('sheet_young_man_red_jacket.jpg',NAMES10),'male02':('sheet_roommate_male_02.jpg',NAMES10)}
out={}
for k,(f,names) in sheets.items():
    im=cv2.imread(D+f); bg=np.median(im[:5].reshape(-1,3),0)
    d=np.abs(im.astype(int)-bg).sum(2)>40
    d=cv2.morphologyEx(d.astype(np.uint8),cv2.MORPH_OPEN,np.ones((3,3),np.uint8))
    n,lab,st,cen=cv2.connectedComponentsWithStats(d)
    boxes=[tuple(map(int,st[i][:4])) for i in range(1,n) if st[i][4]>3000 and st[i][3]>120]
    # merge overlapping boxes horizontally adjacent heads may touch -> split later
    boxes.sort(key=lambda b:(b[1]//150,b[0]))
    print(k,len(boxes),len(names),boxes)
    out[k]=(f,names,boxes)
json.dump(out,open('/tmp/claude-0/x/tiles/boxes.json','w'))
# split rows into heads
rows={'walk':[4,5],'girl':[4,5],'man':[5,5],'hs':[10],'male02':[5,5]}
final={}
for k,(f,names,boxes) in out.items():
    im=cv2.imread(D+f); bg=np.median(im[:5].reshape(-1,3),0)
    fg=(np.abs(im.astype(int)-bg).sum(2)>40)
    # row extents
    rb=[]
    ys=sorted(set(b[1]//150 for b in boxes))
    for r,cnt in zip(ys,rows[k]):
        bs=[b for b in boxes if b[1]//150==r]
        x0=min(b[0] for b in bs); x1=max(b[0]+b[2] for b in bs); y0=min(b[1] for b in bs); y1=max(b[1]+b[3] for b in bs)
        col=fg[y0:y1,x0:x1].sum(0).astype(float)
        cuts=[x0]
        w=(x1-x0)/cnt
        for i in range(1,cnt):
            e=int(i*w); lo=max(0,e-int(w*0.25)); hi=min(len(col)-1,e+int(w*0.25))
            cuts.append(x0+lo+int(np.argmin(col[lo:hi])))
        cuts.append(x1)
        for i in range(cnt): rb.append((cuts[i],y0,cuts[i+1]-cuts[i],y1-y0))
    if k=='girl': names=['neutral','blink','big grin','scared','scream','shocked','sad','angry','eyes closed']
    assert len(rb)==len(names),(k,len(rb))
    final[k]=(f,dict(zip(names,rb)))
    for n,(x,y,w,h) in zip(names,rb): cv2.imwrite(f'/tmp/claude-0/x/tiles/{k}_{n}.png',im[y:y+h,x:x+w])
json.dump(final,open('/tmp/claude-0/x/tiles/boxes.json','w'),indent=0)
print(final)
