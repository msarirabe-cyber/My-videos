"""Expressions for the New Fool (The Fool's own face). Everything is a custom property on the armature
`NewFool` (drivers move jaw, eyes, lids, grin). Values are already the subtle version: weight 1.0 = full."""
import bpy
REST={'blink_L':0.0,'blink_R':0.0,'jaw':0.0,'grin':1.0,'eye_scale':1.0,'look_x':0.0,'look_y':0.0}
EXPRESSIONS={
 'neutral':   {},
 'talk_open': {'jaw':0.45},
 'talk_mid':  {'jaw':0.22},
 'blink':     {'blink_L':1.0,'blink_R':1.0},
 'smile':     {'grin':1.08,'blink_L':0.12,'blink_R':0.12},
 'shock':     {'eye_scale':1.10,'jaw':0.55,'grin':0.95},
 'sad':       {'grin':0.90,'blink_L':0.35,'blink_R':0.35,'look_y':-0.35},
 'bored_yawn':{'jaw':0.9,'blink_L':0.55,'blink_R':0.55},
 'proud_grin':{'grin':1.12,'blink_L':0.25,'blink_R':0.25,'look_y':0.15},
}
def arm(name='NewFool'): return bpy.data.objects[name]
def values(*pairs):
    """mix expressions: values(('smile',1.0),('blink',0.5)) -> property dict (offsets from REST, weighted)."""
    out=dict(REST)
    for nm,w in pairs:
        for k,v in EXPRESSIONS[nm].items(): out[k]=out[k]+(v-REST[k])*w
    return out
def set_values(v, frame=None, name='NewFool'):
    a=arm(name)
    for k,x in {**REST,**v}.items():
        a[k]=x
        if frame is not None: a.keyframe_insert(f'["{k}"]',frame=frame)
def key_expression_track(track, fps=30, name='NewFool'):
    """track: [(seconds, {expression: weight})] - eased Bezier keys (smooth, no pops)."""
    for t,ex in track: set_values(values(*ex.items()), frame=round(t*fps)+1, name=name)
    ad=arm(name).animation_data
    for fc in ad.action.fcurves:
        if fc.data_path.startswith('["'):
            for p in fc.keyframe_points: p.interpolation='BEZIER'; p.handle_left_type=p.handle_right_type='AUTO_CLAMPED'
