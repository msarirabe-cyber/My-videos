"""Assemble the exterior night street world."""
import sys, os; sys.path.insert(0, os.path.dirname(__file__))
from sets import *

def build_world(chimney_cut=False, cap_open=False, neighbors=True):
    W = {}
    W["world"], W["moon"] = world_night()
    W["bar"], W["bar_ms"] = build_bar_ext(os.path.join(TEXD, "bar_window.png"))
    rz = roof_z_at(CH["x"], CH["y"], W["bar_ms"]); W["roof_z"] = rz
    if neighbors:
        W["nb"] = [build_bar_ext(os.path.join(TEXD, "bar_window.png"), name=f"NB{i}", lit=0.15, x=x) for i, x in enumerate((-16.6, 16.6))]
    W["street"] = build_street()
    W["lamps"] = [street_lamp(x, -2.45, face=1) for x in (-10.5, 9.5)]
    W["dress"] = build_bar_dressing()
    top = rz + CH["above"]; W["ch_top"] = top
    W["chimney"], W["crown"], W["P"] = build_chimney(top, cut=chimney_cut, zmin=None if chimney_cut else rz - 0.45)
    W["cap"] = build_cap(W["P"], opened=cap_open)
    return W
