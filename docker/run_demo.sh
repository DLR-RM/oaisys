#!/bin/bash
# Headless OAISYS demo: generate scenes with Blender/Cycles (CPU), check outputs,
# convert them to HDF5 with the repo's post-processing.
set -o pipefail
cd /oaisys
OUT=${OUT:-/out}
THREADS=${DEMO_THREADS:-3}
mkdir -p "$OUT"
python3 docker/make_demo_cfg.py cfgExamples/OAISYS_default_cfg.json /tmp/demo_cfg.json "$OUT" || exit 1
blender --version | head -1
T0=$(date +%s)
# same invocation as run_oaisys.py, plus -t to cap the CPU threads
PYTHONPATH=/oaisys PYTHONNOUSERSITE=1 blender --background -t "$THREADS" \
  --python-use-system-env --python-exit-code 2 \
  --python terrain_stage_simulator_2_cmdline.py -- -c /tmp/demo_cfg.json 2>&1 \
  | sed 's/\x1b\[[0-9;]*m//g' | grep -v '^ *[.,;:'"'"'xXkKoO0NWdlc ]*$' | tee /tmp/oaisys.log
RC=$?
echo "[demo] blender exit code $RC, wall time $(( $(date +%s) - T0 )) s"
RUN_DIR=$(ls -d "$OUT"/*/ 2>/dev/null | sort | tail -1)
python3 docker/check_outputs.py "$RUN_DIR" "$RC"; CHK=$?
echo "[demo] HDF5 post-processing (post_processing/apply_post_processing.py)"
(cd post_processing && python3 apply_post_processing.py --config-file /oaisys/docker/pp_hdf5.yaml \
   FORMAT hdf5 BASE_PATH "$RUN_DIR") ; PPRC=$?
python3 - "$RUN_DIR" <<'PY' ; H5=$?
import glob, sys, h5py
fs = sorted(glob.glob(sys.argv[1] + "/*.hdf5"))
for f in fs:
    with h5py.File(f) as h:
        print("  ", f.split("/")[-1], {k: (h[k].shape, str(h[k].dtype)) for k in h})
sys.exit(0 if fs else 1)
PY
if [ $CHK -eq 0 ] && [ $PPRC -eq 0 ] && [ $H5 -eq 0 ]; then
  echo "[demo] RESULT: PASS"; exit 0
else
  echo "[demo] RESULT: FAIL (check=$CHK postproc=$PPRC hdf5=$H5)"; exit 1
fi
