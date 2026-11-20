import bpy,sys,numpy as np
sys.path.insert(0,'/home/user/My-videos/mocap/examples'); import scene_utils as su
su.clear()
r,a,ms=su.import_character('hijack_short/cool_man/scene.gltf',1.8)
dg=bpy.context.evaluated_depsgraph_get()
o=[m for m in ms if m.data.materials[0].name.startswith('Wolf3D_Skin')][0]
e=o.evaluated_get(dg); me=e.to_mesh()
mw=np.array(e.matrix_world)
co=np.array([v.co for v in me.vertices]); co=co@mw[:3,:3].T+mw[:3,3]
uv=me.uv_layers.active.data
vuv=np.zeros((len(co),2))
for l in me.loops: vuv[l.vertex_index]=uv[l.index].uv
print('bounds',co.min(0),co.max(0))
# landmarks: front-most y (face front is -Y)
for name,(zlo,zhi) in {'mouth':(1.555,1.585),'eyes':(1.64,1.66),'chin':(1.50,1.52),'forehead':(1.72,1.74)}.items():
    sel=(co[:,2]>zlo)&(co[:,2]<zhi)&(co[:,1]<co[:,1].min()+0.03)
    print(name,sel.sum(),'uv',vuv[sel].min(0) if sel.any() else None,vuv[sel].max(0) if sel.any() else None,'x',co[sel,0].min() if sel.any() else None,co[sel,0].max() if sel.any() else None)
np.save('/tmp/claude-0/-home-user-My-videos/717fa1f8-9a83-51f2-adb9-788ae5b3ed10/scratchpad/head.npy',np.hstack([co,vuv]))
img=[n.image for n in o.data.materials[0].node_tree.nodes if n.type=='TEX_IMAGE']
print([ (i.name,i.size[:],i.filepath) for i in img])
