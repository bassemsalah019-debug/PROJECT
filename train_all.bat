@echo off
echo ========================================
echo Seismic Fault Detection Training Pipeline
echo ========================================

REM Uses the Python 3.10 environment (torch + CUDA verified on this machine)
set PY=py -3.10

REM Step 1: Train model
echo Step 1: Training model...
%PY% -m src.train --config configs/default.yaml

REM Step 2: Evaluate model
echo Step 2: Evaluating model...
%PY% -m src.evaluate --checkpoint outputs/checkpoints/best_model.pth --config configs/default.yaml > outputs/evaluation_results.txt

REM Step 3: Run inference on synthetic sample
echo Step 3: Running inference on synthetic sample...
%PY% -m src.inference --mode synthetic --sample-index 0

REM Step 4: Module self-test figures (random data).
REM Real result figures come from notebooks/results.ipynb after training.
echo Step 4: Generating self-test visualizations...
%PY% -m src.visualize

echo ========================================
echo Training pipeline completed!
echo Check outputs/ for results
echo ========================================

pause