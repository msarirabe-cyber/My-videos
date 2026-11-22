import bpy, sys
sys.path.insert(0,"/home/user/My-videos/shower_short/scripts"); sys.path.insert(0,"/home/user/My-videos/mocap"); sys.path.insert(0,"/home/user/My-videos/mocap/examples")
import rutil, scene_utils
SCR="/tmp/claude-0/-home-user-My-videos/1d02a1a8-13ce-5945-9ce4-caefcf29b7e9/scratchpad/"
bpy.ops.wm.read_factory_settings(use_empty=True)
root,arm,meshes=scene_utils.import_character("/home/user/My-videos/assets/characters/mr_man_walking/scene.gltf",height=1.78)
for o in meshes: print(o.name,[m.name for m in o.data.materials], len(o.data.vertices), list(o.data.shape_keys.key_blocks.keys()) if o.data.shape_keys else None)
for m in bpy.data.materials: print(m.name,[(n.type,n.image.name if n.type=='TEX_IMAGE' and n.image else '') for n in m.node_tree.nodes])
rutil.setup((480,640),16); rutil.sun()
rutil.cam((0.8,-3.6,1.1),(0,0,0.95),50); rutil.render(SCR+"mrman_full.png")
rutil.look(bpy.context.scene.camera,(0.25,-0.9,1.68),(0,0,1.62)); rutil.render(SCR+"mrman_face.png")
