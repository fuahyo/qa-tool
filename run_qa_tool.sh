#!/bin/bash

echo
echo "=== QA Tool Launcher (Linux/macOS) ==="
echo

# Check for Python
if ! command -v python3 &> /dev/null; then
    echo "[ERROR] Python3 is not installed or not in PATH."
    exit 1
fi

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "[INFO] Creating virtual environment..."
    python3 -m venv venv
else
    echo "[INFO] Virtual environment already exists."
fi

# Activate the virtual environment
source venv/bin/activate
if [ $? -ne 0 ]; then
    echo "[ERROR] Failed to activate virtual environment."
    exit 1
fi

# Install dependencies
if [ -f "requirements.txt" ]; then
    echo "[INFO] Installing dependencies from requirements.txt..."
    pip install -r requirements.txt
else
    echo "[WARNING] requirements.txt not found. Installing minimum package..."
    pip install streamlit
fi

# Run the Streamlit app
echo "[INFO] Launching QA Tool..."
streamlit run qa_tool_streamlit.py

# Deactivate the virtual environment
deactivate 2>/dev/null

echo
echo "[DONE] QA Tool exited."
