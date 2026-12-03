#!/bin/bash
# Poly Haven (CC0) skies for scenes 12-15 -> ~/work/ph
mkdir -p ~/work/ph; cd ~/work/ph
for h in kloppenheim_06_puresky belfast_sunset_puresky industrial_sunset_puresky kiara_1_dawn evening_road_01_puresky rogland_clear_night moonless_golf; do
  [ -f $h.hdr ] || curl -sf -o $h.hdr "https://dl.polyhaven.org/file/ph-assets/HDRIs/hdr/1k/${h}_1k.hdr"; done; echo ph ok
