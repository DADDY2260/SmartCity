@echo off
echo 🚀 Starting Enhanced Mumbai Infrastructure Monitor...
echo.
echo 📱 Web Dashboard: http://localhost:8000
echo 🔌 API Documentation: http://localhost:8000/docs
echo 📊 Health Check: http://localhost:8000/health
echo 🎯 System Status: http://localhost:8000/api/v1/status
echo.
echo ============================================================
echo.

cd enhanced_interface
python main.py

pause
