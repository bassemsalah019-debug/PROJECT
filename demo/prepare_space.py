"""
prepare_space.py — assemble a self-contained Hugging Face Space at demo/space/.

Copies the app, requirements, README, weights-only checkpoint, the minimal src/
modules the app imports, and a few example volume/mask pairs — so the Space runs
without the full repository.
"""
import os, shutil, glob

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SPACE = os.path.join(HERE, "space")
N_EXAMPLES = 3

os.makedirs(SPACE, exist_ok=True)

# 1) app + config files
for f in ("app.py", "requirements.txt", "README.md"):
    shutil.copy(os.path.join(HERE, f), os.path.join(SPACE, f))

# 2) weights (run export_weights.py first)
w = os.path.join(HERE, "model_weights.pth")
if not os.path.exists(w):
    raise SystemExit("Run `python export_weights.py` first to create model_weights.pth")
shutil.copy(w, os.path.join(SPACE, "model_weights.pth"))

# 3) minimal src/ (only what app.py imports)
os.makedirs(os.path.join(SPACE, "src"), exist_ok=True)
for m in ("__init__.py", "model.py", "inference.py", "preprocessing.py"):
    src_file = os.path.join(ROOT, "src", m)
    if os.path.exists(src_file):
        shutil.copy(src_file, os.path.join(SPACE, "src", m))

# 4) a few example pairs
for sub in ("seis", "fault"):
    os.makedirs(os.path.join(SPACE, "examples", sub), exist_ok=True)
seis = sorted(glob.glob(os.path.join(ROOT, "data", "synthetic", "seis", "*.npy")),
              key=lambda p: int(os.path.splitext(os.path.basename(p))[0])
              if os.path.splitext(os.path.basename(p))[0].isdigit() else 0)[:N_EXAMPLES]
for s in seis:
    name = os.path.basename(s)
    shutil.copy(s, os.path.join(SPACE, "examples", "seis", name))
    f = os.path.join(ROOT, "data", "synthetic", "fault", name)
    if os.path.exists(f):
        shutil.copy(f, os.path.join(SPACE, "examples", "fault", name))

print(f"Space assembled at: {SPACE}")
print(f"  examples: {len(seis)} volume/mask pairs")
print("Next: create a Gradio Space on huggingface.co, then from demo/space/:")
print("  git init && git lfs install && git lfs track '*.pth' '*.npy'")
print("  git add . && git commit -m 'demo' && git remote add origin <space-url> && git push")
