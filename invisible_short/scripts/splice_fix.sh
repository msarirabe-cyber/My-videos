#!/bin/bash
# Replace frames in part4 (frames 355-472) with re-rendered PNGs from $1 (named NNNN.png, global frame numbers).
set -e
V=$(cd "$(dirname "$0")/.." && pwd); FIX=$1; T=$(mktemp -d)
ffmpeg -y -loglevel error -i "$V/parts/part4.mp4" -start_number 355 "$T/%04d.png"
cp "$FIX"/*.png "$T/"
ffmpeg -y -loglevel error -framerate 30 -start_number 355 -i "$T/%04d.png" -frames:v 118 -c:v libx264 -crf 10 -pix_fmt yuv420p "$V/parts/part4.mp4"
rm -rf "$T"
