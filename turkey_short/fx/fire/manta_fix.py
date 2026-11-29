"""Runtime fix for Mantaflow in the pip `bpy` wheel (and Ubuntu's blender 4.0).

In these builds the Mantaflow Python classes are registered WITHOUT their base
classes (LevelsetGrid has no Grid<Real> methods -> "'LevelsetGrid' object has
no attribute 'setConst'"), so every gas/liquid bake crashes.  We rebuild the
class hierarchy by writing tp_base / tp_bases / tp_mro of the (static) types
with ctypes.  Call `manta_fix.apply()` once per process BEFORE any fluid
modifier is evaluated.  Harmless on a correct build (does nothing)."""
import ctypes, sys

_PARENTS = {
    'GridBase': 'PbClass',
    'Grid<Real>': 'GridBase', 'Grid<Vec3>': 'GridBase', 'Grid<int>': 'GridBase',
    'LevelsetGrid': 'Grid<Real>', 'MACGrid': 'Grid<Vec3>', 'FlagGrid': 'Grid<int>',
    'Grid4dBase': 'PbClass',
    'Grid4d<Real>': 'Grid4dBase', 'Grid4d<Vec3>': 'Grid4dBase',
    'Grid4d<Vec4>': 'Grid4dBase', 'Grid4d<int>': 'Grid4dBase',
    'FluidSolver': 'PbClass',
    'Shape': 'PbClass', 'NullShape': 'Shape', 'Box': 'Shape', 'Sphere': 'Shape',
    'Cylinder': 'Shape', 'Slope': 'Shape',
    'ParticleBase': 'PbClass',
    'ParticleSystem<BasicParticleData>': 'ParticleBase',
    'ParticleSystem<ParticleIndexData>': 'ParticleBase',
    'ParticleSystem<TurbulenceParticleData>': 'ParticleBase',
    'ParticleSystem<VortexParticleData>': 'ParticleBase',
    'BasicParticleSystem': 'ParticleSystem<BasicParticleData>',
    'ParticleIndexSystem': 'ParticleSystem<ParticleIndexData>',
    'TurbulenceParticleSystem': 'ParticleSystem<TurbulenceParticleData>',
    'VortexParticleSystem': 'ParticleSystem<VortexParticleData>',
    'ParticleDataBase': 'PbClass',
    'ParticleDataImpl<Real>': 'ParticleDataBase', 'ParticleDataImpl<Vec3>': 'ParticleDataBase',
    'ParticleDataImpl<int>': 'ParticleDataBase',
    'Mesh': 'PbClass', 'VortexSheetMesh': 'Mesh',
    'MeshDataBase': 'PbClass',
    'MeshDataImpl<Real>': 'MeshDataBase', 'MeshDataImpl<Vec3>': 'MeshDataBase',
    'MeshDataImpl<int>': 'MeshDataBase',
    'MovingObstacle': 'PbClass', 'WaveletNoiseField': 'PbClass', 'Timings': 'PbClass',
}

_W = ctypes.sizeof(ctypes.c_void_p)
_IDX_BASE, _IDX_BASES, _IDX_MRO = 32, 42, 43   # PyTypeObject slot indices (CPython 3.10-3.13)


def _slot(t, i):
    return ctypes.c_void_p.from_address(id(t) + i * _W)


def apply(verbose=False):
    try:
        import manta
    except ImportError:
        return False
    types = {}
    for n in dir(manta):
        c = getattr(manta, n)
        if isinstance(c, type):
            types.setdefault(n, c)
    # sanity: our slot index must point at the real tp_mro
    if _slot(object, _IDX_MRO).value != id(object.__mro__):
        raise RuntimeError('manta_fix: unexpected PyTypeObject layout')
    if 'LevelsetGrid' in types and 'Grid<Real>' in types and \
            types['Grid<Real>'] in types['LevelsetGrid'].__mro__:
        return False  # already fine
    keep = []
    done = {}

    def chain(name):
        if name in done:
            return done[name]
        t = types[name]
        p = _PARENTS.get(name)
        ch = [t] + (chain(p) if p in types else []) if p else [t]
        done[name] = ch
        return ch

    pyapi = ctypes.pythonapi
    pyapi.PyType_Modified.argtypes = [ctypes.py_object]
    for name in _PARENTS:
        if name not in types:
            continue
        t = types[name]
        p = _PARENTS.get(name)
        if not p or p not in types:
            continue
        mro = tuple(chain(name)) + (object,)
        bases = (types[p],)
        keep += [mro, bases]
        for tup in (mro, bases):
            ctypes.pythonapi.Py_IncRef(ctypes.py_object(tup))
        _slot(t, _IDX_MRO).value = id(mro)
        _slot(t, _IDX_BASES).value = id(bases)
        _slot(t, _IDX_BASE).value = id(types[p])
        pyapi.PyType_Modified(t)
    sys.modules[__name__]._keep = keep
    if verbose:
        print('manta_fix: LevelsetGrid mro =', [c.__name__ for c in types['LevelsetGrid'].__mro__])
    return True
