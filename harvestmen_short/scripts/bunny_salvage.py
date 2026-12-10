"""Recover the owner's "Bunny Harvestman Spider" OBJ (Sculpt+ export, vertex colours) from an upload with two zeroed chunks.
Parses object by object with local vertex indexing; an object whose lines are damaged is dropped and reported.
usage: python3 bunny_salvage.py IN.obj OUT.json"""
import sys, json, re
src, out = sys.argv[1], sys.argv[2]
objs = []; cur = None
ok_v = re.compile(r'^v (-?[\d.e+-]+ ){2}-?[\d.e+-]+( -?[\d.e+-]+ -?[\d.e+-]+ -?[\d.e+-]+)?$'); ok_f = re.compile(r'^f( \d+/\d+/\d+){3,4}$')
with open(src, 'rb') as fh:
    for raw in fh:
        bad = b'\x00' in raw
        line = raw.replace(b'\x00', b'').decode('ascii', 'replace').strip()
        if bad or '�' in line:
            if cur: cur['bad'] += 1
            # a zeroed chunk may hide an 'o' header: start an unnamed object so lines are not glued to the wrong object
            cur = dict(name='LOST', v=[], f=[], bad=1); objs.append(cur); continue
        if line.startswith('o '):
            cur = dict(name=line[2:], v=[], f=[], bad=0); objs.append(cur)
        elif line.startswith('v ') and cur is not None:
            if ok_v.match(line): cur['v'].append([float(x) for x in line.split()[1:]])
            else: cur['bad'] += 1
        elif line.startswith('f ') and cur is not None:
            if ok_f.match(line): cur['f'].append([int(p.split('/')[0]) for p in line.split()[1:]])
            else: cur['bad'] += 1
res = []
for o in objs:
    if not o['f'] or not o['v']: print('EMPTY', o['name'], len(o['v']), len(o['f'])); continue
    off = min(min(f) for f in o['f']); n = len(o['v'])
    faces = [[i - off for i in f] for f in o['f'] if all(0 <= i - off < n for i in f)]
    dropped = len(o['f']) - len(faces)
    status = 'OK' if o['bad'] == 0 and dropped == 0 else 'DAMAGED'
    print(status, o['name'], 'verts', n, 'faces', len(faces), 'dropped', dropped, 'badlines', o['bad'])
    res.append(dict(name=o['name'], status=status, v=o['v'], f=faces))
json.dump(res, open(out, 'w'))
