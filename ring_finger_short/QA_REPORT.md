# Ring finger Short: QA report (Dec 24, 2026)

Final: ring_finger_final.mp4 (project files), 1080x1920, 20.8 s at 1.1x, voice by Solo (ElevenLabs).
Frames: 1-396 from frames/ (main + fix queues), 397-550 from frames_h2/ (hand v2 queue). All 550 checked readable at 1080x1920.

## Checks done
- Every-frame scan (scan_every_frame.json): hand 1.5-2.5 mm above the wood on all frames, no vertex inside the table; body 2-10 cm behind the table's back edge.
- Camera speed: max 1.37 m/frame (at the ring finger lift); one continuous camera, no cuts.
- Red X: positions recomputed from the final camera (xpos.json); it lands on "aren't" and grows over his head through "human".
- Subtitles are the only text apart from the 3D "1 in N" numbers; subtitle timing checked against the voice.
- Phone screen: Slimey Films logo + plain red button (no other words). Third nipple bigger and darker, all three in frame.
- Hand v2: heel and wrist rest on the wood from frame 433; side view at "folded under your palm" shows the tucked middle finger.

## Known issues left (listed for Solo)
- The fingers look a bit long and spidery (the teen model's hands).
- About 0.4 s of grass and crowd with nobody in focus on glides between people (frames 86-97, 147-152, 213, 333).
- "1 in 10" is cut at the left edge on frames 60-63.
- From the front, the tongue on the nose reads as a dark blob under the nose (frames 45-58).
- Feet 1.5-2 cm above the grass on some frames.
- The phone girl's head tilts (up to 38 degrees) while on the phone after frame 385; her hair is blurry in the over-shoulder view.
- Cast are restyled models already in the repo (no new face models exist); new rigged realistic people with face shape keys would help.

## v3 (Dec 24, 10:40 AM ET): ring_finger_final_v3.mp4
- Solo's fixes: fast pull-back opening from the tongue tip by 0.7 s; third nipple centred between the other two; ring finger lifts clearly; matte skin. Frames 1-96, 283-342, 397-550 re-rendered (frames_v3, JPEG); rest reused.

## v4 (Dec 24): ring_finger_final_v4.mp4 (hand redo, Solo's yes)
- Ring-trick man is now the Character Creator man (real hands), clean-shaven, dark hair, white shirt, matte skin.
- Hand: flat on the wood, ring finger lifts on "lift your ring finger"; middle finger curls under on "folded" (1 mm or more of gap to the wood through the fold); ring finger lifts high on "palm". Camera above-front, little-finger side.
- Frames 397-550 from frames_v4 (JPEG); red X from xpos_v4.json.
- Left: thumb is behind the hand from this angle; faint stubble outline on his face where the beard was painted out; in the aerial frames before 397 the tiny figure at the end of the line is still the old teen.

## v5 (Dec 24): ring_finger_final_v5.mp4 (Solo's new voice, audio/voice_v2.mp3, 24.9 s)
- The first recording skipped "If you have two different colored eyes, you're one in two hundred"; the new one reads Solo's typed script. Word times (rf_words_v2.json) measured against the new recording (sound comparison with the old one for lines that match, syllable spacing inside pauses for the rest; not heard, about 0.15 s).
- No new render: the v4 frames re-timed to the new words (smooth time warp on 28 anchor words), so each line's shot, the hand lift / fold / lift and the red X land on their words. Slowest stretch shows frames at 0.4x (near "three million"), so a few moves there hold frames.
