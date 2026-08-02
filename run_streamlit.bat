@echo off
rem Disable Streamlit onboarding prompt
set STREAMLIT_NO_ONBOARDING=1

rem Change to the folder containing health.py
cd /d "C:\Users\Kiran Kumar\OneDrive\Desktop\FullStack Project-2\SmartNutritionProjectWorking\SMART NUTRITION ASSISTANT"

rem Launch Streamlit on port 8502
python -m streamlit run health.py --server.port 8502