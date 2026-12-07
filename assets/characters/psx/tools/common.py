import bpy, mathutils, os
P='/home/user/My-videos/assets/characters/psx/'
SRC={'walk':(P+'psx_walk_cycle_man/source/Player walk.fbx',P+'psx_walk_cycle_man/textures/Vitalik_edit_2.png'),
'male02':(P+'psx_male_02/source/Walking.fbx',P+'psx_male_02/textures/Male_Jacket.png'),
'hs':(P+'psx_high_school/source/Sketchfab_2020_12_11_17_17_43.fbx',P+'psx_high_school/textures/HS_CHARA_TEXTURE.jpg'),
'man':('/tmp/claude-0/x/misha/Smoking.fbx',P+'psx_man/textures/Misha.png'),
'girl':(P+'psx_soviet_schoolgirl/source/pioner_anim.blend',P+'psx_soviet_schoolgirl/textures/color_pionerka.png')}
def load(k, tex_override=None):
    f,tex=SRC[k]
    if tex_override: tex=tex_override
    if f.endswith('.fbx'):
        bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.fbx(filepath=f)
    else:
        bpy.ops.wm.open_mainfile(filepath=f)
        for im in bpy.data.images:
            n=os.path.basename(im.filepath.replace('\\','/'))
            p=P+'psx_soviet_schoolgirl/textures/'+n
            if os.path.exists(p): im.filepath=p; im.reload()
        for o in list(bpy.context.scene.objects):
            if o.type=='CAMERA' or o.type=='LIGHT': bpy.data.objects.remove(o)
    sc=bpy.context.scene
    ms=[o for o in sc.objects if o.type=='MESH' and o.visible_get()]
    main=os.path.basename(SRC[k][1])
    img=bpy.data.images.load(tex)
    for o in ms:
        for s in o.material_slots:
            m=s.material
            if not m: continue
            m.use_nodes=True; nt=m.node_tree
            ti=[n for n in nt.nodes if n.type=='TEX_IMAGE']
            if k=='girl':
                for t in ti:
                    if t.image and os.path.basename(t.image.filepath)==main: t.image=img; m['face_tex']=1
            elif ti:
                for t in ti: t.image=img
                m['face_tex']=1
            else:
                t=nt.nodes.new('ShaderNodeTexImage'); t.image=img; m['face_tex']=1
                b=[n for n in nt.nodes if n.type=='BSDF_PRINCIPLED'][0]
                nt.links.new(t.outputs[0],b.inputs['Base Color'])
            for t in nt.nodes:
                if t.type=='TEX_IMAGE': t.interpolation='Closest'
    return ms
def head_center(ms):
    pts=[o.matrix_world@v.co for o in ms for v in o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh().vertices]
    hz=max(p.z for p in pts); lz=min(p.z for p in pts); h=hz-lz
    hp=[p for p in pts if p.z>hz-h/9]
    c=sum(hp,mathutils.Vector())/len(hp); c.z=hz-h/15
    if bpy.data.filepath.endswith('pioner_anim.blend'): c.z=1.37; h=1.75
    return c,h
def cam_at(c,h,yaw,pitch,size,scale=1.0,name='c'):
    import math
    sc=bpy.context.scene
    cam=bpy.data.objects.get(name) or bpy.data.objects.new(name,bpy.data.cameras.new(name))
    if cam.name not in sc.collection.objects: sc.collection.objects.link(cam)
    sc.camera=cam
    d=h*0.9
    y,p=math.radians(yaw),math.radians(pitch)
    off=mathutils.Vector((math.sin(y)*math.cos(p),-math.cos(y)*math.cos(p),math.sin(p)))*d
    cam.location=c+off; cam.rotation_euler=(-off).to_track_quat('-Z','Y').to_euler()
    cam.data.sensor_width=36; cam.data.lens=36*d/(h*0.17*scale)
    sc.render.resolution_x=sc.render.resolution_y=size
    return cam
def flat(sc):
    W=bpy.data.worlds.get('w') or bpy.data.worlds.new('w'); sc.world=W; W.color=(0.45,0.47,0.5)
    sc.render.engine='BLENDER_WORKBENCH'; sc.display.shading.color_type='TEXTURE'; sc.display.shading.light='FLAT'
    sc.view_settings.view_transform='Standard'
def uv_mats(ms):
    for o in ms:
        for s in o.material_slots:
            m=s.material
            if not m: continue
            nt=m.node_tree; flag=1.0 if m.get('face_tex') else 0.0
            for n in list(nt.nodes):
                if n.type!='TEX_IMAGE': nt.nodes.remove(n)
            out=nt.nodes.new('ShaderNodeOutputMaterial'); out.is_active_output=True
            uv=nt.nodes.new('ShaderNodeUVMap'); sep=nt.nodes.new('ShaderNodeSeparateXYZ'); comb=nt.nodes.new('ShaderNodeCombineXYZ')
            nt.links.new(uv.outputs[0],sep.inputs[0]); nt.links.new(sep.outputs[0],comb.inputs[0]); nt.links.new(sep.outputs[1],comb.inputs[1]); comb.inputs[2].default_value=flag
            em=nt.nodes.new('ShaderNodeEmission'); nt.links.new(comb.outputs[0],em.inputs[0]); nt.links.new(em.outputs[0],out.inputs[0])
def render_uv(path):
    sc=bpy.context.scene; sc.render.engine='CYCLES'; sc.cycles.samples=1; sc.cycles.use_denoising=False
    sc.cycles.filter_width=0.01; sc.render.film_transparent=True; sc.view_settings.view_transform='Raw'
    sc.cycles.max_bounces=0
    sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='16'
    sc.render.filepath=path; bpy.ops.render.render(write_still=True)
