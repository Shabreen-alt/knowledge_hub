@echo off
cd /d "%~dp0"
echo Starting Iron Niti Automation Scraper...
py -m streamlit run scraper_app.py
pause
