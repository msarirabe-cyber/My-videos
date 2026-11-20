"""M (36.6-44.6): she sneaks out (ladder), eats his yogurt, showers (steam/water), climbs back in; he comes home; ending push-in"""
import sys; sys.path.insert(0, '/home/user/My-videos/closet_short/scripts')
from common import *
from anim import F, CamPath, ease_out, ease_inout, lin, show_between, char_objs
RES = (int(os.environ.get('RX', 540)), int(os.environ.get('RY', 960)))
sc, cam = setup(RES, int(os.environ.get('SAMPLES', 16)))
H = house_day(); hc = bpy.data.collections['house']
UP = H['osh']['updoor_0']; base = UP.location.copy()
# upper door open while she is out (36.6-41.3), shut again for the ending
for f, y in ((F(36.6), 0.86), (F(41.3), 0.86), (F(42.5), 0.0)):
    UP.location = base + Vector((0, y, 0)); UP.keyframe_insert('location', frame=f)
O = house.OSH
props.mattress_set(hc, O['x0'] + 0.03, O['x1'] - 0.03, O['y0'] + 0.03, O['y1'] - 0.03, O['top'] + 0.03)
wc = coll('woman')
LAD_AT = (-1.42, -0.25)
# F29: down the ladder from the high closet to the floor
w1 = chars.woman_option(wc, (*LAD_AT, 0), 'woman_down')
s1 = mocap.Sequence(30); s1.add('climb_ladder_2', start=9.4, end=12.4, speed=1.6)
r1 = mocap.apply(w1[1], s1, start_frame=F(36.5), at=LAD_AT, heading=-90, floor_z=0.07)
lad1 = mocap.fit_ladder(w1[1], r1, tex('ladder_wood', 'japanese_cedar_planks', 2.0, 'object', tint=(0.8, 0.62, 0.42), rough=0.5))
show_between(char_objs(w1[0]), F(36.5), F(38.25)); show_between(list(lad1) if isinstance(lad1, (list, tuple)) else [lad1], F(36.5), F(38.25))
# F30: eating his yogurt at the dining table (spoon in the cup)
w2 = chars.woman_option(wc, (2.55, -0.42, 0), 'woman_eat')
s2 = mocap.Sequence(30); s2.add('drink_coffee', start=1.9, end=3.6)
r2 = mocap.apply(w2[1], s2, start_frame=F(38.1), at=(2.55, -0.42), heading=0)
P2 = anim.joints(w2[1], r2)
yog = H['food']['yogurt_2'].copy(); yog.data = H['food']['yogurt_2'].data; hc.objects.link(yog); yog.parent = None
spoon, _ = props.ph_model('wooden_spoon', c=hc, name='yog_spoon'); spoon.parent = yog; spoon.location = (0.0, 0.0, 0.07); spoon.rotation_euler = (math.radians(70), 0, 0); spoon.scale = (0.6,) * 3
anim.carry(yog, r2, P2, 'RightHand', drop=0.04, palm=0.06)
show_between(char_objs(w2[0]) + [yog, spoon], F(38.1), F(39.35))
# F31: bathroom - running water and steam (built in code; Bathroom Interior model)
bc = coll('bath'); broot, _ = sets.bathroom(bc); B = sets.BATH_AT
bl = bpy.data.lights.new('bath_lamp', 'AREA'); bl.energy = 120; bl.size = 1.2; blo = bpy.data.objects.new('bath_lamp', bl); bc.objects.link(blo); blo.location = B + Vector((3.7, 3.9, 2.35))
water = flat('water_stream', (0.85, 0.9, 1.0), 0.02, trans=1.0)
streams = []
import random; rr = random.Random(5)
for i in range(14):
    x, y = rr.uniform(-0.12, 0.12), rr.uniform(-0.12, 0.12)
    s_ = cyl(f'stream{i}', B + Vector((2.95 + x, 5.0 + y, 1.1)), 0.0035, 2.15, water, bc, verts=6); streams.append(s_)
    for f in range(F(39.2), F(40.5)):
        s_.location.z = 1.1 + rr.uniform(-0.04, 0.04); s_.keyframe_insert('location', frame=f)
stm = box('steam', B + Vector((3.55, 5.0, 1.3)), (2.2, 1.0, 2.4), None, bc)
sm = bpy.data.materials.new('steam'); sm.use_nodes = True; nt = sm.node_tree
nt.nodes.remove(nt.nodes['Principled BSDF'])
vol = nt.nodes.new('ShaderNodeVolumePrincipled'); vol.inputs['Color'].default_value = (0.95, 0.95, 0.97, 1)
nz = nt.nodes.new('ShaderNodeTexNoise'); nz.noise_dimensions = '4D'; nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 3
tcn = nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(tcn.outputs['Object'], nz.inputs['Vector'])
gr = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tcn.outputs['Object'], gr.inputs[0])
mp = nt.nodes.new('ShaderNodeMapRange'); mp.inputs['From Min'].default_value = 0.45; mp.inputs['From Max'].default_value = 0.8; mp.inputs['To Max'].default_value = 0.9
nt.links.new(nz.outputs['Fac'], mp.inputs['Value'])
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; nt.links.new(mp.outputs['Result'], mul.inputs[0])
hgt = nt.nodes.new('ShaderNodeMapRange'); hgt.inputs['From Min'].default_value = -0.5; hgt.inputs['From Max'].default_value = 0.5; hgt.inputs['To Min'].default_value = 0.3; hgt.inputs['To Max'].default_value = 1.0
nt.links.new(gr.outputs['Z'], hgt.inputs['Value']); nt.links.new(hgt.outputs['Result'], mul.inputs[1])
nt.links.new(mul.outputs[0], vol.inputs['Density']); nt.links.new(vol.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
for t, wv in ((39.2, 0.0), (40.5, 1.4)):
    nz.inputs['W'].default_value = wv; nz.inputs['W'].keyframe_insert('default_value', frame=F(t))
stm.data.materials.append(sm)
# F32: back up the ladder into the closet
w3 = chars.woman_option(wc, (*LAD_AT, 0), 'woman_up')
s3 = mocap.Sequence(30); s3.add('climb_ladder_2', start=1.2, end=5.0, speed=1.9)
r3 = mocap.apply(w3[1], s3, start_frame=F(40.3), at=LAD_AT, heading=-90, floor_z=0.07)
lad3 = mocap.fit_ladder(w3[1], r3, tex('ladder_wood', 'japanese_cedar_planks', 2.0, 'object', tint=(0.8, 0.62, 0.42), rough=0.5))
show_between(char_objs(w3[0]), F(40.3), F(41.4)); show_between(list(lad3) if isinstance(lad3, (list, tuple)) else [lad3], F(40.3), F(41.4))
# F33: he comes home, unaware
cc = coll('chars')
m = chars.man(cc, (0.68, 5.5, 0), 'man_home2')
s4 = mocap.Sequence(30); s4.add('walk', start=0.3, end=2.2); s4.add('idle_still', start=1.0, end=3.0, blend=0.4)
r4 = mocap.apply(m[1], s4, start_frame=F(41.2), at=(0.68, 5.5), heading=0)
P4 = anim.joints(m[1], r4); bcase = props.briefcase(cc); anim.carry(bcase, r4, P4, 'RightHand', drop=0.37)
dp = H['door']
for t, a in ((41.0, 0), (41.35, 0), (41.8, -98), (43.2, -98), (43.9, 0)):
    dp.rotation_euler.z = math.radians(a); dp.keyframe_insert('rotation_euler', frame=F(t))
show_between(char_objs(m[0]) + [bcase], F(41.2), F(42.65))
oc = coll('outside')
box('out_ground', (0.7, 9.0, -0.03), (14, 8.6, 0.06), tex('lot', 'concrete_tiles', 0.5, 'world', tint=(0.55, 0.56, 0.57)), oc)
sets.block_wall('out_wall', -3, 8.0, 4.5, 8.0, oc)
sets.jp_house('out_house', 1.0, 13.0, 7.5, 6.0, 2, oc, (0.88, 0.86, 0.8), (0.36, 0.4, 0.46))
# ---- camera
cp = CamPath(cam)
cp.add(36.6, 38.2, ((-0.75, -1.1, 0.75), (-1.95, -0.2, 1.25), 20, 6), ((-1.0, -0.8, 0.85), (-1.85, -0.25, 1.0), 22, 3), ease_out)
cp.add(38.2, 39.3, ((2.75, -1.45, 1.45), (2.55, -0.42, 1.25), 34, 0), ((2.62, -1.2, 1.38), (2.55, -0.42, 1.28), 40, 0), lin)
cp.add(39.3, 40.4, (tuple(B + Vector((4.45, 2.9, 1.65))), tuple(B + Vector((3.0, 5.0, 1.3))), 20, 0), (tuple(B + Vector((4.1, 3.4, 1.6))), tuple(B + Vector((3.0, 5.0, 1.25))), 22, 0), ease_out)
cp.add(40.4, 41.35, ((-0.95, 0.55, 0.7), (-2.0, -0.2, 1.45), 20, -8), ((-1.1, 0.35, 0.8), (-2.0, -0.2, 1.6), 22, -5), ease_out)
cp.add(41.35, 42.6, ((0.9, 3.7, 1.35), (0.68, 5.0, 1.25), 26, 0), ((1.0, 2.6, 1.42), (0.7, 3.9, 1.3), 24, 0), ease_inout)
cp.add(42.6, 44.6, ((-0.2, 0.25, 1.55), (-2.06, 0.2, 1.9), 26, 0), ((-1.15, 0.22, 1.8), (-2.06, 0.2, 1.9), 34, 0), ease_inout)
cp.bake(F(36.6), F(44.6))
fs, fe = int(os.environ.get('FSTART', F(36.6))), int(os.environ.get('FEND', F(44.6)))
render_range(max(fs, F(36.6)), min(fe, 1338), cam)
