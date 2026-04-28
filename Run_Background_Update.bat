@echo off
cd /d "%~dp0"
echo 🚀 Starting Background Scraper Update...
echo This window will close automatically when finished.
py src/auto_updater.py
timeout /t 5
