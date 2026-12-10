"""Check OAISYS demo outputs: RGB, pinhole depth (EXR), 2 semantic levels, instance.

Labels are decoded with the repo's own post_processing.io_utils.PostprocessUtils.denoise_label
(51 labels per channel, as set in src/assets/TSSStage.py / TSSMesh.py).
Expected semantic IDs from cfgExamples/OAISYS_default_cfg.json:
  level 1: terrain 30, rocks 60, sky 500 ; level 2: terrain 500, rocks 200, sky 500
"""
import glob, os, sys
import cv2, numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "post_processing"))
from io_utils import PostprocessUtils as PP

run_dir, blender_rc = sys.argv[1], int(sys.argv[2])
fails = []
def check(cond, msg):
    if not cond:
        fails.append(msg)
        print("  FAIL:", msg)

check(blender_rc == 0, f"blender exit code {blender_rc}")
rgbs = sorted(glob.glob(os.path.join(run_dir, "batch_*", "sensor_1", "*rgb_00.png")))
print(f"[demo] run dir {run_dir}: {len(rgbs)} samples")
check(len(rgbs) > 0, "no rgb images rendered")
dec = lambda f: PP.denoise_label(cv2.imread(f, cv2.IMREAD_UNCHANGED), {"num_classes": 51})
allsem = set()
for rgb_f in rgbs:
    base = rgb_f[:-len("rgb_00.png")]
    name = os.path.relpath(base, run_dir)
    files = {k: base + k for k in ["pinhole_depth_00.exr", "semantic_label_00.png",
                                   "semantic_label_01.png", "instance_label_00.png"]}
    miss = [k for k, f in files.items() if not os.path.exists(f)]
    check(not miss, f"{name}: missing {miss}")
    if miss:
        continue
    rgb = cv2.imread(rgb_f)
    depth = cv2.imread(files["pinhole_depth_00.exr"], cv2.IMREAD_UNCHANGED)[:, :, 0]
    s1, s2, inst = dec(files["semantic_label_00.png"]), dec(files["semantic_label_01.png"]), dec(files["instance_label_00.png"])
    H, W = s1.shape
    u1, c1 = np.unique(s1, return_counts=True)
    u2 = np.unique(s2)
    allsem |= set(u1.tolist())
    sky = s1 == 500
    ground = ~sky
    gd = depth[ground]
    ninst = len(np.unique(inst[inst > 0]))
    inst_on_rock = (s1[inst > 0] == 60).mean() if (inst > 0).any() else float("nan")
    sky_depth_agree = ((depth > 1e9) == sky).mean()
    print(f"  {name}: {W}x{H} rgb mean {rgb.mean():.1f} std {rgb.std():.1f} | "
          f"sem1 {dict(zip(u1.tolist(), (c1 / s1.size).round(3).tolist()))} | sem2 {u2.tolist()} | "
          f"depth(ground) {gd.min() if gd.size else -1:.2f}..{gd.max() if gd.size else -1:.2f} m "
          f"median {np.median(gd) if gd.size else -1:.2f} | sky<->depth=inf agreement {sky_depth_agree:.4f} | "
          f"instances {ninst} ({inst_on_rock:.3f} of instance px on rock class)")
    check(rgb.std() > 5, f"{name}: rgb image is flat")
    check(set(u1.tolist()) <= {30, 60, 500}, f"{name}: unexpected level-1 ids {u1.tolist()}")
    check(set(u2.tolist()) <= {200, 500}, f"{name}: unexpected level-2 ids {u2.tolist()}")
    check(np.all((s1 == 60) == (s2 == 200)), f"{name}: rock pixels differ between semantic levels")
    check(30 in u1, f"{name}: no terrain pixels")
    check(gd.size == 0 or (gd.min() > 0.1 and gd.max() < 1e4), f"{name}: implausible ground depth")
    check(sky_depth_agree > 0.99, f"{name}: sky mask and infinite depth disagree")
    check(np.isnan(inst_on_rock) or inst_on_rock > 0.95, f"{name}: instance pixels not on rocks")
check(60 in allsem, "no rock pixels in any sample")
print(f"[demo] semantic level-1 classes seen over all samples: {sorted(allsem)}")
if fails:
    print(f"[demo] {len(fails)} check(s) failed")
sys.exit(1 if fails else 0)
