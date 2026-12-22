import bpy,sys,addon_utils
z=sys.argv[-1]
bpy.ops.extensions.package_install_files(filepath=z, repo='user_default', enable_on_install=True)
bpy.ops.wm.save_userpref()
print([m.__name__ for m in addon_utils.modules() if 'mpfb' in m.__name__])
