# Scrolling-card videos (Data.screen style) - notes for the next chat

Two videos are built: 16:9, a title card, then cards scrolling left (photo, red name bar, coloured label bar, one info line). No music (the owner adds it). Build with `python3 build.py` inside each folder (needs Pillow + ffmpeg; fonts: /usr/share/fonts/opentype/inter/InterDisplay-Black.otf and /usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf).

## gangsters/ - "Jewish Gangsters of Old America"
- Done with 10 men (photos in photos/01-10.jpg, credits in creds.json).
- Still missing (no free photo found yet): Gyp the Blood (Harry Horowitz), Boo Boo Hoff (Max Hoff), Abe Bernstein, Gurrah Shapiro (Jacob Shapiro), Bugsy Goldstein (Martin Goldstein), Longy Zwillman (Abner Zwillman), Doc Stacher (Joseph Stacher), Moe Dalitz, Kid Cann (Isadore Blumenfeld), Nig Rosen (Harry Stromberg).

## richest_muslims/ - "Richest Muslims in the World 2026" (net worths from Forbes 2026)
- Done with 8 people (photos in raw/, licences in meta1.json + build.py list).
- Missing photos: Prince Alwaleed bin Talal ($19.9B; a public-domain/GODL-India photo exists on Commons: "The Chairman of the Kingdom-holding Companies of Saudi Arabia, Prince Alwaleed bin Talal Alsaud calling on the Union Finance Minister ... 2015" - look up the exact file name), Sulaiman Al Habib ($10.2B), Abdulla Al Futtaim ($4.8B), Abdulla Al Ghurair ($4.5B), Mohamed Mansour ($4B), Issad Rebrab ($3.6B), Abdullah Al Rajhi ($2.6B).
- The build drops anyone without a photo in raw/<Name_With_Underscores>.jpg - add the photo and set the crop (cx, cy, width-fraction) in the P list.

## Photo licence rules (owner's decision, 2026-11-26)
- OK: public domain, CC0, CC BY, OGL, GODL-India, and **CC BY-SA for photos only** (credit every photo: title, author, licence + link, "cropped"). Never CC BY-NC / ND. No unlicensed news/agency photos.
- Get files from Wikimedia Commons (tools/find2.py = photos on each person's Wikipedia page; tools/search2.py = Commons search; tools/dl.py = download by file name).
- **Wikimedia rate-limits hard (HTTP 429):** go slowly - one request every 5-10 s, batch API titles with "|", use 960px thumbnails (a standard thumb size), and wait a few minutes after a 429.
- Write the description credits block for every photo used.
