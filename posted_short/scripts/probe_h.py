from lib import *
bpy.ops.wm.read_factory_settings(use_empty=True)
e,new=import_usd(A+"buildings/suburban_shabby_house/Suburban_shabby_house.usdz",0.01)
for o in new:
    if o.type=='MESH':
        me=o.data; print(o.name,[u.name for u in me.uv_layers],[a.name for a in me.attributes][:12], len(me.polygons))
        for m in me.materials:
            for n in m.node_tree.nodes: print('   ',n.type,getattr(n,'uv_map',''),getattr(n,'attribute_name',''), n.name)
            for l in m.node_tree.links: print('   L',l.from_node.name,l.from_socket.name,'->',l.to_node.name,l.to_socket.name)
