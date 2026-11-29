"""Turn an MPFB build into the library asset: materials, strand hair, lash fix, joint limits, packed textures."""
import bpy, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import look_nf, face_nf, limits_nf
a=sys.argv[sys.argv.index('--')+1:]; src,dst=a[0],a[1]
bpy.ops.wm.open_mainfile(filepath=src)
# MPFB fits teeth/tongue using body distances, which the big cartoon head morph distorts (teeth 2x too tall):
# take their shape (and jaw shape keys) from a build WITHOUT the head morph and move them rigidly with the lips.
REF=os.environ.get('NF_REF_BLEND')
if REF:
    import numpy as np, strand_hair
    body=bpy.data.objects['NewFool.body']; lipsw=strand_hair.vgroup_weights(body,'lips')>0.5
    cur=strand_hair.rest_coords(body)[lipsw].mean(0)
    with bpy.data.libraries.load(REF, link=False) as (src_,ldst): ldst.objects=[n for n in src_.objects if n in ('NewFool.body','NewFool.teeth_base','NewFool.tongue01')]
    rb=[o for o in ldst.objects if o.name.startswith('NewFool.body')][0]
    ref=strand_hair.rest_coords(rb)[lipsw].mean(0); off=cur-ref
    for nm in ('teeth_base','tongue01'):
        r=[o for o in ldst.objects if o.name.startswith('NewFool.'+nm)][0]; t=bpy.data.objects['NewFool.'+nm]
        for kb in t.data.shape_keys.key_blocks:
            rk=r.data.shape_keys.key_blocks.get(kb.name)
            for v,rv in zip(kb.data,rk.data): v.co=rv.co+__import__('mathutils').Vector(off)
        for v,rv in zip(t.data.vertices,r.data.vertices): v.co=rv.co+__import__('mathutils').Vector(off)
    print('teeth/tongue rebuilt from reference, offset mm',(off*1000).round(1))
    for o in list(ldst.objects):
        me_=o.data; bpy.data.objects.remove(o)
        if me_ and me_.users==0: bpy.data.meshes.remove(me_)
    for lib in list(bpy.data.libraries): bpy.data.libraries.remove(lib)
    bpy.ops.outliner.orphans_purge(do_recursive=True)
look_nf.apply()
face_nf.fix_lashes_on_blink()
arm=bpy.data.objects['NewFool']; limits_nf.add(arm)
for o in bpy.data.objects:
    if o.type=='MESH':
        for md in o.modifiers:
            if md.type=='SUBSURF': md.levels=1; md.render_levels=2
# MPFB put the BARE feet on the ground; lift the rig so the shoe soles touch the floor (z=0) at rest
dg=bpy.context.evaluated_depsgraph_get()
mz=min((o.matrix_world@v.co).z for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('NewFool.') and 'shoes' in o.name for v in o.evaluated_get(dg).to_mesh().vertices)
arm.location.z-=mz; print('lifted',-mz)
arm['face_expressions']=str(list(face_nf.EXPRESSIONS))
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=dst, compress=True)
print('SAVED',dst)
