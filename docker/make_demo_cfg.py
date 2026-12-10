"""Derive a small CPU demo config from cfgExamples/OAISYS_default_cfg.json."""
import json, os, sys
src, dst, out = sys.argv[1], sys.argv[2], sys.argv[3]
cfg = json.load(open(src))
W, H = [int(v) for v in os.environ.get("DEMO_RES", "320x240").split("x")]
spp = int(os.environ.get("DEMO_SPP", "16"))
s = cfg["SIMULATION_SETUP"]
s["outputPath"] = out
s["numBatches"] = int(os.environ.get("DEMO_BATCHES", "2"))
s["numSamplesPerBatch"] = int(os.environ.get("DEMO_SAMPLES_PER_BATCH", "2"))
s["saveBlenderFiles"] = False
r = cfg["RENDER_SETUP"]
r["GENERAL"]["renderDevice"] = "CPU"
for p in r["RENDER_PASSES"]:
    if p["type"] == "RGBDPass":
        p["passParams"]["renderSamples"] = spp
for sen in cfg["SENSOR_SETUP"]["SENSORS"]:
    sp = sen["sensorParams"]
    W0, H0 = sp["imageResolution"]
    k = list(sp["KMatrix"])
    k[0] *= W / W0; k[2] *= W / W0; k[4] *= H / H0; k[5] *= H / H0
    sp["imageResolution"] = [W, H]
    sp["KMatrix"] = k
json.dump(cfg, open(dst, "w"), indent=2)
print(f"[demo] cfg: {W}x{H}, {spp} spp, CPU, {s['numBatches']} batches x {s['numSamplesPerBatch']} samples -> {out}")
