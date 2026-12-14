# WHAM (github.com/yohanshin/WHAM) - license + machine check, 2026-12-14

Status: **NOT installed, NOT used.** Stopped at the license check, waiting for the owner.

## What WHAM downloads (`fetch_demo_data.sh`) and whether it allows a monetized channel

| File | Where from | License | Monetized YouTube? |
|---|---|---|---|
| WHAM code | GitHub | MIT | YES |
| DPVO code (camera tracking) | GitHub submodule | MIT | YES |
| ViTPose code | GitHub submodule | Apache-2.0 | YES |
| `SMPL_NEUTRAL.pkl` (basicModel_neutral_lbs_10_207_0) | smplify.is.tue.mpg.de (login) | SMPLify license: non-commercial research only | **NO** |
| `SMPL_MALE.pkl`, `SMPL_FEMALE.pkl` (SMPL_python_v.1.0.0) | smpl.is.tue.mpg.de (login) | SMPL-**Model** license: non-commercial; commercial use needs a paid license (Max Planck / Meshcapade) | **NO** |
| `body_models.tar.gz` (regressors, mean params) | Google Drive | no license given; derived from SMPL | **UNKNOWN -> treat as NO** |
| `wham_vit_w_3dpw.pth.tar`, `wham_vit_bedlam_w_3dpw.pth.tar` (the trained model) | Google Drive | no license given; trained on AMASS, 3DPW, Human3.6M, BEDLAM - all non-commercial datasets. AMASS's license forbids training networks "for commercial use of any kind" | **NO (unknown, almost surely non-commercial)** |
| `hmr2a.ckpt` (4D-Humans) | Google Drive | code MIT; weights no license, trained on non-commercial data | **UNKNOWN -> treat as NO** |
| `dpvo.pth` | Google Drive | code MIT; weights no separate license (trained on TartanAir, CC BY 4.0) | probably yes, unconfirmed |
| `yolov8x.pt` (person detector) | Google Drive | Ultralytics AGPL-3.0 | YES for making videos (AGPL covers the code, not our output) |
| `vitpose-h-multi-coco.pth` | Google Drive | no license on the weights | **UNKNOWN** |
| demo videos | Google Drive | none given | not needed |

About "SMPL is CC BY 4.0": only **SMPL-Body** is CC BY 4.0 (credit: Max Planck Institute for
Intelligent Systems). SMPL-Body has **no shape blendshapes**. WHAM does not use SMPL-Body: it loads
the full SMPL-Model files above (with shape blendshapes), which are non-commercial.

## Machine
- No GPU: no NVIDIA device, no `nvidia-smi`, no `/dev/dri`. 4 CPU cores, 15 GB RAM.
- WHAM needs CUDA: `DEVICE: 'cuda'` in every config, and DPVO only builds as CUDA extensions.
  It cannot run on this machine.

## Network
All WHAM download hosts are blocked here: smpl.is.tue.mpg.de, smplify.is.tue.mpg.de,
download.is.tue.mpg.de, drive.google.com, huggingface.co. The SMPL files also need the owner's
own registration on the Max Planck sites.

## Test / comparison with the phone mocap
Not done - nothing to run (no GPU, no model files, and the files are not licensed for us).
The current phone mocap (branch `phone-body-mocap`, `mocap/phone_mocap.py`, vid2anim + MediaPipe)
is not merged into main either; MediaPipe's pose model is Apache-2.0.
