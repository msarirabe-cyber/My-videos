"""Download the Poly Haven (CC0) assets this video uses into kind_exact_short/ph/ (not committed)."""
import json, os, sys, urllib.request
ROOT = os.path.join(os.path.dirname(__file__), "..", "ph")
UA = {"User-Agent": "Mozilla/5.0"}
MODELS = ["fire_hydrant", "water_manhole_cover", "modular_fire_escape", "modular_urban_apartments_facade",
          "modular_chainlink_fence", "street_lamp_01", "street_lamp_02", "croissant", "wooden_crate_01", "wooden_crate_02",
          "metal_trash_can", "food_apple_01", "bananas", "lemon", "food_pears_asian_01", "carrot_cake",
          "strawberry_chocolate_cake", "hamburger_buns", "cardboard_box_01", "planter_box_01", "potted_plant_02",
          "utility_box_01", "modular_street_seating", "trashbag", "shrub_01", "shrub_02", "tree_small_02",
          "jacaranda_tree", "rollershutter_door", "modular_metal_gutter", "plastic_crate_01", "exterior_aircon_unit"]
TEX = ["concrete_pavement", "pavement_03", "asphalt_02", "red_brick", "brick_wall_02", "white_sandstone_blocks_02",
       "granite_tile", "dark_brick_wall", "painted_concrete", "worn_asphalt", "concrete_floor_02", "red_bricks_04"]
HDRI = ["german_town_street", "hansaplatz", "cobblestone_street_night", "dresden_square", "crosswalk"]


def get(url, path):
    if os.path.exists(path):
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req) as r, open(path + ".part", "wb") as f:
        f.write(r.read())
    os.rename(path + ".part", path)


def files(asset):
    with urllib.request.urlopen(urllib.request.Request(f"https://api.polyhaven.com/files/{asset}", headers=UA)) as r:
        return json.load(r)


for m in MODELS:
    try:
        d = files(m)["gltf"]["1k"]["gltf"]
        base = os.path.join(ROOT, "models", m)
        get(d["url"], os.path.join(base, os.path.basename(d["url"])))
        for rel, inc in d.get("include", {}).items():
            get(inc["url"], os.path.join(base, rel))
        print("model", m)
    except Exception as e:
        print("FAIL", m, e)
for t in TEX:
    try:
        d = files(t)
        for mapn, key in (("Diffuse", "diff"), ("nor_gl", "nor"), ("Rough", "rough")):
            if mapn in d:
                u = d[mapn]["2k"]["jpg"]["url"]
                get(u, os.path.join(ROOT, "tex", t, key + ".jpg"))
        print("tex", t)
    except Exception as e:
        print("FAIL", t, e)
for h in HDRI:
    try:
        u = files(h)["hdri"]["2k"]["hdr"]["url"]
        get(u, os.path.join(ROOT, "hdri", h + ".hdr"))
        print("hdri", h)
    except Exception as e:
        print("FAIL", h, e)
