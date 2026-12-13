# Croc Short: YouTube research, turned into Blender steps

Fourteen YouTube videos were watched (transcript plus key frames), using the method in
`zackd-plan-combined.md`. vidIQ was not used. Real footage is reference only. Every rule below is a
concrete step for `croc_short/scripts/anim.py`. A rule with no video source is marked
"(Blender API, not from a video)".

Sources are listed at the end as [V1] to [V14]. Sections F (tight grip, hand locked to the kid)
and G (the croc never stands still) were added in a second pass. Sections H (kid held in the jaws,
no floating) and I (strikes and grips that land) were added in a third pass.

---

## A. Mom's face: make her act (the biggest problem)

What the current code does (`anim.py`, face block): seven presets built with `W_()`, scaled by
`FACEK` (default 1.6), keyed at the story beats, with blinks on the changes. The timing is
mostly right. The shapes are wrong for the emotions, and the holds don't read on a phone.

**A1. Fear is not surprise. Add the stretched mouth.** [V2]
Surprise is brows up, eyes wide and the jaw *relaxed* open. Fear is the same top half, plus a
*tense* mouth: lips stretched wide and corners pulled down, nose pulled down, and the eyes locked
on the threat. The current `fear` preset has a relaxed open jaw plus `viseme_O`. That reads as
"oh!" (surprise), not terror.
- Remove `viseme_O`. Drop `jaw_open` to about 0.3.
- Add `mouthStretchLeft/Right` at 0.8–1.0, `mouthFrownLeft/Right` at 0.4–0.6,
  `mouthLowerDownLeft/Right` at about 0.5 (shows the bottom teeth), and `noseSneerLeft/Right` at
  about 0.3.
- Keep `eyeWideLeft/Right` 1.0 and `browInnerUp` 1.0. Use `browOuterUpLeft/Right` at about 0.6:
  the outer brow moves less than the inner one [V1].

**A2. Anger/strike: scrunch to the centre, but keep the eyes wide.** [V2]
For the key-in-the-eye beat, everything pulls to the centre of the face: `browDownLeft/Right` 1.0,
`noseSneerLeft/Right` 0.6–0.8, `mouthPressLeft/Right` or `mouthRollLower` 0.6, `jawForward` 0.3.
The eyes stay **wide and locked** (`eyeWideLeft/Right` 0.5–0.7), not squinted. The current
`strike` preset squints at 0.5, which reads as tired. Set squint to 0.1 at most.

**A3. A real relief smile pushes the lower lids up.** [V2]
For the hug, use `mouthSmileLeft/Right` 0.8–1.0 **plus** `cheekSquintLeft/Right` 0.7 **plus**
`eyeSquintLeft/Right` 0.4. A mouth-only smile looks fake. Brows can go slightly inner-up
(`browInnerUp` 0.3) for "relieved, nearly crying".

**A4. Big enough to read on a phone, and held.** (zackd plan, faces must act)
Hit each peak at 0.8–1.0 on the main shapes and **hold it 15–30 frames** (0.5–1 s). During the
hold, keep it alive with a tiny drift (±0.05) rather than freezing [V1: "live within an
expression"]. If a shape still looks weak at 1.0 on the Rocketbox head, raise its ceiling and go
past 1 (A9).

**A5. Brows lead, and they move fast.** [V1]
Brows change over 3–10 frames, snappy, and **2–4 frames before** the beat. When the brows go down,
pull the upper lids down a little too (`eyeSquint` 0.1–0.2) [V1].

**A6. Eyes dart in 1–2 frames, and the lids follow the eyes.** [V1]
The current gaze rig (DAMPED_TRACK on eye.L/eye.R toward an empty) moves the eyes over about 3
frames. Key the target empty with **constant interpolation**, or a 1–2 frame move, at each
look-change. Then add a little `eyeLookDown` lid follow when she looks down at the kid.

**A7. Blinks close fast and open slower.** [V1]
Per blink: closed (`eyeBlinkLeft/Right` 1.0) about 2 frames after the start, held 1 frame, open
about 4 frames later. Blink on the emotion changes (the code already does this). Never blink at
peak fear or during the stare at the croc.

**A8. The mouth never pops open for just 1 frame.** [V1]
Any mouth open or close takes at least 2–3 frames. Mouth-closed shapes (M, B, P) hold at least 2
frames.

**A9. bpy: key ARKit shapes on the Rocketbox head.** [V5] + Blender API
```python
mesh = mom_head_obj.data            # the mesh object that carries the 175 shape keys
kb = mesh.shape_keys.key_blocks
def find(suffix):                   # Rocketbox names may carry a prefix: match by suffix
    hits = [k for k in kb.keys() if k.lower().endswith(suffix.lower())]
    assert hits, suffix
    return kb[hits[0]]
def set_face(frame, **vals):
    for name, v in vals.items():
        k = find(name)
        if v > k.slider_max: k.slider_max = v + 0.2     # allow exaggeration past 1
        k.value = v
        k.keyframe_insert("value", frame=frame)
set_face(F(0.0), eyeWideLeft=1.0, eyeWideRight=1.0, browInnerUp=1.0,
         mouthStretchLeft=0.9, mouthStretchRight=0.9, mouthFrownLeft=0.5,
         mouthFrownRight=0.5, jawOpen=0.3, noseSneerLeft=0.3, noseSneerRight=0.3)
```
- Key **every** shape that a preset uses at **every** beat, including zeros. Otherwise a shape from
  the last beat hangs on.
- Never add or remove mesh geometry after shape keys exist. It breaks them [V5].
- Use `slider_min`/`slider_max` to clamp a shape that breaks the face (for example, cap jawOpen at
  0.6) [V5].

---

## B. Grabbing and pulling (keys in the fist, mom pulling the kid)

**B1. Grab and release with Child Of, done the safe way.** [V4]
Grab at frame G:
1. At G, key the object's loc/rot/scale where it touches the hand.
2. Add Child Of (target = mom armature, subtarget = `RightHand`), press **Set Inverse** once, key
   influence **1 at G** and **0 at G-1**.

Release at frame R:
1. At R-1, key the transform and influence 1.
2. At R, apply Visual Transform (`bpy.ops.object.visual_transform_apply()`), key the transform,
   then set influence 0 and key it.
3. Never press Set Inverse again after keys exist.

In bpy, Set Inverse is:
```python
ch.inverse_matrix = (mom.matrix_world @ mom.pose.bones['RightHand'].matrix).inverted()
```
**Note:** `anim.py` line about 336 sets `ch.inverse_matrix = Matrix()` (identity) and places the
keys in bone space by hand. That is fine *only* while the keys are always held. If the keys must
fly loose (dropped, or stuck in the eye), use the keyed-influence release above.

**B2. Mom pulling the kid out of the jaws.** [V4] + Blender API
Put an empty at the kid's hand or wrist. Give mom's arm an **IK** constraint (on `RightForeArm`,
chain length 2) targeting that empty. Child Of the kid's root to mom's hand only during the pull,
with keyed influence as in B1. That way the kid comes with her and doesn't slide through her.

**B3. Contact rule.** (zackd plan)
At every grab frame the hand must touch: no gap, no hand inside the body. The scan (E) checks it.

---

## C. The crocodile: lunge, bite, thrash, flinch

**C1. The lunge comes from the tail.** [V3]
In the BBC slow-motion attack, the tail drives the body up, the legs tuck against the body, the
head leads like the tip of a whip, and the mouth snaps shut at the top.
- Key the `hara`/`mune` lift about 2 frames after the tail push.
- `kubi`/`atama` lead the arc.
- Rotate the legs back flat against the body during the lunge.

**C2. Overlap down the tail.** [V7]
1. Key `sippo01` at its fastest frame, bent opposite to the direction of travel.
2. Copy its F-curve to `sippo02`…`sippo06`, shifting each **1–2 frames later** than the one before.
3. Scale each one's amplitude up toward the tip (Graph Editor `S Y`, or multiply the keys in bpy).
More delay reads heavier and more relaxed; less delay reads stiff.

**C3. Follow-through and overshoot on the jaw.** [V7]
When `ago` (the jaw) snaps shut, key: open, then shut, then **2–3 frames slightly past shut**
(overshoot about 3°), then back to shut. Head and tail keep moving 3–6 frames after the body stops.

**C4. The thrash after the fist (beat 2).** [V7] + [V3]
Roll the body side to side (`mune`/`hara` Z-rotation ±15–25°) on a 6–8 frame cycle. The tail
follows with C2's delay, and the head counter-rotates a little.

**C5. Flinch at the key (beat 4).**
- Snap the head away from the key in 2–3 frames.
- Squeeze the eyelid shut on that side.
- Open the jaw 5–10° (leading into the spit-out).
- Overshoot, then settle.
No blood (SCRIPT.md).

**C6. Eye detail.** [V3]
Croc pupils are vertical slits. Check the eye texture in close-ups.

---

## D. Water: the croc sliding back in (beat 6)

**D1. Cheap version first.** [V3]
Real croc re-entry shows a white crown splash, then spray, then expanding ring ripples, with water
sheeting off the belly. For a Short, ring ripples (Dynamic Paint wave, or a displaced ring texture
scaled up over 20–30 frames) plus a short white particle burst are often enough.

**D2. Mantaflow crown splash, if you want the real thing.** [V6]
1. Quick Liquid, with the domain packed tight around the water (smaller domain = faster bake).
2. The croc, or a stand-in proxy box, is **Effector**, subframes 5, small surface thickness. Key it
   above the water, then through it over 8–10 frames, with a little rotation.
3. A plain effector never gives a crown. The fix: add a **Force Field** to the proxy, Shape =
   **Surface**, Max Distance 0.15, Strength 30–50. Slow the fall slightly.
4. Domain settings: narrow band 10, resolution 128, timesteps max 8 / min 4.
5. Bake data, then bake mesh (upres 3). Add a Smooth modifier.
Bake on a low-poly proxy, not the rigged croc.

---

## E. The every-frame scan: required before anyone calls it done

The croc session already has a BVH scan (`anim.py` around line 552–640, writing `qa_scan.json`,
summarised by `scripts/scan_report.py`). Keep it. The rules:

**E1. "Done" means every row of `scan_report.py` shows 0 bad frames**, or each remaining bad frame
is written down as intended (for example, the fist touching the keys). The current `qa_scan.json`
still fails on:
- kid and croc overlapping at frames 1–9 (LeftUpLeg)
- mom's hand inside her thigh (54 triangle pairs)
- mom's thighs inside each other (101 triangle pairs)
- foot slide up to 4.9 cm
Fix those first.

**E2. Body-vs-body check, per frame.** (Blender API, not from a video)
```python
import bpy
from mathutils.bvhtree import BVHTree
dg = bpy.context.evaluated_depsgraph_get()
def tree(ob):
    e = ob.evaluated_get(dg); m = e.to_mesh()
    vs = [e.matrix_world @ v.co for v in m.vertices]
    fs = [tuple(p.vertices) for p in m.polygons]
    e.to_mesh_clear(); return BVHTree.FromPolygons(vs, fs)
sc = bpy.context.scene
for f in range(sc.frame_start, sc.frame_end + 1):
    sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get()
    n = len(tree(kid).overlap(tree(croc)))
    if n: print(f, 'kid x croc', n)
```
Run it for kid × croc, mom × croc, mom × kid, keys × croc (allowed only at the stab frame), and kid
legs × teeth.

**E3. Self-intersection on mom.** (Blender API, not from a video)
Split mom's mesh into hands, thighs and torso by vertex group (or build one BVH per group from her
evaluated mesh) and check hand × thigh, thigh × thigh and arm × torso every frame. That catches the
54 and 101 pairs above. To fix: move the hand 2–4 cm out from the thigh, or widen the stance.

**E4. The other checks** (zackd plan, section 8):
- feet on the ground (gap ≤ 1.5 cm)
- foot slide ≤ 1 cm while planted
- no jitter (no bone flips more than 10° between frames without a reason)
- camera never inside or within 15 cm of a mesh
- eyes on target within 8°
- the face actually changes at each beat: add a check that the summed shape-key change between beats
  is > 0.5
Then make contact sheets of every 6th frame and get an independent review before render.

## F. Tight hand grip, and the hand staying locked to the kid

Goal: mom's hand closes hard on the kid (no air gap, no fingers inside the arm), and once it grabs,
it moves with the kid exactly, with no sliding, until she lets go.

F1. Put the grip point first. Make an empty `GripR` (and `GripL` for a second hand) exactly where
    the palm should sit on the kid, e.g. on the kid's wrist or upper arm. Parent it to the kid's
    bone (Child Of the kid armature, subtarget `LeftForeArm` or `LeftArm`, then Set Inverse), so it
    rides with the kid every frame. [V9, V4]

F2. Drive mom's hand from that empty, not from keys. Two ways:
    - IK on mom's `RightForeArm`, chain length 2, target `GripR`, pole target an empty behind and
      below her elbow so the elbow doesn't flip. [V9, B2]
    - Or, if the hand is FK: Copy Location + Copy Rotation on mom's `RightHand` to `GripR`. [V9]
    Key the constraint influence: 0 one frame before contact, 1 on the contact frame, back to 0 at
    the release. At the release, Apply Visual Transform and key the hand, so it doesn't jump back. [V4, V8]
    In anim.py the hand is set per frame, so the same idea there is: from the contact frame on,
    compute the hand target as `kid_bone_matrix @ grip_offset` each frame, where `grip_offset` is
    stored once on the contact frame. That is the "lock". (Blender API, not from a video.)

F3. Find the true contact frame by scrubbing to the first frame the palm touches the kid, and start
    the lock there, not earlier, or the kid's arm will be dragged before she touches it. [V8]

F4. Close the fingers around the arm, not into it. Select the finger bones except the thumb and
    index, set the pivot to Individual Origins, and rotate them closed around the kid's arm; then
    pose the index and the thumb separately so the thumb wraps the other side. [V9]
    Tight grip look: on the pull frames add 5–10° more curl on every joint than the "just touching"
    pose, flex the knuckles (the middle joints bend more than the base), and spread the fingers a
    little less. Lead the squeeze by 2–3 frames before the pull starts, so the hand reads as gripping
    before the body pulls. (Animation rule, not from a video.)

F5. Close each finger until it touches, automatically (Blender API, not from a video):
    ```python
    import bpy, math
    from mathutils.bvhtree import BVHTree
    def bvh(ob, dg):
        e = ob.evaluated_get(dg); m = e.to_mesh()
        t = BVHTree.FromPolygons([e.matrix_world @ v.co for v in m.vertices], [p.vertices[:] for p in m.polygons])
        e.to_mesh_clear(); return t
    def close_finger(mom, mom_mesh, kid_mesh, bones, step=2.0, max_deg=90, back_off=1.0):
        """bones = e.g. ['RightHandMiddle1','RightHandMiddle2','RightHandMiddle3']"""
        dg = bpy.context.evaluated_depsgraph_get(); kid = bvh(kid_mesh, dg)
        for bn in bones:
            pb = mom.pose.bones[bn]; pb.rotation_mode = 'XYZ'; turned = 0.0
            while turned < max_deg:
                pb.rotation_euler.x += math.radians(step); turned += step
                bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
                if bvh(mom_mesh, dg).overlap(kid):      # first touch
                    pb.rotation_euler.x -= math.radians(back_off * step); break
            pb.keyframe_insert('rotation_euler')
    ```
    Use a vertex-group copy of just mom's hand for `mom_mesh` so it runs fast, check which axis
    curls on this rig first, and run it on the contact frame and every few frames during the pull.

F6. Cheap squash where she grips (optional, only if it is quick): a shape key on the kid's sleeve or
    forearm that pinches in 3–5 mm under the palm, keyed 0 → 1 over the squeeze frames. Or a
    Displace modifier on a vertex group under the hand, strength −0.004, influence keyed. Skip it if
    it costs more than a few minutes. (Blender API, not from a video.)

F7. Two hands on the kid: lock the first hand as in F2. For the second hand, put an empty where it
    grips, give that hand's controller Copy Location + Copy Rotation to the empty, then parent the
    empty to the kid (keep transform) so the second hand follows him too. [V9]

F8. The kid reacts to the pull: during the pull, the kid's arm bone is pulled toward mom (a Damped
    Track or a few degrees of rotation keyed on his shoulder and elbow), so the grip looks like force
    and not a hand hovering on a mannequin. (Animation rule, not from a video.)

F9. Scan check for the hands (add to the scan in E, run every frame of the grip window):
    - gap: for each fingertip bone tail and the palm centre, `kid_bvh.find_nearest(point)`; the distance
      must be ≤ 1 cm on every frame of the grip (≤ 0.5 cm for the palm). A bigger gap = "hand floats".
    - penetration: overlap pairs between mom's hand vertex group and the kid mesh must be 0, OR the
      deepest point must be under 3 mm (a light press is fine; a finger through the arm is not). Depth:
      for overlapping hand vertices, distance to the kid surface from inside.
    - slide: put the palm position into the kid bone's local space each frame
      (`kid_bone_world.inverted() @ palm_world`). It must drift ≤ 1 cm across the whole lock window.
    - squeeze timing: the summed finger curl on the pull frames must be higher than on the first
      contact frame.
    Report frame numbers for every failure in qa_scan.json, like the other checks.
    (Blender API, not from a video.)

## G. The crocodile never stands still

Goal: on every frame the croc is doing something: breathing, the tail swaying, the body and head
drifting a little, floating up and down in the water. No frozen frames, even while it waits.

G1. Add noise on top of the keyed animation with an F-curve Noise modifier. In the Graph Editor,
    select a channel, press N, open the Modifiers tab, Add Modifier → Noise. Scale = how slow the
    wobble is (bigger = slower), Strength = how big. Start with a small strength and a big scale;
    the default is far too jittery. [V10]

G2. Turn the noise off where it would break something. Tick Restrict Frame Range on the modifier and
    set start and end (with a few blend-in and blend-out frames), e.g. no noise during the lunge and
    the stab, where the keyed motion must stay exact. Drop noise on any channel that pushes the croc
    through the ground or the water surface; in the video only the vertical (Z) channel went through
    the floor, and the fix was to restrict or weaken just that one. [V10]

G3. Which channels on this rig (bone names from anim.py) and starting values:
    - tail `sippo01`–`sippo06` rotation: Noise scale 25–40 frames, strength 0.02–0.04 on the
      quaternion X/Y/Z channels, plus a different Phase (offset) per bone so the tail ripples instead
      of moving as one stick. Bigger strength toward the tip. [V10, V7]
    - body `hara`, `mune` rotation: scale 40–60, strength about half of the tail's.
    - head and neck `kubi`, `atama`: scale 30–50, very small strength (a few degrees at most) so the
      eye line for the stab stays true.
    - jaw `ago`: tiny noise (1–2°) only while the jaw is not clamped on the kid.
    - croc root location Z (floating): scale 40–60, strength 1–2 cm; restrict it on frames where the
      belly is on the bank. Lock the root X/Y noise near the kid.
    (Values are a starting point; the video shows the method, the numbers are for this rig.)

G4. Breathing: a slow cycle on `hara` (and a smaller one on `mune`), about one breath every
    2–3 seconds (48–72 frames at 24 fps), 1–2 % scale or 1–2° rotation. Key two poses and add a
    Cycles modifier, or add it in code as a sine term. (Blender API, not from a video.)

G5. Tail sway with overlap: each tail bone follows the one before it 1–2 frames later, and the tip
    overshoots. In anim.py this is already the `- i * 0.6` phase term on the tail loop: keep it and
    never let the amplitude go to 0 (the idle floor is the 2.5° term; keep at least that on every
    frame, including during the retreat). [V7, C2]

G6. Because anim.py sets the croc pose in code each frame, the simplest fix is in code: add a small
    idle term to every croc bone on every frame, e.g.
    `idle = math.radians(1.5) * math.sin(t * 2*math.pi * 0.35 + phase[bn])` for body and head,
    plus the breathing term, on top of whatever the beat does, and fade it with `smooth()` only
    around the exact keyed hits. Noise modifiers (G1) can be added after the keys are written as a
    second layer. (Blender API, not from a video.)

G7. It must not slide or pass through things because of the idle: noise is rotation-only on the
    tail, body and head; the root moves only in Z (floating), and only where it is in the water.
    The scan in E still has to show 0 croc×kid and croc×mom overlaps, and the croc must not dip
    under the ground plane on land.

G8. Scan check for "always moving" (add to the scan in E):
    - each frame, for every croc pose bone, store `bone.matrix` (pose space) and the root
      `matrix_world`; compare with the frame before. The croc's motion for that frame is the largest
      change in location (cm) or rotation (degrees) of any bone.
    - flag any run of 3 or more frames where that value is below 0.05 cm and 0.1°: "croc static".
    - also flag a run of 12+ frames where only one bone moves (e.g. only the tail): "croc stiff".
    - the result must be 0 static runs across the whole shot. Write the frame ranges into
      qa_scan.json.
    ```python
    import math
    def croc_motion_scan(sc, croc, f0, f1, eps_cm=0.05, eps_deg=0.1, run=3):
        prev, low, bad = None, [], []
        for f in range(f0, f1 + 1):
            sc.frame_set(f)
            cur = {b.name: b.matrix.copy() for b in croc.pose.bones}; cur['_root'] = croc.matrix_world.copy()
            if prev:
                d = 0.0; a = 0.0
                for k, m in cur.items():
                    d = max(d, (m.translation - prev[k].translation).length * 100)
                    a = max(a, math.degrees(m.to_quaternion().rotation_difference(prev[k].to_quaternion()).angle))
                if d < eps_cm and a < eps_deg:
                    low.append(f)
                else:
                    if len(low) >= run: bad.append((low[0], low[-1]))
                    low = []
            prev = cur
        if len(low) >= run: bad.append((low[0], low[-1]))
        return bad   # list of (first_frame, last_frame) static runs; must be []
    ```
    (Blender API, not from a video.)

## H. Kid held in the jaws: no floating, no stiff level body

**What the still shows.** The jaws are wide open, the kid's head just sits between them, and his body sticks out stiff and level in mid-air. Nothing closes on him and nothing hangs down.

**Why anim.py does that (croc branch):**
- `JAW0 = 0.64` keeps the jaw open on purpose ("measured clear of him"), so the teeth never touch him.
- KidA is parented to the croc's head bone `atama`, not the lower jaw `ago`, so a jaw move never carries him.
- He is laid flat on his back (`R` matrix) with only his head and shoulders between the jaws.
- His body runs the looped `run_short` clip with `plant_feet=False`. The hips are frozen and nothing pulls the legs down, so he reads as a stiff plank kicking in the air.

**Fix in Blender, step by step:**
1. **Bite point, not the head.** Put an empty `BITE` on the lower jaw at the waist or chest line of the kid, and give it a Child Of to the croc armature, bone `ago`. The teeth should land on his middle, not round his head.
2. **Hold him with Child Of, keyed on and off** [V11][V13]:
   - On KidA's `Hips` bone (pose mode), add Child Of, target the croc armature, bone `ago` (or the `BITE` empty).
   - Key influence 0 on the frame before the bite and 1 on the bite frame. Press Set Inverse once, at influence 1, and never again: each extra press adds a new pivot and throws him away [V13].
   - Release: on the last held frame key his loc/rot. On the next frame run Pose > Apply Visual Transform to Pose, key it, then key influence 0. Doing it in the other order makes a double transform and he jumps [V13]. He must sit perfectly still across those two frames.
3. **Close the jaw on him.** Drop the fixed `JAW0` for the hold. Per frame, find the jaw angle `j` where the upper and lower teeth just touch his torso: bisection on `j`, measured with BVH, gap ≤ 1 cm and no tooth deeper than 3 mm. Then add the croc's chewing shake on top. The mouth ends up mostly shut on his waist, not wide open.
4. **Let him hang.** Replace `run_short` for the hold with a hang pose keyed by hand or from a "carried" clip:
   - Spine bends over the lower jaw. Head and shoulders droop toward the ground on one side, legs droop on the other. The feet sit well below the hips.
   - Arms hang down and reach a little (toward mom), with loose wrists.
   - Kicks are small and layered on top with the F-curve Noise modifier, Restrict Frame Range on [V10], or small keys, not a full run stride.
5. **Weight and follow-through.** When the croc shakes or turns its head, each limb lags its parent by about 2 frames: upper leg, then shin, then foot; upper arm, then forearm, then hand [V14][V7]. Hold the pose to the stop, then let the chain swing past it. The croc's head dips a little on the bite and while it holds him, because he has weight.
6. **Check it.** Scrub at 25% speed with Motion Paths on his feet and hands (Armature Data > Motion Paths, Around Frame ±5) [V12]. The paths should swing in loose arcs that follow the head shakes, not slide flat.

**Scan checks for this case** (run per frame over the whole hold; all must pass):
- `jaw_torso_gap` ≤ 1 cm on upper and lower jaw, and `jaw_penetration` < 3 mm.
- `hips_drift_in_jaw`: KidA's Hips position in `ago`-local space moves ≤ 1 cm between frames (no sliding in the mouth).
- `jaw_wide_open_while_held`: flag any held frame where `j` is more open than the measured closed-on-torso value + 0.1.
- `head_only_in_jaws`: flag when Head is the bone nearest the jaw while the torso gap is > 5 cm. That is exactly the still.
- `stiff_level_body`: flag when either foot is not at least 12 cm below the Hips in world z, or the thigh points more than 60° from straight down, for 4+ frames in a row.
- `no_follow_through`: flag 3+ frames where the croc head rotates > 2° per frame but the hands and feet keep the same position relative to the Hips.

```python
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def bvh(obj, dg):
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    me.transform(ev.matrix_world)
    t = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [p.vertices[:] for p in me.polygons])
    ev.to_mesh_clear()
    return t

def wpos(rig, bone):
    return rig.matrix_world @ rig.pose.bones[bone].head

def scan_hold(croc, croc_mesh, kid, kid_mesh, f0, f1, torso_ids):
    """torso_ids: vertex indices of the kid's waist/chest. Returns a list of (frame, problem)."""
    sc = bpy.context.scene
    bad, prev_local, prev_rel, prev_head_rot = [], None, None, None
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        tc = bvh(croc_mesh, dg)
        ev = kid_mesh.evaluated_get(dg)
        me = ev.to_mesh()
        torso = [ev.matrix_world @ me.vertices[i].co for i in torso_ids]
        ev.to_mesh_clear()
        gap = min(tc.find_nearest(p)[3] for p in torso)
        if gap > 0.01:
            bad.append((f, 'jaw_torso_gap %.3f' % gap))
        hips = wpos(kid, 'Hips')
        head = wpos(kid, 'Head')
        if tc.find_nearest(head)[3] < gap and gap > 0.05:
            bad.append((f, 'head_only_in_jaws'))
        ago = croc.matrix_world @ croc.pose.bones['ago'].matrix
        local = ago.inverted() @ hips
        if prev_local is not None and (local - prev_local).length > 0.01:
            bad.append((f, 'hips_drift_in_jaw'))
        prev_local = local
        feet = [wpos(kid, 'LeftFoot'), wpos(kid, 'RightFoot')]
        if min(hips.z - p.z for p in feet) < 0.12:
            bad.append((f, 'stiff_level_body'))
        rel = [p - hips for p in feet + [wpos(kid, 'LeftHand'), wpos(kid, 'RightHand')]]
        head_rot = (croc.matrix_world @ croc.pose.bones['atama'].matrix).to_quaternion()
        if prev_rel is not None and prev_head_rot is not None:
            turned = prev_head_rot.rotation_difference(head_rot).angle > 0.035
            still = max((a - b).length for a, b in zip(rel, prev_rel)) < 0.003
            if turned and still:
                bad.append((f, 'no_follow_through'))
        prev_rel, prev_head_rot = rel, head_rot
    return bad
```
Penetration (< 3 mm) uses the same `overlap()` and inside test already in section F. Turn single-frame flags into runs (4+ frames for `stiff_level_body`, 3+ for `no_follow_through`) before failing the render. (Blender API, not from a video.)

---

## I. Strikes and grips that actually land

**What the still shows.** Mom's right arm is fully stretched with the fist in the air, away from the croc. Her hand with the keys on the croc's back looks fine.

**Why anim.py does that:** only two things are aimed at a target. The right-hand key stab is IK-aimed at the eye around `T_PUNCT`, and the hammer-fist beats are moved onto the top of the head in the pound zone. Every other frame keeps the raw mocap arm, and the pound zone lets a raised fist go free ("a fist raised for the next blow is free"). So between beats, and in clips like `pay_handover`, the arm reaches straight out at nothing.

**Fix in Blender, step by step** [V12]:
1. **Arms on IK.** Bake the mocap arm motion onto IK hand controls over the whole shot, so a hand can be pinned to a spot.
2. **Correction layer, mocap untouched.** Push mom's mocap Action down into the NLA. Make a new Action on top and set its blend mode to Combine, so your fixes add onto the mocap like an adjustment layer.
3. **A target for every hit.** For each strike or grip, put an empty on the croc (or the kid) at the hit frame, snapped to the surface with `closest_point_on_mesh`, and parent it to the nearest croc bone (`atama`, `kubi`, `mune`) so it rides with the thrashing. This extends what line 797 already does for the stab to every punch and grab, both hands.
4. **Key the hit** (Location & Rotation keying set, Auto Keying on):
   - Neutral key (type Extreme) 5 to 6 frames before contact.
   - Contact key: move the hand control onto the target empty.
   - Hold 1 to 3 frames on contact, with the croc reacting (head jerks away, a small squash).
   - Duplicate the neutral key (Shift D) about 5 frames after, so the fix blends back out. The gap to the contact key sets how fast.
   - Keys only 1 frame apart look like a snap; move one back 1 to 2 frames.
5. **Elbow never locks.** If the arm goes fully straight, move the hand control closer to her body so the elbow keeps a slight bend [V12]. A real punch lands with a bent elbow.
6. **Raised fist = wind-up, not a pose.** Between beats the fist goes up and back over her shoulder, close to the head, then comes down on the croc. It never stops in the air pointing at nothing.
7. **Eyes on the target.** Aim her head and eyes at the target empty a few frames before each hit.
8. **Arc check.** Motion Paths on both hands, Around Frame ±5, step 1 [V12]. Look for smooth arcs and no sudden turns. Fix the keys that make a sharp corner.
9. **Bake.** Push the correction down and bake to one Action with NLA Bake Action, Visual Keying on. Mute the old tracks and check before deleting them.

**Scan checks for strikes and grips:**
- `hand_contact_gap`: on every contact frame, fist or palm surface to the target mesh ≤ 1 cm.
- `punching_air`: flag any frame where the elbow angle is > 165° and the hand is > 5 cm from the croc and the kid. That is exactly the still.
- `hand_penetration` < 3 mm (reuse the section F test).
- `sharp_turn`: flag frames outside contact where the hand's direction changes by > 90° between two velocity steps.
- `gaze_off_target`: flag contact frames where her head's forward axis is more than 30° off the line to the target.

```python
import math
from mathutils import Vector

def elbow_angle(rig, side):
    s = rig.pose.bones[side + 'Arm'].head
    e = rig.pose.bones[side + 'ForeArm'].head
    w = rig.pose.bones[side + 'Hand'].head
    a, b = (s - e).normalized(), (w - e).normalized()
    return math.degrees(a.angle(b))

def scan_strikes(mom, croc_mesh, kid_mesh, f0, f1, contact_frames, bvh):
    """contact_frames: {frame: side}. bvh(obj, dg) as in section H. Returns (frame, problem)."""
    import bpy
    sc = bpy.context.scene
    bad, path = [], {'Left': [], 'Right': []}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        tc, tk = bvh(croc_mesh, dg), bvh(kid_mesh, dg)
        for side in ('Left', 'Right'):
            hand = mom.matrix_world @ mom.pose.bones[side + 'Hand'].tail
            d = min(tc.find_nearest(hand)[3], tk.find_nearest(hand)[3])
            path[side].append(hand)
            if contact_frames.get(f) == side and d > 0.01:
                bad.append((f, side + ' hand_contact_gap %.3f' % d))
            if elbow_angle(mom, side) > 165 and d > 0.05:
                bad.append((f, side + ' punching_air'))
            p = path[side]
            if len(p) >= 3 and f not in contact_frames:
                v1, v2 = p[-2] - p[-3], p[-1] - p[-2]
                if v1.length > 1e-4 and v2.length > 1e-4 and math.degrees(v1.angle(v2)) > 90:
                    bad.append((f, side + ' sharp_turn'))
    return bad
```
Bone names follow the Mixamo-style kid rig; on mom's Rocketbox rig map them to her upper arm, forearm and hand bones first. Run it after the pound zone and the stab are written, so it sees the final arms. (Blender API, not from a video.)

---

## Sources

- [V1] "How to Animate the Face in 8 Minutes", AnimSchool (Scott McWhinnie). https://www.youtube.com/watch?v=BBJ24kOttTU
- [V2] "Facial Expression Animation: Conveying Emotion", Animation Mentor (Myles Jackson). https://www.youtube.com/watch?v=bTy42SHv-zc
- [V3] "Crocodile Attack In Slow Motion", BBC Earth (reference only; key frames 3:20, 3:21, 3:33). https://www.youtube.com/watch?v=5kuuayDtkgA
- [V4] "Child Of Constraint Shot Example | Blender Rigging For Animation", Level Pixel Level. https://www.youtube.com/watch?v=jXCq8CncEeA
- [V5] "Shape Keys for Beginners (Blender Tutorial)", Ryan King Art. https://www.youtube.com/watch?v=Kumk-reupso
- [V6] "Simple Hack for Better Crown Splash Simulation with Blender 3D", CrossMind Studio. https://www.youtube.com/watch?v=Y_C4jpisngA
- [V7] "Animation fundamentals in Blender - Overlapping, Follow through and overshoot", Pierrick Picaut. https://www.youtube.com/watch?v=T5R4GT-cuz4
- [V8] "How to Pick up and Throw objects in Blender", MK Graphics. https://www.youtube.com/watch?v=UdQhwOaxnZA
- [V9] "Blender Rigging Tutorial: How to Make a Character Hold a Rifle with Both Hands", MK Graphics. https://www.youtube.com/watch?v=y2iPJBHZkvM
- [V10] "How to Create RANDOM MOVEMENT in Animations with NOISE!", The CG Essentials (Justin Geis). https://www.youtube.com/watch?v=cO4OKaM8SnQ
- [V11] "Blender: The 'Child Of' Constraint Demystified", Johnny Matthews. https://www.youtube.com/watch?v=ul6dDAOc7zY
- [V12] "Clean Up Fight Mocap in Blender — IK Hands & NLA Workflow", 22722studios. https://www.youtube.com/watch?v=xIuN9_tymxc
- [V13] "Child Of Constraint Shot Example | Blender Rigging For Animation", Level Pixel Level. https://www.youtube.com/watch?v=jXCq8CncEeA
- [V14] "Give Your Characters Life | Follow through | Animation Tip | Blender 2.8", Grant Abbitt. https://www.youtube.com/watch?v=gKRyurFWwDM

Not found as a good video: a Python intersection-check tutorial, a croc-in-Blender animation
tutorial and a free finger-contact tutorial (the one found was an ad for a paid add-on, skipped). Those parts come from the Blender API and the zackd plan, and are marked that way above.
