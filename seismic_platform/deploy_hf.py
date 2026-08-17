"""Deploy the Seismic Intelligence OS to Hugging Face (free tier).

Strategy (weights stay private on a free account):
  - the 77 MB checkpoint goes to a PRIVATE model repo;
  - the app code goes to a PUBLIC Docker Space (no weights bundled);
  - the Space downloads the checkpoint at runtime with WEIGHTS_TOKEN.

Secrets are read from the environment (never hard-coded):
  HF_TOKEN   (required)  Hugging Face write token
  MIMO_KEY   (optional)  LLM API key -> Space secret LLM_API_KEY (not committed)
  HF_USER    (optional)  override detected username

Usage:  HF_TOKEN=hf_xxx MIMO_KEY=sk_xxx python seismic_platform/deploy_hf.py
"""

from __future__ import annotations

import os
import shutil
import tempfile
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[1]
_IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", ".venv", "data", "node_modules",
                                 ".pytest_cache", "*.db", "*.db-*",
                                 # images are binary -> force LFS; omit them so the
                                 # HF commit stays pure-git (avoids the LFS storage cap)
                                 "*.png", "*.jpg", "*.jpeg", "*.gif", "screen.png")

HF_README = """---
title: Seismic Intelligence OS
emoji: 🛰️
colorFrom: green
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
short_description: AI platform for synthetic-to-real seismic fault detection
---

# Seismic Intelligence OS

Production platform over a 3D U-Net (FaultSeg3D) fault-detection model: live
inference + 3D viewer, prospect intelligence, analytics, a document-grounded
Seismic Copilot (RAG), and automated report generation. Inference-only.

The trained checkpoint is loaded at runtime from a private model repo
(`WEIGHTS_REPO` + `WEIGHTS_TOKEN`). To enable an OpenAI-compatible Copilot set
`LLM_PROVIDER` / `LLM_API_KEY` / `LLM_BASE_URL` in Space settings; otherwise the
Copilot uses the offline template provider. Health probe: `/api/health`.
"""


def _copy(src: Path, dst: Path):
    if src.is_dir():
        shutil.copytree(src, dst, ignore=_IGNORE, dirs_exist_ok=True)
    elif src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)


def stage() -> Path:
    d = Path(tempfile.mkdtemp(prefix="hfspace_"))
    _copy(ROOT / "seismic_platform", d / "seismic_platform")
    shutil.rmtree(d / "seismic_platform" / "data", ignore_errors=True)
    _copy(ROOT / "src", d / "src")
    _copy(ROOT / "seismicfaultnet" / "core", d / "seismicfaultnet" / "core")
    _copy(ROOT / "seismicfaultnet" / "config.yaml", d / "seismicfaultnet" / "config.yaml")
    _copy(ROOT / "seismicfaultnet" / "docs", d / "seismicfaultnet" / "docs")
    _copy(ROOT / "model" / "model3.json", d / "model" / "model3.json")
    # metrics json — NOT the checkpoint (private repo) and NOT figures (kept
    # out to avoid LFS; analytics/datasets figures degrade gracefully).
    _copy(ROOT / "outputs" / "verification", d / "outputs" / "verification")
    for js in (ROOT / "outputs").glob("*.json"):
        shutil.copy2(js, d / "outputs" / js.name)
    _copy(ROOT / "stitch_seismic_intelligence_os", d / "stitch_seismic_intelligence_os")
    for md in ROOT.glob("*.md"):
        shutil.copy2(md, d / md.name)
    # Dockerfile WITHOUT the checkpoint COPY (fetched at runtime instead)
    dockerfile = (ROOT / "seismic_platform" / "Dockerfile").read_text(encoding="utf-8")
    dockerfile = "\n".join(l for l in dockerfile.splitlines() if "best_model.pth" not in l)
    (d / "Dockerfile").write_text(dockerfile, encoding="utf-8")
    (d / "README.md").write_text(HF_README, encoding="utf-8")
    # Empty .gitattributes: no file in the app upload needs LFS (checkpoint is in
    # the private repo), so keep everything as plain git and avoid the space's
    # old LFS tracking rules.
    (d / ".gitattributes").write_text("", encoding="utf-8")
    (d / "knowledge").mkdir(exist_ok=True)
    (d / "knowledge" / ".gitkeep").write_text("", encoding="utf-8")
    return d


def main():
    token = os.environ["HF_TOKEN"]
    api = HfApi(token=token)
    who = os.environ.get("HF_USER") or api.whoami()["name"]
    # HF_SPACE targets an EXISTING space (free tier can't create new Docker spaces).
    space_id = os.environ.get("HF_SPACE") or f"{who}/seismic-intelligence-os"
    weights_id = os.environ.get("WEIGHTS_REPO_ID") or f"{who}/seismic-faultseg3d-weights"

    # 1) private weights repo (skip upload if already present)
    print(f"Weights repo (private): {weights_id}")
    try:
        api.create_repo(weights_id, repo_type="model", private=True, exist_ok=True)
    except Exception as e:  # noqa: BLE001 — tolerate 'already exists'
        print("  (create skipped:", str(e)[:60], ")")
    if not os.environ.get("SKIP_WEIGHTS"):
        api.upload_file(path_or_fileobj=str(ROOT / "outputs" / "checkpoints" / "best_model.pth"),
                        path_in_repo="best_model.pth", repo_id=weights_id, repo_type="model",
                        commit_message="Add epoch-207 checkpoint")
        print("  checkpoint uploaded.")
    else:
        print("  checkpoint upload skipped (already present).")

    # 2) target Space (create only if a new id was requested; else push to existing)
    if not os.environ.get("HF_SPACE"):
        api.create_repo(space_id, repo_type="space", space_sdk="docker", private=False, exist_ok=True)
    print(f"Space: {space_id}")
    api.add_space_variable(space_id, "WEIGHTS_REPO", weights_id)
    api.add_space_secret(space_id, "WEIGHTS_TOKEN", token, description="read weights from private repo")
    key = os.environ.get("MIMO_KEY")
    if key:
        api.add_space_secret(space_id, "LLM_API_KEY", key, description="LLM API key (mimo)")
        print("  stored LLM_API_KEY secret.")

    d = stage()
    size_mb = sum(f.stat().st_size for f in d.rglob("*") if f.is_file()) / 1e6
    print(f"  staged {size_mb:.0f} MB -> uploading app (clean replace)…")
    api.upload_folder(folder_path=str(d), repo_id=space_id, repo_type="space",
                      commit_message="Deploy Seismic Intelligence OS", delete_patterns="*")
    shutil.rmtree(d, ignore_errors=True)
    print("DONE: https://huggingface.co/spaces/" + space_id)


if __name__ == "__main__":
    main()
