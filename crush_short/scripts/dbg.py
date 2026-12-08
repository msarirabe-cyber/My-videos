import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.argv = sys.argv[:1] + ['--', 'x', '/tmp/x', '1', '1']
import runpy
src = open('shots_c.py').read().split("if __name__ == '__main__':")[0]
exec(compile(src, 'shots_c', 'exec'))
ctx = build(); fx = effects(ctx); cam = cameras(ctx); sc = ctx['sc']
dg = bpy.context.evaluated_depsgraph_get()
tg = {1: ctx['HW'], 2: ctx['HM'], 3: ctx['HM'], 4: Vector((-5.45, 17.98, 0.52)), 5: Vector((-5.45, 18.1, 1.1)), 6: ctx['HM'], 7: ctx['HM'], 8: Vector((-5.78, 18.78, 1.42)), 9: Vector((-5.95, 18.75, 1.22)), 10: Vector((-5.8, 18.1, 1.2))}
for sh, (f0, f1) in S.items():
    for f in (f0, (f0 + f1) // 2, f1):
        sc.frame_set(f); o = cam.matrix_world.translation.copy(); d = (tg[sh] - o); L = d.length; d.normalize()
        pos = o.copy(); seen = []
        for _ in range(6):
            hit, loc, n, i, ob, m = sc.ray_cast(dg, pos, d)
            if not hit or (loc - o).length > L - 0.05: break
            seen.append((ob.name, round((loc - o).length, 2))); pos = loc + d * 0.005
        print('OBS', sh, f, [round(x, 2) for x in o], seen)
for f in (2,):
    sc.frame_set(f)
    print('DBG', f, 'man head', wpos(ctx['arm'], 'Head'), 'arm.loc', ctx['arm'].location, 'woman root', ctx['wroot'].location, 'cam', cam.matrix_world.translation, 'lens', cam.data.lens)
os._exit(0)
