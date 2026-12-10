# OAISYS (IROS 2021) - headless, CPU-only replication image.
#
# Blender 3.6.21 LTS (the version pinned in run_oaisys.py; README still says 2.93)
# is installed from the official tarball. The demo renders a few procedurally
# generated planetary terrain scenes with Cycles on the CPU (small resolution,
# low sample count) and checks the annotation outputs (RGB, pinhole depth EXR,
# 2 semantic levels, instance), then runs the repo's HDF5 post-processing.
#
# Build:
#   docker build --progress=plain -t osrr/dlr-rm__oaisys:demo .
# Run demo (prints "[demo] RESULT: PASS|FAIL"):
#   docker run --rm --name osrr_oaisys osrr/dlr-rm__oaisys:demo
# Options (env): DEMO_THREADS=3 DEMO_BATCHES=2 DEMO_SAMPLES_PER_BATCH=2
#   DEMO_RES=320x240 DEMO_SPP=16 ; mount -v $PWD/out:/out to keep the renders.
# Full upstream run (default cfg, 640x480, 128 spp, GPU->CPU):
#   docker run --rm osrr/dlr-rm__oaisys:demo python3 run_oaisys.py --blender-install-path /opt/blender
FROM ubuntu:22.04

ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl xz-utils python3 python3-pip \
      libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libxkbcommon0 \
      libsm6 libice6 libgl1 libegl1 libglu1-mesa libxext6 \
    && rm -rf /var/lib/apt/lists/*

ARG BLENDER_VERSION=3.6.21
RUN mkdir -p /opt/blender \
 && curl -fsSL https://download.blender.org/release/Blender3.6/blender-${BLENDER_VERSION}-linux-x64.tar.xz \
    | tar -xJ -C /opt/blender \
 && ln -s /opt/blender/blender-${BLENDER_VERSION}-linux-x64/blender /usr/local/bin/blender

# deps for post_processing/ and for the output checker (system python, not Blender's)
RUN pip3 install --no-cache-dir numpy==1.23.5 opencv-python-headless==4.8.1.78 pillow \
      scikit-image==0.21.0 yacs h5py pyyaml

ENV OPENCV_IO_ENABLE_OPENEXR=1
WORKDIR /oaisys
COPY . /oaisys
RUN chmod +x docker/run_demo.sh
CMD ["/oaisys/docker/run_demo.sh"]
