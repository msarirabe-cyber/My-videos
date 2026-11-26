# Microwave Phone - shot list (as built)

Times from Whisper word timing (`whisper_words.json`), 30 fps, frame = round(t*30)+1.
Hard cuts between shots (PROMPT.md override). Render length 11.2 s (frames 1-336); voice used 0-10.5 s.

| # | Frames | Time | Voice | PURPOSE / FOCUS | Camera move |
|---|---|---|---|---|---|
| 1 | 1-61 | 0.00-2.02 | "Idiot see ad on internet." | His staring face lit by the screen, then him at the computer | Tight on his face (IDIOT pop-up + arrow, 0-1.4 s), one continuous eased pull-back past the side of the monitor to the wide desk view |
| 2 | 62-125 | 2.02-4.16 | "Ad say microwave charge phone." | The reel on the screen ("MICROWAVE CHARGE YOUR BIGASS PHONE") | Over his right shoulder, slow push-in on the screen; he nods slowly on "microwave charge" |
| 3 | 126-187 | 4.16-6.24 | "So idiot put phone in microwave." | He bends and looks into the open microwave at his phone on the plate, then swings the door shut by the handle (left hand) | Slow slide along the kitchen aisle toward the microwave |
| 4 | 188-226 | 6.24-7.54 | "Idiot press start." | His index finger pressing START (beep, light on, plate turns) | Close on the microwave front from the right, slow creep-in |
| 5 | 227-265 | 7.54-8.82 | "Phone go boom." | The phone through the window: blue sparks, BOOM (3-frame white flash), smoke fills the window | Through the window, slow push-in |
| 6 | 266-336 | 8.82-11.20 | "Now idiot have no phone." | His sad look at the black scorched smoking phone in his hand; one cough | Slow push-in on his face, following it; still moving at the last frame |

Notes
- All body motion is CMU mocap (sit_down_get_up seated part slowed, place_object bend, idle_still), with hand IK only for contact (door handle, START button, holding the phone), finger poses on added finger bones, a nod, a head tilt and eyes looking down at the phone.
- No text on screen except the reel text on the monitor (allowed by PROMPT.md) and the opening IDIOT pop-up. No subtitles (owner adds them).


# v2 (microwave_voice_v2.mp3, render 0-13.65 s = frames 1-410) - scripts/shots_v2.py

| # | v2 frames | Time | Voice | PURPOSE / FOCUS | Camera |
|---|---|---|---|---|---|
| 1 | 1-62 | 0.00-2.06 | "Idiot see ad on internet" | his face, then him at the computer | v1 shot 1 (pull-back) |
| 2 | 63-131 | 2.06-4.36 | "Ad says microwave charge telephone." | the ad on the screen | v1 shot 2 (over-shoulder push-in) |
| 3 | 132-173 | 4.36-5.76 | "Idiot believe ad." | his face believing the ad (2 slow nods, big smile) | NEW: low side slide from the monitor side round to the front of his face |
| 4 | 174-233 | 5.76-7.76 | "Idiot put phone in microwave." | looks in, shuts the door | v1 shot 3 (slide) |
| 5 | 234-278 | 7.76-9.27 | "Idiot press on button" | finger presses START | v1 shot 4 (creep-in) |
| 6 | 279-317 | 9.27-10.57 | "Phone go boom." | sparks, BOOM on "boom" (frame 299), smoke | v1 shot 5 (through the window) |
| 7 | 318-374 | 10.57-12.45 | "Now idiot have no phone." | burnt phone in his hand, sad look | v1 shot 6 (push-in on the face) |
| 8 | 375-410 | 12.45-13.65 | "Dis is true story." | him and the smoking microwave | NEW: pull back and rise from his face to a high angle on the kitchen |

Re-timing maps each v2 frame onto the v1 scene timeline (piecewise linear, anchors in shots_v2.py). No cough in v2.
