import bpy, sys, numpy as np
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); import sets, rutil
for path,kind in (("assets/nature/pine_forest/source/pine.glb",'glb'),("assets/nature/jungle_trees/Jungle_Trees.usdz",'usd')):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    if kind=='glb': bpy.ops.import_scene.gltf(filepath="/home/user/My-videos/"+path)
    else: bpy.ops.wm.usd_import(filepath="/home/user/My-videos/"+path)
    ms=[o for o in bpy.data.objects if o.type=='MESH']
    print("TREE",path,len(ms))
    for o in ms[:14]:
        mn,mx=sets.bounds([o]); print("TREE  ",o.name[:30],len(o.data.vertices),np.round(mn,1),np.round(mx,1),[m.name for m in o.data.materials][:3])
    mn,mx=sets.bounds(ms); print("TREE all",np.round(mn,1),np.round(mx,1))
    rutil.setup((480,480),8); rutil.sun()
    c=(mn+mx)/2; d=max(mx-mn)*1.3
    rutil.cam((c[0]+d*0.6,c[1]-d,c[2]+d*0.5),tuple(c),35); bpy.context.scene.camera.data.clip_end=10000
    rutil.render(f"/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/tree_{kind}.png")
