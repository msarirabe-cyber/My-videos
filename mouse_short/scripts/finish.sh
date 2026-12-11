#!/bin/bash
# collect helper frames -> 1080x1920 Lanczos -> subtitles -> SUBSCRIBE/LIKE pop-ups -> mix -> mp4 (1.1x)  (mouse_short)
set -e
cd "$(dirname "$0")/../.."
[ -n "$FETCH" ] && for b in 1 2 3 4 5 6 7 8 9 10; do
  git fetch -q origin claude/mouse-r$b 2>/dev/null && git checkout FETCH_HEAD -- mouse_short/frames 2>/dev/null && git reset -q mouse_short/frames || echo "no frames from r$b yet"
done
N=$(ls mouse_short/frames/f*.png | wc -l); echo "frames: $N"
LAST=${LAST:-318}
T=/tmp/mo_post; rm -rf "${T:?}"; mkdir -p $T/comp
python3 - <<PY
from PIL import Image
for f in range(1, $LAST + 1):
    im = Image.open(f'mouse_short/frames/f{f:04d}.png').convert('RGB').resize((1080, 1920), Image.LANCZOS)
    k = 1.0
    for c in (49, 109):            # C1 = 2.0 s (sofa X-ray -> bathroom), C2 = 4.5 s (bathroom X-ray -> ER X-ray): short dip through black
        d = f - c                  # frames c-3..c+2
        k = min(k, {-3: 0.7, -2: 0.4, -1: 0.12, 0: 0.12, 1: 0.45, 2: 0.75}.get(d, 1.0))
    if k < 1.0: im = Image.eval(im, lambda v: int(v * k))
    im.save(f'$T/comp/f_{f:04d}.png')
PY
LOOK=clean python3 mouse_short/scripts/subtitles.py $T/comp $T/sub $LAST
SPEED=1.1 python3 mouse_short/scripts/subscribe_clean.py $T/sub $T/subs $LAST > /dev/null
python3 mouse_short/audio/make_audio.py mouse_short/audio/mouse_mix.wav
mkdir -p mouse_short/outputs
SPEED=1.1 LUFS=-8 FLAGS=lanczos GRADE="eq=contrast=1.07:saturation=1.13" bash mouse_short/scripts/assemble.sh $T/subs ${OUT:-mouse_short/outputs/mouse_final.mp4} 1080x1920 $LAST mouse_short/audio/mouse_mix.wav
