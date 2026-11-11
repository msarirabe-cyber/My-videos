#!/usr/bin/env bash
# Downloads the CC0 MakeHuman assets this model is built from into ./mh
set -e
mkdir -p mh && cd mh
R=https://raw.githubusercontent.com/makehumancommunity/makehuman/master/makehuman/data
for p in 3dobjs/base.obj targets/macrodetails/caucasian-male-young.target \
         targets/macrodetails/height/male-young-averagemuscle-averageweight-maxheight.target \
         eyes/high-poly/high-poly.obj eyes/high-poly/high-poly.mhclo eyes/materials/brown_eye.png \
         rigs/default.mhskel rigs/default_weights.mhw; do
  curl -sSfL -o "$(basename "$p")" "$R/$p"
done
