cd "$(dirname "$0")"
~/bvenv/bin/python scene8.py > /tmp/claude-0/-home-user-My-videos/ea6fd2ed-31a9-51a7-8fc0-341efcb02b3f/scratchpad/b8.log 2>&1 || exit 1
D=../render8/frames; rm -rf $D; mkdir -p $D
for q in "1 152" "153 304" "305 456" "457 606"; do ~/bvenv/bin/python render6.py _src/scene8.blend $D $q 1 10 960 > /dev/null 2>&1 & done; wait
echo RENDER8_DONE
