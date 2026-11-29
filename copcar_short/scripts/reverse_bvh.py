"""Write a time-reversed copy of a CMU clip (backward steps from a forward walk).
python reverse_bvh.py <clip name> <out.bvh>   (frame 0 = T-pose is kept first, the rest is reversed)"""
import sys, os
src = os.path.join(os.path.dirname(__file__), "..", "..", "mocap", "clips", sys.argv[1] + ".bvh")
lines = open(src).read().splitlines()
m = next(i for i, l in enumerate(lines) if l.strip().startswith("Frame Time"))
head, frames = lines[:m + 1], [l for l in lines[m + 1:] if l.strip()]
out = head + [frames[0]] + frames[1:][::-1]
open(sys.argv[2], "w").write("\n".join(out) + "\n")
print("frames", len(frames))
