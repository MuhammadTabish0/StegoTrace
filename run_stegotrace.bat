@echo off
cd /d "%~dp0"
echo Starting StegoTrace (http://localhost:8501)...
streamlit run app.py --server.headless false
pause
