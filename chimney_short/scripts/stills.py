"""Checkpoint 1 stills."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from world import *
from chars import *
from props import *
from vehicles import *
from interior import build_interior, interior_lights, build_fireplace, FP
OUT = os.path.join(ROOT, "outputs", "checkpoint1"); os.makedirs(OUT, exist_ok=True)
jobs = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["street", "roof", "cutaway", "fireplace", "chars", "vehicles", "props"]
SPP = 48

def pose(c, clip, a, b, at, heading, frame=10):
    seq = mocap.Sequence(30); seq.add(clip, a, b)
    r = mocap.apply(c.arm, seq, start_frame=1, at=at, heading=heading); return r

for job in jobs:
    reset(); setup_render(1080, 1920, SPP)
    sc = bpy.context.scene
    if job == "street":
        W = build_world()
        j = make_jesse(); pose(j, "walk_sneak", 1.0, 2.0, (-3.0, -1.6), 90)
        sc.frame_set(12)
        cam = camera(lens=24); aim(cam, (6.5, -13.0, 2.2), (-0.5, 0, 5.2)); render(f"{OUT}/01_bar_exterior_night.png")
    elif job == "roof":
        W = build_world(cap_open=False)
        cam = camera(lens=28); P = W["P"]
        aim(cam, P["top"] + Vector((-3.2, -4.6, 1.4)), P["top"] + Vector((0, 0, -0.6))); render(f"{OUT}/02a_roof_chimney_cap_closed.png")
        reset(); setup_render(1080, 1920, SPP); W = build_world(cap_open=True); P = W["P"]; cam = camera(lens=24)
        aim(cam, P["top"] + Vector((1.2, -1.6, 2.2)), P["top"] + Vector((0, 0.1, -0.4))); cam.data.lens = 24; render(f"{OUT}/02b_chimney_top_cap_open.png")
    elif job == "cutaway":
        W = build_world(chimney_cut=True, cap_open=True)
        ghost_building(W["bar_ms"])
        for o in W["dress"]: 
            if hasattr(o, "hide_render"): o.hide_render = True
        bpy.ops.object.light_add(type='AREA', location=(CH["x"] + 0.4, CH["y"] - 2.5, 7.0)); A = bpy.context.object
        A.data.energy = 120; A.data.size = 3; A.data.size_y = 12; A.data.shape = 'RECTANGLE'; A.rotation_euler = (math.radians(90), 0, 0); A.data.color = (0.7, 0.8, 1.0)
        cam = camera(lens=32); aim(cam, (CH["x"] + 3.5, CH["y"] - 15.0, 9.0), (CH["x"] + 0.45, CH["y"], 7.2)); render(f"{OUT}/03_chimney_cutaway_xray.png")
        cam.data.lens = 35; aim(cam, (CH["x"] + 0.8, CH["y"] - 3.2, CH["bend_z"] + 0.6), (CH["x"] + 0.4, CH["y"], CH["bend_z"])); render(f"{OUT}/03b_cutaway_bend_close.png")
    elif job == "fireplace":
        root, objs = build_interior(); interior_lights(); build_fireplace()
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.05
        for o in objs:   # move the chairs/table that hide the fireplace
            if o.type == 'MESH':
                lo, hi = bounds([o])
                if hi[1] > FP["wall_y"] - 2.6 and lo[1] < FP["wall_y"] and abs((lo[0] + hi[0]) / 2 - FP["x"]) < 1.4 and lo[2] > 1.9 and hi[2] < 3.2:
                    o.hide_render = True
        cam = camera(lens=22); aim(cam, (FP["x"] + 0.5, FP["wall_y"] - 3.4, FP["floor_z"] + 1.45), (FP["x"], FP["wall_y"], FP["floor_z"] + 0.85)); render(f"{OUT}/04_bar_inside_fireplace.png")
        cam.data.lens = 16; aim(cam, (-2.0, 12.6, 1.6), (1.0, 26, 1.4)); render(f"{OUT}/04b_bar_inside_wide.png")
    elif job == "chars":
        W = build_world(neighbors=False)
        cs = [(make_jesse(), "idle"), (make_mr("ff1", "FF1"), "idle"), (make_mr("ff2", "FF2"), "idle"), (make_mr("cop1", "Cop1"), "idle"), (make_mr("cop2", "Cop2"), "idle")]
        for i, (c, clip) in enumerate(cs): pose(c, clip, 0.4, 1.6, (-3.0 + 1.5 * i, -1.5), 0)
        sc.frame_set(16)
        bpy.ops.object.light_add(type='AREA', location=(0, -8, 3)); A = bpy.context.object; A.data.energy = 900; A.data.size = 6; A.rotation_euler = (math.radians(80), 0, 0)
        A.data.color = (1.0, 0.85, 0.7)
        cam = camera(lens=30); aim(cam, (0, -9.0, 1.4), (0, -1.5, 1.0))
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; render(f"{OUT}/05_characters.png")
        # Jesse close: side (belly) + sooty + Santa hat
        j = cs[0][0]
        for c, _ in cs[1:]:
            for o in c.meshes + getattr(c, "hat", []): o.hide_render = True
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1920
        aim(cam, (-3.0 + 2.6, -1.5 - 1.6, 1.25), (-3.0, -1.5, 1.05)); cam.data.lens = 40; render(f"{OUT}/06a_jesse_side.png")
        for o in j.meshes: o["soot"] = 1.0
        hat = santa_hat(); bpy.context.view_layer.update()
        top = head_top(j); hd = bone_head(j, "Head")
        hat.location = (hd.x, hd.y + 0.01, top - 0.10); hat.rotation_euler = (math.radians(-8), 0, math.radians(200))
        attach(j, hat, "Head")
        aim(cam, (-3.0 + 0.4, -1.5 - 1.9, 1.62), (-3.0, -1.5, 1.45)); cam.data.lens = 60; render(f"{OUT}/06b_jesse_sooty_santa_hat.png")
    elif job == "vehicles":
        W = build_world(neighbors=False)
        ft, fms = fire_truck((-4.0, -6.0, 0), 0); pc, pms = police_car((5.0, -5.0, 0), 90)
        cam = camera(lens=24); aim(cam, (12.0, -17.0, 3.2), (0.0, -5.0, 1.6))
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; render(f"{OUT}/07_fire_truck_police_car.png")
    elif job == "props":
        w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (0.25, 0.27, 0.3, 1)
        tbl = box("Table", (3.2, 1.6, 0.05), (0, 0, -0.025), pbr_tex("TableC", "concrete_floor_worn_001", scale=1.5))
        bpy.ops.object.light_add(type='AREA', location=(0.5, -1.5, 2.2)); A = bpy.context.object; A.data.energy = 300; A.data.size = 2; A.rotation_euler = (math.radians(40), 0, math.radians(15))
        lad_root, _ = ladder((-1.35, 0.3, 0.0), (-1.35, 0.3 + 0.0001, 1.6) if False else (-1.35 + 0.001, 0.3, 1.6), name="LadderDemo")
        lad_root.rotation_euler = (math.radians(-90), 0, 0); lad_root.location = (-1.25, 0.6, 0.04)
        ph = smartphone("PhoneDemo"); ph.location = (-0.35, 0.0, 0.0045 + 0.004); ph.rotation_euler = (math.radians(90), 0, math.radians(15))
        hat = santa_hat("HatDemo"); hat.location = (0.25, 0.2, 0.03)
        cf, _ = handcuffs("CuffsDemo"); cf.location = (0.75, -0.25, 0.006); cf.rotation_euler = (math.radians(90), 0, math.radians(20))
        for i in range(4):
            b = loose_brick(f"BrickDemo{i}"); b.location = (1.15 + (i % 2) * 0.26, 0.15 + (i // 2) * 0.16, 0.0325 + (0.065 if i == 3 else 0)); b.rotation_euler = (0, 0, math.radians(8 * i))
        cam = camera(lens=35); aim(cam, (0.1, -2.4, 1.35), (0.05, 0.1, 0.05))
        sc.render.resolution_x, sc.render.resolution_y = 1920, 1080; render(f"{OUT}/08_props.png")
        aim(cam, (-0.35, -0.25, 0.18), (-0.35, 0.0, 0.0)); cam.data.lens = 50
        sc.render.resolution_x, sc.render.resolution_y = 1080, 1080; render(f"{OUT}/08b_phone_closeup.png")
    print("DONE", job)
