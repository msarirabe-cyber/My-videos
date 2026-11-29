"""Small helper to build Geometry Nodes trees from Python (Blender 4.2)."""
import bpy


class GN:
    def __init__(self, name):
        self.tree = bpy.data.node_groups.new(name, 'GeometryNodeTree')
        self.t = self.tree
        self.inp = self.t.nodes.new('NodeGroupInput')
        self.out = self.t.nodes.new('NodeGroupOutput')
        self.x = 0

    def socket(self, name, typ='NodeSocketFloat', io='INPUT', default=None, minv=None, maxv=None):
        s = self.t.interface.new_socket(name, in_out=io, socket_type=typ)
        if default is not None:
            s.default_value = default
        if minv is not None:
            s.min_value = minv
        if maxv is not None:
            s.max_value = maxv
        return s

    def i(self, name):
        return self.inp.outputs[name]

    def o(self, name, sock):
        self.t.links.new(sock, self.out.inputs[name])

    def n(self, typ, inputs=None, out=None, **props):
        nd = self.t.nodes.new(typ); nd.location = (self.x, 0); self.x += 160
        for k, v in props.items():
            setattr(nd, k, v)
        for k, v in (inputs or {}).items():
            sock = nd.inputs[k]
            if isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, sock)
            elif v is not None:
                sock.default_value = v
        if out is not None:
            return nd.outputs[out]
        return nd

    def link(self, a, b):
        self.t.links.new(a, b)

    def math(self, op, a, b=None, c=None, clamp=False):
        nd = self.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for idx, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, nd.inputs[idx])
            else:
                nd.inputs[idx].default_value = v
        return nd.outputs[0]

    def vmath(self, op, a, b=None, scale=None, c=None):
        nd = self.n('ShaderNodeVectorMath', operation=op)
        for idx, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, nd.inputs[idx])
            else:
                nd.inputs[idx].default_value = v
        if scale is not None:
            if isinstance(scale, bpy.types.NodeSocket):
                self.link(scale, nd.inputs['Scale'])
            else:
                nd.inputs['Scale'].default_value = scale
        if op in ('DOT_PRODUCT', 'LENGTH', 'DISTANCE'):
            return nd.outputs['Value']
        return nd.outputs['Vector']

    def comb(self, x, y, z):
        nd = self.n('ShaderNodeCombineXYZ')
        for idx, v in enumerate((x, y, z)):
            if isinstance(v, bpy.types.NodeSocket):
                self.link(v, nd.inputs[idx])
            else:
                nd.inputs[idx].default_value = v
        return nd.outputs[0]

    def sep(self, v):
        nd = self.n('ShaderNodeSeparateXYZ'); self.link(v, nd.inputs[0])
        return nd.outputs

    def rand(self, lo, hi, seed=0, typ='FLOAT', ident=None):
        nd = self.n('FunctionNodeRandomValue', data_type=typ)
        if typ == 'FLOAT':
            nd.inputs[2].default_value = lo; nd.inputs[3].default_value = hi
            o = nd.outputs[1]
        else:
            nd.inputs[0].default_value = lo; nd.inputs[1].default_value = hi
            o = nd.outputs[0]
        nd.inputs['Seed'].default_value = seed
        if ident is not None:
            self.link(ident, nd.inputs['ID'])
        return o

    def maprange(self, v, a, b, c, d, clamp=True, interp='LINEAR'):
        nd = self.n('ShaderNodeMapRange', interpolation_type=interp, clamp=clamp)
        for idx, val in enumerate((v, a, b, c, d)):
            if isinstance(val, bpy.types.NodeSocket):
                self.link(val, nd.inputs[idx])
            else:
                nd.inputs[idx].default_value = val
        return nd.outputs[0]

    def time(self):
        return self.n('GeometryNodeInputSceneTime').outputs['Seconds']

    def pos(self):
        return self.n('GeometryNodeInputPosition').outputs[0]

    def noise(self, vec, scale, w=None, detail=2.0, rough=0.5, out='Fac', dims=None):
        nd = self.n('ShaderNodeTexNoise', noise_dimensions=dims or ('4D' if w is not None else '3D'))
        self.link(vec, nd.inputs['Vector'])
        nd.inputs['Scale'].default_value = scale
        nd.inputs['Detail'].default_value = detail
        nd.inputs['Roughness'].default_value = rough
        if w is not None:
            if isinstance(w, bpy.types.NodeSocket):
                self.link(w, nd.inputs['W'])
            else:
                nd.inputs['W'].default_value = w
        return nd.outputs[out]


def add_modifier(obj, tree, name=None, **inputs):
    m = obj.modifiers.new(name or tree.name, 'NODES'); m.node_group = tree
    set_inputs(m, **inputs)
    return m


def socket_id(mod, name):
    for it in mod.node_group.interface.items_tree:
        if getattr(it, 'in_out', None) == 'INPUT' and it.name == name:
            return it.identifier
    raise KeyError(name)


def set_inputs(mod, **inputs):
    for k, v in inputs.items():
        mod[socket_id(mod, k)] = v


def key_input(mod, name, value, frame, interp=None):
    sid = socket_id(mod, name)
    mod[sid] = value
    mod.id_data.keyframe_insert(f'modifiers["{mod.name}"]["{sid}"]', frame=frame)
