import sys
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
take=sys.argv[1]; frames=[int(x) for x in sys.argv[2].split(',')]; chk=len(sys.argv)>3
sys.argv=['film.py',take,'none']
import film, film2, rutil
from PIL import Image
a,b=film.TAKES[take]; ctx=getattr(film2,"take_"+take)(a,b); s=ctx['scene']; s.render.resolution_x,s.render.resolution_y=film.RES
if chk:
    for tag,arm,r,obs in ctx['chars']: film.check_char(tag,arm,r,obs)
    for tag,darm,dm,d,f0,n in ctx['dogs']: print("DOG",tag,film.dog.check(darm,dm,f0,f0+n-1,contact=d.contact))
ims=[]
for f in frames:
    p=film.SCR+f"{take}_{f:04d}.png"; rutil.render(p,f); ims.append(Image.open(p))
W=Image.new('RGB',(film.RES[0]*len(ims),film.RES[1]))
for i,im in enumerate(ims): W.paste(im,(i*film.RES[0],0))
W.save(film.SCR+f"sheet_{take}.png")
