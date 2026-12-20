"""Face capture: a phone video (or image folder) of Solo's face -> per-frame ARKit 52 blendshape weights + head rotation.
Uses Google MediaPipe Face Landmarker (blendshapes output = the 52 ARKit names). Run with the /root/mp venv:
  /root/mp/bin/python capture.py <video_or_image_dir> <out.json> [--fps 30]
out.json: {"fps": f, "frames": [{"t": s, "ok": bool, "bs": {name: w}, "head": [pitch, yaw, roll] deg}, ...]}"""
import sys, os, json, math
import numpy as np
import cv2
import mediapipe as mp
from mediapipe.tasks import python as mpt
from mediapipe.tasks.python import vision
MODEL = os.environ.get('FACE_MODEL', '/root/mpmodels/face_landmarker.task')
src, out = sys.argv[1], sys.argv[2]
fps_out = float(sys.argv[sys.argv.index('--fps') + 1]) if '--fps' in sys.argv else 30.0
opts = vision.FaceLandmarkerOptions(base_options=mpt.BaseOptions(model_asset_path=MODEL), output_face_blendshapes=True,
                                    output_facial_transformation_matrixes=True, num_faces=1,
                                    running_mode=vision.RunningMode.VIDEO if os.path.isfile(src) else vision.RunningMode.IMAGE)
lm = vision.FaceLandmarker.create_from_options(opts)

def frames():
    if os.path.isdir(src):
        for i, f in enumerate(sorted(os.listdir(src))):
            if f.lower().endswith(('.png', '.jpg', '.jpeg')): yield i / fps_out, cv2.imread(os.path.join(src, f)), f
        return
    cap = cv2.VideoCapture(src); vf = cap.get(cv2.CAP_PROP_FPS) or 30.0; i = 0
    rot = int(cap.get(cv2.CAP_PROP_ORIENTATION_META) or 0) if hasattr(cv2, 'CAP_PROP_ORIENTATION_META') else 0
    while True:
        ok, im = cap.read()
        if not ok: break
        ms = cap.get(cv2.CAP_PROP_POS_MSEC)          # real presentation time (phone clips are often variable frame rate)
        yield (ms / 1000.0 if ms and ms > 0 else i / vf), im, None; i += 1

res = []
for t, im, name in frames():
    rgb = cv2.cvtColor(im, cv2.COLOR_BGR2RGB); mi = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
    r = lm.detect_for_video(mi, int(t * 1000)) if os.path.isfile(src) else lm.detect(mi)
    if not r.face_blendshapes:
        res.append(dict(t=round(t, 4), ok=False, name=name)); continue
    bs = {c.category_name: round(float(c.score), 4) for c in r.face_blendshapes[0] if c.category_name != '_neutral'}
    M = np.array(r.facial_transformation_matrixes[0])[:3, :3]
    pitch = math.degrees(math.atan2(M[2, 1], M[2, 2])); yaw = math.degrees(math.asin(-max(-1, min(1, M[2, 0])))); roll = math.degrees(math.atan2(M[1, 0], M[0, 0]))
    res.append(dict(t=round(t, 4), ok=True, name=name, bs=bs, head=[round(pitch, 2), round(yaw, 2), round(roll, 2)]))
json.dump(dict(fps=fps_out, frames=res), open(out, 'w'))
ok = sum(f['ok'] for f in res); print(f'{ok}/{len(res)} frames with a face -> {out}')
