import importlib, sys, addon_utils
addon_utils.enable('bl_ext.user_default.mpfb', default_set=True)
def imp(pkg, key):
    for m in list(sys.modules):
        if m.endswith(pkg): return getattr(importlib.import_module(m), key)
    raise ValueError(pkg)
