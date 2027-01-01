import bpy, os
R="/home/user/My-videos/assets/"
with bpy.data.libraries.load(R+"characters/cast/woman/woman.blend") as (src,dst):
    print("collections",src.collections); print("objects",src.objects[:40]); print("actions",src.actions)
bpy.ops.import_scene.fbx(filepath=R+"characters/toddler/source/Meshy_AI_A_1_5_year_old_toddle_biped_Animation_Angry_To_Tantrum_Sit_withSkin.fbx")
for o in bpy.data.objects:
    print(o.name,o.type,tuple(o.rotation_euler),tuple(o.scale),o.parent)
    if o.type=='MESH':
        for m in o.data.materials:
            print(" mat",m.name,[n.image.filepath for n in m.node_tree.nodes if n.type=='TEX_IMAGE'])
a=bpy.data.actions[0]; print("frames",a.frame_range)
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
bpy.ops.import_scene.fbx(filepath=R+"animals/alligator/source/AlligatorALL-BigMouth.fbx")
for o in bpy.data.objects:
    print(o.name,o.type,tuple(round(x,3) for x in o.rotation_euler),tuple(o.scale),o.parent)
    if o.type=='MESH':
        for m in o.data.materials: print(" mat",m.name,[n.image.filepath for n in m.node_tree.nodes if n.type=='TEX_IMAGE'])
for a in bpy.data.actions: print(a.name,a.frame_range, len(a.fcurves))
os._exit(0)
