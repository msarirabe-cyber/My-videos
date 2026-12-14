import bpy, addon_utils
bpy.ops.extensions.package_install_files(repo='user_default', filepath='/home/user/work/mpfb.zip')
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
bpy.ops.wm.save_userpref()
print("OK", [m.__name__ for m in addon_utils.modules() if 'mpfb' in m.__name__])
