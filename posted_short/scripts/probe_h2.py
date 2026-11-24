from lib import *
OUT = sys.argv[-1]
scn, cam = setup((800, 800)); sun(3.5)
e,new=import_usd(A+"buildings/suburban_shabby_house/Suburban_shabby_house.usdz",0.027)
fix_house_materials(new)
mn,mx=bounds(new); print('H',mn.round(2),mx.round(2))
c=(mn+mx)/2
for i,yaw in enumerate([0,90,180,270]):
    y=math.radians(yaw)
    look(cam,(c[0]+math.sin(y)*16,c[1]-math.cos(y)*16,2.0),(c[0],c[1],3),lens=24); render(OUT+f'/h{i}.png')
