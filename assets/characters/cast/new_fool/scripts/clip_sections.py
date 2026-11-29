"""Which part of each mocap/clips.csv clip goes into the New Fool library (seconds in the clip; None = to the end).
Long takes (up to 40 s) are cut to their most useful ~10-16 s; the README lists every section."""
MAX_LEN = 16.0
SECTIONS = {
    "walk_drunk": (2.0, 14.0),
    "walk_sneaky_2": (0.0, 12.0),
    "walk_frustrated": (0.0, 12.0),
    "walk_frustrated_2": (0.0, 12.0),
    "sad": (0.0, 12.0),
    "scared": (0.0, 12.0),
    "joy": (0.0, 12.0),
    "point_direct_traffic": (0.0, 12.0),
    "sit_stool_stand_up": (0.0, 16.0),
    "sit_ground": (0.0, 14.0),
    "surprised": (3.0, 6.5),            # the startled jump (note: cartoonish beyond the first 0.5 s of the reaction)
    "cheer": (2.5, None),               # arms thrown up ~3.9 s
    "drag_heavy": (4.0, 10.0),
    "idle_standing": (7.0, 15.9),       # the first 7 s contain a sudden arm jerk in the source take
    "idle": (0.0, 6.0),                 # the last 0.4 s of the take steps through the floor in the source
}
# clips the character sits in (chair auto-fitted with mocap.fit_chair when seated frames are found)
SEATED_HINT = {"sit_down_get_up", "get_up_from_chair", "sit_stool_stand_up", "sit_on_stool", "typing_laptop",
               "tv_channel_surf", "drive", "jockey_ride"}
LADDER = {"climb_ladder", "climb_ladder_2"}
STAIRS = {"climb_stairs", "climb_stairs_2"}
STOOL = {"sit_on_stool", "sit_stool_stand_up"}      # feet may rest on the stool rung (blocks fitted under raised contacts)
FLOOR = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
         "sit_ground", "kneel", "place_object", "pick_up_box", "dig", "dig_hole", "jump_forward", "jump_up",
         "jump_vertical", "walk_stumble", "surprised", "scared", "cry"}
# no sideways-lean removal for these (the lean IS the motion: falling, lying, rolling, sitting on the floor)
NO_LEVEL = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down",
            "sit_ground", "walk_drunk", "walk_drunk_2", "walk_stumble", "kneel", "dig", "dig_hole", "drag_heavy"}


def section(name, length):
    s, e = SECTIONS.get(name, (0.0, None))
    if e is None:
        e = length
    e = min(e, length, s + MAX_LEN)
    return s, e
# lying / rolling on the floor: no foot planting (feet slide on the floor naturally); floor contact by the mesh floor fix
LYING = {"fall_on_face", "fall_banana_slip", "fall_rug_pull", "get_up_from_floor", "get_up_from_floor_2", "lay_down"}
