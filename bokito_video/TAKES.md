# Bokito video - Zack D takes (Solo, Dec 21: "Zack D takes and zooms"; replaces the one continuous camera in PLAN.md)

Rules for every take (CLAUDE.md Zack D guide + Solo's rules):
- A take is one continuous camera move of 2-4 s (up to 4-5 s on a big reveal). The camera never stops inside a take,
  and no two takes in a row use the same move (push, pull, rise, drop, slide, arc, track, tilt, through-object).
- What the voice says is on screen AT that word (column "on screen"). Checked line by line against
  assembly/captions.txt. Injuries are shown non-graphically (bandages, X-ray).
- Subject in frame 0 of every take and already moving; the key action lands within ~0.7 s.
- Transitions between takes are done in assembly (bk_post.py) from the rendered frames, so a helper only renders its
  takes back to back: the camera jumps at the listed cut frame. ZOOM = punch-in: the last 4 frames of the take scale
  1.00 -> 1.30 into the frame centre, the first 4 of the next scale 1.30 -> 1.00. WHIP = 6-frame sideways slide in
  the direction of the next subject. DISS = 5-frame cross-dissolve (match on the same face or object in the same spot;
  the helper renders 3 extra frames after the cut for it). IN = in-camera (foreground wipe or flying through glass:
  no jump). All transitions are SHARP: no motion blur (Solo, Nov 19), only the fast scale/slide.
- Frame = 1 + round(seconds x 30). Ranges per helper below are the frames each helper renders (no overlap now).

| take | seconds | voice | on screen (what the words say) | camera move | out |
|---|---|---|---|---|---|
| **A** | | | **Berlin Zoo, frames 1-441** | | |
| A1 | 0.0-3.0 | In 1996 a baby gorilla was born | newborn baby Bokito in the straw, his mother's hands round him, he squirms | slow pull-back from his face | ZOOM |
| A2 | 3.0-6.4 | at the Berlin Zoo. His name was Bokito. | the Berlin indoor enclosure seen from the visitor side (mother, baby, rocks); on "Bokito" 5.1 he is centred | drop from high and wide, push to the baby | WHIP |
| A3 | 6.4-9.7 | Four months later, a Dutch woman named Yvonne de Horde | the baby, bigger now, playing by the glass; Yvonne walks up to the glass outside, stops on "Yvonne" 8.7 | over the baby's shoulder, slide to her | DISS (her eyes) |
| A4 | 9.7-12.3 | saw him for the first time. And she | her face at the glass, eyes on him, little wonder | slow push in on her eyes | IN |
| A5 | 12.3-14.7 | fell in love. Literally. | hearts pop into her eyes + smile (12.4), hold on "Literally" | arc a little round her face | ZOOM |
| **B** | | | **album + road, frames 442-942** | | |
| B1 | 14.7-16.8 | She started collecting photos of him | top-down: her hands put baby Bokito photos into the album, it opens | top-down creep | WHIP |
| B2 | 16.8-18.2 | then videos | a real video playing: her TV / camcorder screen showing baby Bokito MOVING (not a still) | over her shoulder at the screen, push | ZOOM |
| B3 | 18.2-22.4 | She watched him grow from a tiny baby into a huge silverback | pages flip, photos grow tiny baby -> silverback (subscribe button grows with him) | top-down glide over the pages | IN |
| B4 | 22.4-25.3 | And as the gorilla grew, so did her love | hearts rise off the silverback photo; she smiles over the album | rise from the page to her face | ZOOM |
| B5 | 25.3-29.5 | In 2005 Bokito was moved to another zoo, in Rotterdam. | top-down aerial over a road: truck with Bokito's crate ("moved" 27.2), it drives on | aerial drop toward the truck | WHIP |
| B6 | 29.5-31.4 | So Yvonne followed him there. | through her windshield: Yvonne driving behind the truck | push in through the windshield | ZOOM |
| **C** | | | **Rotterdam glass, frames 943-1872** | | |
| C1 | 31.4-34.1 | Four times a week she would come to his enclosure | she arrives at the glass again and again: 3 quick match-dissolves of her walking up, other coat each visit (4 visits) | same framing, slow slide | WHIP |
| C2 | 34.1-36.6 | often with her husband. And every visit | husband steps in beside her at the glass | low slide past them | DISS |
| C3 | 36.6-38.4 | she would do the same thing | from inside: over Bokito's shoulder, she at the glass | push over his shoulder | ZOOM |
| C4 | 38.4-41.1 | She would press her hand flat against the glass | macro: her palm comes onto the glass and presses flat (38.6) | macro tilt up the hand | IN |
| C5 | 41.1-43.5 | She would stare straight into his eyes | her eyes close, then the camera passes through the glass to HIS eyes on "his eyes" 42.4 | push through the glass | ZOOM |
| C6 | 43.5-45.9 | and she would smile. She was convinced | her smile (43.9), low angle | low rise to her face | IN (bubble grows) |
| C7 | 45.9-47.9 | they shared a special bond | dream bubble from her head: the two staring through the glass, hearts between them | slow creep on the bubble | ZOOM (bubble pops) |
| C8 | 47.9-50.4 | But she didn't know that to a gorilla, staring | over Bokito's shoulder: she stares at him | slide behind his shoulder | WHIP |
| C9 | 50.4-52.3 | into his eyes and showing your teeth | macro on her big grin, white teeth (51.7) | macro pull back | ZOOM |
| C10 | 52.3-54.7 | isn't love. It's a challenge. | Bokito's face: brow drops, glare, one chest beat on "challenge" 53.6 | low angle push | WHIP |
| C11 | 54.7-57.6 | The zookeepers saw what she was doing and warned her to stop | keeper walks up, waves her back from the glass | track with the keeper | IN |
| C12 | 57.6-60.5 | touching the glass and stop looking him in the eyes | keeper points at her hand on the glass (57.9), then at her eyes (59.0) | tilt from the hand up to her eyes | ZOOM |
| C13 | 60.5-62.4 | She ignored them. Then came | she turns back to the glass and smiles; keeper shakes his head | arc round her | WHIP |
| **D** | | | **attack, frames 1873-2532** | | |
| D1 | 62.4-64.9 | May 18, 2007. | the Rotterdam zoo that sunny day: wide, crowds, the couple at the glass | high crane drop | ZOOM |
| D2 | 64.9-68.3 | Yvonne and her husband finished their visit and turned to walk away | they turn from the glass (67.0) and walk away along the path | camera leads in front, low | IN |
| D3 | 68.3-70.9 | Behind them there was a loud splash | over their shoulders: big splash in the moat behind them (69.4); they and the visitors flinch round | over-shoulder, swing to the splash | ZOOM (onto Bokito) |
| D4 | 70.9-74.0 | Bokito had leaped across the moat around his enclosure | Bokito climbs out of the moat over the wall, wet, roars | low angle rise as he comes over | WHIP |
| D5 | 74.0-75.9 | He ran past every other visitor | Bokito charging on all fours (Running Crawl), EVERY visitor runs and screams | camera runs alongside him | ZOOM |
| D6 | 75.9-78.1 | straight for her. He grabbed her | Yvonne running, looking back (turn starts at once, 0.6-0.9 s); he catches her arm on "grabbed" 77.3 | tracking in front of her | IN (bench wipe) |
| D7 | 78.1-80.0 | He dragged her across the ground | wide-ish, partly behind a bench: he pulls her along the grass | slow slide behind the bench | ZOOM |
| D8 | 80.0-82.3 | He bit her again and again | non-graphic: white flash 3 frames on "bit" 80.1, then screaming visitors and her husband shouting | push on the faces | WHIP |
| D9 | 82.3-84.4 | By the time the keepers got him back inside | keepers run in, Bokito goes back through his door | top-down aerial | ZOOM |
| **E** | | | **hospital + ending, frames 2533-3166** | | |
| E1 | 84.4-86.3 | she had over a hundred bite wounds | Yvonne on a stretcher / bed, MANY bandages on her arms and legs (non-graphic), camera glides along them | slide along the bandages | IN (X-ray) |
| E2 | 86.3-89.9 | a broken wrist, a broken arm, and a crushed hand | X-ray cutaway of her arm: crack in the wrist (86.5), crack in the forearm (87.5), hand bones cracked (88.5) | glide wrist -> arm -> hand | ZOOM |
| E3 | 89.9-92.0 | But here's the strange part. From her | outside the hospital window | push through the window | IN |
| E4 | 92.0-94.6 | hospital bed, she wasn't angry at him | Yvonne in bed (cast, blanket), calm, soft face | arc round the bed | WHIP |
| E5 | 94.6-96.0 | She told reporters | reporters with mics, she answers | slide past the reporters | IN (bubble) |
| E6 | 96.0-98.4 | that when she smiled at him, he smiled back | memory bubble from her head: she smiles at the glass (96.3), Bokito bares his teeth back (97.1) | slow creep on the bubble | DISS |
| E7 | 98.4-100.2 | She called him her darling | her eyes on the framed photo of Bokito by the bed, small smile | push to the photo | IN (photo fills) |
| E8 | 100.2-102.3 | The gorilla who nearly killed her? | the photo becomes the real Bokito behind his glass, low angle, staring | low push | ZOOM |
| E9 | 102.3-105.5 | He was still her sweetheart. | Bokito behind the glass, calm; still creeping at the last frame | slow push (keeps moving) | end |

## What each helper changes
- **All (A-E):** camera = takes above, one key set per take, jump at each cut frame; never the same move in two takes
  in a row; frame ranges above (no overlap); stills = one per take (mid-take) at low quality for Solo's OK; run
  `bk_motion_scan.scan` + REALLIFE list + gorilla light rig (BEATS.md, "Scans and rules added Dec 21").
- **A:** add A1 (newborn with mother's hands) and A4/A5 split; the walk-up to the glass in A3.
- **B:** B2 must be a moving video on a screen (not a photo); B5/B6 as listed; render ends at 942.
- **C:** new C1 (4 arrivals, match-dissolve outfits), C5 through-glass to his eyes, C9 teeth macro, C10 chest beat,
  C12 point at hand then eyes, C13 turn back; render the memory picture for E6 (her smiling at the glass, Bokito
  baring teeth back, same look as the dream picture) to /mnt/project-files/bokito_video/dream/memory_smile_back.png.
  C no longer has to end on D's first frame (cut now).
- **D:** D1-D9 as listed, starting at frame 1873 and ending at 2532 (the injury list moves to E); Bokito uses
  Solo's Running Crawl clip in D5; everyone flees in D5/D6; her turn with no pause and a real-length turn.
- **E (main thread):** E1 bandages + E2 X-ray cutaway are new; E5/E6 memory bubble; ranges 2533-3166.
- **Assembly:** bk_post.py applies ZOOM / WHIP / DISS at the cut frames (CUTS.txt, written from this table).
