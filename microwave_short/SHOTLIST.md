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
