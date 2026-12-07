# ACTIONS - who does what, which mocap clip drives it, which bones, what the hands touch (UPDATES 2026-11-29 #2)
Man = psx_walk_cycle_man ("You" from 30 IQ), one copy per scene (hard cuts), CMU mocap through mocap/mocap.py, smoothed (Gaussian), sideways lean removed (30 IQ `upright`).
Body motion is mocap only. Added by hand, as the rules allow: finger curl for grips, face textures, head turn toward the phone, and hand-on-prop IK of the forearm in 6a/6b (the same method as 30 IQ scene_bath shot 7).

| Shot | Character | Action | Clip (seconds of the clip) | Bones driven | Hands touch |
|---|---|---|---|---|---|
| 1 + 1b | man, seated on the toilet | scrolls the phone, then jolts up at the bite (0.95 s) | body: `get_up_from_chair` 1.55-2.5 seated, then 2.5-4.3 at 1.35x (the stand-up); arms: `look_at_device` 2.4-6.0, layered on the arm bones only, blended out over 8 frames at the jolt | whole body; arms = Arm/Forearm/Wrist/Fingers L+R from look_at_device | right hand holds the phone in front (phone parented to the hand every frame, fingers curled round the back); left hand loose |
| 2-4 | man, standing in a towel, bent over the bowl | leans over the bowl, frozen with his mouth open (2), stares (3, 4) | `place_object` 2.80-3.02 (the bend), held | whole body | nothing (hands hang beside his knees) |
| 2-4 | snake | head risen out of the water, looking up at him; on "dominance" it sinks back 8 cm and tips its head | procedural spine curve on the 98 body bones (the PROMPT asks for the spine bones) | head + head.001-098 | - |
| 5 | man in a towel | crouched, pulls the tail up and back like a rope | `drag_heavy` 2.3-4.0 | whole body | right fist round the tail 25 cm from its tip (the tail goes through the fist); left hand loose |
| 5 | snake | tail pulled up out of the water | spine curve through his fist | body bones | - |
| 6a/6b | man in a towel | crouched by the snake, feeds the tail into its mouth, pushes on each gulp | `kneel` 1.7-2.3 (the crouch), held; forearm IK: right wrist to the tail 6-10 cm before the mouth, left wrist above the head | whole body + IK on Forearm_L/R (chain 2) + wrist aim | right fist round the tail; left fingertips on top of the snake's head |
| 6a/6b | snake | lies in a ring, tail in its own mouth; the ring shrinks on 7 gulps; pops at 17.55 s | ring curve (the mouth fixed, radius = visible length / 2π); swallowed bones collapse inside the head | body bones + head | - |
