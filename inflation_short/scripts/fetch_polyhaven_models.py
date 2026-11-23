import json,sys,os,subprocess
for a in sys.argv[1:]:
    d=json.loads(subprocess.check_output(['curl','-s','https://api.polyhaven.com/files/'+a]))
    g=d['gltf']['1k']['gltf']; os.makedirs(a,exist_ok=True)
    subprocess.check_call(['curl','-sf','-o',os.path.join(a,a+'.gltf'),g['url']])
    for rel,v in g['include'].items():
        p=os.path.join(a,rel); os.makedirs(os.path.dirname(p),exist_ok=True); subprocess.check_call(['curl','-sf','-o',p,v['url']])
    print('ok',a)
