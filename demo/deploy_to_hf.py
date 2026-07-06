"""Deploy the FaultLens Gradio demo to a Hugging Face Space.

Usage (PowerShell):
    $env:HF_TOKEN = "<your HF write token>"
    python demo/deploy_to_hf.py                 # -> hazemaaa/faultlens
    python demo/deploy_to_hf.py <user>/<space>  # custom target

This uploads the self-contained `demo/space/` folder (app, requirements, minimal
src/, model_weights.pth, examples). The Space builds automatically afterwards.

NB: this publishes the trained weights + source to a PUBLIC Space. Make the Space
private in its settings first if the model/data must stay confidential.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

from huggingface_hub import create_repo, upload_folder

DEFAULT_REPO = "hazemaaa/faultlens"


def main() -> None:
    token = os.environ.get("HF_TOKEN")
    if not token:
        sys.exit("ERROR: set HF_TOKEN (a Hugging Face *write* token) first.")

    repo_id = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_REPO
    folder = str(Path(__file__).resolve().parent / "space")

    print(f"Creating Space {repo_id} ...")
    create_repo(repo_id, repo_type="space", space_sdk="gradio", exist_ok=True, token=token)

    print(f"Uploading {folder} ...")
    upload_folder(
        folder_path=folder,
        repo_id=repo_id,
        repo_type="space",
        token=token,
        commit_message="Deploy FaultLens 3D seismic fault detection demo",
    )
    print(f"Done -> https://huggingface.co/spaces/{repo_id}")


if __name__ == "__main__":
    main()
