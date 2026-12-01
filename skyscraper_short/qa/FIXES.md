## Problems found and fixed (scans + my own look at every pass)

| # | Problem (where) | Found by | Fix |
|---|---|---|---|
| 1 | Tripod leg hanging over the parapet edge into the air (stills) | owner + tripod scan | the hang/phone spot was at the building's chamfered corner where the parapet top steps back; moved to the straight front, all 3 feet on the stone (1.9 mm) - see `qa/before_after/tripod.png` |
| 2 | Hands floating above the ledge, arms crossed over the head, body looking cut in half (stills) | owner + grip scan | left/right were swapped for a man facing the wall; new crimp grip (palm on the face, fingers hooked over the corner, pads on top), wrists IK'd to the edge every frame, legs from the standing clip so they hang straight - see `qa/before_after/hang.png` |
| 3 | Hand skin 3-7 mm inside the stone after the fit | grip scan | an unkeyed location offset left on the hand bone by the rotation step leaked to every frame; rotation-only now (1.5 / 1.1 mm on every hang frame) |
| 4 | Legs folded up to the hands in every hang | visual check | the leg mask used the roof height as its floor (leg IK reached 300 m up); fixed |
| 5 | Chest above the ledge / body leaning back 40 deg at the top of the pull-ups (a bar pull-up, impossible against a wall) | visual + wrist-error check | torso kept upright from the clip's dead-hang frame; the clip's own rise (hips below hands) drives the pull-up; wrists exact (0.0 mm) |
| 6 | Hand slid down into the stone during the finger slip | grip scan | the slip slides the hands outward only |
| 7 | Fall started 19 m below the ledge / landing pose blended with empty frames (body flicked toward the origin, feet "sliding 3.6 m") | feet scan + track check | hard joins at the fall start and the landing |
| 8 | Shins through the button plinth, hips not touching the button in the gag | set scan | shallower plinth; his distance fitted so the jeans reach the pill face (2 mm) at the thrust peaks and the shoes clear the plinth (62 mm) |
| 9 | Arms of the dance clip reaching into the button; then hands into his chest | set + self scans | arms thrown up in a 'woo' (CMU cheer, arms only) with hands kept 12 cm in front of the button face; shoulders level |
| 10 | Fall onto the back: legs kicking into the button, body under the pavement (CMU falls were captured onto a crash mat) | set + feet scans + side renders | collapse from CMU lay_down (6x speed) rotated so he ends head-away from the button; knees limited to 136 deg; thighs 5 deg apart; smoothed floor lift (nothing under the pavement) |
| 11 | Camera jumped 5 m at the release, stopped dead at every key | camera scan | the camera rides with him through the fall (offset eased over 0.4 s); smooth handles keep velocity through keys |
| 12 | Wrist bent 89 deg / head-tilt false alarms | joint scan review | scan bug (un-normalized bone axis) fixed; real wrists <= 65 deg |
| 13 | Head tilted sideways in idle poses (owner rule: posture straight) | joint scan | `fixes.upright` removes the sideways lean of spine/neck/head on standing beats |
