import numpy as np
from PIL import Image
im=np.array(Image.open('/tmp/carx/0/body_baseColor.jpg').convert('RGB')).astype(float)
L=im.mean(2)
wcol=np.median(im[L>200],0); bcol=np.median(im[L<30],0)
S=2  # boxes in 1024 coords
W=[(190,195,550,280),(600,140,770,230),(280,525,485,605),(550,635,675,715)]
B=[(860,25,950,55),(775,310,895,340),(355,440,415,470),(755,605,800,635),(0,830,275,990)]
for x0,y0,x1,y1 in W:
    r=im[y0*S:y1*S,x0*S:x1*S]; m=r.mean(2)<253; r[m]=wcol
for x0,y0,x1,y1 in B:
    r=im[y0*S:y1*S,x0*S:x1*S]; m=r.mean(2)>12; r[m]=bcol
Image.fromarray(im.astype(np.uint8)).save('tex/car_body_clean.jpg',quality=95)
Image.fromarray(im.astype(np.uint8)).resize((1024,1024)).save('peek/car_clean.jpg')
