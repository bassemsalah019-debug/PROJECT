# Quick Start Instructions

## Files Created

1. **TRAINING_GUIDE.md** - Complete step-by-step training instructions
2. **train_all.bat** - Windows batch script to run complete training pipeline
3. **setup.bat** - Windows batch script to set up environment and install dependencies

## Immediate Next Steps

### Option 1: Quick Setup (Recommended for Windows)

1. Open Command Prompt as Administrator
2. Navigate to project directory:
   ```cmd
   cd C:\Users\Admin\seismic_fault_detection
   ```
3. Run setup script:
   ```cmd
   setup.bat
   ```
4. After setup completes, run training:
   ```cmd
   train_all.bat
   ```

### Option 2: Manual Setup

1. **Install Python dependencies** (if not already installed):
   ```cmd
   pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
   pip install numpy segyio matplotlib pyvista tensorboard pyyaml omegaconf scikit-learn tqdm jupyter
   ```

2. **Verify data exists**:
   ```cmd
   dir data\synthetic\seis\*.npy | find /c /v ""
   ```
   Should show 200 files.

3. **Run training**:
   ```cmd
   python -m src.train
   ```

4. **Monitor training** (in separate terminal):
   ```cmd
   tensorboard --logdir logs\tensorboard
   ```
   Open browser to http://localhost:6006

### Option 3: Step-by-Step Training

If you prefer to run each step manually:

```cmd
REM 1. Train model
python -m src.train --config configs/default.yaml

REM 2. Evaluate model
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml

REM 3. Run inference on synthetic sample
python -m src.inference --mode synthetic --sample-index 0

REM 4. Generate visualizations
python -m src.visualize
```

## Expected Training Time

- **RTX 3060 (12GB)**: 36-48 hours
- **RTX 3070/3080 (16GB)**: 24-36 hours  
- **RTX 3090/4090 (24GB)**: 12-24 hours

## Expected Outputs

After training completes, you'll have:

1. **Trained model**: `outputs/checkpoints/best_model.pth`
2. **Evaluation results**: `outputs/evaluation_results.txt`
3. **Visualizations**: `outputs/figures/`
4. **TensorBoard logs**: `logs/tensorboard/`

## Troubleshooting

### If you get "CUDA out of memory":
Edit `configs/default.yaml` and change:
```yaml
training:
  batch_size: 2  # Change from 4 to 2
```

### If dependencies are missing:
```cmd
pip install <package_name>
```

### If data is missing:
Download from: https://github.com/xinmingwu/FaultSeg3D

## Next Steps After Training

1. **Document results** for your graduation project
2. **Compare F1-score** with literature (target: ≥0.87)
3. **Prepare presentation** with visualizations
4. **Connect to industry** applications (petroleum services)

## Files to Review

- `TRAINING_GUIDE.md` - Complete instructions
- `project_analysis.md` - Project rating and recommendations
- `README.md` - Project overview
- `configs/default.yaml` - Training configuration

## Quick Commands Reference

```cmd
REM Activate environment (if using virtual environment)
call venv\Scripts\activate.bat

REM Train model
python -m src.train

REM Evaluate model
python -m src.evaluate

REM Run inference
python -m src.inference --mode synthetic --sample-index 0

REM Generate visualizations
python -m src.visualize

REM Start TensorBoard
tensorboard --logdir logs\tensorboard
```

## Support

For detailed instructions, see `TRAINING_GUIDE.md`
For project analysis, see `project_analysis.md`
For previous literature review, check session history