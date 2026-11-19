import sys, os, bpy, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from city import *
import numpy as np
s = reset()
c=(float(sys.argv[1]), float(sys.argv[2]))
city, g = load_city(c)
sw, fp, dt = sidewalks(city)
np.save(sys.argv[3], dt)
ax, L = street_axis(fp, dt); print('axis', tuple(round(v,3) for v in ax), L)
def D(x,y):
    i,j=int((y+200)/0.25), int((x+200)/0.25); return dt[i,j]
p = Vector((-ax.y, ax.x, 0))
for name,d in [('axis',ax),('perp',p)]:
    for sg in (1,-1):
        t=0
        while t<120 and D(*(d*sg*t).xy) > 4.2: t+=0.25
        print(name, sg, 'curb at', t)
# cross street direction: second longest free direction excluding +-20deg of axis
best=[]
for a in np.linspace(0,math.pi,180,endpoint=False):
    d=Vector((math.cos(a),math.sin(a),0))
    if abs(d.dot(ax))>0.94: continue
    Ls=0
    for sg in (1,-1):
        t=0
        while t<200 and D(*(d*sg*t).xy)>1.0: t+=1
        Ls+=t
    best.append((Ls,a))
best.sort(); print('cross', best[-1], (math.cos(best[-1][1]), math.sin(best[-1][1])))
# heights of buildings around: sample max z of city verts within rings
co=np.array([v.co[:] for v in city.data.vertices])
r=np.hypot(co[:,0],co[:,1])
for R in (50,100,200,400):
    m=r<R; print('ring',R,'maxz',co[m,2].max().round(1), 'n tall>100m', len(np.unique(np.round(co[m&(co[:,2]>100)][:,:2]/20))))
