@echo off
SETLOCAL

echo.
echo === QA Tool Launcher ===
echo.

:: Check for Python
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed or not added to PATH.
    pause
    EXIT /B 1
)

:: Create virtual environment if it doesn't exist
IF NOT EXIST venv (
    echo [INFO] Creating virtual environment...
    python -m venv venv
) ELSE (
    echo [INFO] Virtual environment already exists.
)

:: Activate virtual environment
CALL venv\Scripts\activate.bat
IF ERRORLEVEL 1 (
    echo [ERROR] Failed to activate virtual environment.
    pause
    EXIT /B 1
)

:: Install dependencies
IF EXIST requirements.txt (
    echo [INFO] Installing dependencies from requirements.txt...
    pip install -r requirements.txt
) ELSE (
    echo [WARNING] requirements.txt not found. Installing minimum package...
    pip install streamlit
)

:: Run the Streamlit app
echo [INFO] Launching QA Tool...
streamlit run qa_tool_streamlit.py

:: Deactivate virtual environment
CALL venv\Scripts\deactivate.bat 2>nul

echo.
echo [DONE] QA Tool exited.
pause
ENDLOCAL
