"""Render the bar interior as the image seen through the shop windows."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from interior import *
reset(); setup_render(960, 540, 24)
root, objs = build_interior(); interior_lights(); build_fireplace()
w = bpy.data.worlds.new("w"); bpy.context.scene.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[1].default_value = 0.05
cam = camera(lens=18); aim(cam, (-2.0, 12.6, 1.6), (1.0, 26, 1.4)); render(os.path.join(TEXD, "bar_window.png"))
