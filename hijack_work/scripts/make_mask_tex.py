from PIL import Image, ImageDraw, ImageFilter, ImageOps
import numpy as np
src=Image.open('hijack_short/cool_man/textures/Wolf3D_Skin.003_baseColor.jpeg').convert('RGB')
W=src.size[0]; s=W/768
a=np.asarray(src).astype(float)/255
lum=(a@[0.3,0.59,0.11])
# pale rubber: ivory with slight yellow-green, keep shading detail softly
base=np.array([0.90,0.88,0.80])
out=base[None,None,:]*(0.80+0.35*(lum[...,None]-lum.mean()))
img=Image.fromarray((np.clip(out,0,1)*255).astype(np.uint8))
d=ImageDraw.Draw(img)
s_=s
def P(x,y): return (x*s,y*s)
# faint painted eyebrows (raised, arched = frozen surprised-happy)
for sx in (1,-1):
    cx=384+sx*75
    d.arc([P(cx-55,170),P(cx+55,235)],200 if sx<0 else 200,340,fill=(110,100,90),width=int(6*s))
# eye holes (dark) - hidden behind sunglasses anyway
for cx in (310,460):
    d.ellipse([P(cx-30,226),P(cx+30,254)],fill=(25,22,20))
# nostril shadows
for cx in (365,403):
    d.ellipse([P(cx-9,318),P(cx+9,330)],fill=(120,110,100))
# wide frozen grin: crescent from cheek to cheek
mouth=Image.new('L',img.size,0); md=ImageDraw.Draw(mouth)
md.chord([P(262,262),P(506,404)],8,172,fill=255)       # outer smile
md.chord([P(280,262),P(488,346)],8,172,fill=0)         # cut top -> crescent
mouth=mouth.filter(ImageFilter.GaussianBlur(1.5*s))
dark=Image.new('RGB',img.size,(45,12,14))
img=Image.composite(dark,img,mouth)
# teeth band inside the grin
teeth=Image.new('L',img.size,0); td=ImageDraw.Draw(teeth)
td.chord([P(284,282),P(484,386)],10,170,fill=255)
td.chord([P(292,282),P(476,336)],10,170,fill=0)
cut=Image.new('L',img.size,0); cd=ImageDraw.Draw(cut); cd.rectangle([P(0,0),P(768,368)],fill=255)
teeth=Image.fromarray(np.minimum(np.asarray(teeth),np.asarray(cut)))
img=Image.composite(Image.new('RGB',img.size,(235,228,205)),img,teeth.filter(ImageFilter.GaussianBlur(1*s)))
d=ImageDraw.Draw(img)
for i in range(8):     # tooth gaps
    x=296+i*25
    d.line([P(x-4,336+abs(i-3.5)*1.2),P(x-4,366-abs(i-3.5)*2)],fill=(150,140,120),width=int(2*s))
# lip outline + deep dimples at the corners
d.arc([P(262,262),P(506,404)],8,172,fill=(120,60,60),width=int(4*s))
for cx,sx in ((262,-1),(506,1)):
    d.arc([P(cx-18,296),P(cx+18,338)],-60 if sx>0 else 120, 60 if sx>0 else 240,fill=(140,120,105),width=int(4*s))
img.save('tex/mask_skin.png')
img.resize((768,768)).save('/tmp/claude-0/-home-user-My-videos/717fa1f8-9a83-51f2-adb9-788ae5b3ed10/scratchpad/mask_tex.png')
