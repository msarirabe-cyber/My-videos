import bpy, sys, os
R="/home/user/My-videos/assets/"
def imp(p):
    before=set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=p)
    return [o for o in bpy.data.objects if o not in before]
for name,p in [("toddler",R+"characters/toddler/source/Meshy_AI_A_1_5_year_old_toddle_biped_Animation_Angry_To_Tantrum_Sit_withSkin.fbx"),("gator",R+"animals/alligator/source/AlligatorALL-BigMouth.fbx")]:
    objs=imp(p)
    print("==",name)
    for o in objs:
        dims=tuple(round(x,3) for x in o.dimensions)
        print(o.type,o.name,dims, "sk" if o.type=='MESH' and o.data.shape_keys else "")
        if o.type=='ARMATURE': print("  bones",len(o.data.bones),[b.name for b in o.data.bones][:60])
    print(" actions",[a.name for a in bpy.data.actions])
    for o in objs: o.select_set(True)
    bpy.ops.object.delete()
os._exit(0)
