"""Re-render a saved test scene with different fire-material values (no re-bake).
  ~/bpyenv/bin/python shade_try.py <blend> <frame> <out.png> key=val ...
keys: smoke_density flame_strength t0 t1 gamma step samples pct"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
blend, frame, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
kv = {k: float(v) for k, v in (a.split("=") for a in sys.argv[4:])}
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
for m in bpy.data.materials:
    if not m.node_tree or "smoke_density" not in m.node_tree.nodes:
        continue
    n = m.node_tree.nodes
    if "smoke_density" in kv: n["smoke_density"].inputs[1].default_value = kv["smoke_density"]
    if "flame_strength" in kv: n["flame_strength"].inputs[1].default_value = kv["flame_strength"]
    if "tr" in kv: n["flame_tint"].inputs[7].default_value = (kv["tr"], kv["tg"], kv["tb"], 1)
    if "lo" in kv:
        n["flame_range"].inputs["From Min"].default_value = kv["lo"]; n["flame_range"].inputs["From Max"].default_value = kv["hi"]
    if "t0" in kv: n["flame_temp"].inputs["To Min"].default_value = kv["t0"]
    if "t1" in kv: n["flame_temp"].inputs["To Max"].default_value = kv["t1"]
    if "detail" in kv:
        n["detail_range"].inputs["To Min"].default_value = 1 - kv["detail"]; n["detail_range"].inputs["To Max"].default_value = 1 + kv["detail"]
    if "dscale" in kv: n["flame_detail"].inputs["Scale"].default_value = kv["dscale"]
    for nd in n:
        if False:
            pass
        if nd.type == "MATH" and nd.operation == "POWER" and "gamma" in kv:
            nd.inputs[1].default_value = kv["gamma"]
sc.cycles.volume_step_rate = kv.get("step", 2.0)
sc.cycles.volume_bounces = int(kv.get("bounces", 0))
sc.cycles.samples = int(kv.get("samples", 32))
sc.render.resolution_percentage = int(kv.get("pct", 50))
sc.frame_set(frame)
sc.render.filepath = out
import time; t = time.time()
bpy.ops.render.render(write_still=True)
print("render", round(time.time() - t), "s")
os._exit(0)
