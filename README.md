# Automated Seismic Fault Detection Using 3D Deep Learning

Graduation project implementing a 3D U-Net for automated seismic fault detection.
Trains on synthetic data and transfers to real Netherlands F3 field data.

## Key Value Proposition: Transfer Learning

This project demonstrates **transfer learning** in seismic interpretation:
- **Train** only on synthetic data (FaultSeg3D — 200 volume pairs)
- **Test** on real Netherlands F3 field data (no real fault labels needed for training)

This is exactly how **SLB, Halliburton, Baker Hughes** use deep learning in production workflows. The model learns fault patterns from synthetic examples and generalizes to real seismic volumes.

## Project Structure

```
seismic_fault_detection/
├── data/
│   ├── synthetic/     ← FaultSeg3D NPY pairs (seismic + fault mask)
│   │   ├── seis/     ← Seismic volumes (128×128×128 NPY files)
│   │   └── fault/    ← Fault masks (128×128×128 NPY files, binary 0/1)
│   └── f3/           ← Netherlands F3 SEG-Y file
├── src/
│   ├── dataset.py    ← PyTorch Dataset + DataLoader + augmentation
│   ├── model.py      ← 3D U-Net architecture
│   ├── losses.py     ← BCEDice loss + weighted BCE
│   ├── train.py      ← Full training loop
│   ├── evaluate.py   ← F1, IoU, Dice, Precision, Recall
│   ├── inference.py  ← Sliding window inference on full volume
│   └── visualize.py  ← matplotlib 2D slices + pyvista 3D
├── configs/
│   └── default.yaml  ← ALL hyperparameters (no hardcoded values)
├── notebooks/
│   └── results.ipynb ← Final figures + comparison table
├── outputs/
│   ├── checkpoints/  ← Saved model weights
│   └── figures/      ← Generated visualizations
├── requirements.txt
└── README.md
```

## Architecture

**3D U-Net** (FaultSeg3D design):
- Input: `(batch, 1, 128, 128, 128)` — single channel seismic amplitude
- Output: `(batch, 1, 128, 128, 128)` — sigmoid probability map
- Encoder: 4 levels, channels [16, 32, 64, 128], stride-2 conv downsampling
- Bottleneck: 256 channels
- Decoder: symmetric, trilinear upsampling + skip connections
- Normalization: BatchNorm3d after every Conv3d
- Activation: ReLU (final layer: Sigmoid)

## Training

- **Loss**: `0.5 × BCE(pos_weight=10) + 0.5 × (1 - Dice)`
- **Optimizer**: Adam (lr=1e-4, weight_decay=1e-5)
- **Scheduler**: ReduceLROnPlateau (patience=10, factor=0.5, track val_F1)
- **Batch size**: 4 (for 24GB GPU) / 2 (for 12GB GPU)
- **Epochs**: up to 300 with early stopping (patience=25 on val_F1). The **promoted
  model** is the best-validation checkpoint at **epoch 207** (the 300-epoch run
  early-stopped at 232). An earlier 100-epoch run (best epoch 99) is preserved as
  `best_model_100ep.pth`.
- **Data split**: 160 train / 20 val / 20 test (from 200 synthetic volumes), seed 42
- **Augmentation**: RandomFlip3D, RandomRotate90, GaussianNoise

## Results (Final — Promoted Model, epoch 207)

**Synthetic held-out test set (20 volumes):**

| Metric | @ threshold 0.5 | @ validation-tuned 0.84 |
|---|---|---|
| **F1 / Dice** | **0.8625** | **0.8773** |
| IoU | 0.7597 | 0.7830 |
| Precision | 0.7927 | 0.8609 |
| Recall | 0.9465 | 0.8946 |

The tuned F1 of **0.877 meets/exceeds the published FaultSeg3D benchmark (≈ 0.87)**.
Validation F1 = 0.858. ~6.47 M parameters.

**Zero-shot transfer to real surveys** (no fine-tuning; real-data operating
threshold **0.25**, since the model is under-confident out-of-distribution — the
synthetic 0.5 threshold is too strict for field data):

| Survey | Coherent fraction | Notes |
|---|---|---|
| **F3** (North Sea) | **0.937** | 651×951×462, ~24 s inference |
| **Penobscot** (Nova Scotia) | **0.987** | 601×481×1501, ~33 s; 2nd independent survey |

Real surveys have no dense fault labels, so transfer is assessed by *coherence*
(fraction of detections forming large connected surfaces) plus visual/geological
plausibility, not a real-data F1. See `FINAL_PROJECT_REPORT.md` (Sections M, N) and
`EXECUTIVE_SUMMARY.md`.

## Installation

```bash
# Clone repository
git clone <repo-url>
cd seismic_fault_detection

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
.\venv\Scripts\Activate.ps1  # Windows

# Install dependencies
pip install -r requirements.txt

# Verify GPU
python -c "import torch; print(torch.cuda.is_available())"
```

## Data Setup

### Synthetic Data (FaultSeg3D)
1. Download from: github.com/xinwucwp/faultSeg
2. Place files (`.npy` or raw `.dat` both supported):
   - Seismic: `data/synthetic/seis/` (200 training volumes)
   - Fault masks: `data/synthetic/fault/` (200 training masks)
   - Official validation set: `data/synthetic/validation/{seis,fault}/` (20 raw `.dat` pairs)
3. Each file: shape (128, 128, 128), float32

### F3 Real Data
1. Download SEG-Y from: opendtect.org/osr (dGB Open Seismic Repository)
2. Place file: `data/f3/f3.segy`
3. Dimensions: 651 inlines × 951 crosslines × 462 time samples
   (the survey polygon is irregular — `src.inference.load_segy_cube` rebuilds
   a zero-padded cube from trace headers automatically)

## Usage

### Training
```bash
python -m src.train --config configs/default.yaml
```

### Evaluation
```bash
# Held-out test split (20 volumes)
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml

# Official FaultSeg3D validation set (20 .dat volumes)
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth \
    --seismic-dir data/synthetic/validation/seis --fault-dir data/synthetic/validation/fault
```

### Inference on Synthetic Data
```bash
python -m src.inference --mode synthetic --sample-index 0
```

### Inference on F3 Data
```bash
python -m src.inference --mode f3 --segy-path data/f3/f3.segy --output outputs/f3_prediction.npy
```

### Visualization
```bash
# Generate slice figures
python -m src.visualize

# View TensorBoard logs
tensorboard --logdir logs/tensorboard
```

## Integration Path

Model outputs can be:
- Loaded into **OpendTect** (open-source seismic interpretation)
- Exported as **SEG-Y probability volumes** compatible with **Petrel**

## Reference Papers

- Wu et al. 2019 (GEOPHYSICS): DOI 10.1190/geo2018-0646.1
- Zu et al. 2024 (JGR): DOI 10.1029/2024JH000232

## License

Academic use only — graduation project.
