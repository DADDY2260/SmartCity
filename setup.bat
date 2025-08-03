@echo off
echo ========================================
echo SIMAI Project Setup Script
echo ========================================

echo.
echo 1. Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo 2. Upgrading pip...
python -m pip install --upgrade pip

echo.
echo 3. Installing project dependencies...
pip install -r requirements.txt

echo.
echo 4. Testing basic setup...
python -c "print('✅ Python environment is working!')"

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo To activate the environment in the future:
echo   venv\Scripts\activate.bat
echo.
echo To run the project:
echo   python main.py
echo.
pause 