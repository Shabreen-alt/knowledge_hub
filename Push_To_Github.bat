@echo off
cd /d "%~dp0"
echo 🚀 Setting up Git...
git init
git add .
git commit -m "Initial commit of BabyAuto Scraper"
git branch -M main
git remote remove origin
git remote add origin https://github.com/purushotham03011-star/BabyCenter-automation.git
echo.
echo ☁️ Pushing to GitHub...
echo (A sign-in window might pop up - please sign in!)
git push -u origin main
pause
