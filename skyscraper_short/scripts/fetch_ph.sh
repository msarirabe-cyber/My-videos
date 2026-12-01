#!/bin/bash
# Poly Haven (CC0) files the skyscraper scene uses -> ~/work/ph
set -e; mkdir -p ~/work/ph; cd ~/work/ph
[ -f sky.exr ] || curl -sf -o sky.exr "https://dl.polyhaven.org/file/ph-assets/HDRIs/exr/2k/kloofendal_48d_partly_cloudy_puresky_2k.exr"
for t in asphalt_02 concrete_floor_02; do for m in diff nor_gl rough; do
  [ -f ${t}_$m.jpg ] || curl -sf -o ${t}_$m.jpg "https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/$t/${t}_${m}_2k.jpg"; done; done
echo ph ok
