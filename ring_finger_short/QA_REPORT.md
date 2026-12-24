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
