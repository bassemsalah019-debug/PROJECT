"""Export a light, weights-only checkpoint for the demo / Hugging Face Space."""
import os, torch
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
src = os.path.join(ROOT, "outputs", "checkpoints", "best_model.pth")
dst = os.path.join(HERE, "model_weights.pth")
ckpt = torch.load(src, map_location="cpu", weights_only=False)
torch.save(ckpt["model_state_dict"], dst)
mb = os.path.getsize(dst) / 1e6
print(f"Saved {dst} ({mb:.1f} MB) from epoch {ckpt['epoch']+1}, val_F1 {ckpt['val_F1']:.4f}")
