"""German Shepherd: the USDZ still contains the artist's skeleton + skin weights (only the bone names were lost).
Clean it up: real names, metres, ground at z=0, facing -Y, mouth parts re-attached, textures at a stable path.
Saves assets/animals/german_shepherd/german_shepherd_rigged.blend"""
import bpy, sys, os, zipfile, math, numpy as np
from mathutils import Matrix, Vector
REPO="/home/user/My-videos/"; D=REPO+"assets/animals/german_shepherd/"
bpy.ops.wm.read_factory_settings(use_empty=True)
os.makedirs(D+"textures",exist_ok=True)
with zipfile.ZipFile(D+"German_Shepherd.usdz") as z:
    for n in z.namelist():
        if n.startswith("0/"): open(D+"textures/"+os.path.basename(n),"wb").write(z.read(n))
bpy.ops.wm.usd_import(filepath=D+"German_Shepherd.usdz")
for im in bpy.data.images:
    fn=os.path.basename(im.filepath)
    if os.path.exists(D+"textures/"+fn): im.filepath=D+"textures/"+fn; im.reload()
arm=bpy.data.objects['skeleton']; sk=bpy.data.objects['skin0'].matrix_world.copy()
meshes=[o for o in bpy.data.objects if o.type=='MESH']
for o in meshes:
    if o.name in('Object_5','Object_6','Object_7'): o.matrix_world=sk.copy()
keep=[arm]+meshes
mats={o.name:o.matrix_world.copy() for o in keep}
for o in keep: o.parent=None; o.matrix_world=mats[o.name]
for o in list(bpy.data.objects):
    if o not in keep: bpy.data.objects.remove(o,do_unlink=True)
# metres, withers ~0.65 m, ground z=0, centred, facing -Y
S=0.0074
T=Matrix.Rotation(math.pi,4,'Z')@Matrix.Scale(S,4)@Matrix.Translation((-7.5,0,7.8))
for o in keep: o.matrix_world=T@o.matrix_world
bpy.ops.object.select_all(action='DESELECT')
for o in keep: o.select_set(True)
bpy.context.view_layer.objects.active=arm
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
NAMES={'n16':'pelvis','n17':'tail1','n18':'tail2','n19':'tail3','n20':'tail4','n21':'spine1','n22':'spine2','n23':'spine3','n24':'chest',
 'n25':'neck1','n26':'neck2','n27':'head','n32':'ear1.R','n33':'ear2.R','n34':'ear1.L','n35':'ear2.L','n36':'jaw',
 'n41':'scapula.L','n42':'humerus.L','n43':'forearm.L','n44':'pastern.L','n45':'paw_f.L',
 'n46':'scapula.R','n47':'humerus.R','n48':'forearm.R','n49':'pastern.R','n50':'paw_f.R','n51':'chest_fur.L','n52':'chest_fur.R',
 'n53':'belly.L','n54':'belly.R','n55':'thigh.L','n56':'shin.L','n57':'hock.L','n58':'paw_h.L','n59':'thigh.R','n60':'shin.R','n61':'hock.R','n62':'paw_h.R'}
for b in arm.data.bones:
    if b.name in NAMES: b.name=NAMES[b.name]      # vertex groups are renamed automatically
arm.name="DogRig"; arm.data.name="DogRig"
ren={'Object_0':'DogBody','Object_1':'DogHead','Object_2':'DogEye.L','Object_4':'DogEye.R','Object_3':'DogFur','Object_5':'DogTeethUp','Object_6':'DogPalate','Object_7':'DogJawTongue'}
for o in meshes:
    o.name=ren.get(o.name,o.name)
    for m in o.modifiers:
        if m.type=='ARMATURE': m.object=arm
    if o.name in('DogTeethUp','DogPalate','DogJawTongue'):
        vg=o.vertex_groups.new(name='jaw' if o.name=='DogJawTongue' else 'head'); vg.add(range(len(o.data.vertices)),1.0,'REPLACE')
        md=o.modifiers.new('Armature','ARMATURE'); md.object=arm
    o.parent=arm
    for p in o.data.polygons: p.use_smooth=True
for m in bpy.data.materials:
    if not m.use_nodes: continue
    b=m.node_tree.nodes.get('Principled BSDF')
    if b:
        b.inputs['Roughness'].default_value=0.75
        if 'Specular IOR Level' in b.inputs: b.inputs['Specular IOR Level'].default_value=0.2
    print(m.name, m.blend_method, [(l.from_node.type,l.from_socket.name,l.to_socket.name) for l in m.node_tree.links])
for b in arm.data.bones:
    print(b.name.ljust(12),'head',[round(x,3) for x in b.head_local],'tail',[round(x,3) for x in b.tail_local])
arm["credit"]='"German Shepherd Rig" (https://skfb.ly/oCswy) by Puppies4life, CC BY 4.0. Modified: bones renamed, scaled to metres, mouth parts re-attached to head/jaw bones.'
bpy.ops.wm.save_as_mainfile(filepath=D+"german_shepherd_rigged.blend")
bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
