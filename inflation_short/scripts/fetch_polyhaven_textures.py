import json,sys,os,subprocess
for a in sys.argv[1:]:
    d=json.loads(subprocess.check_output(['curl','-s','https://api.polyhaven.com/files/'+a]))
    os.makedirs(a,exist_ok=True)
    for key,fn in [('Diffuse','diff'),('nor_gl','nor'),('Rough','rough')]:
        if key in d:
            u=d[key]['1k']['jpg']['url']; subprocess.check_call(['curl','-sf','-o',f'{a}/{fn}.jpg',u])
    print('ok',a,[k for k in d.keys()][:12])
