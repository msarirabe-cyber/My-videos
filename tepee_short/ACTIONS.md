# ACTIONS - tepee_short (UPDATES 2026-11-29 rule 2). 100% mocap. SHE NEVER HOLDS ANYTHING.
Character: Awinita (assets/characters/cast/awinita, MakeHuman/MPFB rebuild of "Awinita" by Seleech, CC BY 4.0), 1.62 m.
Hands: never touch any prop. Fingers = relaxed pose (posefix.relax_hands); pointing hand = index straight, others curled.
Every clip applied with posefix.apply_clean (smoothing, foot plant, joint limits, head levelled = owner upright rule).

| beat | time (s) | action | mocap clip [section s] | bones driven | hands touch |
|---|---|---|---|---|---|
| 1 | 1.1-2.7 | walks across prairie, pole bundle slides behind her on its own | walk [0.5-2.5] | whole body | nothing |
| 2 | 2.7-5.1 | stops, points at the ground -> 3 poles slide out | point [10.0-12.0] | whole body | nothing |
| 3 | 5.1-7.2 | watches poles topple in the gust | idle_still [1.0-3.1] | whole body | nothing (relaxed) |
| 4 | 7.2-8.3 | points at pole tops (rope winds itself) | point [5.0-6.2] | whole body | nothing |
| 4 | 8.3-10.1 | gestures upward -> tripod rises, feet spread | point_direct_traffic [20.25-21.0] then [18.0-18.75] | whole body | nothing |
| 5 | 10.1-12.3 | waves the poles in like directing traffic | point_direct_traffic [6.0-8.2] | whole body | nothing |
| 6 | 12.3-14.7 | stands, braids/dress blow in wind | idle_still [3.0-5.4] | whole body | nothing |
| 7 | 14.7-19.5 | watches hides sew themselves, small nod | idle_still [5.0-9.8] + mocap.nod (head) | whole body + head nod | nothing |
| 8 | 19.5-22.9 | stands inside, watches fire catch | idle_still [1.0-4.4] | whole body | nothing |
| 9 | 22.9-24.2 | walks out of the door | walk [0.5-1.8] | whole body | nothing |
| 10 | 24.2-28.9 | points up at a smoke flap -> its pole swings | point [5.0-6.5] then idle_still | whole body | nothing |
| 11-13 | 28.9-40.2 | off-frame / small in wide shots: calm idle | idle_still | whole body | nothing |
| 14 | 40.2-45.8 | stands in the doorway, looks at the sunrise | idle_still | whole body | nothing |
| 15 | 45.8-51.6 | walks away across the prairie, bundle slides behind | walk (looped sections) | whole body | nothing |

Not used: no clip for carrying/holding (she holds nothing by design). Nods = mocap.nod (allowed head motion).
