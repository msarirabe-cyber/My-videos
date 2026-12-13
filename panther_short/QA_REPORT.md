# panther_short - QA report

Final: `outputs/panther_final.mp4` (1080x1920, 1.1x speed, subtitles, SUBSCRIBE/LIKE pop-ups, no bell, LUFS -8).
Final: 18.5 s, 1080x1920, -9.6 LUFS integrated. Post (subtitles, pop-ups, mix, encode): 20 min.
Render: Cycles CPU, 16 samples + OpenImageDenoise, 720x1280, Lanczos upscale to 1080x1920. ~17-25 s per frame;
488 frames split over this session (1-100) + 4 helper sessions (101-197, 198-294, 295-391, 392-488), all at commit 67ab8c4.

## Every-frame scan (scripts/pt_scan.py, outputs/scan.json) - 488 / 488 frames

| Scan | Frames checked | Failures (first run) | Failures (final) |
|---|---|---|---|
| Joint limits, Jake + 4 visitors (CLAUDE 10.2) | 488 | 150 (knee hyper-extension in the idle / idle_standing clips) | 0 |
| Self-intersection, Jake | 488 | 0 | 0 |
| Self-intersection, visitors | 488 | 1285 | 1010 - see "not fixed" |
| Body below floor | 488 | 27 | 3 - see "not fixed" |
| Foot slide | all | Jake 1.7 / 4.8 cm before planting, 0 after | 0 after planting |
| Panther paws on the ground (sink/float > 3 cm) | 488 x 5 | 441 (front paws 5-7 cm into the ground in the crouch) | 0 |
| Jake vs panthers (contact) | 488 | 0 (closest 1.16 m) | 0 |
| Panther vs panther, visitor vs visitor | 488 | 0 | 0 |
| Camera inside a mesh / plant / under ground | 488 | 1 (glide behind him at 2.8 s) | 0 |
| Eye turn > 35 deg | 488 | 735 | 0 |
| Jitter (sign-flipping acceleration > 2 mm) head / hands / camera | 488 | 5 | 7 frames - see "not fixed" |
| Heights | - | Jake 1.74 m; visitors 1.63 / 1.77 / 1.62 / 1.76 m | all adult range |

## What was fixed
- Jake faced the wrong way: mocap.apply's heading turns the travel path twice (library bug) -> heading 0 and rigs turned as objects.
- Night look: first pass was daylight-bright; HDRI, moon and lights lowered, blue moonlight + warm zoo-lamp rim.
- A huge background tree (Jungle Trees asset) cut through the clearing -> removed.
- Fence showed too early -> layout flipped (fence behind the panthers), moved to 14.5 m and hidden behind a screen of tall plants until the reveal.
- Chain-link rendered as a solid sheet -> Poly Haven wire alpha map added.
- Poly Haven plant sets scattered plants 7 m apart (some outside the fence) -> single plants placed.
- Yell face did not open the mouth (retarget keyed the jaw every frame) -> jaw keys replaced; mouth opens ~2 cm.
- Panther front paws sank 5-7 cm in the stalk crouch -> each panther's height keyed per frame from its lowest paw.
- Eyes over-rotated (up to 99 deg) -> look target at eye level, partial influence, off when the head looks around.
- Knee hyper-extension in the idle clips -> idle_still (CMU 113_21) instead.
- Two camera glides passed through/near his body -> routed round his sides.
- Contact-sheet check found the camera inside his spread arm at 8.3 s (frames 200-202 nearly black) -> path moved outside his arms, frames 190-222 re-rendered.
- "Don't run" shot had him out of frame; "twist" frame was empty ground; ending visitors too small -> re-framed.

## NOT fixed (plainly)
- Jake's toe goes 3-4 cm into the leaf litter on 3 frames (48-50, the push-off as he bolts). fix_floor did not remove it. Seen from behind at ~3 m.
- 7 frames of tiny jitter flagged on Jake's head/hands (frames 71, 77, 114, 314, 358, 359) - accelerations of a few mm.
- The MJ visitors (visitor0/2) are flagged "left thigh x right thigh" on every frame: she stands with her legs together, so the capsule test overlaps. Not checked on the mesh; they are only on screen at the very end, small, from behind.
- Reference camera comparison (style/compare_reference.py) is NOT all PASS - see below.
- Independent review: see below.

## Reference comparison (style/compare_reference.py on the final) - NOT all PASS
Round 2 final: full video 3 out of range (sideways speed p90, push-in 31% vs 33% min, pull-back 54% vs 53.5% max); first 4 s 6 out of range (sideways speed, a 1.1 s glide, subject left of centre, calm centring 91%, smoother than refs).
Round 1: full video 4 out of range; first 4 s: 5 out of range (sideways speed too high in the top-down glide, subject left of centre, calm-frame centring 90% vs 92% min, camera smoother than the references).
Not fixed: it needs camera changes and a re-render of the affected frames.
Full output: outputs/reference_compare.txt

## Independent review (fresh session, all 17 contact sheets) - verdict: NOT READY
1 surrounded by panthers - WEAK (panthers first seen 0.35 s late, small; collar flaps f1-12; stiff arms f13-24)
2 don't run - FAIL (reads as walking toward a panther; camera through his body f66; jump f70->71)
3 look huge - FAIL (stands limp, head to the sky ~1.8 s, nearly still camera, no panther in frame; orange speck on trousers f75-114)
4 raise your arms - OK
5 open your jacket (arms wide) - WEAK (arms pump like a stretch; eyes on the sky; dark lump at frame edge; side panther reads as a tapir)
6 yell - OK (skin pokes through the shirt at the armpit f182-198; arm fills frame f199; whip too frantic f199-206)
7 back away slowly - FAIL (he faces AWAY from the panthers - reads as walking off; crouched gait; panthers read as tapirs in profile)
8 eyes on them - FAIL (no panther in frame)
9 twist - FAIL (whip to empty ground, cut-like jumps f299-306)
10 hunt alone - WEAK (panther frozen f331-372)
11 surrounded by them - OK
12 at the zoo - WEAK (dark, man tiny, visitors frozen, woman's arms rigid, camera nearly static)
Status: fix round 2 done and re-rendered (commit c30f342, all 488 frames), final re-assembled.
Round 2 fixed: head axis bug -> his head now turns toward the panthers (no more staring at the sky); "back away" filmed low past the front panther (he faces it while backing off); twist = pan to the lone panther; lone panther stalks at real speed (not frozen); visitors move at normal speed and look into the enclosure; ending higher so visitors + fence + man + ring are all in frame.
Still NOT fixed after round 2: "don't run" still reads as him bolting toward the front panther; "look huge" is a calm stand (no clip for puffing up); the "eyes on them" push stays medium-wide and the panther's head does not make it into the foreground; the twist pan passes 3-5 dark frames; panther reads as a tapir in profile in wide side shots; skin pokes through the shirt at the armpit when arms are up; 3 frames of toe in the leaf litter (f48-50).
The independent review was NOT re-run on round 2.

## v3 (owner notes, 2026-12-12/13)
Changes: ground-level opening pan across the panthers; arms already up on "look bigger" (CMU wave re-timed: up -> held -> wide -> up); "never taking your eyes off them" = his eye in profile, then the camera rides a 3D dotted eyeline into the front panther's eyes (scripts/eyeline.py); "at the zoo" = eye-level shot right behind the (Poly Haven) gate, visitors either side, man + panthers seen through it, plants in that line of sight removed only while the camera is high (17.4 s); MJ visitors removed (2 re-coloured Jake visitors remain).
Final: 18.5 s, 1080x1920, -9.6 LUFS. Reference compare: full 4 out of range, first 4 s 5 out of range (not fixed).
Not fixed: a faint fence line can be seen at the top of the frame behind the plants during the eyeline ride (dark, ~1 s); toe in the leaves f48-50; armpit skin through the shirt with arms up; independent review not re-run on v3.
v3.1: owner asked for a gate sign "MORRISTOWN ZOO / PANTHERS" (owner request overrides the no-text rule for this sign). Built in code (green plate, white border + letters, brackets on the gate frame); frames 420-488 re-rendered.
v4 (owner): "make yourself look huge" (3.33-4.88 s) and "open your jacket" (5.88-6.88 s) cut from audio AND video (scripts/cut.py, 4-frame dissolve at each join, mix cut at the same times with 40 ms crossfades, subtitles re-timed). New length: 427 frames = 16.2 s at 1.1x, -9.7 LUFS. The voice ends ~1.2 s before the video.
Not fixed: the two joins are short dissolves (a brief ghost of the pose/camera change is visible for 4 frames).
