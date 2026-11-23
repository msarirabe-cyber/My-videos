"""Settle coin piles with Blender rigid bodies (run once; results cached as JSON)."""
import sys, json, os; sys.path.insert(0, '/home/user/My-videos/inflation_short/scripts')
from props import *
specs = [('pile', 260, 0.13, 1), ('pile', 520, 0.17, 2), ('handful', 14, 0.03, 3), ('heap', 120, 0.08, 4)]
sel = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else None
for (name, n, radius, seed) in specs:
    if sel and '%s_%d' % (name, n) not in sel: continue
    out = VID + '/cache/pile_%s_%d_%d.json' % (name, n, seed)
    if os.path.exists(out): continue
    reset(); scn = bpy.context.scene
    bpy.ops.rigidbody.world_add()
    rw = scn.rigidbody_world; rw.substeps_per_frame = 30; rw.solver_iterations = 30
    frames = 150; rw.point_cache.frame_end = frames; scn.frame_end = frames
    K = 10.0       # simulate at 10x size (Bullet is unstable with 2 mm coins); scale back after
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, -0.5)); fl = bpy.context.object; fl.scale = (40, 40, 1)
    bpy.ops.rigidbody.object_add(); fl.rigid_body.type = 'PASSIVE'; fl.rigid_body.collision_shape = 'BOX'; fl.rigid_body.friction = 3.0
    rnd = random.Random(seed); coins = []
    sp = 0.255; R = radius * K * 0.9
    grid = [(x * sp, y * sp) for x in range(-12, 13) for y in range(-12, 13) if math.hypot(x * sp, y * sp) <= max(R, sp * 0.5)]
    i = 0; layer = 0
    while i < n:
        for (gx, gy) in grid:
            if i >= n: break
            rmax = R * max(0.12, 0.8 - layer * 0.07)
            if math.hypot(gx, gy) > rmax: continue
            o = coin('c%d' % i, loc=(gx + rnd.uniform(-0.04, 0.04), gy + rnd.uniform(-0.04, 0.04), 0.06 + layer * 0.075),
                     rot=(rnd.uniform(-0.08, 0.08), rnd.uniform(-0.08, 0.08), rnd.uniform(0, 6.28)))
            o.scale = (K, K, K); coins.append(o); i += 1
        layer += 1
    bpy.ops.object.select_all(action='DESELECT')
    for o in coins: o.select_set(True)
    bpy.context.view_layer.objects.active = coins[0]
    bpy.ops.rigidbody.objects_add(type='ACTIVE')
    for o in coins:
        rb = o.rigid_body; rb.collision_shape = 'CYLINDER'; rb.mass = 1.0; rb.friction = 3.0; rb.restitution = 0.0
        rb.linear_damping = 0.85; rb.angular_damping = 0.9; rb.use_margin = True; rb.collision_margin = 0.002
    for f in range(1, frames + 1):
        scn.frame_set(f)
    T = []
    for o in coins:
        mw = o.matrix_world
        T.append((tuple(mw.translation / K), tuple(mw.to_quaternion())))
    zs = [t[0][2] for t in T]
    print('PILE', name, n, 'height %.3f' % max(zs), 'spread %.3f' % max(math.hypot(t[0][0], t[0][1]) for t in T), 'lowest %.4f' % min(zs))
    os.makedirs(os.path.dirname(out), exist_ok=True); json.dump(T, open(out, 'w'))
