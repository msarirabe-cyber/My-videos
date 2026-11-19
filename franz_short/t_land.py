import bpy, sys
sys.path.insert(0,"/home/user/franz_work")
import lib_char as C
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
for path,h,nm,act in [("assets/cool_man/scene.gltf",1.78,"F","Pose"),("assets/mr_man/scene.gltf",1.75,"M",None)]:
    ch=C.import_char(path,h,nm)
    if act: C.set_action(ch["arm"],act,30)
    else: C.clear_anim(ch["arm"])
    bpy.context.view_layer.update()
    for o in ch["meshes"]:
        ws=C.eval_verts(o)
        print(nm,o.name,[o.material_slots[0].material.name if o.material_slots else None],"x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f"%(min(w.x for w in ws),max(w.x for w in ws),min(w.y for w in ws),max(w.y for w in ws),min(w.z for w in ws),max(w.z for w in ws)))
    skin=[o for o in ch["meshes"] if o.material_slots and o.material_slots[0].material.name.startswith(("Wolf3D_Skin","Bodymat"))]
    for o in skin:
        ws=C.eval_verts(o); head=[w for w in ws if w.z>1.45]
        if not head: continue
        nose=min(head,key=lambda w:w.y); print(nm,"nose tip",nose)
        lip=[w for w in head if abs(w.x)<0.01 and nose.z-0.06<w.z<nose.z-0.02]; 
        if lip: print(nm,"upper lip front",min(lip,key=lambda w:w.y))
        print(nm,"head top z",max(w.z for w in head),"head x width",max(w.x for w in head)-min(w.x for w in head), "head y back",max(w.y for w in head))
    for b in ["Head","Neck","Spine2","LeftHand","RightHand","LeftFoot","RightFoot"]:
        p=C.pb(ch["arm"],b); print(nm,b,"head",ch["arm"].matrix_world@p.head,"tail",ch["arm"].matrix_world@p.tail)
    ch["root"].location.x+=3
