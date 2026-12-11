# mouse_short - action table (UPDATES 2026-11-29 rule 2)

| Beat (s) | Character | Action | Mocap clip / driver | Bones | Hands touch |
|---|---|---|---|---|---|
| 0-4.6 | Jake (patient) | asleep on his back on the sofa, mouth open | CMU 111_12 lay_down, last second slowed (lying still) | all | sofa seat (rest) |
| 4.6-13.2 | Jake | lying on the hospital bed, awake: worried, mouth open for the tube, smile at the end; head turns ~0.3 toward the mouse | same clip; face shape keys; head Damped Track 0.3 | all + face | mattress |
| 0-13.2 | Doctor (Jake copy in scrubs) | stands at the head of the bed, calm idle | CMU 113_21 idle_still | legs, spine, head (upright fix: no sideways lean, nod <= 8 deg) | - |
| 6.4-11.2 | Doctor | holds the tube with both hands, feeds it 8 cm toward the mouth, pulls it back 12 cm | 113_21 + two-bone arm IK to the tube (the prop drives the hands; no clip for endoscopy exists) - stated exception | arms | tube: R hand at the palm, L hand behind it; fingers curled 65/70/50 deg, thumb opposed |
| 0-2.2 | Mouse | runs up his chest, over the chin, into the mouth, slides down to the stomach | model's own run cycle; path keyed every frame | mouse rig | - |
| 2.2-9.4 | Mouse | sits in the stomach; bounced by two heaves, stays in | model's idle | mouse rig | - |
| 9.4-10.45 | Mouse | carried out behind the tube tip | idle | mouse rig | tube tip |
| 10.45-13.2 | Mouse | hops onto his chest and sits facing him | model's jump, then idle | mouse rig | his shirt |
