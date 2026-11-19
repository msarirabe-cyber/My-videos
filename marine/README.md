# Rigged marine

- `marine_rigged.blend`: the "Fig 36" Vietnam-era US Marine, rigged and ready to animate (Blender 5.x).
  - 1.83 m tall, feet on the ground at the origin, facing -Y, in a T-pose.
  - Armature `MarineRig` has 19 bones: hips, spine, chest, neck, head, and on each side clavicle, upper_arm, forearm, hand, thigh, shin and foot (.L is his left, on the +X side).
  - All 9 meshes are bound with automatic weights. The bandolier, buckles and pouches are limited to the torso bones, and the helmet and eyes follow the head only.
  - All 13 textures are packed into the file.
- `marine_rig.py`: rebuilds the rigged file from `Fig 36.fbx` and its `textures/` folder.
- `marine_anim.py`: makes the 3-second walk, sprint and salute test (`outputs/marine_rig_test.mp4`).
