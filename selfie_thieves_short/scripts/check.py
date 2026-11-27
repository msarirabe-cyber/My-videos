"""scripted checks per shot: python check.py <shot> ... -> floor/self/joints/props report per character"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, lib, shots, mocap
out = {}
for n in [int(x) for x in sys.argv[sys.argv.index('--') + 1:]] if '--' in sys.argv else [int(x) for x in sys.argv[1:]]:
    S = getattr(shots, f'shot{n}')()
    rs = {k: S[k] for k in ('r', 'r1', 'r2') if k in S}
    obst = []
    if n in (1, 2):
        obst = [o for o in S['car_meshes'][:1]] + [S['door']]
    for k, r in rs.items():
        arm = r.T.arm
        rep = mocap.check(arm, r, obstacles=obst, every=3, verbose=False)
        out[f'{n}:{k}'] = {kk: (v if isinstance(v, (int, float, str)) else str(v)[:300]) for kk, v in rep.items()}
        print(n, k, out[f'{n}:{k}'], flush=True)
json.dump(out, open(lib.V + f'work/check_{"_".join(sys.argv[1:])}.json', 'w'), indent=1)
