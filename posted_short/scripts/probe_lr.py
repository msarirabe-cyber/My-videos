from lib import *
OUT = sys.argv[-1]
scn, cam = setup((800, 800))
sun(3.0)
e,new=import_usd(A+"buildings/living_room/Living_Room.usdz",0.01)
mn,mx=bounds(new); print('LR',mn.round(2),mx.round(2))
c=(mn+mx)/2
point('p',(c[0],c[1],2.6),300)
for i,(tx,ty) in enumerate([(1,0),(-1,0),(0,1),(0,-1)]):
    look(cam,(c[0],c[1],1.6),(c[0]+tx,c[1]+ty,1.3),lens=16); render(OUT+f'/lr{i}.png')
e2,new2=import_usd(A+"buildings/suburban_shabby_house/Suburban_shabby_house.usdz",0.01,loc=(30,0,0))
mn,mx=bounds(new2); print('H',mn.round(2),mx.round(2))
for i,(yaw) in enumerate([0,90,180,270]):
    y=math.radians(yaw); c=(mn+mx)/2
    look(cam,(c[0]+math.sin(y)*7,c[1]-math.cos(y)*7,1.6),(c[0],c[1],1.2),lens=24); render(OUT+f'/h{i}.png')
