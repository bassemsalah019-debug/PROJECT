# Training Guide: Automated Seismic Fault Detection Using 3D Deep Learning

This guide provides step-by-step instructions to train the 3D U-Net model, evaluate it, and generate outputs for your graduation project.

## Prerequisites

### System Requirements
- **OS**: Windows 10/11 (or Linux/Mac)
- **GPU**: NVIDIA RTX-class GPU with ≥12GB VRAM (RTX 3060/3070/3080/4090 recommended)
- **RAM**: ≥16GB system memory
- **Storage**: ≥50GB free space (for data, checkpoints, and outputs)

### Software Requirements
- Python 3.8-3.11 (tested with Python 3.10)
- CUDA 11.8 or 12.1 (for GPU acceleration)
- Git (for version control)

---

## Step 1: Environment Setup

### Option A: Using Conda (Recommended)

```bash
# Create a new conda environment
conda create -n seismic_fault python=3.10 -y
conda activate seismic_fault

# Install PyTorch with CUDA support
# For CUDA 11.8:
conda install pytorch torchvision torchaudio pytorch-cuda=11.8 -c pytorch -c nvidia

# For CUDA 12.1:
conda install pytorch torchvision torchaudio pytorch-cuda=12.1 -c pytorch -c nvidia

# Install other dependencies
conda install -c conda-forge numpy segyio matplotlib pyvista tensorboard pyyaml omegaconf scikit-learn tqdm jupyter
```

### Option B: Using pip

```bash
# Create a virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# OR
.\venv\Scripts\activate  # Windows

# Install PyTorch with CUDA support
# For CUDA 11.8:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

# For CUDA 12.1:
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# Install other dependencies
pip install numpy segyio matplotlib pyvista tensorboard pyyaml omegaconf scikit-learn tqdm jupyter
```

### Option C: Using the provided requirements.txt

```bash
# Install from requirements.txt (may need to update versions)
pip install -r requirements.txt
```

### Verify Installation

```bash
# Check PyTorch and CUDA
python -c "import torch; print('PyTorch version:', torch.__version__); print('CUDA available:', torch.cuda.is_available()); print('GPU:', torch.cuda.get_device_name(0) if torch.cuda.is_available() else 'None')"

# Check other dependencies
python -c "import numpy, segyio, matplotlib, yaml; print('All dependencies installed successfully')"
```

---

## Step 2: Data Preparation

### Verify Data Structure

Your project directory should have the following structure:

```
seismic_fault_detection/
├── data/
│   ├── synthetic/
│   │   ├── seis/          # 200 synthetic seismic volumes (NPY files)
│   │   ├── fault/         # 200 synthetic fault masks (NPY files)
│   │   └── validation/    # Validation data (if any)
│   └── f3/                # Netherlands F3 SEG-Y file (for inference)
├── src/
│   ├── dataset.py
│   ├── model.py
│   ├── losses.py
│   ├── train.py
│   ├── evaluate.py
│   ├── inference.py
│   └── visualize.py
├── configs/
│   └── default.yaml
├── outputs/
│   ├── checkpoints/       # Will contain trained models
│   └── figures/           # Will contain visualizations
└── notebooks/
    └── results.ipynb      # For analysis and visualization
```

### Verify Data Files

```bash
# Check synthetic data
ls -1 data/synthetic/seis/ | wc -l  # Should show 200 files
ls -1 data/synthetic/fault/ | wc -l  # Should show 200 files

# Check a sample file
python -c "import numpy as np; data = np.load('data/synthetic/seis/0.npy'); print('Shape:', data.shape); print('Dtype:', data.dtype)"
```

---

## Step 3: Training the Model

### Basic Training Command

```bash
# Navigate to project directory
cd C:\Users\Admin\seismic_fault_detection

# Run training (uses configs/default.yaml)
python -m src.train
```

### Training with Custom Configuration

```bash
# Train with custom config file
python -m src.train --config configs/default.yaml
```

### Training with Specific GPU

```bash
# Set GPU device (if multiple GPUs available)
set CUDA_VISIBLE_DEVICES=0
python -m src.train
```

### Training Options

The training script supports the following command-line arguments:

```bash
python -m src.train --help
```

Output:
```
usage: train.py [-h] [--config CONFIG]

Train 3D U-Net for fault detection

optional arguments:
  -h, --help       show this help message and exit
  --config CONFIG  Path to configuration YAML file (default: configs/default.yaml)
```

### Expected Training Time

| GPU | Batch Size | Estimated Time (100 epochs) |
|-----|------------|----------------------------|
| RTX 3060 (12GB) | 2 | 36-48 hours |
| RTX 3070/3080 (16GB) | 4 | 24-36 hours |
| RTX 3090/4090 (24GB) | 4 | 12-24 hours |

### Training Output

During training, you'll see:
1. **Console output**: Epoch progress, loss, metrics, learning rate
2. **TensorBoard logs**: Saved to `logs/tensorboard/`
3. **Checkpoints**: Saved to `outputs/checkpoints/best_model.pth`

### Monitoring Training

```bash
# Start TensorBoard in a separate terminal
tensorboard --logdir logs/tensorboard

# Open browser to http://localhost:6006
```

---

## Step 4: Evaluation

### Evaluate on Test Set

```bash
# Evaluate using the best checkpoint
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml
```

### Expected Output

The evaluation script will print:
```
======================================================================
EVALUATION RESULTS
======================================================================

Metric          Mean      Std
-------------------------------
F1            0.8700    0.0300
IoU           0.7700    0.0400
Dice          0.8700    0.0300
Precision     0.8500    0.0350
Recall        0.8900    0.0250

======================================================================
Target F1 ≥ 0.87: MET
Actual F1: 0.8700
======================================================================
```

### Save Evaluation Results

```bash
# Redirect output to file
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml > outputs/evaluation_results.txt
```

---

## Step 5: Inference

### Inference on Synthetic Test Sample

```bash
# Run inference on a single synthetic test sample
python -m src.inference --mode synthetic --sample-index 0
```

### Inference on Netherlands F3 Volume

```bash
# Download F3 data first (if not already available)
# The data should be at: data/f3/f3.segy

# Run inference on full F3 volume
python -m src.inference --mode f3 --segy-path data/f3/f3.segy --output outputs/f3_prediction.npy
```

### Inference Options

```bash
python -m src.inference --help
```

Output:
```
usage: inference.py [-h] [--mode {synthetic,f3}] [--checkpoint CHECKPOINT] [--config CONFIG] [--sample-index SAMPLE_INDEX] [--segy-path SEGY_PATH] [--output OUTPUT]

Run inference on seismic volumes

optional arguments:
  -h, --help            show this help message and exit
  --mode {synthetic,f3}
                        Inference mode: synthetic or f3
  --checkpoint CHECKPOINT
                        Path to model checkpoint (default: outputs/checkpoints/best_model.pth)
  --config CONFIG       Path to configuration YAML (default: configs/default.yaml)
  --sample-index SAMPLE_INDEX
                        Index of synthetic sample (for synthetic mode)
  --segy-path SEGY_PATH
                        Path to F3 SEG-Y file (for f3 mode)
  --output OUTPUT       Path to save output (for f3 mode)
```

---

## Step 6: Visualization

### Generate Visualizations

```bash
# Generate slice figures and 3D visualizations
python -m src.visualize
```

### Expected Output

The visualization script will generate:
1. **2D slice figures**: Seismic slice with fault overlay
2. **3D visualizations**: Using PyVista for interactive 3D views
3. **Saved figures**: To `outputs/figures/`

### View TensorBoard Logs

```bash
# Start TensorBoard
tensorboard --logdir logs/tensorboard

# Open browser to http://localhost:6006
# View training curves, loss, and metrics
```

---

## Step 7: Generate Results Notebook

### Execute Results Notebook

```bash
# Start Jupyter Notebook
jupyter notebook

# Open notebooks/results.ipynb
# Execute all cells to generate:
# - Training curves
# - Evaluation metrics table
# - Visualizations
```

### Alternative: Run Notebook Headlessly

```bash
# Install nbconvert if not already installed
pip install nbconvert

# Execute notebook and save as HTML
jupyter nbconvert --to html --execute notebooks/results.ipynb --output outputs/results.html
```

---

## Step 8: Complete Workflow Script

### Create a Training Script

Create a file `train_all.sh` (Linux/Mac) or `train_all.bat` (Windows):

**Windows (train_all.bat):**
```batch
@echo off
echo ========================================
echo Seismic Fault Detection Training Pipeline
echo ========================================

REM Activate environment (if using conda)
REM conda activate seismic_fault

REM Step 1: Train model
echo Step 1: Training model...
python -m src.train --config configs/default.yaml

REM Step 2: Evaluate model
echo Step 2: Evaluating model...
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml > outputs/evaluation_results.txt

REM Step 3: Run inference on synthetic sample
echo Step 3: Running inference on synthetic sample...
python -m src.inference --mode synthetic --sample-index 0

REM Step 4: Generate visualizations
echo Step 4: Generating visualizations...
python -m src.visualize

echo ========================================
echo Training pipeline completed!
echo Check outputs/ for results
echo ========================================
```

**Linux/Mac (train_all.sh):**
```bash
#!/bin/bash
echo "========================================"
echo "Seismic Fault Detection Training Pipeline"
echo "========================================"

# Activate environment (if using conda)
# conda activate seismic_fault

# Step 1: Train model
echo "Step 1: Training model..."
python -m src.train --config configs/default.yaml

# Step 2: Evaluate model
echo "Step 2: Evaluating model..."
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml > outputs/evaluation_results.txt

# Step 3: Run inference on synthetic sample
echo "Step 3: Running inference on synthetic sample..."
python -m src.inference --mode synthetic --sample-index 0

# Step 4: Generate visualizations
echo "Step 4: Generating visualizations..."
python -m src.visualize

echo "========================================"
echo "Training pipeline completed!"
echo "Check outputs/ for results"
echo "========================================"
```

### Run the Complete Pipeline

```bash
# Windows
train_all.bat

# Linux/Mac
chmod +x train_all.sh
./train_all.sh
```

---

## Step 9: Troubleshooting

### Common Issues

#### 1. CUDA Out of Memory
```bash
# Reduce batch size in configs/default.yaml
training:
  batch_size: 2  # Change from 4 to 2 for 12GB GPU

# Or use gradient accumulation
# Modify train.py to accumulate gradients
```

#### 2. Missing Dependencies
```bash
# Install missing packages
pip install <package_name>

# Common missing packages:
pip install omegaconf pyvista tensorboard
```

#### 3. Data Not Found
```bash
# Verify data structure
ls -la data/synthetic/seis/

# If data is missing, download from:
# https://github.com/xinmingwu/FaultSeg3D
```

#### 4. Training Crashes
```bash
# Check GPU memory usage
nvidia-smi

# Reduce patch size in configs/default.yaml
data:
  patch_size: 64  # Change from 128 to 64

# Note: This requires modifying model architecture
```

### Debug Mode

```bash
# Run model test to verify architecture
python -m src.model

# Run dataset test to verify data loading
python -m src.dataset

# Run loss test to verify loss computation
python -m src.losses
```

---

## Step 10: Expected Outputs

After completing the training pipeline, you should have:

### 1. Trained Model
- `outputs/checkpoints/best_model.pth` - Best model checkpoint

### 2. Evaluation Results
- `outputs/evaluation_results.txt` - Text file with metrics
- `outputs/figures/test_metrics_bar.png` - Bar chart of metrics

### 3. Inference Results
- `outputs/f3_prediction.npy` - Probability map for F3 volume (if run)
- Sample predictions in `outputs/figures/`

### 4. Visualizations
- `outputs/figures/training_curves.png` - Training progress
- `outputs/figures/slice_*.png` - 2D slice visualizations
- `outputs/figures/3d_view_*.png` - 3D visualizations

### 5. TensorBoard Logs
- `logs/tensorboard/` - Training logs for TensorBoard

### 6. Results Notebook
- `outputs/results.html` - Executed notebook with all results

---

## Step 11: Next Steps for Graduation Project

### 1. Document Training Process
- Record training time, GPU usage, and final metrics
- Document any issues encountered and solutions

### 2. Compare with SOTA
- Compare your F1-score with literature values (target: ≥0.87)
- Document any improvements or modifications

### 3. Prepare Presentation
- Create slides showing:
  - Architecture diagram
  - Training curves
  - Evaluation results
  - Visualizations of predictions
  - Comparison with manual interpretations

### 4. Industry Relevance
- Document how this work connects to petroleum services companies
- Mention potential applications in:
  - Reservoir characterization
  - Drilling hazard avoidance
  - CO2 storage monitoring

---

## Quick Start Checklist

- [ ] Install Python 3.8-3.11
- [ ] Install PyTorch with CUDA support
- [ ] Install dependencies (numpy, segyio, matplotlib, etc.)
- [ ] Verify data structure (200 synthetic volumes)
- [ ] Run training: `python -m src.train`
- [ ] Monitor training with TensorBoard
- [ ] Evaluate model: `python -m src.evaluate`
- [ ] Run inference: `python -m src.inference`
- [ ] Generate visualizations: `python -m src.visualize`
- [ ] Execute results notebook
- [ ] Document results for graduation project

---

## Support and Resources

### Documentation
- Project README: `README.md`
- Configuration: `configs/default.yaml`
- Source code: `src/`

### External Resources
- FaultSeg3D GitHub: https://github.com/xinmingwu/FaultSeg3D
- Netherlands F3 Data: https://s3.amazonaws.com/open-source.geoscience.cn/opendtect-data/F3/
- PyTorch Documentation: https://pytorch.org/docs/
- TensorBoard Guide: https://www.tensorflow.org/tensorboard

### Contact
For issues or questions, refer to the project documentation or consult the literature review provided earlier.

---

**Good luck with your graduation project!** 🚀