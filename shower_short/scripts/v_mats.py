import sys; sys.path.insert(0,"/home/user/My-videos/shower_short/scripts")
from set_view import *
fresh()
new,mats=sets._import(sets.ASSETS+"/buildings/modern_apartment_interior/Modern_apartment_interior.usdz","apartment")
for m in mats[:12]:
    b=sets._bsdf(m)
    print(m.name,{k:(tuple(round(x,2) for x in b.inputs[k].default_value) if hasattr(b.inputs[k].default_value,'__len__') else round(b.inputs[k].default_value,2), b.inputs[k].is_linked) for k in ('Base Color','Metallic','Roughness','Alpha','Emission Strength')})
    for n in m.node_tree.nodes: print("   ",n.type, getattr(n,'image',None) and (n.image.size[:],n.image.filepath))
    for l in m.node_tree.links: print("    L",l.from_node.type,l.from_socket.name,'->',l.to_node.type,l.to_socket.name)
o=[o for o in new if o.type=='MESH'][0]
print(o.name,[a.name for a in o.data.attributes],[u.name for u in o.data.uv_layers], o.data.polygons[0].normal)
