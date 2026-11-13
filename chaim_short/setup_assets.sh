#!/usr/bin/env bash
# Unpacks the downloaded models from the repo zips into .assets/ (git-ignored).
set -e
cd "$(dirname "$0")/.."
A=.assets
mkdir -p $A
for z in 3d-character-young-boy dorm-room reeser_bundle; do
  [ -d $A/$z ] || { mkdir -p $A/$z && unzip -oq $z.zip -d $A/$z; }
done
if [ ! -d $A/soldier ]; then
  T=$(mktemp -d); cp soldier_bundle.z0* soldier_bundle.zip $T/
  (cd $T && zip -q -s 0 soldier_bundle.zip --out all.zip)
  mkdir -p $A/soldier && unzip -oq $T/all.zip -d $A/soldier && rm -rf $T
  mkdir -p $A/soldier/soldier_short/dave && unzip -oq $A/soldier/soldier_short/dave-business.zip -d $A/soldier/soldier_short/dave
fi
echo "assets ready in $A"
