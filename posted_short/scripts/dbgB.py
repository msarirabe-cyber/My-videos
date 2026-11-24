import runpy, sys
sys.argv = ['sceneB.py', '--', 'quick', '999']
try:
    g = runpy.run_path('sceneB.py', run_name='x')
except SystemExit: pass
