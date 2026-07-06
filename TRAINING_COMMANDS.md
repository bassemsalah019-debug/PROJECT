# Training Commands Summary

## Current Status
✅ Project directory: `C:\Users\Admin\seismic_fault_detection`
✅ Data available: 200 synthetic volumes
✅ Source code: Complete
✅ Configuration: Ready

## Immediate Training Commands

### Option 1: Quick Training (Recommended)

Open Command Prompt and run:

```cmd
cd C:\Users\Admin\seismic_fault_detection
python -m src.train
```

### Option 2: Complete Pipeline

```cmd
cd C:\Users\Admin\seismic_fault_detection

REM Train model
python -m src.train

REM Evaluate model (after training completes)
python -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth

REM Run inference on synthetic sample
python -m src.inference --mode synthetic --sample-index 0

REM Generate visualizations
python -m src.visualize
```

### Option 3: Using Batch Scripts

```cmd
cd C:\Users\Admin\seismic_fault_detection

REM Run complete training pipeline
train_all.bat
```

## Expected Training Process

1. **Training starts**: You'll see epoch progress with loss and metrics
2. **Checkpoints saved**: Best model saved to `outputs/checkpoints/best_model.pth`
3. **TensorBoard logs**: Saved to `logs/tensorboard/`
4. **Training completes**: Early stopping after 20 epochs without improvement

## Monitoring Training

### Option A: Console Output
Training progress printed to console every epoch:
```
Epoch 1/100 | Train Loss: 0.4567 | Val Loss: 0.3456 | Val F1: 0.7890 | Val IoU: 0.6543 | LR: 0.000100
```

### Option B: TensorBoard (Recommended)
1. Open new Command Prompt
2. Run:
   ```cmd
   cd C:\Users\Admin\seismic_fault_detection
   tensorboard --logdir logs\tensorboard
   ```
3. Open browser to: `http://localhost:6006`
4. View training curves, loss, and metrics

## Expected Training Time

| GPU | Batch Size | Estimated Time |
|-----|------------|----------------|
| RTX 3060 (12GB) | 2 | 36-48 hours |
| RTX 3070/3080 (16GB) | 4 | 24-36 hours |
| RTX 3090/4090 (24GB) | 4 | 12-24 hours |

## Expected Results

After training completes, you should have:

### 1. Model Checkpoint
- `outputs/checkpoints/best_model.pth` (≈ 5-10 MB)

### 2. Evaluation Results
- `outputs/evaluation_results.txt` with metrics:
  - F1-score: Target ≥0.87
  - IoU: Target ≥0.77
  - Dice: Target ≥0.87

### 3. Visualizations
- `outputs/figures/training_curves.png`
- `outputs/figures/test_metrics_bar.png`
- `outputs/figures/slice_*.png`

### 4. TensorBoard Logs
- `logs/tensorboard/` with training history

## Troubleshooting

### Issue: "CUDA out of memory"
**Solution**: Edit `configs/default.yaml`:
```yaml
training:
  batch_size: 2  # Change from 4 to 2
```

### Issue: "Module not found" errors
**Solution**: Install missing packages:
```cmd
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118
pip install numpy segyio matplotlib pyvista tensorboard pyyaml omegaconf scikit-learn tqdm
```

### Issue: Training too slow
**Solution**: 
1. Reduce `patch_size` in config (requires model modification)
2. Use gradient accumulation
3. Consider using mixed precision training

## Next Steps After Training

1. **Document results** for graduation project
2. **Compare F1-score** with literature (target: ≥0.87)
3. **Prepare presentation** with visualizations
4. **Connect to industry** applications

## Files Created for Training

1. `TRAINING_GUIDE.md` - Complete instructions
2. `QUICK_START.md` - Quick reference
3. `train_all.bat` - Complete pipeline script
4. `setup.bat` - Environment setup script
5. `project_analysis.md` - Project rating and recommendations

## Quick Reference Commands

```cmd
REM Navigate to project
cd C:\Users\Admin\seismic_fault_detection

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

## Important Notes

1. **GPU Memory**: If you have <16GB VRAM, reduce batch size to 2
2. **Training Time**: First epoch may be slow due to data loading
3. **Early Stopping**: Training stops after 20 epochs without improvement
4. **Best Model**: Saved based on validation F1-score

## Success Criteria

Your training is successful if:
- ✅ Model trains without errors
- ✅ Validation F1-score reaches ≥0.80
- ✅ Checkpoint saved to `outputs/checkpoints/`
- ✅ TensorBoard logs generated
- ✅ Evaluation completes successfully

## For Graduation Project

1. **Record training time** and GPU usage
2. **Save final metrics** (F1, IoU, Dice, Precision, Recall)
3. **Generate visualizations** for presentation
4. **Compare with literature** values
5. **Document any issues** and solutions

---

**Ready to train?** Run: `python -m src.train`