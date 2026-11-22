import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
import numpy as np, collections
fresh()
new,mats=sets._import(sets.ASSETS+"/buildings/bathroom_interior/scene.gltf","bathroom")
root=sets._root(new,"bathroom",1.0,origin=(3.675,3.675,0.01))
def grp(o):
    p=o
    while p.parent and not p.name.startswith('group_'): p=p.parent
    return p.name
for o in new:
    if o.type=='MESH' and grp(o) in ('group_102','group_0','group_97','group_98','group_91','group_93','group_94','group_1','group_3','group_41','group_14','group_90'):
        a,b=sets.bounds([o]); print(grp(o),o.name,len(o.data.vertices),a.round(3),b.round(3),o.data.materials[0].name, o.data.has_custom_normals if hasattr(o.data,'has_custom_normals') else '')
# catch-all group: cluster by parent chain depth-1 name
C=collections.defaultdict(list)
for o in new:
    if o.type=='MESH' and grp(o)=='bathroom':
        p=o; chain=[]
        while p.parent: chain.append(p.parent.name); p=p.parent
        C[tuple(chain[:3])].append(o)
for k,v in sorted(C.items(), key=lambda kv:-len(kv[1]))[:40]:
    a,b=sets.bounds(v); print("C",len(v),k,a.round(2),b.round(2),sorted({o.data.materials[0].name for o in v})[:3])
for n in ('CoolGray1','Mirror','Cream_Ceramic','2011.14_highres','Gray8','Glass_Pure','Color_F16','R4371-Mountain-Oak-dunkel-b'):
    m=bpy.data.materials[n]; print("MAT",n,m.use_backface_culling)
    for nd in m.node_tree.nodes: print("   ",nd.type,nd.name,[ (i.name, (tuple(round(x,2) for x in i.default_value) if hasattr(i.default_value,'__len__') else round(i.default_value,2))) for i in nd.inputs if not i.is_linked and hasattr(i,'default_value') and i.name in ('Base Color','Roughness','Metallic','Alpha','Specular IOR Level','Specular Tint','Fac','Color','Emission Strength','IOR','Transmission Weight')])
    for l in m.node_tree.links: print("    L",l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
