"""Checkpoint verification utility — prints epoch / val_F1 / config and an md5 fingerprint
of each checkpoint's sorted state_dict, and checks data-source existence. Reproduces the
table in CHECKPOINT_VERIFICATION.md. Run: py -3.10 experiments/_verify_ckpts.py"""
import os, sys, hashlib
import torch
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sd_hash(sd):
    h = hashlib.md5()
    for k in sorted(sd.keys()):
        h.update(k.encode())
        h.update(sd[k].detach().cpu().float().numpy().tobytes())
    return h.hexdigest()[:12]


def meta(p, key="full"):
    if not os.path.exists(p):
        return f"MISSING: {p}"
    ck = torch.load(p, map_location="cpu", weights_only=False)
    if isinstance(ck, dict) and "model_state_dict" in ck:
        sd = ck["model_state_dict"]
        info = {k: v for k, v in ck.items() if k not in ("model_state_dict", "optimizer_state_dict")}
        return f"epoch={info.get('epoch')} | keys={list(info.keys())} | metrics={info} | sdhash={sd_hash(sd)}"
    else:
        sd = ck if isinstance(ck, dict) else ck
        return f"raw state_dict | sdhash={sd_hash(sd)}"


print("best_model.pth        :", meta(os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth")))
print("best_model_100ep.pth  :", meta(os.path.join(ROOT, "outputs", "checkpoints", "best_model_100ep.pth")))
print("demo/model_weights.pth:", meta(os.path.join(ROOT, "demo", "model_weights.pth")))

# existence of data sources for figure regeneration
for label, p in [
    ("uploaded F3 sgy", r"C:\Users\student\Desktop\My Data Bassem\Fault_enhancement_filter.sgy"),
    ("penobscot h5", os.path.join(ROOT, "data", "penobscot", "dataset.h5")),
    ("f3 segy", os.path.join(ROOT, "data", "f3", "f3.segy")),
    ("f3_prediction.npy", os.path.join(ROOT, "outputs", "f3_prediction.npy")),
    ("upload_prediction.npy", os.path.join(ROOT, "outputs", "upload_prediction.npy")),
]:
    print(f"{label:22}: {'EXISTS' if os.path.exists(p) else 'MISSING'}  {p}")
