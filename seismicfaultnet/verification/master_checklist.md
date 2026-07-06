# Verification — Master Checklist (evidence-backed)

> Every item below was proven by a real command whose output is quoted.

| # | Check | Evidence | Status |
|---|---|---|---|
| 1 | GPU present, 16 GB | `nvidia-smi` → `NVIDIA RTX 2000 Ada, 16380 MiB, 581.15` | ✅ |
| 2 | Model is a plain U-Net (no dropout/attention) | `model3.json` layers; `src/inference.py:260` "this model has no dropout" | ✅ |
| 3 | Dependencies install in a clean venv | `pip install torch(cpu)+deps` → `imports OK, torch 2.12.1+cpu` | ✅ |
| 4 | Core unit tests pass | `pytest seismicfaultnet/tests -q` → **7 passed in 23.81s** | ✅ |
| 5 | OOM ladder falls back (batch 4→2) | `test_oom_ladder_falls_back` passes (simulated OOM) | ✅ |
| 6 | Inference shape/range correct | `test_inference_shape_and_range` — output == input, probs ∈ [0,1] | ✅ |
| 7 | E2E pipeline on the REAL checkpoint | `smoke_e2e` → inference 0.78s · TTA ok · 3 components · report ok · **PDF 48 KB** · ALL GREEN | ✅ |
| 8 | Bilingual report (EN+AR) generated | smoke → `EN 1623 chars, AR 1243 chars` (offline template) | ✅ |
| 9 | Arabic PDF renders | `smoke_report.pdf` (48 KB) built with reshaper+bidi + Windows Arabic font | ✅ |
| 10 | All 8 pages + app modules import | import check → **ALL APP MODULES IMPORT OK: 11 modules** | ✅ |
| 11 | Dashboard launches & serves | `streamlit run …` → `/_stcore/health` = `ok`, index 200 at http://localhost:8501 | ✅ |

## Commands (reproduce)
```powershell
seismicfaultnet\.venv\Scripts\python.exe -m pytest seismicfaultnet\tests -q
seismicfaultnet\.venv\Scripts\python.exe -m seismicfaultnet.scripts.smoke_e2e
seismicfaultnet\run.bat            # or: streamlit run seismicfaultnet\app\main.py
```

## Not yet verified (needs the CUDA torch build — flagged, >500 MB install)
- Live GPU VRAM-peak numbers and true GPU OOM-ladder rung (CPU build was used for
  verification). Install `torch==2.6.0 --index-url .../cu124` for the live GPU defense.
