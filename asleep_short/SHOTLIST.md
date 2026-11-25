# Shot list (word times from Whisper on asleep_voice.mp3, 30 fps, video 23.5 s)
One continuous camera - every shot glides (0.4-0.7 s, eased) into the next. FOCUS = what the voice says.

| # | time (s) | words | PURPOSE / FOCUS | move (13.3) |
|---|---|---|---|---|
| 1 | 0.00-0.78 | This IDIOT | burglar's sneaky face, beanie, moonlight (IDIOT + arrow pop-up) | slow push-in on face, already moving |
| 2 | 0.78-1.72 | broke into a house | him climbing in through the window | pull-back from face to reveal window (opening a) |
| 3 | 1.72-3.82 | and fell ASLEEP, on the couch | flash-forward: him asleep on the couch, mouth open | glide across room to couch, slow push |
| 4 | 3.82-4.78 | He grabbed the TV | both hands lift TV off the stand | glide back to TV stand, side tracking |
| 5 | 4.78-5.34 | the laptop | hand slides laptop into duffel | macro insert, slow creep |
| 6 | 5.34-6.16 | and other stuff | top-down: full bag (jewelry box, remote, gadgets) | crane up to top-down |
| 7 | 6.16-7.36 | but when he saw the couch | follow his look to the couch in lamp light | over-the-shoulder push / follow look |
| 8 | 7.36-8.46 | he fell in love | dreamy face, smile; bag slips to the floor | pull-back from face, tilt down with bag |
| 9 | 8.46-10.00 | So he decided to take a five-minute nap | lies down, checks wristwatch, closes eyes | slow lateral dolly along couch |
| 10 | 10.00-11.04 | with his new girlfriend | hugs pillow, smiling | push-in |
| 11 | 11.04-13.14 | but ended up falling into a deep sleep | snoring, mouth open; moonlight -> sunlight on wall | slow pull-back / rise |
| 12 | 13.14-14.48 | In the morning, the family woke up | dad, mom, kid coming down the stairs, stretching | glide to stairs, reveal pan |
| 13 | 14.48-17.08 | and found a burglar SNORING in their living room | shocked faces, then turn with their look to snoring burglar + loot | push on faces, then follow look |
| 14 | 17.08-18.62 | The police didn't even need to chase him | out the window: police car, cop walks calmly | through-glass push out |
| 15 | 18.62-20.54 | 'cause he was still snoring on the couch | cop over burglar, click cuffs, he sleeps on | foreground wipe back inside, slow push |
| 16 | 20.54-23.50 | Comment your idiot story. | rise over couch: still asleep, cuffed, hugging pillow | ending crane/overhead rotate, never stops |

## Render split (2 sessions)
- Part 1: frames 1-331 (0.00-11.03 s, shots 1-10) -> asleep_short/part1.mp4
- Part 2: frames 332-705 (11.04-23.50 s, shots 11-16) -> asleep_short/part2.mp4
- Command: `bash asleep_short/scripts/setup_env.sh` then `~/bvenv/bin/python asleep_short/scripts/render_part.py <a> <b> <png_dir> <out.mp4>` (720x1280, 12 spp, no motion blur). Join, upscale to 1080x1920, then `compose.py` adds captions + audio.
