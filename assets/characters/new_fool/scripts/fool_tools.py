"""Helpers for using the New Fool (The Fool's own model) with mocap.py.
After mocap.apply(...):  fool_tools.arms_out(arm,res); fool_tools.ground(arm,res)"""
import bpy, math
import numpy as np
from mathutils import Matrix, Vector

def _frames(res): return range(res.frames[0],res.frames[1]+1)

def arms_out(arm, res, deg=9.0):
    """His cartoon hips are much wider than a human's: lift both upper arms `deg` sideways (about the
    character's forward axis at the shoulder) on every frame so the hands pass BESIDE the hips."""
    sc=bpy.context.scene
    fwd=(arm.matrix_world.to_3x3()@Vector((0,-1,0))).normalized()
    for f in _frames(res):
        sc.frame_set(f)
        for side,sg in (('L',1),('R',-1)):
            pb=arm.pose.bones['upper_arm.'+side]
            head_w=arm.matrix_world@pb.head
            R=Matrix.Rotation(math.radians(deg)*sg,4,fwd)      # outward = away from the body centre line
            Mw=arm.matrix_world@pb.matrix
            Mw=Matrix.Translation(head_w)@R@Matrix.Translation(-head_w)@Mw
            pb.matrix=arm.matrix_world.inverted()@Mw
            bpy.context.view_layer.update()
            pb.keyframe_insert('rotation_quaternion' if pb.rotation_mode=='QUATERNION' else 'rotation_euler',frame=f)

def _lowest(arm):
    dg=bpy.context.evaluated_depsgraph_get(); z=1e9
    for o in arm.children_recursive:
        if o.type!='MESH' or o.hide_render: continue
        me=o.evaluated_get(dg).to_mesh()
        n=len(me.vertices)
        if n:
            co=np.empty(n*3); me.vertices.foreach_get('co',co); co=co.reshape(-1,3)
            M=np.array(o.matrix_world); z=min(z,float((co@M[:3,:3].T+M[:3,3])[:,2].min()))
        o.evaluated_get(dg).to_mesh_clear()
    return z

def ground(arm, res, floor_z=0.0):
    """Shoes ON the floor: shift the hips so the lowest point of the skinned mesh over the clip touches floor_z
    (his sneaker soles are thicker than the rig's ankle height). Returns the shift in m."""
    sc=bpy.context.scene; lows=[]
    for f in _frames(res):
        sc.frame_set(f); lows.append(_lowest(arm))
    dz=floor_z-min(lows)
    act=arm.animation_data.action
    for fc in act.fcurves:
        if fc.data_path=='pose.bones["Hips"].location':
            pass
    hb=arm.pose.bones['Hips']
    # hips location is in bone space: convert a world z shift into it
    for f in _frames(res):
        sc.frame_set(f)
        Mw=arm.matrix_world@hb.matrix
        Mw=Matrix.Translation(Vector((0,0,dz)))@Mw
        hb.matrix=arm.matrix_world.inverted()@Mw
        bpy.context.view_layer.update()
        hb.keyframe_insert('location',frame=f)
    return dz
