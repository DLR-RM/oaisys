---
venue: IROS
year: 2021
repo: DLR-RM__oaisys
url: https://github.com/DLR-RM/oaisys
commit: febd3f6
paper: A Photorealistic Terrain Simulation Pipeline for Unstructured Outdoor Environments
languages: Python (Blender bpy)
ros: none
upstream_docker: none
replication_files: Dockerfile, .dockerignore, docker/run_demo.sh, docker/make_demo_cfg.py, docker/check_outputs.py, docker/pp_hdf5.yaml
base_image: ubuntu:22.04 (+ official Blender 3.6.21 LTS tarball)
gpu_required: no (Cycles on CPU works; GPU/CUDA is optional and only faster)
data: bundled (oaisys_data textures/rock meshes, 394 MB in repo); Blender 3.6.21 tarball downloaded at build (273 MB)
demo: default OAISYS cfg reduced to 320x240, 16 spp, CPU, 2 batches x 2 samples; renders RGB, pinhole depth EXR, 2 semantic levels, instance masks; checks label/depth consistency; converts to HDF5 with the repo's post-processing
run_command: docker build --progress=plain -t osrr/dlr-rm__oaisys:demo . && docker run --rm --name osrr_oaisys osrr/dlr-rm__oaisys:demo
result: success
result_detail: "4 procedural terrain scenes rendered on CPU (-t 3) in 184 s; semantic IDs {30 terrain, 60 rocks, 500 sky} / {200, 500} exactly as configured; sky mask == infinite depth on 100% of pixels; ground depth 1.1-129 m; 3-25 rock instances per frame, all on rock class; 4 HDF5 files written; RESULT: PASS"
fixes: Blender version taken from run_oaisys.py (3.6.21, not 2.93 as in README); renderDevice GPU->CPU in the derived demo cfg; Blender called directly with -t 3 (run_oaisys.py has no thread option); numpy pinned to 1.23.5 for post_processing (uses np.bool); separate globs for the two semantic levels in the post-processing cfg
image_size: 2.51 GB
build_minutes: 1.5
work_minutes: 20
date: "2026-12-06"
---

## Summary

OAISYS is a Blender (bpy) pipeline that procedurally generates planetary or outdoor terrain scenes (A.N.T. landscape stage, mixed PBR terrain materials, scattered rock particles, Nishita sky) and renders RGB, depth and multi-level semantic plus instance annotations. The repo had no Docker support, so I wrote a Dockerfile around the official Blender 3.6.21 LTS tarball. The demo takes the repo's default config, changes it only for speed, and renders 4 scenes headless with Cycles on the CPU. It checks every annotation output for consistency, then runs the repo's own HDF5 post-processing. The demo printed `[demo] RESULT: PASS`. No GPU is needed (the host GPU was down, so everything ran CPU-only).

## Repository

- `run_oaisys.py`: downloads Blender (pinned to 3.6.21 in code; the README still says 2.93), then runs `blender --background --python terrain_stage_simulator_2_cmdline.py -- -c cfg.json`.
- `src/TSS_simulation.py` plus handles and modules for stages, materials, meshes, sensors, environment effects and render passes. Everything is configured by `cfgExamples/OAISYS_default_cfg.json`.
- `post_processing/`: decodes the color-encoded labels (51 labels per channel) and writes HDF5 or COCO files.
- Assets are bundled in `oaisys_data/`. There is no training code and no ROS.

## Steps

1. Read the README, the tutorial (`doc/wiki/basicExample`), `run_oaisys.py` and the render handle. `renderDevice` only switches to CUDA when it is set to "GPU", so "CPU" is supported directly.
2. Wrote the `Dockerfile`: ubuntu:22.04, the X11/GL runtime libraries Blender needs, the Blender 3.6.21 tarball, and the system-Python dependencies for post_processing. The build took about 1.3 min and worked on the first try.
3. `docker/make_demo_cfg.py` derives the demo config from the default cfg: CPU device, 320x240 with the K matrix scaled, 16 spp for the RGBD pass, and 2 batches x 2 samples. It keeps the assets, rock counts (density maps with thousands of particles) and the bloom effect unchanged.
4. First run (1 sample) took 38 s. Outputs: `rgb_00.png`, `pinhole_depth_00.exr`, `semantic_label_00/01.png`, `instance_label_00.png`. Inspection showed that labels are colors in steps of 5 (with +-1 noise). Decoding with the repo's `PostprocessUtils.denoise_label` gives exactly the IDs from the cfg: terrain 30, rocks 60, sky 500 at level 1, and rocks 200 at level 2.
5. Wrote `docker/check_outputs.py`. Its checks: level-1 IDs within {30,60,500}, level-2 IDs within {200,500}, rock pixels identical in both levels, terrain present, sky mask equal to depth=1e10, ground depth within (0.1 m, 10 km), instance pixels lying on the rock class, and rocks present in at least one sample.
6. Added HDF5 post-processing (`docker/pp_hdf5.yaml`). `annotation_writer.py` uses `np.bool`, so I pinned numpy to 1.23.5. The default glob `*semantic_label*` would match both levels and trip its sample-count assert, so I used one glob per level.
7. Full demo run: PASS.

## Result

Host load during the run: `uptime` load average 13.5 at the start and 11.1 at the end (other replications were running in parallel). Blender was limited to `-t 3`.

```
Sample 1 / 4
 Render time (RGBD Pass): 17.15  Semantic: 11.20 / 10.53  Instance: 10.04
 ...
[demo] blender exit code 0, wall time 184 s
[demo] run dir /out/2026-12-06-05-59-07/: 4 samples
  batch_0001/.../0002sensor_1_: 320x240 rgb mean 137.4 std 24.5 | sem1 {30: 0.55, 60: 0.033, 500: 0.418} | sem2 [200, 500] | depth(ground) 1.86..31.88 m median 4.13 | sky<->depth=inf agreement 1.0000 | instances 13 (1.000 of instance px on rock class)
  batch_0001/.../0003sensor_1_: ... sem1 {30: 0.616, 60: 0.006, 500: 0.378} | depth(ground) 1.10..15.43 m | agreement 1.0000 | instances 3
  batch_0002/.../0004sensor_1_: ... sem1 {30: 0.699, 60: 0.01, 500: 0.291} | depth(ground) 1.42..79.11 m | agreement 1.0000 | instances 17
  batch_0002/.../0005sensor_1_: ... sem1 {30: 0.599, 60: 0.001, 500: 0.4} | depth(ground) 1.54..129.01 m | agreement 1.0000 | instances 25
[demo] semantic level-1 classes seen over all samples: [30, 60, 500]
In total 4 samples processed. 18 Labels remain while 44 labels are filtered
   0.hdf5 {'sensor_1_inst_label': (240, 320) int64, 'sensor_1_pinhole_depth': (240, 320) float32, 'sensor_1_rgb': (240, 320, 3) uint8, 'sensor_1_sem_label', 'sensor_1_sem_label_l2'}
   ... 1.hdf5 2.hdf5 3.hdf5
[demo] RESULT: PASS
```
I looked at one of the RGB images: it shows a plausible rocky terrain under a low-sun sky.

## How to reproduce

```bash
git clone https://github.com/DLR-RM/oaisys.git
cd oaisys
docker build --progress=plain -t osrr/dlr-rm__oaisys:demo .
docker run --rm --name osrr_oaisys -v $PWD/out:/out osrr/dlr-rm__oaisys:demo
# env knobs: DEMO_THREADS=3 DEMO_BATCHES=2 DEMO_SAMPLES_PER_BATCH=2 DEMO_RES=320x240 DEMO_SPP=16
```

## Limitations / notes

- The run used a lower resolution and sample count than the paper or default config (640x480, 128 spp, GPU). Image quality was not compared with the paper; only that the outputs are structurally and semantically consistent.
- The default cfg has `"renderDevice": "GPU"`. The demo cfg switches it to CPU. GPU (CUDA/OptiX) rendering was not tested because the host GPU was down.
- Blender prints warnings about missing specular textures for two bundled materials (it falls back to a default color). These warnings are harmless.
- `run_oaisys.py` itself was not used because it has no thread-limit option. The demo runs the same Blender command line directly, with `-t 3` added.
- The euclidean depth output is disabled upstream ("depth not supported anymore"). Only pinhole depth is produced.
