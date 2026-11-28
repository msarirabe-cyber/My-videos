"""contact sheets of work/check (30 frames each, frame numbers drawn) -> work/sheets/sheet_NN.jpg; plain python3"""
import os, sys, subprocess, tempfile, shutil
here = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(here, '..')
a, b = int(sys.argv[1]), int(sys.argv[2])
src = os.path.join(V, 'work', 'check'); out = os.path.join(V, 'work', 'sheets'); os.makedirs(out, exist_ok=True)
fs = [f'f{f:04d}.png' for f in range(a, b + 1) if os.path.exists(os.path.join(src, f'f{f:04d}.png'))]
for k in range(0, len(fs), 30):
    d = tempfile.mkdtemp()
    for f in fs[k:k + 30]: os.symlink(os.path.join(src, f), os.path.join(d, f))
    n = int(fs[k][1:5])
    subprocess.run(['python3', os.path.join(here, 'sheet.py'), os.path.join(out, f'sheet_{n:04d}.jpg'), d, '10', '180'])
    shutil.rmtree(d)
print('sheets', len(fs))
