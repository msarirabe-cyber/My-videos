#!/bin/sh
# final-quality renders for the scenes 6-8 stills checkpoint (4 at a time)
cd "$(dirname "$0")"
P=~/bvenv/bin/python
$P still_foot.py & $P still_clipping.py 48 1 0.6 -0.5 & $P still_fungus.py 48 9 & $P still_salad.py 48 0 fork & wait
$P still_salad.py 48 60 salad & $P still_props.py 32 bowl & $P still_props.py 24 gfoot & $P still_props.py 24 big & wait
$P still_props.py 24 small & $P still_sets.py 24 street & $P still_sets.py 24 restaurant & $P still_sets.py 24 gym & wait
$P still_sets.py 24 stage & $P still_sets.py 24 salon & $P still_sets.py 24 salon_out & $P still_sets.py 24 launch & wait
$P still_richman.py 32 neutral; cp ../stills68/s8_richman_full.png /tmp/rm_full.png; $P still_richman.py 32 smile; cp /tmp/rm_full.png ../stills68/s8_richman_full.png
$P still_cast.py 24 0 & $P still_cast.py 24 1 & wait
echo FINALS_DONE
