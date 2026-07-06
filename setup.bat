@echo off
echo ========================================
echo Seismic Fault Detection - Quick Setup
echo ========================================

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8-3.11 and add it to PATH
    pause
    exit /b 1
)

echo Python found: 
python --version

REM Create virtual environment
echo.
echo Creating virtual environment...
python -m venv venv

REM Activate virtual environment
echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install dependencies
echo.
echo Installing dependencies...
pip install --upgrade pip

REM Install PyTorch with CUDA support
echo.
echo Installing PyTorch (this may take a few minutes)...
pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118

REM Install other dependencies
echo.
echo Installing other dependencies...
pip install numpy segyio matplotlib pyvista tensorboard pyyaml omegaconf scikit-learn tqdm jupyter

REM Verify installation
echo.
echo Verifying installation...
python -c "import torch; print('PyTorch version:', torch.__version__); print('CUDA available:', torch.cuda.is_available())"
python -c "import numpy, segyio, matplotlib, yaml; print('All dependencies installed successfully')"

echo.
echo ========================================
echo Setup completed successfully!
echo.
echo To start training, run:
echo   train_all.bat
echo.
echo Or activate environment and run manually:
echo   call venv\Scripts\activate.bat
echo   python -m src.train
echo ========================================
pause