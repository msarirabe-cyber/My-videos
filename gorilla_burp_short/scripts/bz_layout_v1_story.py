"""Gorilla burp Short - shared layout + timing (everyone imports this; change only by agreement).
World: metres, Z up. 24 fps, frame = round(t*24)+1. Voice starts at frame 1. LAST = 372 (15.5 s).
Word timings: /mnt/project-files/gorilla_burp_short/word_timings.json (pocketsphinx forced alignment to the script)."""
FPS = 24; LAST = 372
def fr(t): return int(round(t * FPS)) + 1

# --- the enclosure ---
WALL_X = 1.0          # enclosure wall: vertical face at x=+1.0 facing -X (into the enclosure), runs along Y from -25 to +25
WALL_TOP = 3.0        # top of the wall (visitor walkway level), metal railing on top along x ~ 1.15
# visitors' side is x > 1.0 (walkway at z = 3.0). Inside the enclosure the ground is z = 0 (gentle grass, rocks, plants).
TREE_LINE_Y = -15.0   # dense trees/bushes from y = -14 to -22 (and along x = -14 .. -20); far fence at y = -22

# --- Jake ---
JAKE_LAND = (0.0, 0.0)        # lands on his back here: head toward +Y, feet toward -Y, body parallel to the wall
JAKE_STAND = (-0.6, -0.3)     # where he stands / crouches after the get-up (faces -Y)

# --- gorillas ---
RING_C = (-0.6, -0.3); RING_R = 3.0
RING_ANG = (90, 140, 190, 240, 290)      # deg from +X, CCW: the ring positions (none on the wall side)
# Clear zone: NO set dressing (rocks, plants, trees) inside radius 5.0 of RING_C, nor in the gorillas' paths
# from their starts to the ring and from the ring to the tree line (corridors ~1.6 m wide).
G_START = ((-1.2, -8.0), (-4.5, -6.5), (0.2, -9.5), (-7.5, 0.5), (-4.0, 6.0))   # where each gorilla is at t=0 (G1..G5)
G_END = ((-1.5, -14.0), (-5.0, -13.0), (0.0, -15.5), (-7.0, -12.0), (-3.0, -16.0))  # at the tree line at the end, backs to camera

# --- beats (seconds, from the word timings) ---
BEATS = [
  (0.00, 1.90, "I fell into the gorilla enclosure"),      # falls off the wall top (back first, arms up), lands on his back ~0.55 s
  (1.90, 3.02, "and was about to run"),                   # scrambles up (sit-up -> crouch -> stand), turns to run
  (3.02, 5.31, "when I realized that I was surrounded"),  # stops; 5 gorillas close the ring around him (ring complete by ~4.5)
  (5.31, 7.80, "but then I recalled a video from THIS channel"),   # dream bubble with our gorilla Short on a phone
  (7.80, 10.28, "that said to crouch down and make a burping sound"),  # bubble shows Jake crouch + burp, pops ~10.3
  (10.28, 11.82, "I did exactly that"),                   # crouches, head down, burps (mouth open ~10.9-11.5)
  (11.82, 15.50, "and when I looked up the gorillas were gone"),  # lifts head 12.3-12.9; reveal 13.1: gorillas walking off at the tree line
]
# gorillas: hold the ring (hunched, huffing, shifting) until 11.0; nearest one (G3) stops/flinches at the burp 11.2;
# from ~11.4 all turn and amble off toward G_END (off camera while the camera is low on Jake's bowed head);
# at 13.1-15.5 they are seen from behind, walking away, small, at the tree line.
