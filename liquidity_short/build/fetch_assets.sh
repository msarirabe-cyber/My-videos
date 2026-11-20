#!/bin/bash
# Rebuild the asset folder used by the liquidity build scripts.
#   bash fetch_assets.sh <assets dir>
# Repo assets (CC BY) come out of earlier bundles; Poly Haven assets (CC0) are downloaded.
set -e
OUT=$1; REPO=$(cd "$(dirname "$0")/../.." && pwd); T=$(mktemp -d)
mkdir -p "$OUT/repo"
cd "$REPO"
zip -s 0 soldier_bundle.zip --out "$T/soldier.zip" >/dev/null
unzip -oqj "$T/soldier.zip" soldier_short/Jungle_Trees.usdz -d "$OUT/repo"
unzip -oqj reeser_bundle.zip reeser_short/Old_Apartment_Building.usdz -d "$OUT/repo"
zip -s 0 apple_bundle.zip --out "$T/apple.zip" >/dev/null
unzip -oqj "$T/apple.zip" apple_short/Manhattan.usdz -d "$OUT/repo"
for d in cool_man mr_man_walking; do mkdir -p "$T/$d"; unzip -oq liquidity_short/$d.zip -d "$T/$d"; done
mkdir -p "$OUT/pigeon"; unzip -oq liquidity_short/pigeon.zip -d "$T/pg"; unzip -oq "$T"/pg/source/*.zip -d "$OUT/pigeon"
cp -r "$T/cool_man" "$OUT/cool"; cp -r "$T/mr_man_walking" "$OUT/mr"
python3 "$REPO/liquidity_short/build/ph_get.py" "$OUT/ph"
python3 "$REPO/liquidity_short/build/recolor.py" "$OUT"
rm -rf "$T"
