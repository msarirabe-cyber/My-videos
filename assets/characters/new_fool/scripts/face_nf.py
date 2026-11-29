"""New Fool face rig: named expressions built from the ARKit face-unit shape keys (MakeHuman faceunits01, CC0).
Values are already subtle (30-60 % of the full range) - use weight 1.0 for the full expression."""
import bpy, math
EXPRESSIONS = {
 'neutral': {},
 'talk_open': {'jawOpen':0.32,'mouthLowerDownLeft':0.12,'mouthLowerDownRight':0.12,'mouthUpperUpLeft':0.06,'mouthUpperUpRight':0.06},
 'talk_mid':  {'jawOpen':0.18,'mouthFunnel':0.10},
 'blink':     {'eyeBlinkLeft':1.0,'eyeBlinkRight':1.0},
 'smile':     {'mouthSmileLeft':0.75,'mouthSmileRight':0.75,'cheekSquintLeft':0.35,'cheekSquintRight':0.35,'mouthDimpleLeft':0.2,'mouthDimpleRight':0.2,'eyeSquintLeft':0.15,'eyeSquintRight':0.15,'browOuterUpLeft':0.1,'browOuterUpRight':0.1},
 'shock':     {'browInnerUp':0.8,'browOuterUpLeft':0.75,'browOuterUpRight':0.75,'eyeWideLeft':0.45,'eyeWideRight':0.45,'jawOpen':0.30,'mouthFunnel':0.12},
 'sad':       {'browInnerUp':0.7,'browDownLeft':0.12,'browDownRight':0.12,'mouthFrownLeft':0.5,'mouthFrownRight':0.5,'mouthShrugLower':0.25,'mouthPressLeft':0.15,'mouthPressRight':0.15,'eyeLookDownLeft':0.25,'eyeLookDownRight':0.25,'eyeSquintLeft':0.1,'eyeSquintRight':0.1},
 'bored_yawn':{'jawOpen':0.45,'mouthFunnel':0.18,'mouthStretchLeft':0.15,'mouthStretchRight':0.15,'eyeBlinkLeft':0.55,'eyeBlinkRight':0.55,'browInnerUp':0.35,'eyeSquintLeft':0.2,'eyeSquintRight':0.2},
 'proud_grin':{'mouthSmileLeft':0.85,'mouthSmileRight':0.7,'mouthStretchLeft':0.12,'mouthStretchRight':0.12,'cheekSquintLeft':0.35,'cheekSquintRight':0.3,'browOuterUpLeft':0.25,'browOuterUpRight':0.25,'eyeSquintLeft':0.2,'eyeSquintRight':0.2,'mouthPressLeft':0.1,'mouthPressRight':0.1},
}
REST = {'mouthClose':0.05,'mouthSmileLeft':0.25,'mouthSmileRight':0.25}   # the Fool always grins a little   # MakeHuman's rest mouth shows a sliver of teeth; this closes the lips
ALL_KEYS = sorted({k for e in EXPRESSIONS.values() for k in e}|set(REST))

def face_meshes(prefix='NewFool'):
    return [o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith(prefix+'.') and o.data.shape_keys]

def set_values(values, prefix='NewFool', frame=None):
    """values: {shape_key: value}; keys not given are set to 0 among the expression keys. Keyframes if frame given."""
    values={**REST,**values}
    for o in face_meshes(prefix):
        kb=o.data.shape_keys.key_blocks
        for k in set(ALL_KEYS)|set(values):
            if k in kb:
                kb[k].value=values.get(k,0.0)
                if frame is not None: kb[k].keyframe_insert('value',frame=frame)

def mix(*pairs):
    out={}
    for name,w in pairs:
        for k,v in EXPRESSIONS[name].items(): out[k]=out.get(k,0)+v*w
    return out

def key_expression_track(track, fps=30, prefix='NewFool'):
    """track: list of (time_s, {expr: weight}) - keyframes with Bezier ease in/out (smooth, no pops)."""
    for t,ex in track:
        set_values(mix(*ex.items()), prefix, frame=round(t*fps)+1)
    for o in face_meshes(prefix):
        ad=o.data.shape_keys.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for p in fc.keyframe_points: p.interpolation='BEZIER'; p.easing='EASE_IN_OUT'; p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'

def fix_lashes_on_blink(prefix='NewFool', margin=0.0004):
    """At full blink a few eyelash vertices sink ~1 mm into the closed lid. Push those vertices out along the
    lid normal inside the eyeBlink shape keys (rest pose), so the lashes always sit ON the skin."""
    from mathutils.bvhtree import BVHTree
    body=bpy.data.objects[prefix+'.body']
    for lash in [o for o in face_meshes(prefix) if 'eyelash' in o.name]:  # (none on the cartoon New Fool)
        for side in ('eyeBlinkLeft','eyeBlinkRight'):
            set_values({side:1.0},prefix)
            bk=body.data.shape_keys.key_blocks; base=bk[0]
            # body rest coords with shape keys (no armature) - matches lash shape-key space (both rest, same object frame)
            import numpy as np
            n=len(body.data.vertices); acc=np.empty(n*3); base.data.foreach_get('co',acc); acc=acc.reshape(-1,3); b0=acc.copy(); tmp=np.empty(n*3)
            for kb in bk[1:]:
                if kb.value: kb.data.foreach_get('co',tmp); acc+=(tmp.reshape(-1,3)-b0)*kb.value
            Mb=body.matrix_world; V=[Mb@__import__('mathutils').Vector(c) for c in acc]
            hg={body.vertex_groups[g].index for g in ('HelperGeometry','JointCubes')}
            helper={v.index for v in body.data.vertices if any(g.group in hg and g.weight>0.5 for g in v.groups)}
            F=[tuple(p.vertices) for p in body.data.polygons if not any(i in helper for i in p.vertices)]
            bvh=BVHTree.FromPolygons(V,F)
            lk=lash.data.shape_keys.key_blocks; L0=lk[0]; Ls=lk[side]; Ml=lash.matrix_world; Mi=Ml.inverted()
            fixed=0
            for i,(a,c) in enumerate(zip(L0.data,Ls.data)):
                co=c.co.copy()
                for k in lk[1:]:
                    if k.name!=side and k.value: co+=k.data[i].co-a.co
                w=Ml@co; p,nrm,fi,d=bvh.find_nearest(w)
                if p is None or d>0.01: continue
                s=(w-p).dot(nrm)
                if s<margin:
                    c.co=c.co+Mi.to_3x3()@(nrm*(margin-s)); fixed+=1
            print('lash fix',lash.name,side,fixed)
    set_values({},prefix)
