@echo off
cd /d "%~dp0"
echo Starting Iron Niti Automation Scraper...
py -m streamlit run src/scraper_app.py
pause
