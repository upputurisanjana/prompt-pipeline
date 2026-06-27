@echo off
echo ========================================
echo Prompt Pipeline - Streamlit App Launcher
echo ========================================
echo.

echo Checking dependencies...
python -c "import streamlit; import requests" 2>nul
if %errorlevel% neq 0 (
    echo Installing dependencies...
    python -m pip install streamlit requests
    if %errorlevel% neq 0 (
        echo.
        echo ERROR: Failed to install dependencies
        echo Please run manually: pip install streamlit requests
        pause
        exit /b 1
    )
)

echo.
echo Starting Streamlit app...
echo The app will open in your browser at http://localhost:8501
echo Press Ctrl+C to stop the server
echo.

python -m streamlit run app.py

pause
