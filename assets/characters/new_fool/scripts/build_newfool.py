"""Build the New Fool with MPFB (MakeHuman, CC0). Usage: python build_newfool.py -- <out.blend> [hair]"""
import bpy, addon_utils, sys, os, json
argv=sys.argv[sys.argv.index('--')+1:]
OUT=argv[0]; HAIR=argv[1] if len(argv)>1 else 'short02'
SHAPE=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'newfool_shape.json')))
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService
from bl_ext.user_default.mpfb.services.faceservice import FaceService
for o in list(bpy.data.objects): bpy.data.objects.remove(o)
hi=HumanService._create_default_human_info_dict()
hi['name']='NewFool'
hi['phenotype'].update(SHAPE['macro'])
hi['targets']=[{'target':k,'value':v} for k,v in SHAPE['targets'].items()]
hi['rig']='mixamo'
def part(key,default):
    v=SHAPE.get(key,default)
    return '' if not v else v+'/'+v+'.mhclo'
hi['eyes']=part('eyes','high-poly'); hi['eyebrows']=part('eyebrows','eyebrow001'); hi['eyelashes']=part('eyelashes','eyelashes01')
hi['teeth']='teeth_base/teeth_base.mhclo'; hi['tongue']='tongue01/tongue01.mhclo'; hi['hair']=(HAIR+'/'+HAIR+'.mhclo') if HAIR!='none' else ''
hi['clothes']=SHAPE['clothes']
hi['skin_mhmat']=SHAPE['skin']; hi['skin_material_type']='ENHANCED_SSS'
hi['eyes_material_type']='MAKESKIN'
st=HumanService.get_default_deserialization_settings(); st['subdiv_levels']=1
body=HumanService.deserialize_from_dict(hi, st)
FaceService.load_targets(body, load_microsoft_visemes=False, load_meta_visemes=False, load_arkit_faceunits=True)
FaceService.interpolate_targets(body)
for o in bpy.data.objects: print('OBJ',o.name,o.type,o.parent.name if o.parent else '', len(o.data.shape_keys.key_blocks) if o.type=='MESH' and o.data.shape_keys else 0)
bpy.ops.wm.save_as_mainfile(filepath=OUT)
